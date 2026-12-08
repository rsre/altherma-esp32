#pragma once

#include <cstddef>
#include <cstdint>

namespace esphome::homebus {

// Decode the first half of each HBS bit: a low pulse means zero, idle means one.
// Symbol is the RMT duration0/level0/duration1/level1 representation. Keeping
// this independent of ESP-IDF allows malformed captures to be tested on a host.
template<typename Symbol>
size_t decode_homebus(const Symbol *symbols, size_t count, uint32_t bit_ticks,
                      uint8_t *output, size_t capacity) {
  if (symbols == nullptr || output == nullptr || count == 0 || bit_ticks < 4 || capacity == 0)
    return 0;

  size_t phase = 0;
  uint64_t run_start = 0;
  uint64_t run_end = 0;
  bool level = true;
  auto next_run = [&]() {
    while (phase < count * 2) {
      const auto &symbol = symbols[phase / 2];
      const bool second = (phase++ & 1) != 0;
      uint32_t duration = second ? symbol.duration1 : symbol.duration0;
      if (duration == 0)
        return false;  // RMT end marker
      run_start = run_end;
      run_end += duration;
      level = second ? symbol.level1 : symbol.level0;
      return true;
    }
    return false;
  };

  size_t length = 0;
  while (next_run()) {
    if (level)
      continue;  // Find the falling edge of the next start bit.
    if (length == capacity)
      return 0;  // Reject the whole frame rather than a truncated prefix.
    const uint64_t byte_start = run_start;
    uint16_t word = 0;
    for (size_t bit = 0; bit < 11; bit++) {
      const uint64_t sample = byte_start + bit * bit_ticks + bit_ticks / 4;
      while (sample >= run_end) {
        if (!next_run())
          return 0;
      }
      if (level)
        word |= uint16_t(1) << bit;
    }
    const uint8_t data = (word >> 1) & 0xFF;
    const bool parity = (word >> 9) & 1;
    if ((word & 1) != 0 || (word & 0x400) == 0 ||
        ((__builtin_popcount(data) & 1) != parity))
      return 0;
    output[length++] = data;
    // The current run contains the stop bit. Its next falling edge starts
    // another byte; long idle runs at the end of a capture are valid.
  }
  return length;
}

}  // namespace esphome::homebus
