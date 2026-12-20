# What Skinwalker is built on, and whom to thank

Skinwalker itself, and the kit it is built on (`kit/`), are slickrick773's, under the GNU General Public License,
version 3: [LICENSE](LICENSE). The other licences' texts are in `licenses/`.

Additional permission under GNU GPL version 3 section 7: if you modify Skinwalker, or any covered work, by linking or
combining it with the libraries Espressif Systems publishes only in compiled form (the Wi-Fi, Bluetooth and radio
libraries of ESP-IDF and of the Arduino core for ESP32), the licensors of Skinwalker grant you additional permission to
convey the resulting work. Corresponding Source for a non-source form of such a combination shall include the source
code of the parts of Skinwalker used, and need not include the source code of those libraries.

## Other people's code inside the handheld's firmware

Read from the linker's own map, not from memory.

| What | Whose | Licence |
| --- | --- | --- |
| Arduino core for ESP32, 3.3.12, and its BLE, FS, LittleFS, SPI, Wire, I2S and Preferences libraries | Espressif, the Arduino project, Ivan Grokhotkov, Paul Stoffregen, Hernando Barragan and others | **LGPL 2.1 or later** (the `BLE` library and some files: Apache 2.0) |
| ESP-IDF 5.5, with the Wi-Fi, Bluetooth and radio libraries that come as binaries | Espressif Systems | Apache 2.0 |
| FreeRTOS kernel | Amazon.com and others | MIT |
| lwIP | Swedish Institute of Computer Science | BSD |
| wpa_supplicant | Jouni Malinen and contributors | BSD |
| Mbed TLS | Arm and contributors | Apache 2.0 |
| Mozilla's list of certificate authorities | Mozilla | [MPL 2.0](https://www.mozilla.org/MPL/2.0/); the list itself is in [ESP-IDF](https://github.com/espressif/esp-idf/tree/v5.5/components/mbedtls/esp_crt_bundle) |
| newlib | Red Hat and others | BSD and alike |
| TLSF allocator | Matthew Conte | BSD |
| SPIFFS | Peter Andersson | MIT |
| esp_littlefs | Brian Pugh | MIT |
| littlefs | The littlefs authors, Arm | BSD |
| GCC's support libraries | Free Software Foundation | GPL 3 with the runtime exception, which allows this use |
| TFT_eSPI 2.5.43 | Bodmer; parts by Adafruit | FreeBSD, MIT, BSD |
| XPowersLib | lewis he | MIT |
| ESP32-C5-BSP | slickrick773; the parts by others are listed there | MIT, Apache 2.0 for five files, TFT_eSPI's for eight |
| Skateboard | slickrick773 | GPL 3, with Skinwalker; its code is in `kit/` |

The flasher's own parts carry their licences in its folder and its `vendor/`. The node image for the XIAOs (`bench/wifi`, `node`) links fewer of the same things, by its own linker's map: the Arduino core with its BLE and Preferences libraries, ESP-IDF, FreeRTOS, lwIP, wpa_supplicant, Mbed TLS, newlib, the TLSF allocator and GCC's support libraries. Of Skateboard it holds one part, the Bluetooth start (`platform/esp32-c5/ble_host.h`). No BSP, TFT_eSPI, XPowersLib or SPIFFS is in it, and Mozilla's list is not.

## The LGPL part

The Arduino core is LGPL 2.1 and is linked into each image. Its text is in `licenses/`, and a zip of the image's
compiled parts goes beside each release so that it can be linked again with a changed core. The same zip holds
the source of the core and of its libraries as they were built, in `arduino-source/`. Skinwalker changes nothing in it.
