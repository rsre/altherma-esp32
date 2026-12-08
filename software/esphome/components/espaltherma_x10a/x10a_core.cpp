#include "x10a_core.h"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <strings.h>
#define ESPALTHERMA_X10A_PRIVATE
#include "beta_catalog.tcc"
#include "beta_converters.tcc"
#include "beta_layoutfix.tcc"
#include "beta_detect.tcc"
#include "beta_stats.tcc"
#include "beta_unitguard.tcc"
#include "beta_readonly_meters.tcc"
#ifdef USE_ESP32
#include "esp_attr.h"
RTC_DATA_ATTR static StatsDay rtc_stats_day;
#else
static StatsDay rtc_stats_day;
#endif

namespace esphome::espaltherma_x10a {
namespace {
constexpr const char *MODEL = "Altherma(EPGA D EAB-EAV-EAVZ D(J) series 11-16kW)";
void numeric(Value &value, float number) {
  const bool known = std::isfinite(number);
  if (value.known != known || (known && value.number != number)) {
    value.number = number; value.known = known; value.revision++;
  }
}
void text(Value &value, const std::string &string, bool known = true) {
  if (value.known != known || value.text != string) {
    value.text = string; value.known = known; value.revision++;
  }
}
uint32_t le32(const uint8_t *bytes) {
  return uint32_t(bytes[0]) | uint32_t(bytes[1]) << 8 | uint32_t(bytes[2]) << 16 | uint32_t(bytes[3]) << 24;
}
struct Raw { bool valid{false}; uint8_t size{0}; std::array<uint8_t, 60> bytes{}; };
enum class JobKind { REGISTRY, GUARD_BEFORE, GUARD_AFTER, SOFTWARE, MODEL_BYTE, METER };
struct Job { JobKind kind; uint16_t address; size_t index{0}; };
struct Binding { uint8_t reg; std::string label; Value value; uint32_t read_at{0}; bool ever{false}; };
}
struct Core::Impl {
  Settings settings;
  int model{catalogFindModel(MODEL)};
  Converter converter;
  LayoutChecker layout{};
  UnitGuard guard{};
  std::vector<CatalogFix> fixes;
  std::array<Raw, 256> raw{};
  Raw before{}, after{};
  std::vector<Binding> bindings;
  std::vector<Job> jobs;
  size_t cursor{0};
  bool active{false}, waiting{false}, completed{false}, ever_online{false}, model_done{false};
  unsigned attempt{0}, model_attempts{0};
  uint32_t cycle_at{0}, sent_at{0}, next_at{0}, last_good{0}, expiry_at{0}, cycles{0}, errors{0};
  uint32_t statistics_at{0}, meters_at{0};
  uint32_t epoch{0}, up_clock{0};
  FrameParser parser;
  Request request;
  Stats stats;
  std::array<Value, 18> statistics;
  std::array<Value, 16> meters;
  std::array<uint32_t, 16> highest{};
  std::array<Raw, 16> pending_meters{};
  std::string software, unit_model, board_as, detected, corrections, meter_state{"Not identified"};
  std::array<char, 17> model_bytes{};
  const MeterProfile *meter_profile{nullptr};
  DetectResult detection{};

