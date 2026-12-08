// Locally maintained adaptation; see UPSTREAM.md and the root CHANGELOG.md.
/*
 * SPDX-FileCopyrightText: 2022 Espressif Systems (Shanghai) CO LTD
 *                         2022 Greg Davill
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#include "driver/gpio.h"
#include "driver/rmt_tx.h"
#include "driver/rmt_rx.h"
#include "driver/rmt_encoder.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "esphome/core/component.h"

namespace esphome::homebus {

static constexpr size_t MAX_HOMEBUS_BYTES = 32;
static constexpr size_t SYMBOLS_PER_BYTE = 11;
static constexpr size_t RX_BUFFER_SYMBOLS = MAX_HOMEBUS_BYTES * SYMBOLS_PER_BYTE;
static constexpr uint32_t HOMEBUS_RMT_RESOLUTION_HZ = 8000000;

struct HomebusFrame {
  size_t num_symbols;
  int64_t captured_at_us;
  uint32_t activity_generation;
  rmt_symbol_word_t symbols[RX_BUFFER_SYMBOLS];
};

struct HomebusStore {
  HomebusFrame capture{};
  rmt_channel_handle_t rx_channel{nullptr};
  QueueHandle_t queue{nullptr};
  uint32_t idle_ns{0};
  volatile uint32_t dropped_frames{0};
  volatile uint32_t activity_generation{0};
  volatile esp_err_t receive_error{ESP_OK};
};

class HomebusRMT : public Component {
 public:
  ~HomebusRMT();
  void setup() override;
  void dump_config() override;
  void loop() override;
  void on_shutdown() override;

  void set_rx_pin(uint8_t pin) { this->rx_pin_ = pin; }
  void set_tx_pin(uint8_t pin) { this->tx_pin_ = pin; }
  void set_enable_pin(uint8_t pin) { this->enable_pin_ = pin; }
  void set_bit_rate(uint32_t rate) { this->bit_rate_ = rate; }
  void set_enable_control(bool enabled) { this->enable_control_ = enabled; }
  bool write_bytes(const uint8_t *data, uint8_t length, uint32_t expected_generation);
  uint32_t activity_generation() const { return this->store_.activity_generation; }
  uint32_t receive_errors() const { return this->receive_errors_ + this->store_.dropped_frames; }
  void register_callback(void (*callback)(void *, const uint8_t[], uint32_t, int64_t, uint32_t), void *arg) {
    this->callback_ = callback;
    this->callback_arg_ = arg;
  }

 protected:
  uint8_t rx_pin_{6};
  uint8_t tx_pin_{1};
  uint8_t enable_pin_{0};
  uint32_t bit_rate_{9600};
  uint32_t bit_ticks_{0};
  uint32_t receive_errors_{0};
  bool gpio_isr_registered_{false};
  bool enable_control_{false};
  bool rx_enabled_{false};
  bool tx_enabled_{false};
  rmt_channel_handle_t rx_channel_{nullptr};
  rmt_channel_handle_t tx_channel_{nullptr};
  rmt_encoder_handle_t tx_encoder_{nullptr};
  HomebusStore store_{};
  uint32_t reported_drops_{0};
  rmt_symbol_word_t tx_buffer_[SYMBOLS_PER_BYTE * MAX_HOMEBUS_BYTES]{};
  void (*callback_)(void *, const uint8_t[], uint32_t, int64_t, uint32_t){nullptr};
  void *callback_arg_{nullptr};
};

}  // namespace esphome::homebus
