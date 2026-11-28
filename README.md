# Altherma ESP32 control

## Hardware design

The KiCad 10 project, local symbol/footprint libraries, schematic PDF, BOM and
PCB review files are in [hardware/altherma](hardware/altherma/README.md).
Revision 0.6 is an engineering draft for the D6V7/D9W7 family, using an
ESP32-C6-MINI-1-N4 module, P1/P2, isolated X10A, isolated USB, four external relay
controls, a separate pump PWM output, and three DS18B20 connections.
The [C6 pinout and programming reference](docs/esp32-c6-mini-1.md) documents
the module pads, GPIO assignments and power circuit.
Controller power comes from P1/P2 or an isolated USB supply. USB-only power
requires a Type-C source advertising at least 1.5 A; USB-A/default-current
ports support data when P1/P2 powers the board. X10A is an isolated data interface;
its 5 V pin supplies only the Daikin side of the UART isolator.

## Features

- ESP32-C6-MINI-1 for control, with USB-C programming and onboard 3.3 V regulation.
- Uses the Chipanalog CA-IF42088 HBS transceiver.
- Every fitted PCB component has an [LCSC ordering code](hardware/altherma/SOURCING.md).
- Connects also on port X10A for extra information.

- 5 pin JST EH 2.5mm connector for X10A.
- 3 extra connectors for external relays for J1 wired thermostat and SG1 and SG2 contacts for smart grid.
- 3 extra DS18B20 temperature sensors in case you want to monitor an external inertia tank. (tank input, tank output, room).
- extra relay or PWM to handle external pump.

## Notes

- Serial port x10A is TTL 5V and ESP32 is 3V3, so a level shifter is needed.
- ESPHome might be an option for firmware.

## References

### P1P2

- [Greg Davill Daikin ESP32 WiFi controller](https://gregdavill.com/posts/daikin-esp-001/)
- [gregdavill/daikin-esp](https://github.com/gregdavill/daikin-esp)
  - Replacements:
    - ESP32-C3-MINI-1 -> ESP32-C6-MINI-1
    - 2x CA-IS3720s -> 1x CA-IS3721 (or CA-IS3722)
    - MAX22088 -> [CA-IF42088](https://www.lcsc.com/product-detail/C39673499.html)
- [budulinek/arduino-altherma-controller](https://github.com/budulinek/arduino-altherma-controller)
- [Arnold-n/P1P2MQTT](https://github.com/Arnold-n/P1P2MQTT)
- [rothn/P1P2Adapter](https://github.com/rothn/P1P2Adapter)

### X10A

- [raomin/ESPAltherma](https://github.com/raomin/ESPAltherma)
