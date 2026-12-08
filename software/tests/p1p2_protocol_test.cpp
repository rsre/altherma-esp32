#include "p1p2_packet.h"
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>

using esphome::homebus::calculate_crc;
using esphome::homebus::fixed_point_to_float;

// Polynomial division provides an independent check of the table inherited
// from gregdavill/daikin-esp against the documented Daikin generator.
static uint8_t reference_crc(const std::vector<uint8_t> &bytes) {
  unsigned remainder = 0;
  for (uint8_t byte : bytes) {
    remainder ^= byte;
    for (unsigned bit = 0; bit < 8; bit++)
      remainder = (remainder >> 1) ^ ((remainder & 1) ? 0xD9 : 0);
  }
  return remainder;
}

int main() {
  // Published f8.8 examples plus the signed range boundaries. In particular,
  // FA C0 represents -5.25 C, which must not become +250.75 C.
  assert(fixed_point_to_float(0x15, 0x80) == 21.5f);
  assert(fixed_point_to_float(0xFA, 0xC0) == -5.25f);
  assert(fixed_point_to_float(0xFF, 0xFF) == -1.0f / 256);
  assert(fixed_point_to_float(0x00, 0x00) == 0.0f);
  assert(fixed_point_to_float(0x80, 0x00) == -128.0f);
  assert(fixed_point_to_float(0x7F, 0xFF) == 127.99609375f);

  const std::array<uint8_t, 9> check{'1', '2', '3', '4', '5', '6', '7', '8', '9'};
  assert(calculate_crc(check.data(), check.size()) == 0x25);
  assert(calculate_crc(nullptr, 0) == 0);
  const std::array<uint8_t, 4> request{0x00, 0xF0, 0x30, 0x50};
  const std::array<uint8_t, 4> response{0x40, 0xF0, 0x30, 0x6D};
  assert(calculate_crc(request.data(), 3) == request.back());
  assert(calculate_crc(response.data(), 3) == response.back());

  std::mt19937 random(0xD9);
  for (unsigned trial = 0; trial < 4000; trial++) {
    std::vector<uint8_t> bytes(random() % 33);
    for (auto &byte : bytes)
      byte = random();
    const uint8_t crc = calculate_crc(bytes.data(), bytes.size());
    assert(crc == reference_crc(bytes));
    bytes.push_back(crc);
    assert(calculate_crc(bytes.data(), bytes.size()) == 0);
    if (bytes.size() > 1) {
      bytes[0] ^= 0x01;
      assert(calculate_crc(bytes.data(), bytes.size()) != 0);
    }
  }
  std::cout << "P1P2 protocol: signed temperatures, CRC vectors and 4000 polynomial comparisons passed\n";
}
