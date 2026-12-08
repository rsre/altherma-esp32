#pragma once
#include "x10a_core.h"
#include "esphome/core/component.h"
#include "esphome/components/uart/uart.h"
#include "esphome/components/time/real_time_clock.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/components/text_sensor/text_sensor.h"

namespace esphome::espaltherma_x10a {
class X10A : public Component, public uart::UARTDevice {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA; }
  void set_clock(time::RealTimeClock *clock) { this->clock_ = clock; }
  void set_enabled(bool value) { settings_.enabled = value; }
  void set_automatic_layout(bool value) { settings_.automatic_layout = value; }
  void set_power_estimates(bool value) { settings_.power_estimates = value; }
  void set_voltage(float value) { settings_.voltage = value; }
  void set_phases(unsigned value) { settings_.phases = value; }
  void set_power_factor(float value) { settings_.power_factor = value; }
  void set_auxiliary_watts(float value) { settings_.auxiliary_watts = value; }
  void set_heater_step_1_kw(float value) { settings_.heater_kw[0] = value; }
  void set_heater_step_2_kw(float value) { settings_.heater_kw[1] = value; }
  void set_update_interval(uint32_t value) { settings_.update_interval = value; }
  void set_request_interval(uint32_t value) { settings_.request_interval = value; }
  void set_timeout(uint32_t value) { settings_.timeout = value; }
  void set_stale_after(uint32_t value) { settings_.stale_after = value; }
  void add_numeric(uint8_t reg, const std::string &label, sensor::Sensor *sensor);
  void add_binary(uint8_t reg, const std::string &label, binary_sensor::BinarySensor *sensor);
  void add_text(uint8_t reg, const std::string &label, text_sensor::TextSensor *sensor);
  void set_statistics_sensor(size_t index, sensor::Sensor *sensor) { statistics_[index] = sensor; }
  void set_meters_sensor(size_t index, sensor::Sensor *sensor) { meters_[index] = sensor; }
  void set_diagnostic_sensor(size_t index, sensor::Sensor *sensor) { diagnostics_[index] = sensor; }
  void set_online_sensor(binary_sensor::BinarySensor *sensor) { online_ = sensor; }
  void set_status_sensor(text_sensor::TextSensor *sensor) { status_ = sensor; }
  void set_identification_sensor(text_sensor::TextSensor *sensor) { identification_ = sensor; }
  void set_detected_definition_sensor(text_sensor::TextSensor *sensor) { detected_ = sensor; }
  void set_layout_corrections_sensor(text_sensor::TextSensor *sensor) { corrections_ = sensor; }
  void set_meter_status_sensor(text_sensor::TextSensor *sensor) { meter_status_ = sensor; }
 protected:
  struct Binding {
    size_t index;
    sensor::Sensor *numeric{nullptr};
    binary_sensor::BinarySensor *binary{nullptr};
    text_sensor::TextSensor *text{nullptr};
    uint32_t revision{UINT32_MAX};
  };
  Settings settings_;
  Core core_;
  std::vector<Binding> bindings_;
  time::RealTimeClock *clock_{nullptr};
  std::array<sensor::Sensor *, 18> statistics_{};
  std::array<sensor::Sensor *, 16> meters_{};
  std::array<sensor::Sensor *, 4> diagnostics_{};
  binary_sensor::BinarySensor *online_{nullptr};
  text_sensor::TextSensor *status_{nullptr}, *identification_{nullptr}, *detected_{nullptr}, *corrections_{nullptr}, *meter_status_{nullptr};
  uint32_t last_publish_{0}, last_diagnostics_{0};
  void publish_(uint32_t now);
};
}  // namespace esphome::espaltherma_x10a
