# Altherma ESP32 control

Targeting a Daikin D6V7 through its P1/P2 and X10A interfaces.

## Features

- ESP32-C6-MINI-1-H8 with 8 MB flash for control, with UART firmware installation and onboard 3.3 V regulation.
- Uses the Chipanalog CA-IF42088 HBS transceiver and two fitted CA-IS3720HS signal isolators, following Greg Davill's arrangement. The P1/P2 power supply retains a shared ground.
- Every fitted PCB component has an [LCSC ordering code](hardware/altherma/SOURCING.md).
- Connects also on port X10A for extra information.

- 5 pin JST EH 2.5mm connector for X10A.

## Notes

- X10A uses 5 V TTL; U4 ISO6721 isolates its UART signals and translates them to ESP32 3.3 V logic.
- ESPHome might be an option for firmware.

Project history and changes are recorded in [CHANGELOG.md](CHANGELOG.md).

## References

### P1P2

- [Greg Davill Daikin ESP32 WiFi controller](https://gregdavill.com/posts/daikin-esp-001/)
- [gregdavill/daikin-esp](https://github.com/gregdavill/daikin-esp)
- [budulinek/arduino-altherma-controller](https://github.com/budulinek/arduino-altherma-controller)
- [Arnold-n/P1P2MQTT](https://github.com/Arnold-n/P1P2MQTT)
- [rothn/P1P2Adapter](https://github.com/rothn/P1P2Adapter)

### X10A

- [raomin/ESPAltherma](https://github.com/raomin/ESPAltherma)
