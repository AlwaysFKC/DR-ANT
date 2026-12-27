#include "ant_ctrl.h"

#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "sdkconfig.h"

#if CONFIG_DRANT_ANT_ENABLE
#include "driver/gpio.h"
#include "driver/spi_master.h"
#endif

/* BGSA143GL10 CTL2..CTL0 per state: 0 = RF1 (via short), 1 = RF2 (L), 2 = RF3 (C),
 * 3 = all throws isolated (data sheet state 5, CTL = 100). */
static const uint8_t ctl_bits[ANT_STATES_PER_ELEMENT] = {0x0, 0x1, 0x2, 0x4};

typedef struct {
    uint8_t s[ANT_ELEMENTS];
    uint16_t dwell;
} sched_entry_t;

static SemaphoreHandle_t s_lock;
static uint8_t s_state[ANT_ELEMENTS] = {3, 3, 3, 3, 3, 3};  /* all off = quasi-omni */
static sched_entry_t s_sched[ANT_SCHED_MAX];
static int s_sched_n;
static int s_sched_pos;
static uint16_t s_sched_count;
static bool s_sched_running;

#if CONFIG_DRANT_ANT_ENABLE
static spi_device_handle_t s_spi;
#endif

uint32_t ant_ctl_word(const uint8_t s[ANT_ELEMENTS])
{
    uint32_t w = 0;
    for (int k = 0; k < ANT_ELEMENTS; k++) {
        w |= (uint32_t)(ctl_bits[s[k] & 3] & 0x7) << (3 * k);
    }
    return w;
}

static void drive_hw(const uint8_t s[ANT_ELEMENTS])
{
#if CONFIG_DRANT_ANT_ENABLE
    uint32_t w = ant_ctl_word(s);
    uint8_t tx[3] = {(uint8_t)(w >> 16), (uint8_t)(w >> 8), (uint8_t)w};
    spi_transaction_t t = {.length = 24, .tx_buffer = tx};
    spi_device_polling_transmit(s_spi, &t);
    gpio_set_level(CONFIG_DRANT_ANT_LATCH_GPIO, 1);  /* RCLK rising edge latches all six at once */
    gpio_set_level(CONFIG_DRANT_ANT_LATCH_GPIO, 0);
#else
    (void)s;
#endif
}

void ant_init(void)
{
    s_lock = xSemaphoreCreateMutex();
#if CONFIG_DRANT_ANT_ENABLE
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << CONFIG_DRANT_ANT_LATCH_GPIO,
        .mode = GPIO_MODE_OUTPUT,
    };
    gpio_config(&io);
    gpio_set_level(CONFIG_DRANT_ANT_LATCH_GPIO, 0);
    spi_bus_config_t bus = {
        .mosi_io_num = CONFIG_DRANT_ANT_MOSI_GPIO,
        .miso_io_num = -1,
        .sclk_io_num = CONFIG_DRANT_ANT_SCLK_GPIO,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = 4,
    };
    spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_DISABLED);
    spi_device_interface_config_t dev = {
        .clock_speed_hz = CONFIG_DRANT_ANT_SPI_HZ,
        .mode = 0,
        .spics_io_num = -1,
        .queue_size = 1,
    };
    spi_bus_add_device(SPI2_HOST, &dev, &s_spi);
#endif
    drive_hw(s_state);
}

bool ant_set_state(const uint8_t s[ANT_ELEMENTS])
{
    for (int k = 0; k < ANT_ELEMENTS; k++) {
        if (s[k] >= ANT_STATES_PER_ELEMENT) {
            return false;
        }
    }
    xSemaphoreTake(s_lock, portMAX_DELAY);
    s_sched_running = false;
    memcpy(s_state, s, ANT_ELEMENTS);
    drive_hw(s_state);
    xSemaphoreGive(s_lock);
    return true;
}

uint16_t ant_index(void)
{
    uint16_t idx = 0;
    for (int k = 0; k < ANT_ELEMENTS; k++) {
        idx = (uint16_t)(idx * 4 + s_state[k]);
    }
    return idx;
}

void ant_sched_clear(void)
{
    xSemaphoreTake(s_lock, portMAX_DELAY);
    s_sched_running = false;
    s_sched_n = 0;
    s_sched_pos = 0;
    s_sched_count = 0;
    xSemaphoreGive(s_lock);
}

bool ant_sched_add(const uint8_t s[ANT_ELEMENTS], uint16_t dwell_frames)
{
    for (int k = 0; k < ANT_ELEMENTS; k++) {
        if (s[k] >= ANT_STATES_PER_ELEMENT) {
            return false;
        }
    }
    if (dwell_frames == 0) {
        return false;
    }
    bool ok = false;
    xSemaphoreTake(s_lock, portMAX_DELAY);
    if (s_sched_n < ANT_SCHED_MAX) {
        memcpy(s_sched[s_sched_n].s, s, ANT_ELEMENTS);
        s_sched[s_sched_n].dwell = dwell_frames;
        s_sched_n++;
        ok = true;
    }
    xSemaphoreGive(s_lock);
    return ok;
}

void ant_sched_run(bool run)
{
    xSemaphoreTake(s_lock, portMAX_DELAY);
    if (run && s_sched_n > 0) {
        s_sched_pos = 0;
        s_sched_count = 0;
        memcpy(s_state, s_sched[0].s, ANT_ELEMENTS);
        drive_hw(s_state);
        s_sched_running = true;
    } else {
        s_sched_running = false;
    }
    xSemaphoreGive(s_lock);
}

bool ant_on_frame(void)
{
    bool changed = false;
    xSemaphoreTake(s_lock, portMAX_DELAY);
    if (s_sched_running && s_sched_n > 1) {
        s_sched_count++;
        if (s_sched_count >= s_sched[s_sched_pos].dwell) {
            s_sched_count = 0;
            s_sched_pos = (s_sched_pos + 1) % s_sched_n;
            memcpy(s_state, s_sched[s_sched_pos].s, ANT_ELEMENTS);
            drive_hw(s_state);
            changed = true;
        }
    }
    xSemaphoreGive(s_lock);
    return changed;
}
