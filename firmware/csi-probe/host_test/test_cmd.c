/* Host test of ant_ctrl.c (control words, schedule) and cmd.c (command parser) with the
 * capture and serial modules replaced by recorders.
 *
 *   zig cc (or gcc) -Wall -Wextra -Istubs -I../main test_cmd.c ../main/cmd.c ../main/ant_ctrl.c -o test_cmd
 */
#include <stdio.h>
#include <string.h>

#include "ant_ctrl.h"
#include "capture.h"
#include "cmd.h"
#include "serial_out.h"

capture_stats_t g_stats;

/* ---- recorders standing in for capture.c / serial_out.c */
static int last_channel, mac_count, amp_mode = -1, gain_force = -1, stats_requests;
static uint8_t last_mac[6];

bool capture_set_channel(uint8_t ch)
{
    if (ch < 1 || ch > 13) {
        return false;
    }
    last_channel = ch;
    return true;
}
bool capture_mac_add(const uint8_t mac[6])
{
    if (mac_count >= 8) {
        return false;
    }
    memcpy(last_mac, mac, 6);
    mac_count++;
    return true;
}
void capture_mac_clear(void) { mac_count = 0; }
void capture_set_amp_mode(bool amp) { amp_mode = amp; }
void capture_gain_force(bool force) { gain_force = force; }
QueueHandle_t capture_start(void) { return 0; }
void serial_start(QueueHandle_t q) { (void)q; }
void serial_text(const char *m) { (void)m; }
void serial_request_stats(void) { stats_requests++; }

static int fails;
#define CHECK(c, m)                         \
    do {                                    \
        if (!(c)) {                         \
            printf("FAIL: %s\n", m);        \
            fails++;                        \
        }                                   \
    } while (0)

static void expect(const char *line, const char *want)
{
    char r[64];
    cmd_execute(line, r, sizeof(r));
    if (strcmp(r, want) != 0) {
        printf("FAIL: '%s' -> '%s' (want '%s')\n", line, r, want);
        fails++;
    }
}

int main(void)
{
    ant_init();

    /* control words: same mapping as dr_ant/antenna.py ctl_word() and firmware/PROTOCOL.md */
    uint8_t s1[6] = {0, 1, 2, 3, 0, 1};
    uint8_t omni[6] = {3, 3, 3, 3, 3, 3};
    CHECK(ant_ctl_word(s1) == 0x8888u, "ctl word of (0,1,2,3,0,1)");
    CHECK(ant_ctl_word(omni) == 0x24924u, "ctl word of the all-off state");

    /* state index convention c0*4^5 + ... + c5 */
    CHECK(ant_index() == 4095, "initial state is all off (index 4095)");
    expect("state 0 1 2 3 0 1", "ok");
    CHECK(ant_index() == (0 * 1024 + 1 * 256 + 2 * 64 + 3 * 16 + 0 * 4 + 1), "index of (0,1,2,3,0,1)");
    expect("state 0 1 2 3 0 4", "err state");
    expect("state 0 1 2", "err unknown");

    /* commands */
    expect("ping", "pong");
    expect("ch 11", "ok");
    CHECK(last_channel == 11, "channel applied");
    expect("ch 14", "err channel");
    expect("mac add 02:00:00:00:00:0a", "ok");
    CHECK(mac_count == 1 && last_mac[5] == 0x0a && last_mac[0] == 0x02, "mac parsed");
    expect("mac add zz", "err mac");
    expect("mac clear", "ok");
    CHECK(mac_count == 0, "mac cleared");
    expect("mode amp", "ok");
    CHECK(amp_mode == 1, "amp mode");
    expect("mode iq", "ok");
    CHECK(amp_mode == 0, "iq mode");
    expect("gain force", "ok");
    CHECK(gain_force == 1, "gain force");
    expect("gain auto", "ok");
    CHECK(gain_force == 0, "gain auto");
    expect("stats", "ok");
    CHECK(stats_requests == 1, "stats requested");
    expect("nonsense", "err unknown");

    /* schedule: two states, 7 and 3 frames; it must change exactly at the dwell boundaries */
    expect("sched clear", "ok");
    expect("sched add 3 3 3 3 3 3 7", "ok");
    expect("sched add 0 0 0 0 0 0 3", "ok");
    expect("sched add 0 0 0 0 0 0 0", "err sched");
    expect("sched run", "ok");
    CHECK(ant_index() == 4095, "schedule starts on the first entry");
    int changes = 0, at7 = 0;
    for (int i = 1; i <= 20; i++) {
        if (ant_on_frame()) {
            changes++;
            if (changes == 1) {
                at7 = i;
            }
        }
    }
    CHECK(at7 == 7, "first change after 7 frames");
    CHECK(changes == 4, "four changes in 20 frames (7+3, 7+3)");
    expect("state 3 3 3 3 3 3", "ok");
    CHECK(!ant_on_frame(), "a manual state stops the schedule");

    if (fails == 0) {
        printf("all ant_ctrl/cmd checks passed\n");
    }
    return fails != 0;
}
