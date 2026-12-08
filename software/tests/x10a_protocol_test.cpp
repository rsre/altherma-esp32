#include "../esphome/components/espaltherma_x10a/x10a_core.h"
#include "fixtures/real_epga_series.h"
#include <cassert>
#include <cmath>
#include <cstring>
#include <iostream>
#include <map>
#include <random>
#include <vector>
using namespace esphome::espaltherma_x10a;
using Bytes = std::vector<uint8_t>;

static Bytes reply(uint8_t command, const Bytes &data, uint8_t reg = 0) {
  Bytes bytes{command};
  if (command == 0x40) { bytes.push_back(reg); bytes.push_back(data.size() + 2); }
  bytes.insert(bytes.end(), data.begin(), data.end());
  bytes.push_back(checksum(bytes.data(), bytes.size()));
  return bytes;
}
static Bytes from_hex(const char *hex) {
  Bytes bytes;
  for (size_t i = 0; hex[i]; i += 2) { unsigned value; sscanf(hex + i, "%2x", &value); bytes.push_back(value); }
  return bytes;
}
static Bytes word(uint32_t value) {
  Bytes bytes(16);
  for (size_t i = 0; i < 4; i++) bytes[i] = value >> (i * 8);
  return bytes;
}
static Bytes floating(float value) { uint32_t bits; memcpy(&bits, &value, 4); return word(bits); }
struct Harness {
  Core core;
  Settings settings;
  uint32_t now{0};
  std::map<uint8_t, Bytes> registries;
  bool acknowledge{true}, unsupported_software{false};
  std::string unit_name{"EAVX16S23DJ6V7"};
  uint32_t total_heat{4200};
  unsigned requests{0};
  Harness() {
    settings.request_interval = 1; settings.update_interval = 1000; settings.stale_after = 5000;
    settings.power_estimates = true; settings.auxiliary_watts = 0;
    core.configure(settings);
    registries[0] = Bytes(13, 1);
    for (const auto &row : REAL_EPGA_SERIES[0]) registries[row.reg] = from_hex(row.hex);
    registries[0x63] = from_hex("800001700921073001");
    core.set_clock(1800000000, 60);
  }
  void feed(const Bytes &bytes) { for (uint8_t byte : bytes) core.receive(byte, now); }
  void cycle() {
    const uint32_t before = core.completed_cycles();
    for (size_t steps = 0; steps < 100000 && core.completed_cycles() == before; steps++, now++) {
      core.set_clock(1800000000 + now / 1000, 60);
      Request request;
      if (!core.next_request(now, request)) continue;
      requests++;
      assert(checksum(request.bytes.data(), request.length - 1) == request.bytes[request.length - 1]);
      // The sensor integration is constrained to these read commands.
      assert(request.command == 0x40 || request.command == 0x4C || request.command == 0x49 || request.command == 0x52);
      if (!acknowledge) continue;
      // Beta regression: an idle-line FF byte and a level-shifter's query echo.
      feed({0xFF}); feed(Bytes(request.bytes.begin(), request.bytes.begin() + request.length));
      if (request.command == 0x40) {
        auto it = registries.find(request.registry);
        if (it == registries.end()) feed({0x15, 0xEA});
        else feed(reply(0x40, it->second, request.registry));
      } else if (request.command == 0x4C) {
        feed(reply(0x4C, unsupported_software ? Bytes{0, 0, 0, 0} : Bytes{4, 0x29, 0, 0x18}));
      } else if (request.command == 0x49) {
        const char *name = unit_name.c_str();
        const size_t offset = request.bytes[2] | size_t(request.bytes[3]) << 8;
        assert(offset < 16);
        feed(reply(0x49, {uint8_t(offset < strlen(name) ? name[offset] : 0)}));
      } else {
        const uint16_t address = request.bytes[2] | uint16_t(request.bytes[3]) << 8;
        const std::map<uint16_t, Bytes> memory{
          {0x08C2, word(total_heat)}, {0x1A90, word(123)}, {0x1A74, word(12)}, {0x1A22, word(42)},
          {0x1A70, word(200)}, {0x1B44, word(80)}, {0x1AA0, floating(2000.5f)},
          {0x1A36, floating(1000.25f)}, {0x1A84, floating(10.5f)}, {0x08BE, word(2200)},
        };
        auto it = memory.find(address); assert(it != memory.end());
        feed(reply(0x52, it->second));
      }
    }
    assert(core.completed_cycles() == before + 1);
  }
};
int main() {
  FrameParser parser;
  Request request;
  request.bytes = {3, 0x40, 0x21, 0x9B, 0}; request.length = 4; request.registry = 0x21;
  parser.reset(request);
  auto recorded = from_hex("402112F9009500E600A8CEFF67011A00C4FF005E");
  FrameResult result = FrameResult::WAITING;
  parser.feed(0xFF);
  for (size_t i = 0; i < request.length; i++) parser.feed(request.bytes[i]);
  for (uint8_t byte : recorded) result = parser.feed(byte);
  assert(result == FrameResult::COMPLETE && parser.length == recorded.size());
  assert(parser.stray_bytes == 1 && parser.echoes == 1);
  parser.reset(request); parser.feed(0x40); parser.feed(0x60);
  assert(parser.feed(255) == FrameResult::LENGTH_ERROR);
  parser.reset(request); parser.feed(0x15); assert(parser.feed(0xEA) == FrameResult::NAK);
  recorded.back() ^= 1;
  parser.reset(request);
  for (uint8_t byte : recorded) result = parser.feed(byte);
  assert(result == FrameResult::CHECKSUM_ERROR);

  Harness bus;
  const size_t outside = bus.core.add_field(0x20, "R1T-Outdoor air temp.", ValueKind::NUMERIC);
  const size_t raw_signed = bus.core.add_field(0xA1, "(Raw data)Water heat exchanger inlet temp.", ValueKind::NUMERIC);
  const size_t brine = bus.core.add_field(0x21, "Brine inlet temp.", ValueKind::NUMERIC);
  const size_t corrected = bus.core.add_field(0x21, "Refrig. temp. evap. In", ValueKind::NUMERIC);
  const size_t old_label = bus.core.add_field(0x21, "Compressor outlet temperature", ValueKind::NUMERIC);
  const size_t current = bus.core.add_field(0x21, "INV primary current (A)", ValueKind::NUMERIC);
  const size_t short_slot = bus.core.add_field(0x63, "HP Forced FG", ValueKind::BINARY);
  bus.core.add_field(0x30, "INV frequency (rps)", ValueKind::NUMERIC);
  bus.core.add_field(0x60, "Operation Mode", ValueKind::TEXT); // absent labels remain unknown
  bus.core.add_field(0x61, "Leaving water temp. before BUH (R1T)", ValueKind::NUMERIC);
  bus.core.add_field(0x61, "Leaving water temp. after BUH (R2T)", ValueKind::NUMERIC);
  bus.core.add_field(0x61, "Inlet water temp.(R4T)", ValueKind::NUMERIC);
  bus.core.add_field(0x62, "Flow sensor (l/min)", ValueKind::NUMERIC);
  bus.registries[0xA1] = {0, 0xFA, 0, 0, 0};  // beta converter 119: -6 C, not 250 C
  bus.cycle();
  assert(std::fabs(bus.core.field(outside).number - 21.7f) < 0.01f);
  assert(bus.core.field(raw_signed).known && bus.core.field(raw_signed).number == -6.0f);
  assert(!bus.core.field(short_slot).known); // short response cannot read a stale checksum byte
  assert(bus.core.meter(0).known && bus.core.meter(0).number == 4200);
  assert(bus.core.meter(1).number == 123 && bus.core.meter(6).number == 2000.5f);
  assert(bus.core.identification().find("EAVX16S23DJ6V7") != std::string::npos);
  assert(bus.core.meter_status().find("18002904") != std::string::npos);
  assert(bus.core.echoes() > 0 && bus.core.stray_bytes() > 0);

  for (int cycle = 1; cycle < REAL_EPGA_CYCLES; cycle++) {
    for (const auto &row : REAL_EPGA_SERIES[cycle]) bus.registries[row.reg] = from_hex(row.hex);
    bus.cycle();
  }
  assert(bus.core.layout_corrections().find("0x21") != std::string::npos);
  assert(bus.core.field(brine).known && std::fabs(bus.core.field(brine).number - 22.5f) < 0.01f);
  assert(!bus.core.field(old_label).known); // no silent reuse for differently named sensors
  assert(bus.core.field(corrected).known);
  assert(bus.core.field(current).known);

  // Lifetime totals do not decrease, and initialization zeros are not new totals.
  bus.total_heat = 4000; bus.cycle(); assert(bus.core.meter(0).number == 4200);
  bus.total_heat = 0; bus.cycle(); assert(!bus.core.meter(0).known);
  bus.total_heat = 4300; bus.cycle(); assert(bus.core.meter(0).number == 4300);

  // Beta restart guard: a valid checksum on a zeroed identification is insufficient.
  const float previous_outdoor = bus.core.field(outside).number;
  bus.registries[0] = Bytes(13, 0); bus.registries[0x20] = Bytes(16, 0);
  bus.cycle();
  assert(bus.core.status(bus.now).find("restarting") != std::string::npos);
  assert(bus.core.field(outside).number == previous_outdoor);
  bus.registries[0] = Bytes(13, 1);
  bus.cycle();
  assert(bus.core.status(bus.now).find("restarting") == std::string::npos);

  // Missing reads expire rather than becoming false/zero sensor values.
  bus.acknowledge = false;
  bus.now += 6000; bus.core.tick(bus.now);
  assert(!bus.core.field(outside).known && !bus.core.online(bus.now));
  assert(!bus.core.meter(0).known && !bus.core.statistic(0).known);
  bus.acknowledge = true; bus.unsupported_software = true; bus.cycle();
  assert(bus.core.meter_status().find("Unsupported") != std::string::npos);
  assert(!bus.core.meter(0).known);

  Harness stats;
  stats.settings.stale_after = 120000; stats.core.configure(stats.settings);
  stats.core.add_field(0x30, "INV frequency (rps)", ValueKind::NUMERIC);
  stats.core.add_field(0x21, "INV primary current (A)", ValueKind::NUMERIC);
  stats.core.add_field(0x61, "Leaving water temp. before BUH (R1T)", ValueKind::NUMERIC);
  stats.core.add_field(0x61, "Leaving water temp. after BUH (R2T)", ValueKind::NUMERIC);
  stats.core.add_field(0x61, "Inlet water temp.(R4T)", ValueKind::NUMERIC);
  stats.core.add_field(0x62, "Flow sensor (l/min)", ValueKind::NUMERIC);
  stats.core.add_field(0x20, "R1T-Outdoor air temp.", ValueKind::NUMERIC);
  stats.registries[0x30][0] = 40;
  stats.registries[0x21][0] = 100; stats.registries[0x21][1] = 0;
  stats.registries[0x61][2] = 0x5E; stats.registries[0x61][3] = 1; // 35.0 before BUH
  stats.registries[0x61][4] = 0x68; stats.registries[0x61][5] = 1; // 36.0 after BUH
  stats.registries[0x61][8] = 0x36; stats.registries[0x61][9] = 1; // 31.0 return
  stats.registries[0x62][9] = 120; stats.registries[0x62][10] = 0; // 12 l/min
  for (int i = 0; i < 4; i++) { stats.cycle(); stats.now += 60000; }
  assert(std::fabs(stats.core.statistic(0).number - 4.18f) < 0.01f);
  assert(std::fabs(stats.core.statistic(1).number - 2.3f) < 0.01f);
  assert(stats.core.statistic(2).known); // beta warmup/Carnot gating has passed
  assert(stats.core.statistic(5).number > 0);
  const float accumulated_heat = stats.core.statistic(5).number;
  const Bytes valid_flow = stats.registries[0x62];
  stats.registries.erase(0x62); stats.cycle();
  assert(!stats.core.statistic(0).known);
  stats.now += 120000; stats.registries[0x62] = valid_flow; stats.cycle();
  assert(std::fabs(stats.core.statistic(5).number - accumulated_heat) < 0.0001f); // no energy across missing readings
  stats.settings.power_estimates = false; stats.core.configure(stats.settings);
  stats.now += 1000; stats.cycle();
  assert(!stats.core.statistic(1).known && !stats.core.statistic(2).known);

  // Identification can recover from a zeroed startup model, with bounded retries.
  Harness identification;
  identification.unit_name.clear(); identification.cycle();
  assert(identification.core.identification().find("EAVX") == std::string::npos);
  identification.unit_name = "EAVX16S23DJ6V7"; identification.cycle();
  assert(identification.core.identification().find(identification.unit_name) != std::string::npos);

  // A complete reply delivered at the deadline cannot refresh the link.
  Core late;
  Request late_request;
  assert(late.next_request(0, late_request));
  for (uint8_t byte : reply(0x4C, {4, 0x29, 0, 0x18})) late.receive(byte, 300);
  assert(!late.online(300) && late.failures() == 1);

  Harness disabled;
  disabled.settings.enabled = false; disabled.core.configure(disabled.settings);
  Request none;
  assert(!disabled.core.next_request(0, none));

  // Bounded malformed-stream parsing under address/undefined-behavior sanitizers.
  std::mt19937 random(0xA10A);
  for (unsigned trial = 0; trial < 10000; trial++) {
    parser.reset(request);
    for (unsigned i = 0, n = random() % 600; i < n; i++) parser.feed(random());
  }
  std::cout << "X10A beta: framing, echoes/noise, signed conversion, EPGA layout replay, restart guard, meters, expiry and 10000 malformed streams passed\n";
}
