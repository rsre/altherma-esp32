#include "daikin_altherma.h"
#include "esp_timer.h"
#include "esphome/core/log.h"
#include <cmath>

namespace esphome::daikin_altherma {
static const char *const TAG = "daikin_altherma";

void ParameterSwitch::write_state(bool state) {
  if (this->parent_ != nullptr)
    this->parent_->request_write(this->index_, state ? 1 : 0);
}
void ParameterNumber::control(float value) {
  if (this->parent_ != nullptr && std::isfinite(value) && value >= 0 && value <= 100)
    this->parent_->request_write(this->index_, static_cast<uint16_t>(std::lround(value * 10)));
}
void Altherma::add_switch(ParameterSwitch *entity, uint16_t write_id, uint16_t read_id) {
  const size_t index = this->protocol_.parameters.size();
  if (!this->protocol_.add_parameter(0x35, write_id, read_id, 0, 1)) {
    this->mark_failed();
    return;
  }
  entity->set_parent(this, index);
  this->switches_[index] = entity;
}
void Altherma::add_number(ParameterNumber *entity, uint16_t write_id, uint16_t read_id, uint16_t minimum, uint16_t maximum) {
  const size_t index = this->protocol_.parameters.size();
  if (!this->protocol_.add_parameter(0x36, write_id, read_id, minimum, maximum)) {
    this->mark_failed();
    return;
  }
  entity->set_parent(this, index);
  this->numbers_[index] = entity;
}
void Altherma::setup() {
  this->bus_.register_callback(receive_, this);
  this->bus_.setup();
  if (this->bus_.is_failed())
    this->mark_failed();
  this->publish_();
}
void Altherma::request_write(size_t index, uint16_t value) {
  if (this->is_failed() || !this->protocol_.queue_write(index, value, esp_timer_get_time())) {
    ESP_LOGW(TAG, "Write refused: passive/fault, slot unavailable, feedback unseen, range or rate limit");
    return;
  }
  ESP_LOGI(TAG, "Queued parameter %u = %u; awaiting controller request and feedback", (unsigned) index, value);
}
void Altherma::receive_(void *arg, const uint8_t bytes[], uint32_t length, int64_t captured_us, uint32_t generation) {
  auto *self = static_cast<Altherma *>(arg);
  if (!self->protocol_.receive(bytes, length, captured_us, generation))
    ESP_LOGW(TAG, "Rejected P1/P2 packet; auxiliary discovery reset or control fault latched");
}
void Altherma::loop() {
  this->bus_.loop();
  if (this->bus_.is_failed()) {
    this->protocol_.bus_error();
    this->bus_.on_shutdown();
    this->publish_();
    this->mark_failed();
    return;
  }
  if (this->bus_.receive_errors() != this->errors_) {
    this->errors_ = this->bus_.receive_errors();
    this->protocol_.bus_error();
  }
  const int64_t now = esp_timer_get_time();
  const Reply *pending = this->protocol_.poll(now, this->bus_.activity_generation());
  if (pending != nullptr) {
    const Reply reply = *pending;
    const bool success = this->bus_.write_bytes(reply.bytes.data(), reply.length, reply.generation);
    this->protocol_.transmitted(reply, now, success);
    ESP_LOGD(TAG, "Auxiliary 0x%02X reply 0x%02X: %s", reply.bytes[1], reply.bytes[2], success ? "sent" : "cancelled");
  }
  if (this->revision_ != this->protocol_.revision())
    this->publish_();
}
void Altherma::publish_() {
  this->revision_ = this->protocol_.revision();
  for (size_t i = 0; i < MEASUREMENT_COUNT; i++) {
    const auto &reading = this->protocol_.measurements[i];
    if (this->measurements_[i] != nullptr && reading.known)
      this->measurements_[i]->publish_state(reading.value);
  }
  for (size_t i = 0; i < 3; i++) {
    const auto &reading = this->protocol_.status[i];
    if (this->status_[i] != nullptr && reading.known)
      this->status_[i]->publish_state(reading.value != 0);
  }
  for (size_t i = 0; i < this->protocol_.parameters.size(); i++) {
    const auto &observed = this->protocol_.parameters[i].observed;
    if (!observed.known)
      continue;
    if (this->switches_[i] != nullptr)
      this->switches_[i]->publish_state(observed.value != 0);
    if (this->numbers_[i] != nullptr)
      this->numbers_[i]->publish_state(observed.value / 10.0f);
  }
  if (this->ready_ != nullptr)
    this->ready_->publish_state(this->protocol_.control_ready() && !this->is_failed());
  if (this->fault_ != nullptr)
    this->fault_->publish_state(this->protocol_.fault() || this->is_failed());
  const char *state = !this->enabled_ ? "Passive" : this->protocol_.fault() || this->is_failed() ? "Fault: restart required" :
                      this->protocol_.address() == 0xF0 ? "Active: 0xF0 (experimental)" :
                      this->protocol_.address() == 0xF1 ? "Active: 0xF1 (experimental)" : "Discovering auxiliary slot";
  if (this->bus_status_ != nullptr)
    this->bus_status_->publish_state(state);
}
void Altherma::dump_config() {
  ESP_LOGCONFIG(TAG, "Daikin Altherma E-series, target %s (model mapping unverified)", this->model_.c_str());
  ESP_LOGCONFIG(TAG, "  Controls: %s; five unanswered polls required", this->enabled_ ? "experimental" : "passive");
  ESP_LOGCONFIG(TAG, "  Reply scheduling: 100/30 ms after capture, maximum 5 ms lateness");
  ESP_LOGCONFIG(TAG, "  Parameter feedback required; writes limited to one per parameter per 10 s");
  this->bus_.dump_config();
}
}  // namespace esphome::daikin_altherma
