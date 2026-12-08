#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace esphome::espaltherma_x10a {
inline uint8_t checksum(const uint8_t *bytes, size_t length) {
  uint8_t sum = 0;
  for (size_t i = 0; i < length; i++) sum += bytes[i];
  return ~sum;
}
struct Request {
  std::array<uint8_t, 5> bytes{};
  size_t length{0};
  uint8_t command{0x40};
  uint8_t registry{0};
  size_t reply_data{0};
};
enum class FrameResult { WAITING, COMPLETE, CHECKSUM_ERROR, LENGTH_ERROR, WRONG_REGISTRY, NAK };
class FrameParser {
 public:
  void reset(const Request &request) { request_ = request; used_ = target_ = echo_used_ = 0; nak_ = false; }
  FrameResult feed(uint8_t byte) {
    if (echo_used_) {
      if (byte == request_.bytes[echo_used_]) {
        if (++echo_used_ == request_.length) { echo_used_ = 0; echoes++; }
        return FrameResult::WAITING;
      }
      echo_used_ = 0;
      stray_bytes++;
    }
    if (nak_) {
      nak_ = false;
      if (byte == 0xEA) return FrameResult::NAK;
      stray_bytes++;
    }
    if (used_ == 0) {
      if (byte == request_.bytes[0]) { echo_used_ = 1; return FrameResult::WAITING; }
      if (byte == 0x15) { nak_ = true; return FrameResult::WAITING; }
      if (byte != request_.command) { stray_bytes++; return FrameResult::WAITING; }
      buffer[used_++] = byte;
      if (request_.command != 0x40) target_ = request_.reply_data + 2;
      return FrameResult::WAITING;
    }
    if (used_ >= buffer.size()) { used_ = 0; return FrameResult::LENGTH_ERROR; }
    buffer[used_++] = byte;
    if (request_.command == 0x40 && used_ == 3) {
      target_ = size_t(byte) + 2;
      if (target_ < 4 || target_ > buffer.size()) { used_ = 0; return FrameResult::LENGTH_ERROR; }
    }
    if (!target_ || used_ < target_) return FrameResult::WAITING;
    length = used_;
    used_ = 0;
    if (checksum(buffer.data(), length - 1) != buffer[length - 1]) return FrameResult::CHECKSUM_ERROR;
    if (request_.command == 0x40 && buffer[1] != request_.registry) return FrameResult::WRONG_REGISTRY;
    return FrameResult::COMPLETE;
  }
  std::array<uint8_t, 64> buffer{};
  size_t length{0};
  uint32_t stray_bytes{0}, echoes{0};
 private:
  Request request_{};
  size_t used_{0}, target_{0}, echo_used_{0};
  bool nak_{false};
};
}  // namespace esphome::espaltherma_x10a
