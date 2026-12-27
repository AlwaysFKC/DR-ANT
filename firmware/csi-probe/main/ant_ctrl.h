/* Antenna-state control: 3 x 74HC595 over SPI (24 bits), common latch.
 * When CONFIG_DRANT_ANT_ENABLE is off, the state is only recorded (so the PC pipeline can be
 * tested without hardware) and nothing is driven. See firmware/PROTOCOL.md for the codes. */
#pragma once

#include <stdbool.h>
#include <stdint.h>

#define ANT_ELEMENTS 6
#define ANT_STATES_PER_ELEMENT 4
#define ANT_SCHED_MAX 8

void ant_init(void);

/* Sets all six loads (each 0..3). Returns false if a value is out of range. */
bool ant_set_state(const uint8_t s[ANT_ELEMENTS]);

/* Index 0..4095 of the current state: c0*4^5 + c1*4^4 + ... + c5. */
uint16_t ant_index(void);

/* 24-bit control word for a state (exposed for tests). */
uint32_t ant_ctl_word(const uint8_t s[ANT_ELEMENTS]);

void ant_sched_clear(void);
bool ant_sched_add(const uint8_t s[ANT_ELEMENTS], uint16_t dwell_frames);
void ant_sched_run(bool run);

/* Call once per accepted frame, after it was tagged. Advances the schedule and returns true
 * if the state just changed, so the next frame must be flagged as guard. */
bool ant_on_frame(void);
