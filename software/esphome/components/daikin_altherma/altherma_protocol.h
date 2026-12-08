#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>
#include "../homebus/p1p2_packet.h"

namespace esphome::daikin_altherma {

// Independent E-series implementation from the documented packet format.
// Appliance-specific parameter mappings require validation; see docs/p1p2-protocol.md.
struct Reading {
  bool known{false};
  float value{0};
};
enum Measurement : size_t {
  ROOM_WALL, LEAVING_WATER, DHW_TANK, OUTDOOR, RETURN_WATER,
  MID_WATER, REFRIGERANT, ROOM, OUTDOOR_FILTERED, FLOW, MEASUREMENT_COUNT
};
struct Parameter {
  uint8_t type;
  uint16_t write_id;
  uint16_t read_id;
  uint16_t minimum;
  uint16_t maximum;
  Reading observed{};
  bool queued{false};
  bool awaiting_feedback{false};
  uint16_t desired{0};
  uint32_t version{0};
  int64_t command_us{0};
  int64_t sent_us{-10000000};
};
struct Reply {
  std::array<uint8_t, 24> bytes{};
  size_t length{0};
  uint32_t generation{0};
  int64_t due_us{0};
  uint16_t writes{0};
  std::array<uint32_t, 16> versions{};
};

class AlthermaProtocol {
 public:
  static constexpr int64_t POLL_WAIT_US = 200000;
  static constexpr int64_t POLL_REPLY_US = 100000;
  static constexpr int64_t REPLY_US = 30000;
  static constexpr int64_t DEADLINE_SLACK_US = 5000;
  static constexpr int64_t COMMAND_TTL_US = 60000000;
  static constexpr int64_t WRITE_INTERVAL_US = 10000000;

  void set_control_enabled(bool enabled) { this->enabled_ = enabled; }
  bool add_parameter(uint8_t type, uint16_t write_id, uint16_t read_id, uint16_t minimum, uint16_t maximum) {
    if (this->parameters.size() >= 16 || (type != 0x35 && type != 0x36) || minimum > maximum ||
        (type == 0x35 && maximum > 255) || write_id == 0xFFFF || read_id == 0xFFFF)
      return false;
    for (const auto &parameter : this->parameters)
      if (parameter.type == type && (parameter.write_id == write_id || parameter.read_id == read_id))
        return false;
    this->parameters.push_back(Parameter{type, write_id, read_id, minimum, maximum});
    return true;
  }
  bool control_ready() const { return this->enabled_ && !this->fault_ && this->address_ != 0; }
  bool fault() const { return this->fault_; }
  uint8_t address() const { return this->address_; }
  uint32_t revision() const { return this->revision_; }
  uint32_t expired_commands() const { return this->expired_commands_; }
  bool busy() const { return this->awaiting_echo_ || this->reply_pending_; }

  bool queue_write(size_t index, uint16_t value, int64_t now_us) {
    if (!this->control_ready() || index >= this->parameters.size())
      return false;
    auto &parameter = this->parameters[index];
    if (!parameter.observed.known || value < parameter.minimum || value > parameter.maximum ||
        now_us - parameter.sent_us < WRITE_INTERVAL_US)
      return false;
    if (parameter.observed.value == value && !parameter.awaiting_feedback) {
      parameter.queued = false;
      return true;
    }
    parameter.desired = value;
    parameter.version++;
    parameter.command_us = now_us;
    parameter.queued = true;
    parameter.awaiting_feedback = false;
    return true;
  }

  void bus_error() {
    // A corrupted capture or dropped packet makes slot ownership uncertain.
    if (this->address_ != 0 || this->awaiting_echo_)
      this->fault_ = true;
    this->address_ = 0;
    this->reply_pending_ = false;
    this->awaiting_echo_ = false;
    this->slots_ = {};
    for (auto &parameter : this->parameters) {
      parameter.queued = false;
      parameter.awaiting_feedback = false;
    }
    this->revision_++;
  }

