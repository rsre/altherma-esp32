# ESP32-C3 SuperMini pinout

Historical reference for revision 0.1. Revision 0.2 uses the soldered
[ESP32-C6-MINI-1 module](../esp32-c6-mini-1.md); this pinout does not apply.

## Component-side view

Hold the board with its components facing you and the USB-C connector at the
top. **5V is the upper-right header pin.** This is the orientation used by the
project's SuperMini footprint.

![ESP32-C3 SuperMini component-side pinout](esp32-c3-supermini-pinout-top.png)

This PNG is a preview of the supplied [original TIFF](esp32_supermini.tiff).

| Row from USB-C | Left header | Carrier pad | Right header | Carrier pad |
|---|---|---|---|---|
| 1 | GPIO5 | 16 | 5V | 1 |
| 2 | GPIO6 | 15 | GND | 2 |
| 3 | GPIO7 | 14 | 3V3 | 3 |
| 4 | GPIO8 | 13 | GPIO4 | 4 |
| 5 | GPIO9 | 12 | GPIO3 | 5 |
| 6 | GPIO10 | 11 | GPIO2 | 6 |
| 7 | GPIO20 | 10 | GPIO1 | 7 |
| 8 | GPIO21 | 9 | GPIO0 | 8 |

Carrier pad numbers are this project's numbering convention, clockwise from
the 5V pin; they are not ESP32 chip pin numbers. Use **GPIO numbers** when
matching wires and firmware: the two diagrams use different D/A and peripheral
aliases. The [hardware GPIO allocation](../hardware/altherma/README.md#gpio-and-startup)
lists how this project uses each GPIO.

## Manufacturer's underside view

The manufacturer's diagram shows the underside, so the left and right headers
are reversed: with USB-C at the top, 5V appears on the left.

![ESP32-C3 SuperMini underside pinout from Nologo](esp32-c3-supermini-pinout-bottom.jpg)

Source: [Nologo SuperMini documentation](https://www.nologo.tech/product/esp32/esp32c3/esp32c3supermini/esp32C3SuperMini.html),
pin diagram ([original image](https://www.nologo.tech/assets/img/esp32/esp32c3supermini/esp32c3foot1.png)).
Reference checked on 2026-11-27. Image credit: Nologo / Shenzhen Yunzao Technology.
