/* Passive Wi-Fi capture: promiscuous mode + CSI. This module NEVER transmits. */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "protocol.h"

typedef struct {
    drant_csi_meta_t m;
    uint16_t nbytes;
    uint8_t data[DRANT_MAX_PAYLOAD];
} csi_item_t;

typedef struct {
    volatile uint32_t n_csi;
    volatile uint32_t n_filtered;
    volatile uint32_t drop_queue;
    volatile uint32_t drop_serial;
} capture_stats_t;

extern capture_stats_t g_stats;

/* Starts Wi-Fi (sniffer only) and CSI. Frames go to the returned queue (csi_item_t by value). */
QueueHandle_t capture_start(void);

bool capture_set_channel(uint8_t ch);
bool capture_mac_add(const uint8_t mac[6]);
void capture_mac_clear(void);
void capture_set_amp_mode(bool amp);
void capture_gain_force(bool force);