  bool receive(const uint8_t *bytes, size_t length, int64_t captured_us, uint32_t generation) {
    if (bytes == nullptr || length < 4 || length > 24 ||
        homebus::calculate_crc(bytes, length - 1) != bytes[length - 1]) {
      this->bus_error();
      return false;
    }
    if (this->awaiting_echo_) {
      if (length == this->echo_.length && captured_us >= this->echo_start_us_ &&
          std::equal(bytes, bytes + length, this->echo_.bytes.begin())) {
        this->awaiting_echo_ = false;
        return true;  // Local readback never confirms an appliance setting.
      }
      this->bus_error();  // Missing/corrupt readback or unexpected traffic.
    }
    const uint8_t direction = bytes[0], address = bytes[1], type = bytes[2];
    const uint8_t *payload = bytes + 3;
    const size_t size = length - 4;
    if (address == 0)
      this->decode_measurements_(direction, type, payload, size);
    if ((address & 0xFE) != 0xF0)
      return true;
    const size_t slot_index = address & 1;
    auto &slot = this->slots_[slot_index];
    if (direction == 0x40 && type >= 0x30 && type <= 0x3E) {
      slot.unanswered = 0;
      slot.poll_pending = false;
      if (address == this->address_)
        this->bus_error();  // Another device uses our claimed slot.
      return true;
    }
    if (direction != 0x00)
      return true;
    if (type == 0x35 || type == 0x36)
      this->decode_parameters_(type, payload, size);
    if (type == 0x30 && size == 14) {
      slot.poll_pending = true;
      slot.poll_us = captured_us;
      if (this->enabled_ && !this->fault_ && this->address_ == 0 && slot.unanswered >= 5) {
        this->address_ = address;
        this->revision_++;
      }
    }
    if (!this->control_ready() || address != this->address_)
      return true;
    this->last_request_us_ = captured_us;
    if (this->reply_pending_)
      this->reply_pending_ = false;
    this->prepare_reply_(type, payload, size, captured_us, generation);
    return true;
  }

  const Reply *poll(int64_t now_us, uint32_t generation) {
    if (this->awaiting_echo_ && now_us - this->echo_start_us_ > 100000)
      this->bus_error();
    for (auto &slot : this->slots_) {
      if (slot.poll_pending && now_us - slot.poll_us >= POLL_WAIT_US) {
        slot.poll_pending = false;
        slot.unanswered = std::min<unsigned>(5, slot.unanswered + 1);
      }
    }
    for (auto &parameter : this->parameters) {
      if ((parameter.queued || parameter.awaiting_feedback) && now_us - parameter.command_us > COMMAND_TTL_US) {
        parameter.queued = false;
        parameter.awaiting_feedback = false;
        this->expired_commands_++;
        this->revision_++;
      }
    }
    if (this->address_ && now_us - this->last_request_us_ > 30000000)
      this->bus_error();
    if (!this->reply_pending_ || this->awaiting_echo_ || !this->control_ready())
      return nullptr;
    if (generation != this->reply_.generation || now_us > this->reply_.due_us + DEADLINE_SLACK_US) {
      this->reply_pending_ = false;
      return nullptr;
    }
    return now_us >= this->reply_.due_us ? &this->reply_ : nullptr;
  }

  void transmitted(const Reply &reply, int64_t start_us, bool success) {
    this->reply_pending_ = false;
    if (!success) {
      this->bus_error();
      return;
    }
    this->echo_ = reply;
    this->echo_start_us_ = start_us;
    this->awaiting_echo_ = true;
    for (size_t i = 0; i < this->parameters.size(); i++) {
      auto &parameter = this->parameters[i];
      if (reply.writes & (1U << i)) {
        parameter.sent_us = start_us;
        if (reply.versions[i] == parameter.version) {
          parameter.queued = false;
          parameter.awaiting_feedback = true;
        }
      }
    }
  }

  std::array<Reading, MEASUREMENT_COUNT> measurements{};
  std::array<Reading, 3> status{};  // compressor, circulation pump, defrost
  std::vector<Parameter> parameters{};

 private:
  struct Slot {
    unsigned unanswered{0};
    bool poll_pending{false};
    int64_t poll_us{0};
  };
  bool enabled_{false}, fault_{false}, reply_pending_{false}, awaiting_echo_{false};
  uint8_t address_{0};
  uint32_t revision_{0}, expired_commands_{0};
  int64_t last_request_us_{0}, echo_start_us_{0};
  std::array<Slot, 2> slots_{};
  Reply reply_{}, echo_{};

