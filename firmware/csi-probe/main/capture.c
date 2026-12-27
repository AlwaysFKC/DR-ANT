#include "capture.h"

#include <math.h>
#include <string.h>

#include "ant_ctrl.h"
#include "esp_csi_gain_ctrl.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "nvs_flash.h"
#include "sdkconfig.h"

/* RECEIVE-ONLY RULE (contest requirement R1): this file must never call esp_wifi_connect(),
 * esp_wifi_scan_start(), esp_now_*(), esp_wifi_80211_tx() or anything else that transmits. */

static const char *TAG = "capture";

capture_stats_t g_stats;

#define MAC_FILTER_MAX 8
static uint8_t s_macs[MAC_FILTER_MAX][6];
static volatile int s_mac_n;
static volatile bool s_amp_mode;
static volatile bool s_guard_next;
static QueueHandle_t s_q;

/* gain control state */
static volatile bool s_force_wanted;
static volatile int s_gain_count;
#define GAIN_BASELINE_FRAMES 100

static bool mac_allowed(const uint8_t mac[6])
{
    int n = s_mac_n;
    if (n == 0) {
        return true;
    }
    for (int i = 0; i < n; i++) {
        if (memcmp(s_macs[i], mac, 6) == 0) {
            return true;
        }
    }
    return false;
}

bool capture_mac_add(const uint8_t mac[6])
{
    if (s_mac_n >= MAC_FILTER_MAX) {
        return false;
    }
    memcpy(s_macs[s_mac_n], mac, 6);
    s_mac_n++;
    return true;
}

void capture_mac_clear(void)
{
    s_mac_n = 0;
}

void capture_set_amp_mode(bool amp)
{
    s_amp_mode = amp;
}

void capture_gain_force(bool force)
{
    if (force) {
        esp_csi_gain_ctrl_reset_rx_gain_baseline();
        s_gain_count = 0;
        s_force_wanted = true;
    } else {
        s_force_wanted = false;
        esp_csi_gain_ctrl_set_rx_force_gain(0, 0);  /* (0, 0) restores automatic gain */
    }
}

bool capture_set_channel(uint8_t ch)
{
    if (ch < 1 || ch > 13) {
        return false;
    }
    return esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE) == ESP_OK;
}

static void csi_cb(void *ctx, wifi_csi_info_t *info)
{
    (void)ctx;
    if (!info || !info->buf || info->len == 0) {
        return;
    }
    if (!mac_allowed(info->mac)) {
        g_stats.n_filtered++;
        return;
    }

    const wifi_pkt_rx_ctrl_t *rx = &info->rx_ctrl;
    csi_item_t it;
    memset(&it.m, 0, sizeof(it.m));
    it.m.t_us = (uint32_t)rx->timestamp;
    memcpy(it.m.mac, info->mac, 6);
    it.m.rssi = (int8_t)rx->rssi;
    it.m.noise_floor = (int8_t)rx->noise_floor;
    it.m.channel = (uint8_t)rx->channel;

    /* sequence control and retry bit from the 802.11 header; fall back to rx_seq */
    if (info->hdr) {
        it.m.seqctl = (uint16_t)(info->hdr[22] | (info->hdr[23] << 8));
        if (info->hdr[1] & 0x08) {
            it.m.flags |= DRANT_F_RETRY;
        }
    } else {
        it.m.seqctl = (uint16_t)(info->rx_seq << 4);
    }
    if (info->first_word_invalid) {
        it.m.flags |= DRANT_F_FWI;
    }

    uint8_t agc = 0;
    int8_t fft = 0;
    esp_csi_gain_ctrl_get_rx_gain(rx, &agc, &fft);
    it.m.agc_gain = agc;
    it.m.fft_gain = fft;
    if (s_gain_count < GAIN_BASELINE_FRAMES && s_force_wanted) {
        esp_csi_gain_ctrl_record_rx_gain(agc, fft);
        s_gain_count++;
        if (s_gain_count == GAIN_BASELINE_FRAMES) {
            uint8_t a0 = 0;
            int8_t f0 = 0;
            if (esp_csi_gain_ctrl_get_rx_gain_baseline(&a0, &f0) == ESP_OK) {
                esp_csi_gain_ctrl_set_rx_force_gain(a0, f0);
            }
        }
    }

    it.m.ant = ant_index();
    if (s_guard_next) {
        it.m.flags |= DRANT_F_GUARD;
        s_guard_next = false;
    }

    /* CSI bytes: pairs (imag, real) per subcarrier */
    size_t nbytes = info->len;
    if (nbytes > DRANT_MAX_PAYLOAD) {
        nbytes = DRANT_MAX_PAYLOAD;
    }
    nbytes &= ~(size_t)1;
    size_t nsc = nbytes / 2;
    if (s_amp_mode) {
        for (size_t i = 0; i < nsc; i++) {
            float im = (float)info->buf[2 * i];
            float re = (float)info->buf[2 * i + 1];
            float a = sqrtf(re * re + im * im) + 0.5f;
            it.data[i] = (uint8_t)(a > 255.0f ? 255 : a);
        }
        it.nbytes = (uint16_t)nsc;
        it.m.flags |= DRANT_F_AMP;
    } else {
        memcpy(it.data, info->buf, nbytes);
        it.nbytes = (uint16_t)nbytes;
    }
    it.m.nsc = (uint8_t)nsc;

    if (xQueueSend(s_q, &it, 0) != pdTRUE) {
        g_stats.drop_queue++;
    } else {
        g_stats.n_csi++;
    }
    /* advance the antenna schedule only after this frame was tagged */
    if (ant_on_frame()) {
        s_guard_next = true;
    }
}

static void promisc_cb(void *buf, wifi_promiscuous_pkt_type_t type)
{
    (void)buf;
    (void)type;  /* the CSI callback does the work; sniffer mode must stay enabled for CSI */
}

QueueHandle_t capture_start(void)
{
    s_q = xQueueCreate(CONFIG_DRANT_QUEUE_LEN, sizeof(csi_item_t));

    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
#if CONFIG_DRANT_WIFI_MODE_NULL
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_NULL));
#else
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));  /* started but never connected */
#endif
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_err_t e = esp_wifi_set_bandwidth(WIFI_IF_STA, WIFI_BW_HT20);
    if (e != ESP_OK) {
        ESP_LOGW(TAG, "set_bandwidth: %s", esp_err_to_name(e));
    }
    esp_wifi_set_ps(WIFI_PS_NONE);
    ESP_ERROR_CHECK(esp_wifi_set_channel(CONFIG_DRANT_DEFAULT_CHANNEL, WIFI_SECOND_CHAN_NONE));

    wifi_promiscuous_filter_t filt = {
        .filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT | WIFI_PROMIS_FILTER_MASK_DATA,
    };
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous_filter(&filt));
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous_rx_cb(promisc_cb));
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));

    wifi_csi_config_t csi = {
        .lltf_en = true,
        .htltf_en = !CONFIG_DRANT_CSI_LLTF_ONLY,
        .stbc_htltf2_en = false,
        .ltf_merge_en = false,
        .channel_filter_en = false,
        .manu_scale = false,
        .shift = 0,
        .dump_ack_en = false,
    };
    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&csi));
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(csi_cb, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));
    return s_q;
}
