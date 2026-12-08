// Locally maintained adaptation; see UPSTREAM.md and the root CHANGELOG.md.
/*
 * SPDX-FileCopyrightText: 2022 Espressif Systems (Shanghai) CO LTD
 *                         2022 Greg Davill
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "homebus_rmt.h"
#include "homebus_codec.h"
#include "soc/soc_caps.h"
#include "esp_timer.h"
#include "esphome/core/hal.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::homebus {
static const char *const TAG = "homebus";

static esp_err_t start_receive(HomebusStore *store) {
  rmt_receive_config_t config{};
  config.signal_range_min_ns = 1000;
  config.signal_range_max_ns = store->idle_ns;
  return rmt_receive(store->rx_channel, store->capture.symbols,
                     sizeof(store->capture.symbols), &config);
}

static void IRAM_ATTR rx_edge(void *arg) {
  auto *store = static_cast<HomebusStore *>(arg);
  store->activity_generation = store->activity_generation + 1;
}

static bool rx_done(rmt_channel_handle_t, const rmt_rx_done_event_data_t *event, void *arg) {
  auto *store = static_cast<HomebusStore *>(arg);
  BaseType_t woken = pdFALSE;
  if (event->num_symbols > 0 && event->num_symbols <= RX_BUFFER_SYMBOLS) {
    store->capture.num_symbols = event->num_symbols;
    store->capture.captured_at_us = esp_timer_get_time();
    store->capture.activity_generation = store->activity_generation;
    // Copy completed symbols into a bounded queue before rearming the capture.
    // The main loop owns its copy even while another packet is arriving.
    if (xQueueSendFromISR(store->queue, &store->capture, &woken) != pdTRUE)
      store->dropped_frames = store->dropped_frames + 1;
  } else {
    store->dropped_frames = store->dropped_frames + 1;
  }
  store->receive_error = start_receive(store);
  return woken == pdTRUE;
}

HomebusRMT::~HomebusRMT() {
  this->on_shutdown();
  if (this->gpio_isr_registered_)
    gpio_isr_handler_remove(static_cast<gpio_num_t>(this->rx_pin_));
  if (this->rx_channel_ != nullptr) {
    if (this->rx_enabled_)
      rmt_disable(this->rx_channel_);
    rmt_del_channel(this->rx_channel_);
  }
  if (this->tx_channel_ != nullptr) {
    if (this->tx_enabled_)
      rmt_disable(this->tx_channel_);
    rmt_del_channel(this->tx_channel_);
  }
  if (this->tx_encoder_ != nullptr)
    rmt_del_encoder(this->tx_encoder_);
  if (this->store_.queue != nullptr)
    vQueueDelete(this->store_.queue);
}

void HomebusRMT::on_shutdown() {
  gpio_set_level(static_cast<gpio_num_t>(this->enable_pin_), 1);
}

void HomebusRMT::setup() {
  // Preload RST HIGH before enabling its output; LOW enables the transmitter.
  // Do this before allocating resources so every failure path keeps TX disabled.
  auto enable_gpio = static_cast<gpio_num_t>(this->enable_pin_);
  esp_err_t error = gpio_set_level(enable_gpio, 1);
  gpio_config_t output_config{};
  output_config.pin_bit_mask = 1ULL << this->enable_pin_;
  output_config.mode = GPIO_MODE_OUTPUT;
  if (error == ESP_OK)
    error = gpio_config(&output_config);
  if (error != ESP_OK) {
    ESP_LOGE(TAG, "Enable GPIO setup failed: %s", esp_err_to_name(error));
    this->mark_failed();
    return;
  }

  this->bit_ticks_ = (HOMEBUS_RMT_RESOLUTION_HZ + this->bit_rate_ / 2) / this->bit_rate_;
  this->store_.idle_ns = uint64_t(this->bit_ticks_) * 12 * 1000000000ULL / HOMEBUS_RMT_RESOLUTION_HZ;
  this->store_.queue = xQueueCreate(4, sizeof(HomebusFrame));
  if (this->store_.queue == nullptr) {
    ESP_LOGE(TAG, "RX queue allocation failed");
    this->mark_failed();
    return;
  }

  rmt_rx_channel_config_t rx_config{};
  rx_config.clk_src = RMT_CLK_SRC_DEFAULT;
  rx_config.resolution_hz = HOMEBUS_RMT_RESOLUTION_HZ;
  rx_config.mem_block_symbols = SOC_RMT_MEM_WORDS_PER_CHANNEL;
  rx_config.gpio_num = static_cast<gpio_num_t>(this->rx_pin_);
  error = rmt_new_rx_channel(&rx_config, &this->rx_channel_);
  if (error == ESP_OK) {
    this->store_.rx_channel = this->rx_channel_;
    rmt_rx_event_callbacks_t callbacks{};
    callbacks.on_recv_done = rx_done;
    error = rmt_rx_register_event_callbacks(this->rx_channel_, &callbacks, &this->store_);
  }
  if (error == ESP_OK) {
    error = rmt_enable(this->rx_channel_);
    this->rx_enabled_ = error == ESP_OK;
  }
  if (error == ESP_OK)
    error = start_receive(&this->store_);
  if (error != ESP_OK) {
    ESP_LOGE(TAG, "RMT RX setup failed: %s", esp_err_to_name(error));
    this->mark_failed();
    return;
  }
  // Count every received falling edge, including traffic still in progress.
  // A new edge invalidates a scheduled response before TX can start.
  error = gpio_install_isr_service(0);
  if (error == ESP_ERR_INVALID_STATE)
    error = ESP_OK;  // ESPHome or another component owns the shared service.
  if (error == ESP_OK)
    error = gpio_set_intr_type(static_cast<gpio_num_t>(this->rx_pin_), GPIO_INTR_NEGEDGE);
  if (error == ESP_OK) {
    error = gpio_isr_handler_add(static_cast<gpio_num_t>(this->rx_pin_), rx_edge, &this->store_);
    this->gpio_isr_registered_ = error == ESP_OK;
  }
  if (error != ESP_OK) {
    ESP_LOGE(TAG, "RX activity interrupt setup failed: %s", esp_err_to_name(error));
    this->mark_failed();
    return;
  }
  if (!this->enable_control_)
    return;

  // Preload DIN idle HIGH before handing it to the RMT output peripheral.
  gpio_set_level(static_cast<gpio_num_t>(this->tx_pin_), 1);
  rmt_tx_channel_config_t tx_config{};
  tx_config.clk_src = RMT_CLK_SRC_DEFAULT;
  tx_config.resolution_hz = HOMEBUS_RMT_RESOLUTION_HZ;
  tx_config.mem_block_symbols = SOC_RMT_MEM_WORDS_PER_CHANNEL;
  tx_config.gpio_num = static_cast<gpio_num_t>(this->tx_pin_);
  tx_config.trans_queue_depth = 1;
  error = rmt_new_tx_channel(&tx_config, &this->tx_channel_);
  if (error == ESP_OK) {
    rmt_copy_encoder_config_t encoder_config{};
    error = rmt_new_copy_encoder(&encoder_config, &this->tx_encoder_);
  }
  if (error == ESP_OK) {
    error = rmt_enable(this->tx_channel_);
    this->tx_enabled_ = error == ESP_OK;
  }
  if (error != ESP_OK) {
    ESP_LOGE(TAG, "RMT TX setup failed: %s", esp_err_to_name(error));
    this->mark_failed();
    return;
  }
  // Initialize the RMT end-of-transmission level while the transmitter is disabled.
  rmt_symbol_word_t idle{};
  idle.level0 = idle.level1 = 1;
  idle.duration0 = idle.duration1 = this->bit_ticks_;
  rmt_transmit_config_t config{};
  config.flags.eot_level = 1;
  error = rmt_transmit(this->tx_channel_, this->tx_encoder_, &idle, sizeof(idle), &config);
  if (error == ESP_OK)
    error = rmt_tx_wait_all_done(this->tx_channel_, 100);
  if (error != ESP_OK) {
    ESP_LOGE(TAG, "RMT idle setup failed: %s", esp_err_to_name(error));
    this->mark_failed();
  }
}

bool HomebusRMT::write_bytes(const uint8_t *data, uint8_t length, uint32_t expected_generation) {
  if (!this->enable_control_ || this->is_failed() || data == nullptr || length == 0 || length > MAX_HOMEBUS_BYTES)
    return false;
  size_t position = 0;
  for (size_t i = 0; i < length; i++) {
    uint16_t word = (uint16_t(data[i]) << 1) | ((__builtin_popcount(data[i]) & 1) << 9) | 0x400;
    for (size_t bit = 0; bit < SYMBOLS_PER_BYTE; bit++) {
      auto &symbol = this->tx_buffer_[position++];
      symbol.level0 = (word >> bit) & 1;
      symbol.duration0 = this->bit_ticks_ / 2;
      symbol.level1 = 1;
      symbol.duration1 = this->bit_ticks_ - symbol.duration0;
    }
  }
  if (this->store_.receive_error != ESP_OK ||
      this->store_.activity_generation != expected_generation ||
      gpio_get_level(static_cast<gpio_num_t>(this->rx_pin_)) == 0)
    return false;
  gpio_set_level(static_cast<gpio_num_t>(this->enable_pin_), 0);
  rmt_transmit_config_t config{};
  config.flags.eot_level = 1;
  esp_err_t error = rmt_transmit(this->tx_channel_, this->tx_encoder_, this->tx_buffer_,
                                position * sizeof(rmt_symbol_word_t), &config);
  if (error == ESP_OK)
    error = rmt_tx_wait_all_done(this->tx_channel_, 100);
  // Disable on success AND error. Never hold the transmitter enabled at idle.
  this->on_shutdown();
  if (error != ESP_OK) {
    ESP_LOGE(TAG, "RMT TX failed: %s", esp_err_to_name(error));
    this->mark_failed();
  }
  return error == ESP_OK;
}

void HomebusRMT::dump_config() {
  ESP_LOGCONFIG(TAG, "HBS: RX GPIO%u, TX GPIO%u, active-low enable GPIO%u", this->rx_pin_, this->tx_pin_, this->enable_pin_);
  ESP_LOGCONFIG(TAG, "  Target bitrate: %lu bit/s; RMT bit: %lu ticks at %lu Hz", (unsigned long) this->bit_rate_,
                (unsigned long) this->bit_ticks_, (unsigned long) HOMEBUS_RMT_RESOLUTION_HZ);
  ESP_LOGCONFIG(TAG, "  Transmit support: %s", this->enable_control_ ? "experimental" : "passive");
}

void HomebusRMT::loop() {
  if (this->is_failed())
    return;
  if (this->store_.receive_error != ESP_OK) {
    ESP_LOGE(TAG, "RMT RX restart failed: %s", esp_err_to_name(this->store_.receive_error));
    this->on_shutdown();
    this->mark_failed();
    return;
  }
  if (this->store_.dropped_frames != this->reported_drops_) {
    this->reported_drops_ = this->store_.dropped_frames;
    ESP_LOGW(TAG, "Dropped RX frames: %lu", (unsigned long) this->reported_drops_);
  }
  HomebusFrame frame;
  if (xQueueReceive(this->store_.queue, &frame, 0) != pdTRUE)
    return;
  uint8_t bytes[MAX_HOMEBUS_BYTES];
  const size_t length = decode_homebus(frame.symbols, frame.num_symbols, this->bit_ticks_, bytes, sizeof(bytes));
  if (length < 4) {
    this->receive_errors_++;
    ESP_LOGV(TAG, "Rejected HBS capture (%u symbols)", (unsigned) frame.num_symbols);
    return;
  }
  char hex[MAX_HOMEBUS_BYTES * 3];
  ESP_LOGD(TAG, "RX [%u]: %s", (unsigned) length, format_hex_pretty_to(hex, bytes, length));
  if (this->callback_ != nullptr)
    this->callback_(this->callback_arg_, bytes, length, frame.captured_at_us, frame.activity_generation);
}
}  // namespace esphome::homebus
