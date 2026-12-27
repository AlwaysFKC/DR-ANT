#pragma once

#include <stdint.h>

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

/* Installs the UART driver, then starts the writer task (CSI frames, 1 Hz stats, text replies)
 * and the command-reader task. */
void serial_start(QueueHandle_t csi_q);

/* Queues a text reply (type 3 frame). Safe to call from the command task. */
void serial_text(const char *msg);

/* Sends a stats frame at the next opportunity. */
void serial_request_stats(void);
