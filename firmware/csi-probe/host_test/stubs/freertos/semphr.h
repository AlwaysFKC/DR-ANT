#pragma once
#include "FreeRTOS.h"
typedef void *SemaphoreHandle_t;
#define xSemaphoreCreateMutex() ((SemaphoreHandle_t)1)
#define xSemaphoreTake(h, t) ((void)(h), (void)(t), pdTRUE)
#define xSemaphoreGive(h) ((void)(h), pdTRUE)
