#include "../esphome/components/daikin_altherma/altherma_protocol.h"
#include <cassert>
#include <iostream>
#include <random>
#include <vector>

using namespace esphome::daikin_altherma;
using esphome::homebus::calculate_crc;

static std::vector<uint8_t> packet(uint8_t direction, uint8_t address, uint8_t type,
                                   const std::vector<uint8_t> &payload) {
  std::vector<uint8_t> bytes{direction, address, type};
  bytes.insert(bytes.end(), payload.begin(), payload.end());
  bytes.push_back(calculate_crc(bytes.data(), bytes.size()));
  return bytes;
}
struct Bus {
  AlthermaProtocol protocol;
  int64_t now{1000000};
  uint32_t generation{0};
  Bus(bool enabled = true) { protocol.set_control_enabled(enabled); }
  void receive(const std::vector<uint8_t> &bytes) {
    generation++;
    protocol.receive(bytes.data(), bytes.size(), now, generation);
  }
  void request(uint8_t type, const std::vector<uint8_t> &payload, uint8_t address = 0xF0) {
    receive(packet(0, address, type, payload));
  }
  Reply send_reply(int64_t delay) {
    now += delay;
    const Reply *pending = protocol.poll(now, generation);
    assert(pending != nullptr);
    Reply reply = *pending;
    assert(calculate_crc(reply.bytes.data(), reply.length) == 0);
    protocol.transmitted(reply, now, true);
    now += 28000;
    receive(std::vector<uint8_t>(reply.bytes.begin(), reply.bytes.begin() + reply.length));
    return reply;
  }
  void learn(uint8_t address = 0xF0) {
    for (unsigned i = 0; i < 5; i++) {
      request(0x30, std::vector<uint8_t>(14), address);
      assert(protocol.poll(now + 100000, generation) == nullptr);
      protocol.poll(now + 200000, generation);
      assert(!protocol.control_ready());
      now += 1000000;
    }
    request(0x30, std::vector<uint8_t>(14), address);
    assert(protocol.control_ready());
    assert(protocol.address() == address);
    assert(protocol.poll(now + 99999, generation) == nullptr);
    send_reply(100000);
  }
};
static std::vector<uint8_t> feedback8(uint16_t id, uint8_t value) {
  std::vector<uint8_t> payload(18, 0xFF);
  payload[0] = id & 0xFF;
  payload[1] = id >> 8;
  payload[2] = value;
  return payload;
}
static std::vector<uint8_t> feedback16(uint16_t id, uint16_t value) {
  std::vector<uint8_t> payload(20, 0xFF);
  payload[0] = id & 0xFF;
  payload[1] = id >> 8;
  payload[2] = value & 0xFF;
  payload[3] = value >> 8;
  return payload;
}
int main() {
  // Passive operation decodes actual E-series offsets and never claims a slot.
  Bus passive(false);
  for (int i = 0; i < 8; i++) {
    passive.request(0x30, std::vector<uint8_t>(14));
    assert(passive.protocol.poll(passive.now + 200000, passive.generation) == nullptr);
    passive.now += 1000000;
  }
  assert(!passive.protocol.control_ready());
  std::vector<uint8_t> temperatures(20);
  temperatures[0] = 0x23; temperatures[1] = 0x80;  // 35.5 LWT
  temperatures[2] = 0x2D; temperatures[3] = 0x40;  // 45.25 tank
  temperatures[4] = 0xFA; temperatures[5] = 0xC0;  // -5.25 outside
  temperatures[6] = 0x1E; temperatures[7] = 0x80;  // 30.5 RWT
  passive.receive(packet(0x40, 0, 0x11, temperatures));
  assert(passive.protocol.measurements[LEAVING_WATER].value == 35.5f);
  assert(passive.protocol.measurements[DHW_TANK].value == 45.25f);
  assert(passive.protocol.measurements[OUTDOOR].value == -5.25f);
  assert(passive.protocol.measurements[RETURN_WATER].value == 30.5f);
  passive.receive(packet(0, 0, 0x11, {0x15, 0x80}));
  assert(passive.protocol.measurements[ROOM_WALL].value == 21.5f);
  std::vector<uint8_t> flow(20);
  flow[8] = 0x01; flow[9] = 0x2C;
  passive.receive(packet(0x40, 0, 0x13, flow));
  assert(passive.protocol.measurements[FLOW].value == 30.0f);

  Bus active;
  assert(active.protocol.add_parameter(0x35, 0x40, 0x3F, 0, 1));
  assert(active.protocol.add_parameter(0x36, 0x03, 0x04, 300, 600));
  assert(!active.protocol.queue_write(0, 1, active.now));
  active.learn();
  assert(!active.protocol.queue_write(0, 1, active.now));  // feedback unseen
  active.request(0x35, feedback8(0x3F, 0));
  assert(active.protocol.queue_write(0, 1, active.now));
  assert(active.protocol.parameters[0].observed.value == 0);
  active.request(0x30, std::vector<uint8_t>(14));
  auto advertise = active.send_reply(100000);
  assert(advertise.bytes[3 + (0x35 - 0x31)] == 1);
  active.request(0x35, feedback8(0x3F, 0));
  auto write8 = active.send_reply(30000);
  assert(write8.length == 22);
  assert(write8.bytes[3] == 0x40 && write8.bytes[4] == 0 && write8.bytes[5] == 1);
  assert(write8.bytes[6] == 0xFF);
  assert(active.protocol.parameters[0].observed.value == 0);  // echo is not acceptance
  assert(active.protocol.parameters[0].awaiting_feedback);
  assert(!active.protocol.queue_write(0, 0, active.now));  // rate limit
  active.request(0x35, feedback8(0x3F, 1));
  assert(active.protocol.parameters[0].observed.value == 1);
  assert(!active.protocol.parameters[0].awaiting_feedback);
  active.request(0x36, feedback16(0x04, 450));
  assert(active.protocol.parameters[1].observed.value == 450);
  assert(!active.protocol.queue_write(1, 299, active.now));
  assert(active.protocol.queue_write(1, 500, active.now));
  active.request(0x36, feedback16(0x04, 450));
  auto write16 = active.send_reply(30000);
  assert(write16.bytes[3] == 3 && write16.bytes[4] == 0);
  assert(write16.bytes[5] == 0xF4 && write16.bytes[6] == 1);  // LE 500

  // Once occupied, F0 cannot be claimed; discovery may use observed free F1.
  Bus occupied;
  for (int i = 0; i < 7; i++) {
    occupied.request(0x30, std::vector<uint8_t>(14));
    occupied.now += 50000;
    occupied.receive(packet(0x40, 0xF0, 0x30, std::vector<uint8_t>(14)));
    occupied.protocol.poll(occupied.now + 200000, occupied.generation);
    assert(!occupied.protocol.control_ready());
    occupied.now += 1000000;
  }
  occupied.learn(0xF1);
  occupied.receive(packet(0x40, 0xF1, 0x35, feedback8(0x40, 1)));
  assert(occupied.protocol.fault());
  assert(!occupied.protocol.control_ready());

  Bus activity;
  activity.learn();
  activity.request(0x35, feedback8(0x3F, 0));
  assert(activity.protocol.poll(activity.now + 30000, activity.generation + 1) == nullptr);
  assert(activity.protocol.poll(activity.now + 30000, activity.generation) == nullptr);
  activity.request(0x35, feedback8(0x3F, 0));
  assert(activity.protocol.poll(activity.now + 35001, activity.generation) == nullptr);
  activity.request(0x35, feedback8(0x3F, 0));
  const Reply missing_echo = *activity.protocol.poll(activity.now + 30000, activity.generation);
  activity.protocol.transmitted(missing_echo, activity.now + 30000, true);
  activity.protocol.poll(activity.now + 130001, activity.generation);
  assert(activity.protocol.fault());

  Bus expiry;
  assert(expiry.protocol.add_parameter(0x35, 0x40, 0x3F, 0, 1));
  expiry.learn();
  expiry.request(0x35, feedback8(0x3F, 0));
  assert(expiry.protocol.queue_write(0, 1, expiry.now));
  expiry.now += AlthermaProtocol::COMMAND_TTL_US + 1;
  expiry.protocol.poll(expiry.now, expiry.generation);
  assert(expiry.protocol.expired_commands() == 1);
  assert(!expiry.protocol.parameters[0].queued);

  // Successful local readback cannot stand in for controller feedback or
  // cause automatic retries. Superseding a staged command keeps the new one.
  Bus supersede;
  assert(supersede.protocol.add_parameter(0x36, 3, 4, 300, 600));
  supersede.learn();
  supersede.request(0x36, feedback16(4, 450));
  assert(supersede.protocol.queue_write(0, 500, supersede.now));
  supersede.request(0x36, feedback16(4, 450));
  const Reply old_write = *supersede.protocol.poll(supersede.now + 30000, supersede.generation);
  assert(supersede.protocol.queue_write(0, 510, supersede.now));
  supersede.now += 30000;
  supersede.protocol.transmitted(old_write, supersede.now, true);
  supersede.now += 28000;
  supersede.receive(std::vector<uint8_t>(old_write.bytes.begin(), old_write.bytes.begin() + old_write.length));
  assert(supersede.protocol.parameters[0].queued);
  assert(supersede.protocol.parameters[0].desired == 510);
  supersede.request(0x36, feedback16(4, 450));
  const Reply cooling_down = supersede.send_reply(30000);
  assert(cooling_down.writes == 0);
  supersede.now += AlthermaProtocol::WRITE_INTERVAL_US;
  supersede.request(0x36, feedback16(4, 450));
  supersede.send_reply(30000);
  assert(!supersede.protocol.parameters[0].queued);
  assert(supersede.protocol.parameters[0].awaiting_feedback);
  supersede.request(0x36, feedback16(4, 480));
  auto no_retry = supersede.send_reply(30000);
  assert(no_retry.writes == 0);
  assert(supersede.protocol.parameters[0].awaiting_feedback);
  assert(supersede.protocol.parameters[0].observed.value == 480);

  // Requests with unsupported lengths must never produce a partial response.
  Bus malformed;
  malformed.learn();
  for (unsigned length = 0; length < 20; length++) {
    malformed.request(0x36, std::vector<uint8_t>(length));
    assert(malformed.protocol.poll(malformed.now + 30000, malformed.generation) == nullptr);
  }
  malformed.request(0x38, std::vector<uint8_t>(18));
  const Reply counters = malformed.send_reply(30000);
  for (size_t i = 3; i < counters.length - 1; i++)
    assert(counters.bytes[i] == 0xFF);  // no ducted-AC control bytes

  Bus corruption;
  corruption.learn();
  auto bad_crc = packet(0, 0xF0, 0x35, feedback8(0x3F, 0));
  bad_crc.back() ^= 1;
  corruption.receive(bad_crc);
  assert(corruption.protocol.fault());

  std::mt19937 random(0xEA16);
  AlthermaProtocol fuzz;
  for (unsigned trial = 0; trial < 10000; trial++) {
    std::vector<uint8_t> bytes(random() % 33);
    for (auto &byte : bytes)
      byte = random();
    if (bytes.size() >= 4) {
      bytes[0] = (trial & 1) ? 0x00 : 0x40;
      bytes[1] = (trial & 2) ? 0x00 : 0xF0;
      bytes[2] = 0x10 + (trial % 48);
      bytes.back() = calculate_crc(bytes.data(), bytes.size() - 1);
    }
    fuzz.receive(bytes.data(), bytes.size(), trial * 1000000LL, trial);
    assert(fuzz.poll(trial * 1000000LL + 100000, trial) == nullptr);
  }
  std::cout << "Altherma: telemetry, slot ownership, writes/feedback, deadlines, readback and 10000 malformed packets passed\n";
}
