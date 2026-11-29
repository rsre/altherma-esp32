# Comparison with Greg Davill's Daikin design

This compares our Altherma controller schematic with Greg Davill's
[HomeBus breakout r1.0](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/hb-bob-r1p0.pdf)
and [ESP32 controller r1p1](https://github.com/gregdavill/daikin-esp/blob/main/pcb/esp-daikin/esp-daikin-r1p1-sch.pdf).

## System differences

| Area | Greg's design | Our design |
| --- | --- | --- |
| Controller | ESP32-C3-MINI-1 | ESP32-C6-MINI-1-H8, with a different GPIO assignment |
| Board arrangement | Separate HBS breakout and ESP32 controller | One board containing the controller, HBS, X10A and pump/sensor interfaces |
| HBS transceiver | MAX22088 | Chipanalog CA-IF42088 |
| Isolation location | Two fitted CA-IS3720HS devices on transmit, receive and reset signals | Same two fitted CA-IS3720HS devices; additional X10A isolation |
| Controller supply | AOZ1280 buck converts VRAW directly to 3.3 V | AP63205 converts VRAW to 5 V; AP2114H regulates that to 3.3 V |
| Supply selection | Controller powered through its VRAW header | P1/P2 supply through JP3 and D11 to the 3.3 V regulator |
| X10A | No interface | Isolated UART using ISO6721, including 5 V/3.3 V translation |
| Temperature sensors | No dedicated connections | Five powered DS18B20 connectors sharing one 1-Wire bus |
| Pump control | No dedicated outputs | One external relay-module control and one open-collector PWM output |
| Indicators | Power and communication LEDs, with buffered activity indication | Those LEDs and their buffer are omitted |
| Programming | UART test points and boot test point | UART0 header J15, BOOT and RESET buttons |

**The isolation distinction matters:** tracing Greg's two schematics shows that
powering his controller through the breakout's VRAW/GND connection shares the
controller and bus grounds with the signal isolators fitted. Greg's
[assembly BOM](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/BOM-hb-bob-r1p0.csv)
lists both isolators as C428882; our design now fits the same parts.
Our ESP32 and UART0 programming header also share the HBS ground. X10A has
a separate ground domain. Both designs leave the native USB pins unconnected.

## P1/P2 circuit differences

| Circuit | Greg's design | Our design |
| --- | --- | --- |
| Rectifier | Two BAT54S dual Schottky packages | Four individual SS14 diodes |
| Main TVS | 24 V bidirectional TVS across the incoming bus | SMBJ16A unidirectional TVS across the rectified supply |
| AC coupling | One 10 µF capacitor per bus leg | Two parallel 22 µF capacitors per leg: 44 µF nominal |
| Signal protection | 5.6 V clamps on the IC side of the 4.7 Ω series resistors | SMAJ5.0A TVSs on the coupling side of those resistors |
| VRAW reservoir | 220 µF | 330 µF / 35 V |
| Transceiver VCC reservoir | 10 µF plus 1 µF | 22 µF plus 1 µF |
| Transmit enable | RST driven through the fitted isolator, with a pull-up | Q6 pulls the 3.3 V isolator input low; U15 then drives RST low. GPIO3 HIGH still enables transmission |
| DTA configuration | No dedicated DTA resistor shown | R15, 180 kΩ, configures the CA-IF42088 termination interval |

## Firmware differences

Greg documents working ESPHome firmware for his ducted system, including FXMQ
control messages. Our target is the Altherma D6V7, with additional sensors and
pump functions, so its protocol handling and GPIO configuration require
adaptation. See [Greg's project description](https://gregdavill.com/posts/daikin-esp-001/).
