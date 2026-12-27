idf_component_register(
    SRCS "main.c" "protocol.c" "capture.c" "serial_out.c" "ant_ctrl.c" "cmd.c"
    INCLUDE_DIRS "."
    REQUIRES esp_wifi nvs_flash esp_netif esp_event driver esp_timer
)
