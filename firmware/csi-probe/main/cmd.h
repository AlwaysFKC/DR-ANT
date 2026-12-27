#pragma once

#include <stddef.h>

/* Executes one text command (see firmware/PROTOCOL.md) and writes a short reply. */
void cmd_execute(const char *line, char *reply, size_t cap);
