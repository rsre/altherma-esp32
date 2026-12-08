#pragma once
#include "x10a_protocol.h"
#include <memory>
#include <string>
#include <vector>
#include <cmath>

namespace esphome::espaltherma_x10a {
enum class ValueKind { NUMERIC, BINARY, TEXT };
struct Value {
  ValueKind kind{ValueKind::NUMERIC};
  bool known{false};
  float number{NAN};
  std::string text{};
  uint32_t revision{0};
};
struct Settings {
  bool enabled{true}, automatic_layout{true}, power_estimates{false};
  uint32_t update_interval{30000}, request_interval{500}, timeout{300}, stale_after{120000};
  float voltage{230}, auxiliary_watts{100}, power_factor{1};
  unsigned phases{1};
  float heater_kw[2]{3, 3};
};
class Core {
 public:
  Core();
  ~Core();
  Core(const Core &) = delete;
  Core &operator=(const Core &) = delete;
  void configure(const Settings &settings);
  size_t add_field(uint8_t registry, const std::string &label, ValueKind kind);
  void set_clock(uint32_t epoch, int timezone_minutes);
  bool next_request(uint32_t now, Request &request);
  void receive(uint8_t byte, uint32_t now);
  void tick(uint32_t now);
  const Value &field(size_t index) const;
  const Value &statistic(size_t index) const;
  const Value &meter(size_t index) const;
  std::string detected_definition() const;
  std::string identification() const;
  std::string layout_corrections() const;
  std::string meter_status() const;
  std::string status(uint32_t now) const;
  bool online(uint32_t now) const;
  uint32_t failures() const;
  uint32_t stray_bytes() const;
  uint32_t echoes() const;
  uint32_t completed_cycles() const;
 private:
  struct Impl;
  std::unique_ptr<Impl> impl_;
};
}  // namespace esphome::espaltherma_x10a
