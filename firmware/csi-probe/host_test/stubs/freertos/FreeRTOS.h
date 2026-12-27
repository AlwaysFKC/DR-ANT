/* Minimal host stand-in for FreeRTOS, just enough to build ant_ctrl.c and cmd.c on a PC. */
#pragma once
#include <stdint.h>
#define pdTRUE 1
#define pdFALSE 0
#define portMAX_DELAY 0xFFFFFFFFu
typedef int BaseType_t;
typedef uint32_t TickType_t;