  Impl() {
    layoutCheckInit(layout, model);
    stats.begin(&rtc_stats_day);
    stats.settings.maxHeatKW = 25.6f;
    for (auto &value : statistics) value.kind = ValueKind::NUMERIC;
    for (auto &value : meters) value.kind = ValueKind::NUMERIC;
  }
  const CatalogEntry *entry(const Binding &binding) const {
    const int effective_model = catalogModelFor(binding.reg, model, fixes.data(), fixes.size());
    for (const auto &entry : CATALOG_ENTRIES)
      if (entry.reg == binding.reg && catalogInModel(entry, effective_model) &&
          strcasecmp(catalogLabel(entry), binding.label.c_str()) == 0)
        return &entry;
    return nullptr;
  }
  void advance(uint32_t now) { waiting = false; attempt = 0; cursor++; next_at = now + settings.request_interval; }
  void failed(uint32_t now, bool retry) {
    errors++;
    waiting = false;
    if (retry && ++attempt < 4) next_at = now + settings.request_interval;
    else advance(now);
  }
  void start(uint32_t now) {
    active = true; cursor = 0; attempt = 0; cycle_at = now;
    model_done = !unit_model.empty() || model_attempts >= 3;
    for (auto &frame : raw) { frame.valid = false; frame.size = 0; frame.bytes.fill(0); }
    before = {}; after = {};
    for (auto &frame : pending_meters) { frame.valid = false; frame.size = 0; frame.bytes.fill(0); }
    jobs.clear(); jobs.push_back({JobKind::SOFTWARE, 0}); jobs.push_back({JobKind::GUARD_BEFORE, 0});
    bool registries[256]{};
    for (const auto &binding : bindings) registries[binding.reg] = true;
    registries[0x60] = registries[0x63] = true;  // Identification even with a small custom selection.
    for (size_t reg = 1; reg < 256; reg++)
      if (registries[reg]) jobs.push_back({JobKind::REGISTRY, uint16_t(reg)});
    jobs.push_back({JobKind::GUARD_AFTER, 0});
    next_at = now;
  }
  void identified(const uint8_t *data) {
    char id[9];
    snprintf(id, sizeof(id), "%02X%02X%02X%02X", data[3], data[2], data[1], data[0]);
    if (software != id) {
      software = id; highest = {};
      unit_model.clear(); model_bytes.fill(0); model_attempts = 0; model_done = false;
      for (auto &value : meters) numeric(value, NAN);
    }
    meter_profile = nullptr;
    for (const auto &profile : METER_PROFILES)
      if (software == profile.software) meter_profile = &profile;
    meter_state = meter_profile ? "Mapped software " + software : "Unsupported software " + software;
    std::vector<Job> extra;
    if (!model_done) {
      model_attempts++; model_bytes.fill(0);
      for (size_t i = 0; i < 16; i++) extra.push_back({JobKind::MODEL_BYTE, uint16_t(i), i});
    }
    if (meter_profile && meter_profile->heat) {
      extra.push_back({JobKind::METER, meter_profile->heat, 0});
      for (size_t i = 0; i < 15; i++)
        if (meter_profile->counters[i]) extra.push_back({JobKind::METER, meter_profile->counters[i], i + 1});
    }
    jobs.insert(jobs.end() - 1, extra.begin(), extra.end());
  }
  void accepted(uint32_t now) {
    const Job job = jobs[cursor];
    const size_t offset = request.command == 0x40 ? 3 : 1;
    const size_t size = parser.length - offset - 1;
    const auto *payload = parser.buffer.data() + offset;
    ever_online = true; last_good = now;
    if (job.kind == JobKind::SOFTWARE && size == 4) identified(payload);
    else if (job.kind == JobKind::MODEL_BYTE && size == 1) {
      model_bytes[job.index] = char(payload[0]);
      if (payload[0] == 0 || job.index == 15) {
        model_done = true;
        bool valid = strlen(model_bytes.data()) >= 4 && model_bytes[0] >= 'A' && model_bytes[0] <= 'Z';
        for (const char *p = model_bytes.data(); *p; p++)
          valid &= (*p >= 'A' && *p <= 'Z') || (*p >= '0' && *p <= '9') || *p == '-' || *p == '/';
        if (valid) unit_model = model_bytes.data();
      }
    } else if (job.kind == JobKind::METER) {
      auto &target = pending_meters[job.index];
      target.valid = size >= 4; target.size = std::min<size_t>(size, target.bytes.size());
      std::copy(payload, payload + target.size, target.bytes.begin());
    } else if (request.command == 0x40) {
      Raw data;
      data.valid = true; data.size = size;
      std::copy(payload, payload + size, data.bytes.begin());
      if (job.kind == JobKind::GUARD_BEFORE) before = data;
      if (job.kind == JobKind::GUARD_AFTER) after = data;
      raw[request.registry] = data;
    }
    advance(now);
  }
  float number(const char *prefix) const {
    for (const auto &binding : bindings)
      if (strncasecmp(binding.label.c_str(), prefix, strlen(prefix)) == 0 && raw[binding.reg].valid)
        return binding.value.known ? binding.value.number : NAN;
    return NAN;
  }
  int flag(const char *prefix) const { float value = number(prefix); return std::isfinite(value) ? int(value != 0) : -1; }
  void finish(uint32_t now) {
    active = false; completed = true; cycles++;
    guard.answered(before.valid || after.valid);
    auto verdict = guard.poll(before.valid ? before.bytes.data() : nullptr, before.size,
                              after.valid ? after.bytes.data() : nullptr, after.size, now);
    if (verdict == UNIT_GUARD_HOLD) { stats.noReading(); stats.haveSample = false; update_statistics(now); return; }
    LayoutCycle cycle{};
    Survey survey{}; survey.protocol = 'I';
    if (software.size() == 8) {
      survey.hasSwId = true;
      for (size_t i = 0; i < 4; i++) survey.swId[3 - i] = strtoul(software.substr(i * 2, 2).c_str(), nullptr, 16);
    }
    snprintf(survey.unitModel, sizeof(survey.unitModel), "%s", unit_model.c_str());
    for (size_t reg = 0; reg < raw.size(); reg++) {
      if (!raw[reg].valid) continue;
      cycle.add(reg, raw[reg].bytes.data(), raw[reg].size);
      if (survey.count < SURVEY_MAX_REGS) {
        auto &target = survey.regs[survey.count++];
        target.id = reg; target.answered = true; target.len = raw[reg].size;
        memcpy(target.payload, raw[reg].bytes.data(), target.len);
      }
    }
    AsNumber as{};
    if (surveyAsNumber(survey, as)) {
      char board[40];
      if (as.suffix2 >= 0) snprintf(board, sizeof(board), "AS%07lu-%d%d %c", (unsigned long)as.body, as.suffix1, as.suffix2, as.letter);
      else snprintf(board, sizeof(board), "AS%07lu-%d %c", (unsigned long)as.body, as.suffix1, as.letter);
      board_as = board;
    }
    detectModel(survey, detection);
    detected = detection.model >= 0 ? CATALOG_MODELS[detection.model].name : "Unknown";
    detected += detection.confidence == DETECT_HIGH ? " (high confidence)" : " (unconfirmed)";
    layoutCheckCycle(layout, cycle);
    if (settings.automatic_layout) {
      for (size_t i = 0; i < layout.count; i++) {
        const auto &check = layout.regs[i];
        const int chosen = layoutCheckDecide(check);
        if (chosen < 0) continue;
        const int fix_model = check.c[chosen].model;
        auto previous = std::find_if(fixes.begin(), fixes.end(), [&](const CatalogFix &fix) { return fix.reg == check.reg; });
        if (previous == fixes.end()) fixes.push_back({check.reg, fix_model});
        else previous->model = fix_model;
      }
    }
    corrections.clear();
    for (const auto &fix : fixes) {
      char prefix[12]; snprintf(prefix, sizeof(prefix), "0x%02X: ", fix.reg);
      if (!corrections.empty()) corrections += "; ";
      corrections += prefix; corrections += CATALOG_MODELS[fix.model].name;
    }
    for (auto &binding : bindings) {
      const auto &data = raw[binding.reg];
      if (!data.valid) continue;
      const auto *definition = entry(binding);
      if (definition == nullptr || definition->offset + definition->size > data.size) {
        if (binding.value.kind == ValueKind::TEXT) text(binding.value, "Unavailable", false);
        else numeric(binding.value, NAN);
        continue;
      }
      LabelDef label(definition->reg, definition->offset, definition->conv, definition->size, definition->type, catalogLabel(*definition));
      converter.convert(&label, const_cast<uint8_t *>(data.bytes.data()) + definition->offset);
      binding.read_at = now; binding.ever = true;
      if (binding.value.kind == ValueKind::TEXT) text(binding.value, label.asString);
      else if (binding.value.kind == ValueKind::BINARY) numeric(binding.value, strcmp(label.asString, "ON") == 0 ? 1 : 0);
      else {
        char *end = nullptr;
        const float converted = strtof(label.asString, &end);
        numeric(binding.value, end != label.asString && *end == 0 ? converted : NAN);
      }
    }
    update_meters(now);
    bool stale = false;
    for (const auto &binding : bindings) if (binding.ever && !raw[binding.reg].valid) {
      // Only a missing input used below invalidates derived measurements.
      const char *prefixes[] = {"INV frequency", "INV primary current", "Flow sensor", "Leaving water temp.", "Inlet water temp", "Defrost Operation", "BUH Step", "3way valve", "Operation Mode"};
      for (const char *prefix : prefixes) stale |= strncasecmp(binding.label.c_str(), prefix, strlen(prefix)) == 0;
    }
    if (stale) { stats.noReading(); stats.haveSample = false; }
    else {
      StatsInput input;
      input.inv = number("INV frequency"); input.flow = number("Flow sensor");
      input.lw = number("Leaving water temp. before BUH"); input.lwAfter = number("Leaving water temp. after BUH");
      input.inlet = number("Inlet water temp"); input.outdoor = number("R1T-Outdoor air temp");
      input.amp = settings.power_estimates ? number("INV primary current") : NAN;
      input.volt = number("Voltage (N-phase)");
      input.v3 = flag("3way valve"); input.defrost = flag("Defrost Operation");
      input.buh = flag("BUH Step1"); input.buh2 = flag("BUH Step2");
      for (const auto &binding : bindings)
        if (binding.label == "Operation Mode" && binding.value.known && raw[binding.reg].valid)
          input.cooling = strcasestr(binding.value.text.c_str(), "cool") != nullptr;
      stats.update(input, epoch, now / 1000);
    }
    if (stats.haveSample) statistics_at = now;
    update_statistics(now);
  }
  void update_meters(uint32_t now) {
    if (!meter_profile) { for (auto &value : meters) numeric(value, NAN); return; }
    const auto &heat = pending_meters[0];
    const uint32_t total = heat.valid ? le32(heat.bytes.data()) : 0;
    if (!total || total > 4000000UL) {
      for (auto &value : meters) numeric(value, NAN);
      meter_state = "Waiting for loaded lifetime counters (" + software + ")";
      return;
    }
    highest[0] = std::max(highest[0], total);
    meters_at = now;
    numeric(meters[0], highest[0]);
    for (size_t i = 1; i < meters.size(); i++) {
      const auto &data = pending_meters[i];
      if (!data.valid) { numeric(meters[i], NAN); continue; }
      uint32_t value = le32(data.bytes.data());
      const bool energy_float = i >= 6 && i <= 8;
      const bool energy_count = i == 9;
      const bool energy_wh = i >= 10 && i <= 13;
      if (energy_float) {
        float kwh; memcpy(&kwh, &value, sizeof(kwh));
        if (!(kwh >= 0 && kwh < 4000000)) { numeric(meters[i], NAN); continue; }
        value = uint32_t(kwh * 1000.0f + 0.5f);
      } else if (energy_count) {
        if (value > 4000000UL) { numeric(meters[i], NAN); continue; }
        value *= 1000;
      }
      highest[i] = std::max(highest[i], value);
      numeric(meters[i], (energy_float || energy_count || energy_wh) ? highest[i] / 1000.0f : float(highest[i]));
    }
    meter_state = "Mapped software " + software;
  }
  void update_statistics(uint32_t now) {
    const auto &day = *stats.day;
    const float values[] = {stats.heatKW, stats.elecKW, stats.cop, stats.copToday(STATS_HEATING), stats.copToday(STATS_DHW),
      day.heatKWh[0], day.heatKWh[1], day.heatKWh[2], day.elecKWh[0], day.elecKWh[1], day.elecKWh[2],
      float(day.starts), float(stats.startsLastHour(epoch, now / 1000)), float(day.defrosts), day.runSec / 60.0f,
      day.buhSec / 60.0f, day.lastRunSec / 60.0f, day.lastPauseSec / 60.0f};
    for (size_t i = 0; i < statistics.size(); i++) {
      const bool electrical = i == 1 || (i >= 2 && i <= 4) || (i >= 8 && i <= 10);
      const bool daily = i >= 3 && i <= 15 && i != 12;
      numeric(statistics[i], !stats.haveSample || (electrical && !settings.power_estimates) || (daily && !epoch) ? NAN : values[i]);
    }
  }
};

Core::Core() : impl_(new Impl) {}
Core::~Core() = default;
void Core::configure(const Settings &settings) {
  impl_->settings = settings;
  impl_->stats.settings.voltage = settings.voltage; impl_->stats.settings.phases = settings.phases;
  impl_->stats.settings.auxW = settings.auxiliary_watts; impl_->stats.settings.powerFactor = settings.power_factor;
  impl_->stats.settings.buhKW[0] = settings.heater_kw[0]; impl_->stats.settings.buhKW[1] = settings.heater_kw[1];
}
size_t Core::add_field(uint8_t registry, const std::string &label, ValueKind kind) {
  impl_->bindings.push_back({registry, label, Value{kind, false, NAN, {}, 0}});
  return impl_->bindings.size() - 1;
}
void Core::set_clock(uint32_t epoch, int timezone_minutes) { impl_->epoch = epoch; impl_->stats.settings.tzMinutes = timezone_minutes; }
bool Core::next_request(uint32_t now, Request &request) {
  tick(now);
  auto &self = *impl_;
  if (!self.settings.enabled || self.waiting) return false;
  if (!self.active) {
    if (self.completed && uint32_t(now - self.cycle_at) < self.settings.update_interval) return false;
    self.start(now);
  }
  if (int32_t(now - self.next_at) < 0) return false;
  while (self.cursor < self.jobs.size() && self.jobs[self.cursor].kind == JobKind::MODEL_BYTE && self.model_done) self.cursor++;
  if (self.cursor == self.jobs.size()) { self.finish(now); return false; }
  const Job job = self.jobs[self.cursor];
  request = {};
  if (job.kind == JobKind::SOFTWARE) { request.command = 0x4C; request.reply_data = 4; request.length = 3; }
  else if (job.kind == JobKind::MODEL_BYTE) { request.command = 0x49; request.reply_data = 1; request.length = 5; }
  else if (job.kind == JobKind::METER) { request.command = 0x52; request.reply_data = 16; request.length = 5; }
  else { request.command = 0x40; request.registry = job.address; request.length = 4; }
  request.bytes[0] = request.length - 1; request.bytes[1] = request.command;
  if (request.command == 0x40) request.bytes[2] = request.registry;
  else if (request.length == 5) { request.bytes[2] = job.address & 0xFF; request.bytes[3] = job.address >> 8; }
  request.bytes[request.length - 1] = checksum(request.bytes.data(), request.length - 1);
  self.request = request; self.parser.reset(request); self.sent_at = now; self.waiting = true;
  return true;
}
void Core::receive(uint8_t byte, uint32_t now) {
  auto &self = *impl_;
  if (!self.waiting) return;
  if (uint32_t(now - self.sent_at) >= self.settings.timeout) { self.failed(now, true); return; }
  const FrameResult result = self.parser.feed(byte);
  if (result == FrameResult::COMPLETE) self.accepted(now);
  else if (result == FrameResult::NAK) self.failed(now, false);
  else if (result == FrameResult::CHECKSUM_ERROR || result == FrameResult::LENGTH_ERROR) self.failed(now, true);
}
void Core::tick(uint32_t now) {
  auto &self = *impl_;
  if (self.waiting && uint32_t(now - self.sent_at) >= self.settings.timeout) self.failed(now, true);
  if (uint32_t(now - self.expiry_at) < 1000) return;
  self.expiry_at = now;
  for (auto &binding : self.bindings) if (binding.ever && uint32_t(now - binding.read_at) >= self.settings.stale_after) {
    if (binding.value.kind == ValueKind::TEXT) text(binding.value, "Unavailable", false);
    else numeric(binding.value, NAN);
  }
  if (uint32_t(now - self.statistics_at) >= self.settings.stale_after) {
    self.stats.noReading(); self.stats.haveSample = false;
    for (auto &value : self.statistics) numeric(value, NAN);
  }
  if (uint32_t(now - self.meters_at) >= self.settings.stale_after)
    for (auto &value : self.meters) numeric(value, NAN);
}
const Value &Core::field(size_t index) const { return impl_->bindings.at(index).value; }
const Value &Core::statistic(size_t index) const { return impl_->statistics.at(index); }
const Value &Core::meter(size_t index) const { return impl_->meters.at(index); }
std::string Core::detected_definition() const { return impl_->detected.empty() ? "Unknown" : impl_->detected; }
std::string Core::identification() const { return impl_->unit_model + (impl_->software.empty() ? "" : " / software " + impl_->software) + (impl_->board_as.empty() ? "" : " / " + impl_->board_as); }
std::string Core::layout_corrections() const { return impl_->corrections.empty() ? "None" : impl_->corrections; }
std::string Core::meter_status() const { return impl_->meter_state; }
bool Core::online(uint32_t now) const { return impl_->ever_online && uint32_t(now - impl_->last_good) < impl_->settings.stale_after; }
std::string Core::status(uint32_t now) const {
  if (!impl_->settings.enabled) return "Polling disabled";
  if (impl_->guard.holding) return "Unit restarting: readings held";
  return online(now) ? "Connected (protocol I)" : "Waiting for X10A";
}
uint32_t Core::failures() const { return impl_->errors; }
uint32_t Core::stray_bytes() const { return impl_->parser.stray_bytes; }
uint32_t Core::echoes() const { return impl_->parser.echoes; }
uint32_t Core::completed_cycles() const { return impl_->cycles; }
}  // namespace esphome::espaltherma_x10a
