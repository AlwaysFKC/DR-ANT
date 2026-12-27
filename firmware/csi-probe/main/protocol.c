#include "protocol.h"

#include <string.h>

static void put_u16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xFF);
    p[1] = (uint8_t)(v >> 8);
}

static void put_u32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v & 0xFF);
    p[1] = (uint8_t)((v >> 8) & 0xFF);
    p[2] = (uint8_t)((v >> 16) & 0xFF);
    p[3] = (uint8_t)((v >> 24) & 0xFF);
}

uint16_t drant_crc16(const uint8_t *data, size_t n)
{
    uint16_t crc = 0xFFFF;
    for (size_t i = 0; i < n; i++) {
        crc ^= (uint16_t)data[i] << 8;
        for (int b = 0; b < 8; b++) {
            crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
        }
    }
    return crc;
}

size_t drant_cobs_encode(const uint8_t *in, size_t n, uint8_t *out)
{
    size_t read = 0, write = 1, code_idx = 0;
    uint8_t code = 1;
    while (read < n) {
        if (in[read] == 0) {
            out[code_idx] = code;
            code = 1;
            code_idx = write++;
            read++;
        } else {
            out[write++] = in[read++];
            code++;
            if (code == 0xFF) {
                out[code_idx] = code;
                code = 1;
                code_idx = write++;
            }
        }
    }
    out[code_idx] = code;
    return write;
}

static size_t put_header(uint8_t *raw, uint8_t type, uint32_t t_us)
{
    raw[0] = DRANT_PROTO_VERSION;
    raw[1] = type;
    put_u32(raw + 2, t_us);
    return DRANT_HDR_LEN;
}

size_t drant_pack_csi(uint8_t *raw, size_t cap, const drant_csi_meta_t *m,
                      const uint8_t *data, size_t data_len)
{
    if (cap < DRANT_CSI_HDR_LEN + data_len + 2 || data_len > DRANT_MAX_PAYLOAD) {
        return 0;
    }
    size_t p = put_header(raw, DRANT_T_CSI, m->t_us);
    memcpy(raw + p, m->mac, 6);
    p += 6;
    put_u16(raw + p, m->seqctl);
    p += 2;
    raw[p++] = m->flags;
    raw[p++] = (uint8_t)m->rssi;
    raw[p++] = (uint8_t)m->noise_floor;
    raw[p++] = m->channel;
    raw[p++] = m->agc_gain;
    raw[p++] = (uint8_t)m->fft_gain;
    put_u16(raw + p, m->ant);
    p += 2;
    raw[p++] = m->nsc;
    memcpy(raw + p, data, data_len);
    return p + data_len;
}

size_t drant_pack_stats(uint8_t *raw, size_t cap, uint32_t t_us, uint32_t n_csi,
                        uint32_t n_filtered, uint32_t drop_queue, uint32_t drop_serial)
{
    if (cap < DRANT_HDR_LEN + 16 + 2) {
        return 0;
    }
    size_t p = put_header(raw, DRANT_T_STATS, t_us);
    put_u32(raw + p, n_csi);
    put_u32(raw + p + 4, n_filtered);
    put_u32(raw + p + 8, drop_queue);
    put_u32(raw + p + 12, drop_serial);
    return p + 16;
}

size_t drant_pack_text(uint8_t *raw, size_t cap, uint32_t t_us, const char *text)
{
    size_t len = strnlen(text, DRANT_MAX_TEXT);
    if (cap < DRANT_HDR_LEN + len + 2) {
        return 0;
    }
    size_t p = put_header(raw, DRANT_T_TEXT, t_us);
    memcpy(raw + p, text, len);
    return p + len;
}

size_t drant_frame_finish(uint8_t *raw, size_t raw_len, uint8_t *out)
{
    put_u16(raw + raw_len, drant_crc16(raw, raw_len));
    size_t n = drant_cobs_encode(raw, raw_len + 2, out);
    out[n++] = 0x00;
    return n;
}
