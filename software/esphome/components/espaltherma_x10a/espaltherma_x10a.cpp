#include "espaltherma_x10a.h"
#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome::espaltherma_x10a {
static const char *const TAG = "x10a";
void X10A::add_numeric(uint8_t reg, const std::string &label, sensor::Sensor *sensor) {
  bindings_.push_back({core_.add_field(reg, label, ValueKind::NUMERIC), sensor, nullptr, nullptr});
}
void X10A::add_binary(uint8_t reg, const std::string &label, binary_sensor::BinarySensor *sensor) {
  bindings_.push_back({core_.add_field(reg, label, ValueKind::BINARY), nullptr, sensor, nullptr});
}
void X10A::add_text(uint8_t reg, const std::string &label, text_sensor::TextSensor *sensor) {
  bindings_.push_back({core_.add_field(reg, label, ValueKind::TEXT), nullptr, nullptr, sensor});
}
void X10A::setup() {
  core_.configure(settings_);
}
void X10A::loop() {
  const uint32_t now = millis();
  const auto current = clock_ != nullptr ? clock_->now() : ESPTime{};
  core_.set_clock(current.is_valid() ? current.timestamp : 0, current.is_valid() ? ESPTime::timezone_offset() / 60 : 0);
  // Bound work per iteration. UART waiting and retries never block the P1/P2 loop.
  for (size_t read = 0; read < 64 && this->available(); read++) {
    uint8_t byte;
    if (!this->read_byte(&byte)) break;
    core_.receive(byte, now);
  }
  Request request;
  if (core_.next_request(now, request)) {
    this->write_array(request.bytes.data(), request.length);
    ESP_LOGV(TAG, "Read command 0x%02X / registry 0x%02X", request.command, request.registry);
  }
  if (uint32_t(now - last_publish_) >= 100) { last_publish_ = now; publish_(now); }
}
void X10A::publish_(uint32_t now) {
  for (auto &binding : bindings_) {
    const Value &value = core_.field(binding.index);
    if (binding.revision == value.revision) continue;
    binding.revision = value.revision;
    if (binding.numeric != nullptr) binding.numeric->publish_state(value.known ? value.number : NAN);
    if (binding.binary != nullptr) {
      if (value.known) binding.binary->publish_state(value.number != 0);
      else binding.binary->invalidate_state();
    }
    if (binding.text != nullptr) binding.text->publish_state(value.known ? value.text : "Unavailable");
  }
  if (uint32_t(now - last_diagnostics_) < 1000) return;
  last_diagnostics_ = now;
  for (size_t i = 0; i < statistics_.size(); i++) if (statistics_[i] != nullptr) {
    const auto &value = core_.statistic(i);
    statistics_[i]->publish_state(value.known ? value.number : NAN);
  }
  for (size_t i = 0; i < meters_.size(); i++) if (meters_[i] != nullptr) {
    const auto &value = core_.meter(i);
    meters_[i]->publish_state(value.known ? value.number : NAN);
  }
  const uint32_t counters[] = {core_.failures(), core_.stray_bytes(), core_.echoes(), core_.completed_cycles()};
  for (size_t i = 0; i < 4; i++) if (diagnostics_[i] != nullptr) diagnostics_[i]->publish_state(counters[i]);
  if (online_ != nullptr) online_->publish_state(core_.online(now));
  if (status_ != nullptr) status_->publish_state(core_.status(now));
  if (identification_ != nullptr) identification_->publish_state(core_.identification());
  if (detected_ != nullptr) detected_->publish_state(core_.detected_definition());
  if (corrections_ != nullptr) corrections_->publish_state(core_.layout_corrections());
  if (meter_status_ != nullptr) meter_status_->publish_state(core_.meter_status());
}
void X10A::dump_config() {
  ESP_LOGCONFIG(TAG, "ESPAltherma beta protocol I, EPGA D / EAB-EAV-EAVZ D(J), 9600 8E1");
  ESP_LOGCONFIG(TAG, "  %u register entities; automatic layout correction: %s", (unsigned)bindings_.size(), settings_.automatic_layout ? "enabled" : "disabled");
  ESP_LOGCONFIG(TAG, "  Electrical power/COP estimates: %s", settings_.power_estimates ? "enabled (configured assumptions)" : "disabled");
  ESP_LOGCONFIG(TAG, "  Polling: %s, every %lu ms; request interval %lu ms; stale after %lu ms", settings_.enabled ? "enabled" : "disabled",
                (unsigned long)settings_.update_interval, (unsigned long)settings_.request_interval, (unsigned long)settings_.stale_after);
}
}  // namespace esphome::espaltherma_x10a
