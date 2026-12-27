#include "serial_out.h"

#include <string.h>

#include "capture.h"
#include "cmd.h"
#include "driver/uart.h"
#include "esp_timer.h"
#include "protocol.h"
#include "sdkconfig.h"

#define UART_PORT UART_NUM_0
#define TX_RING 32768
#define RX_RING 1024

static QueueHandle_t s_csi_q;
static QueueHandle_t s_text_q;
static volatile bool s_stats_now;

typedef struct {
    char s[DRANT_MAX_TEXT + 1];
} text_item_t;

void serial_text(const char *msg)
{
    text_item_t t;
    strncpy(t.s, msg, DRANT_MAX_TEXT);
    t.s[DRANT_MAX_TEXT] = 0;
    xQueueSend(s_text_q, &t, 0);
}

void serial_request_stats(void)
{
    s_stats_now = true;
}

static void write_frame(uint8_t *raw, size_t raw_len)
{
    uint8_t enc[DRANT_MAX_ENC];
    size_t n = drant_frame_finish(raw, raw_len, enc);
    size_t free_b = 0;
    uart_get_tx_buffer_free_size(UART_PORT, &free_b);
    if (free_b < n) {
        g_stats.drop_serial++;  /* never block the radio path on a slow host */
        return;
    }
    uart_write_bytes(UART_PORT, (const char *)enc, n);
}

static void send_stats(void)
{
    uint8_t raw[DRANT_HDR_LEN + 16 + 4];
    size_t n = drant_pack_stats(raw, sizeof(raw), (uint32_t)esp_timer_get_time(), g_stats.n_csi,
                                g_stats.n_filtered, g_stats.drop_queue, g_stats.drop_serial);
    write_frame(raw, n);
}

static void writer_task(void *arg)
{
    (void)arg;
    csi_item_t it;
    int64_t last_stats = esp_timer_get_time();
    for (;;) {
        if (xQueueReceive(s_csi_q, &it, pdMS_TO_TICKS(20)) == pdTRUE) {
            uint8_t raw[DRANT_MAX_RAW];
            size_t n = drant_pack_csi(raw, sizeof(raw), &it.m, it.data, it.nbytes);
            if (n) {
                write_frame(raw, n);
            }
        }
        text_item_t t;
        while (xQueueReceive(s_text_q, &t, 0) == pdTRUE) {
            uint8_t raw[DRANT_HDR_LEN + DRANT_MAX_TEXT + 4];
            size_t n = drant_pack_text(raw, sizeof(raw), (uint32_t)esp_timer_get_time(), t.s);
            if (n) {
                write_frame(raw, n);
            }
        }
        int64_t now = esp_timer_get_time();
        if (s_stats_now || now - last_stats >= 1000000) {
            s_stats_now = false;
            last_stats = now;
            send_stats();
        }
    }
}

static void reader_task(void *arg)
{
    (void)arg;
    char line[96];
    size_t len = 0;
    for (;;) {
        uint8_t c;
        if (uart_read_bytes(UART_PORT, &c, 1, pdMS_TO_TICKS(50)) != 1) {
            continue;
        }
        if (c == '\n' || c == '\r') {
            if (len > 0) {
                line[len] = 0;
                char reply[DRANT_MAX_TEXT + 1];
                cmd_execute(line, reply, sizeof(reply));
                serial_text(reply);
                len = 0;
            }
        } else if (len < sizeof(line) - 1) {
            line[len++] = (char)c;
        } else {
            len = 0;  /* overlong line: drop it */
        }
    }
}

void serial_start(QueueHandle_t csi_q)
{
    s_csi_q = csi_q;
    s_text_q = xQueueCreate(8, sizeof(text_item_t));
    uart_config_t cfg = {
        .baud_rate = CONFIG_DRANT_UART_BAUD,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    ESP_ERROR_CHECK(uart_driver_install(UART_PORT, RX_RING, TX_RING, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(UART_PORT, &cfg));
    xTaskCreate(writer_task, "drant_wr", 4096, NULL, 5, NULL);
    xTaskCreate(reader_task, "drant_rd", 3072, NULL, 4, NULL);
}
