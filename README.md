# Altherma ESP32 control

Targeting a Daikin D6V7.

## Features

- ESP32-C6-MINI-1-H8 with 8 MB flash for control, with UART firmware installation and onboard 3.3 V regulation.
- Uses the Chipanalog CA-IF42088 HBS transceiver and two fitted CA-IS3720HS signal isolators, following Greg Davill's arrangement. The P1/P2 power supply retains a shared ground.
- Every fitted PCB component has an [LCSC ordering code](hardware/altherma/SOURCING.md).
- Connects also on port X10A for extra information.

- 5 pin JST EH 2.5mm connector for X10A.
- 5 powered DS18B20 temperature sensor connections on one shared bus.
- 1 onboard high-inrush relay for the WITA Delta MIDI 40 pump mains, plus a separate PWM output.
  See [relay wiring and external protection](hardware/altherma/PUMP-RELAY.md).

## Notes

- Serial port x10A is TTL 5V and ESP32 is 3V3, so a level shifter is needed.
- ESPHome might be an option for firmware.

## References

### P1P2

- [Greg Davill Daikin ESP32 WiFi controller](https://gregdavill.com/posts/daikin-esp-001/)
- [gregdavill/daikin-esp](https://github.com/gregdavill/daikin-esp)
  - Replacements:
    - ESP32-C3-MINI-1 -> ESP32-C6-MINI-1
    - MAX22088 -> [CA-IF42088](https://www.lcsc.com/product-detail/C39673499.html)
- [budulinek/arduino-altherma-controller](https://github.com/budulinek/arduino-altherma-controller)
- [Arnold-n/P1P2MQTT](https://github.com/Arnold-n/P1P2MQTT)
- [rothn/P1P2Adapter](https://github.com/rothn/P1P2Adapter)

### X10A

- [raomin/ESPAltherma](https://github.com/raomin/ESPAltherma)