  void update_(Reading &reading, float value) {
    if (!reading.known || reading.value != value) {
      reading = {true, value};
      this->revision_++;
    }
  }
  void decode_measurements_(uint8_t direction, uint8_t type, const uint8_t *data, size_t length) {
    if (type == 0x11 && direction == 0x00 && length >= 2)
      this->update_(this->measurements[ROOM_WALL], homebus::fixed_point_to_float(data[0], data[1]));
    if (type == 0x11 && direction == 0x40 && length >= 16) {
      for (size_t i = 0; i < 8; i++)
        this->update_(this->measurements[LEAVING_WATER + i], homebus::fixed_point_to_float(data[i * 2], data[i * 2 + 1]));
    }
    if (type == 0x13 && direction == 0x40 && length >= 10)
      this->update_(this->measurements[FLOW], float((uint16_t(data[8]) << 8) | data[9]) / 10.0f);
    if (type == 0x10 && direction == 0x40 && length == 20) {
      this->update_(this->status[0], (data[18] & 1) != 0);
      this->update_(this->status[1], (data[18] & 8) != 0);
      this->update_(this->status[2], (data[17] & 2) != 0);
    }
  }
  void decode_parameters_(uint8_t type, const uint8_t *data, size_t length) {
    const size_t width = type == 0x35 ? 3 : 4;
    if (length == 0 || length % width != 0)
      return;
    for (size_t offset = 0; offset < length; offset += width) {
      const uint16_t id = data[offset] | (uint16_t(data[offset + 1]) << 8);
      const uint16_t value = type == 0x35 ? data[offset + 2] : data[offset + 2] | (uint16_t(data[offset + 3]) << 8);
      for (auto &parameter : this->parameters) {
        if (parameter.type == type && parameter.read_id == id && value >= parameter.minimum && value <= parameter.maximum) {
          this->update_(parameter.observed, value);
          if (parameter.awaiting_feedback && value == parameter.desired)
            parameter.awaiting_feedback = false;
        }
      }
    }
  }
  void prepare_reply_(uint8_t type, const uint8_t *payload, size_t size, int64_t captured_us, uint32_t generation) {
    const bool poll = type == 0x30 && size == 14;
    const bool identity = type == 0x31 && size == 12;
    const bool copy = type == 0x32 && size == 16;
    const bool parameters8 = (type == 0x35 || type == 0x3A) && size == 18;
    const bool parameters16 = (type == 0x36 || type == 0x3B) && size == 20;
    const bool parameters24 = (type == 0x37 || type == 0x3C) && size == 20;
    const bool parameters32 = (type == 0x38 || type == 0x39 || type == 0x3D) && size == 18;
    const bool schedule = type == 0x3E && size == 20;
    if (!(poll || identity || copy || parameters8 || parameters16 || parameters24 || parameters32 || schedule))
      return;
    this->reply_ = {};
    auto &reply = this->reply_;
    reply.length = size + 4;
    reply.generation = generation;
    reply.due_us = captured_us + (poll ? POLL_REPLY_US : REPLY_US);
    reply.bytes[0] = 0x40;
    reply.bytes[1] = this->address_;
    reply.bytes[2] = type;
    auto *output = reply.bytes.data() + 3;
    if (poll) {
      for (const auto &parameter : this->parameters)
        if (parameter.queued)
          output[parameter.type - 0x31] = 1;
    } else if (identity || copy) {
      std::copy(payload, payload + size, output);
      if (identity)
        output[5] = 0x10;  // Auxiliary identity; no installer/UI requests.
    } else {
      std::fill(output, output + size, 0xFF);
      if (schedule)
        output[0] = payload[0];
      if (type == 0x35 || type == 0x36) {
        const size_t width = type == 0x35 ? 3 : 4;
        size_t offset = 0;
        for (size_t i = 0; i < this->parameters.size() && offset + width <= size; i++) {
          const auto &parameter = this->parameters[i];
          if (!parameter.queued || parameter.type != type || captured_us - parameter.sent_us < WRITE_INTERVAL_US)
            continue;
          output[offset] = parameter.write_id & 0xFF;
          output[offset + 1] = parameter.write_id >> 8;
          output[offset + 2] = parameter.desired & 0xFF;
          if (width == 4)
            output[offset + 3] = parameter.desired >> 8;
          reply.writes |= 1U << i;
          reply.versions[i] = parameter.version;
          offset += width;
        }
      }
    }
    reply.bytes[reply.length - 1] = homebus::calculate_crc(reply.bytes.data(), reply.length - 1);
    this->reply_pending_ = true;
  }
};
}  // namespace esphome::daikin_altherma
