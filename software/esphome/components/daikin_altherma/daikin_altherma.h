#pragma once

#include "altherma_protocol.h"
#include "esphome/components/homebus/homebus_rmt.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/components/text_sensor/text_sensor.h"
#include "esphome/components/switch/switch.h"
#include "esphome/components/number/number.h"
#include "esphome/core/component.h"

namespace esphome::daikin_altherma {
class Altherma;
class ParameterSwitch : public switch_::Switch {
 public:
  void set_parent(Altherma *parent, size_t index) { this->parent_ = parent; this->index_ = index; }
 protected:
  void write_state(bool state) override;
  Altherma *parent_{nullptr};
  size_t index_{0};
};
class ParameterNumber : public number::Number {
 public:
  void set_parent(Altherma *parent, size_t index) { this->parent_ = parent; this->index_ = index; }
 protected:
  void control(float value) override;
  Altherma *parent_{nullptr};
  size_t index_{0};
};

class Altherma : public Component {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;
  void on_shutdown() override { this->bus_.on_shutdown(); }
  float get_setup_priority() const override { return setup_priority::HARDWARE; }
  void set_model(const std::string &model) { this->model_ = model; }
  void set_rx_pin(uint8_t pin) { this->bus_.set_rx_pin(pin); }
  void set_tx_pin(uint8_t pin) { this->bus_.set_tx_pin(pin); }
  void set_enable_pin(uint8_t pin) { this->bus_.set_enable_pin(pin); }
  void set_bit_rate(uint32_t rate) { this->bus_.set_bit_rate(rate); }
  void set_enable_control(bool enabled) {
    this->enabled_ = enabled;
    this->protocol_.set_control_enabled(enabled);
    this->bus_.set_enable_control(enabled);
  }
  void set_measurement_sensor(size_t index, sensor::Sensor *sensor) { this->measurements_[index] = sensor; }
  void set_status_sensor(size_t index, binary_sensor::BinarySensor *sensor) { this->status_[index] = sensor; }
  void set_control_ready_sensor(binary_sensor::BinarySensor *sensor) { this->ready_ = sensor; }
  void set_control_fault_sensor(binary_sensor::BinarySensor *sensor) { this->fault_ = sensor; }
  void set_bus_status_sensor(text_sensor::TextSensor *sensor) { this->bus_status_ = sensor; }
  void add_switch(ParameterSwitch *entity, uint16_t write_id, uint16_t read_id);
  void add_number(ParameterNumber *entity, uint16_t write_id, uint16_t read_id, uint16_t minimum, uint16_t maximum);
  void request_write(size_t index, uint16_t value);

 protected:
  static void receive_(void *arg, const uint8_t bytes[], uint32_t length, int64_t captured_us, uint32_t generation);
  void publish_();
  homebus::HomebusRMT bus_;
  AlthermaProtocol protocol_;
  std::string model_;
  bool enabled_{false};
  uint32_t errors_{0}, revision_{UINT32_MAX};
  std::array<sensor::Sensor *, MEASUREMENT_COUNT> measurements_{};
  std::array<binary_sensor::BinarySensor *, 3> status_{};
  std::array<ParameterSwitch *, 16> switches_{};
  std::array<ParameterNumber *, 16> numbers_{};
  binary_sensor::BinarySensor *ready_{nullptr}, *fault_{nullptr};
  text_sensor::TextSensor *bus_status_{nullptr};
};
}  // namespace esphome::daikin_altherma
