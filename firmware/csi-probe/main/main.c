/* DR-ANT passive CSI probe.
 *
 * Receive-only: Wi-Fi runs in sniffer mode (promiscuous + CSI). There is no connection, no scan,
 * no probe request, no ESP-NOW and no ping. Traffic must come from other devices (a laptop
 * streaming through the router). Output: framed binary on UART0 (firmware/PROTOCOL.md). */
#include "ant_ctrl.h"
#include "capture.h"
#include "esp_log.h"
#include "serial_out.h"

void app_main(void)
{
    ant_init();
    QueueHandle_t q = capture_start();
    serial_start(q);
    esp_log_level_set("*", ESP_LOG_NONE);  /* keep the UART free of text; frames only */
}
