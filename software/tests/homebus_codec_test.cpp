#include "homebus_codec.h"
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <random>
#include <utility>
#include <vector>

using esphome::homebus::decode_homebus;
struct Symbol {
  uint32_t duration0{0}, level0{0}, duration1{0}, level1{0};
};

// Model the receiver, which merges adjacent equal levels across symbol and
// byte boundaries. This differs from the one-symbol-per-bit TX representation.
static std::vector<Symbol> capture(const std::vector<uint8_t> &bytes, uint32_t ticks,
                                   int flip_bit = -1) {
  std::vector<std::pair<bool, uint32_t>> runs;
  auto add_run = [&](bool level, uint32_t duration) {
    if (!runs.empty() && runs.back().first == level)
      runs.back().second += duration;
    else
      runs.emplace_back(level, duration);
  };
  for (size_t i = 0; i < bytes.size(); i++) {
    uint16_t word = (uint16_t(bytes[i]) << 1) | ((__builtin_popcount(bytes[i]) & 1) << 9) | 0x400;
    for (int bit = 0; bit < 11; bit++) {
      bool level = (word >> bit) & 1;
      if (int(i * 11 + bit) == flip_bit)
        level = !level;
      add_run(level, ticks / 2);
      add_run(true, ticks - ticks / 2);
    }
  }
  add_run(true, ticks * 12);  // RMT idle timeout, not another byte.
  std::vector<Symbol> symbols((runs.size() + 1) / 2);
  for (size_t i = 0; i < runs.size(); i++) {
    auto &symbol = symbols[i / 2];
    if (i & 1) {
      symbol.level1 = runs[i].first;
      symbol.duration1 = runs[i].second;
    } else {
      symbol.level0 = runs[i].first;
      symbol.duration0 = runs[i].second;
    }
  }
  return symbols;
}

int main() {
  std::mt19937 random(0xDA141);
  std::array<uint8_t, 32> output{};
  for (uint32_t rate : {9600u, 57600u}) {
    const uint32_t ticks = (8000000 + rate / 2) / rate;
    for (int trial = 0; trial < 4000; trial++) {
      std::vector<uint8_t> bytes(1 + random() % 32);
      for (auto &byte : bytes)
        byte = random();
      auto symbols = capture(bytes, ticks);
      assert(decode_homebus(symbols.data(), symbols.size(), ticks, output.data(), output.size()) == bytes.size());
      assert(std::equal(bytes.begin(), bytes.end(), output.begin()));
    }
    for (uint8_t byte : {0x00, 0xFF, 0x55, 0xAA}) {
      auto symbols = capture(std::vector<uint8_t>(32, byte), ticks);
      assert(decode_homebus(symbols.data(), symbols.size(), ticks, output.data(), 32) == 32);
      symbols = capture(std::vector<uint8_t>(33, byte), ticks);
      assert(decode_homebus(symbols.data(), symbols.size(), ticks, output.data(), 32) == 0);
    }
    auto bad_parity = capture({0x00, 0xF0, 0x38, 0xA5}, ticks, 9);
    assert(decode_homebus(bad_parity.data(), bad_parity.size(), ticks, output.data(), 32) == 0);
    auto bad_stop = capture({0x00}, ticks, 10);
    assert(decode_homebus(bad_stop.data(), bad_stop.size(), ticks, output.data(), 32) == 0);
    auto truncated = capture({0x00}, ticks);
    truncated.resize(2);
    assert(decode_homebus(truncated.data(), truncated.size(), ticks, output.data(), 32) == 0);
  }
  assert(decode_homebus<Symbol>(nullptr, 0, 139, output.data(), 32) == 0);
  auto symbols = capture({0x00}, 139);
  assert(decode_homebus(symbols.data(), symbols.size(), 139, output.data(), 0) == 0);

  // Random malformed captures exercise duration/end-marker and indexing paths
  // under address/undefined-behavior sanitizers.
  for (int trial = 0; trial < 10000; trial++) {
    std::vector<Symbol> noise(1 + random() % 352);
    for (auto &symbol : noise)
      symbol = {random() % 32768, random() % 2, random() % 32768, random() % 2};
    assert(decode_homebus(noise.data(), noise.size(), 139, output.data(), 32) <= 32);
  }
  std::cout << "HBS codec: 8000 round trips, framing/parity/bounds checks, 10000 malformed captures passed\n";
}
