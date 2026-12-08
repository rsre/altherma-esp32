# Altherma ESP32 control

Targeting a Daikin EAVX16S23DJ6V7 (EPGA D / EAB-EAV-EAVZ D(J), 11–16 kW)
through its P1/P2 and X10A interfaces.

## Features

- ESP32-C6-MINI-1-H8 with 8 MB flash for control, with UART firmware installation and onboard 3.3 V regulation.
- Uses the Chipanalog CA-IF42088 HBS transceiver with direct 3.3 V ESP32 GPIO connections. P1/P2 logic and power share a ground.
- Every fitted PCB component has an [LCSC ordering code](hardware/altherma/SOURCING.md).
- Connects also on port X10A for extra information.

- 5 pin JST EH 2.5mm connector for X10A.

## Notes

- X10A uses 5 V TTL; U4 ISO6721 isolates its UART signals and translates them to ESP32 3.3 V logic.
- [ESPHome firmware](software/SOFT.md) provides experimental P1/P2 control and
  receive-only diagnostics for the ESP32-C6 at 9,600 bit/s.
- [X10A telemetry](software/docs/x10a.md) integrates ESPAltherma beta's EPGA
  definition, layout checks, power/COP estimates and supported lifetime meters
  through the isolated 9,600 baud 8E1 UART on GPIO18/19.
- Parameter mappings, appliance acceptance, electrical behavior and simultaneous
  live P1/P2/X10A timing require validation on the EAVX16S23DJ6V7.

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
