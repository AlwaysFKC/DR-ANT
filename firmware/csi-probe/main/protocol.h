/* DR-ANT serial protocol v1. Pure C, no ESP-IDF dependency: it also builds on a PC
 * (see ../host_test). Layout and rules: firmware/PROTOCOL.md. */
#pragma once

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define DRANT_PROTO_VERSION 1

enum { DRANT_T_CSI = 1, DRANT_T_STATS = 2, DRANT_T_TEXT = 3 };
enum {
    DRANT_F_RETRY = 0x01,
    DRANT_F_FWI = 0x02,    /* first_word_invalid */
    DRANT_F_AMP = 0x04,    /* data are amplitudes (u8), not I/Q (i8 pairs) */
    DRANT_F_GUARD = 0x08,  /* first frame after an antenna-state change */
};

#define DRANT_HDR_LEN 6
#define DRANT_CSI_HDR_LEN 23
#define DRANT_MAX_PAYLOAD 256
#define DRANT_MAX_RAW (DRANT_CSI_HDR_LEN + DRANT_MAX_PAYLOAD + 2)
#define DRANT_MAX_ENC (DRANT_MAX_RAW + (DRANT_MAX_RAW / 254) + 3)
#define DRANT_MAX_TEXT 96

typedef struct {
    uint32_t t_us;
    uint8_t mac[6];
    uint16_t seqctl;
    uint8_t flags;
    int8_t rssi;
    int8_t noise_floor;
    uint8_t channel;
    uint8_t agc_gain;
    int8_t fft_gain;
    uint16_t ant;
    uint8_t nsc;
} drant_csi_meta_t;

/* CRC-16/CCITT-FALSE. */
uint16_t drant_crc16(const uint8_t *data, size_t n);

/* COBS encode; `out` needs n + n/254 + 1 bytes. Returns the encoded length (no delimiter). */
size_t drant_cobs_encode(const uint8_t *in, size_t n, uint8_t *out);

/* Raw body builders. Return the raw length (without CRC), or 0 if it does not fit. */
size_t drant_pack_csi(uint8_t *raw, size_t cap, const drant_csi_meta_t *m,
                      const uint8_t *data, size_t data_len);
size_t drant_pack_stats(uint8_t *raw, size_t cap, uint32_t t_us, uint32_t n_csi,
                        uint32_t n_filtered, uint32_t drop_queue, uint32_t drop_serial);
size_t drant_pack_text(uint8_t *raw, size_t cap, uint32_t t_us, const char *text);

/* Appends the CRC to `raw` (needs 2 spare bytes), COBS-encodes and appends the 0x00
 * delimiter. `out` needs DRANT_MAX_ENC bytes. Returns the number of bytes to send. */
size_t drant_frame_finish(uint8_t *raw, size_t raw_len, uint8_t *out);

#ifdef __cplusplus
}
#endif
