#include "cmd.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ant_ctrl.h"
#include "capture.h"
#include "serial_out.h"

static int split(char *s, char *argv[], int max)
{
    int n = 0;
    char *save = NULL;
    for (char *t = strtok_r(s, " \t", &save); t && n < max; t = strtok_r(NULL, " \t", &save)) {
        argv[n++] = t;
    }
    return n;
}

static int parse_mac(const char *s, uint8_t mac[6])
{
    unsigned v[6];
    if (sscanf(s, "%2x:%2x:%2x:%2x:%2x:%2x", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5]) != 6) {
        return 0;
    }
    for (int i = 0; i < 6; i++) {
        mac[i] = (uint8_t)v[i];
    }
    return 1;
}

static int parse_state(char *argv[], uint8_t s[ANT_ELEMENTS])
{
    for (int k = 0; k < ANT_ELEMENTS; k++) {
        char *end;
        long v = strtol(argv[k], &end, 10);
        if (*end || v < 0 || v >= ANT_STATES_PER_ELEMENT) {
            return 0;
        }
        s[k] = (uint8_t)v;
    }
    return 1;
}

void cmd_execute(const char *line, char *reply, size_t cap)
{
    char buf[96];
    strncpy(buf, line, sizeof(buf) - 1);
    buf[sizeof(buf) - 1] = 0;
    char *argv[10];
    int argc = split(buf, argv, 10);
    const char *r = "err";

    if (argc == 0) {
        r = "err empty";
    } else if (!strcmp(argv[0], "ping")) {
        r = "pong";
    } else if (!strcmp(argv[0], "ch") && argc == 2) {
        r = capture_set_channel((uint8_t)atoi(argv[1])) ? "ok" : "err channel";
    } else if (!strcmp(argv[0], "mac") && argc == 3 && !strcmp(argv[1], "add")) {
        uint8_t mac[6];
        r = (parse_mac(argv[2], mac) && capture_mac_add(mac)) ? "ok" : "err mac";
    } else if (!strcmp(argv[0], "mac") && argc == 2 && !strcmp(argv[1], "clear")) {
        capture_mac_clear();
        r = "ok";
    } else if (!strcmp(argv[0], "mode") && argc == 2) {
        if (!strcmp(argv[1], "amp")) {
            capture_set_amp_mode(true);
            r = "ok";
        } else if (!strcmp(argv[1], "iq")) {
            capture_set_amp_mode(false);
            r = "ok";
        }
    } else if (!strcmp(argv[0], "gain") && argc == 2) {
        if (!strcmp(argv[1], "auto")) {
            capture_gain_force(false);
            r = "ok";
        } else if (!strcmp(argv[1], "force")) {
            capture_gain_force(true);
            r = "ok";
        }
    } else if (!strcmp(argv[0], "state") && argc == 7) {
        uint8_t s[ANT_ELEMENTS];
        r = (parse_state(argv + 1, s) && ant_set_state(s)) ? "ok" : "err state";
    } else if (!strcmp(argv[0], "sched") && argc >= 2) {
        if (!strcmp(argv[1], "clear")) {
            ant_sched_clear();
            r = "ok";
        } else if (!strcmp(argv[1], "run")) {
            ant_sched_run(true);
            r = "ok";
        } else if (!strcmp(argv[1], "stop")) {
            ant_sched_run(false);
            r = "ok";
        } else if (!strcmp(argv[1], "add") && argc == 9) {
            uint8_t s[ANT_ELEMENTS];
            int dwell = atoi(argv[8]);
            r = (parse_state(argv + 2, s) && dwell > 0 && ant_sched_add(s, (uint16_t)dwell)) ? "ok"
                                                                                           : "err sched";
        }
    } else if (!strcmp(argv[0], "stats")) {
        serial_request_stats();
        r = "ok";
    } else {
        r = "err unknown";
    }
    snprintf(reply, cap, "%s", r);
}
