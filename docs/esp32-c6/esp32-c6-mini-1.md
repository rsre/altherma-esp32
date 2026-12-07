# ESP32-C6-MINI-1 reference

U1 is a **soldered ESP32-C6-MINI-1-H8 module** with a PCB antenna and 8 MB
Quad SPI flash. Its specified ambient temperature range is −40 to +105 °C;
this is the module rating, not a temperature rating for the complete board.
All pin numbers below are physical **module pads**, not development-board
header numbers or ESP32 chip-package pins.

Project history is recorded in [CHANGELOG.md](../../CHANGELOG.md).

## Sources and circuit provenance

- [Espressif module datasheet, local PDF](esp32-c6-mini-1_mini-1u_datasheet_en.pdf):
  pin layout/table, strapping pins, peripheral schematic, package and land pattern.
  [Official source](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf).
- [Espressif DevKitM-1 schematic, local PDF](esp32-c6-devkitm-1-schematics.pdf):
  module supply/decoupling, EN reset RC, BOOT switch and native USB-C circuit.
  [Official source](https://dl.espressif.com/dl/schematics/esp32-c6-devkitm-1-schematics.pdf).
- [Espressif hardware schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c6/schematic-checklist.html)
  and [PCB checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c6/pcb-layout-design.html).
- [LMR51420YDDCR manufacturer datasheet, local PDF](../lcsc/LMR51420.pdf): regulator pinout,
  output filter, soft start and thermal requirements.
The controller supply, reset and boot circuitry follow Espressif's references,
adapted for P1/P2 power and UART0 firmware installation. U3 LMR51420YDDCR supplies
3.3 V directly from VRAW through JP1. See the
[LCSC sourcing notes](../../hardware/altherma/SOURCING.md).

## GPIO assignment

| Module pad | ESP32-C6 function | Altherma net / use |
| --- | --- | --- |
| 3 | 3V3 | +3V3 input; **never 5 V** |
| 8 | EN | ESP_EN; 10 kΩ pull-up, 1 µF delay, SW1 reset |
| 12 | GPIO0 | P1P2_ENABLE; directly drives U2 RST pin 3; LOW enables TX, HIGH disables; R11 pull-up |
| 13 | GPIO1 | P1P2_TX directly to U2 DIN pin 2 |
| 6 | GPIO3 | Unused; marked unconnected |
| 15 | GPIO6 | P1P2_RX directly from U2 DOUT pin 1 |
| 16 | GPIO7 | Unused |
| 17 | GPIO12 | Unused; marked unconnected |
| 18 | GPIO13 | Unused; marked unconnected |
| 22 | GPIO8 | BOOT_IO8, 10 kΩ pull-up; no external load |
| 23 | GPIO9 | BOOT_IO9, 10 kΩ pull-up and SW2 to GND |
| 24 | GPIO18 | X10A_TX to isolated UART |
| 25 | GPIO19 | X10A_RX from isolated UART |
| 26 | GPIO20 | Unused; marked unconnected |
| 27 | GPIO21 | Unused; marked unconnected |
| 28 | GPIO22 | Unused; marked unconnected |
| 30 | GPIO17 / RXD0 | UART0_RX, firmware installation header J3 pin 3 |
| 31 | GPIO16 / TXD0 | UART0_TX, firmware installation header J3 pin 2; ROM logging allowed |
| 5, 19, 29 | GPIO2, GPIO14, GPIO23 | Unused |
| 9, 10, 20 | GPIO4, GPIO5, GPIO15 | Reserved strapping pins; no application load |
| 1, 2, 11, 14, 36–53 | GND, including exposed pad 49 | All connected to GND |
| 4, 7, 21, 32–35 | NC | Leave unconnected |

## Power and programming

The P1/P2-derived LMR51420YDDCR buck supplies +3V3_BUCK directly. JP1 connects
that rail to +3V3. Feedback and the 22 µF output capacitor remain before
JP1, so opening the jumper disconnects the controller without opening feedback.
C15 (100 nF) and C16 (22 µF) provide external supply decoupling, matching
[Figure 9-1 of the module datasheet, page 40](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf#page=40).
JP1 is a normally closed copper bridge: cut to disconnect power and solder
to reconnect.
GPIO1 directly drives U2 DIN; GPIO6 reads U2's open-drain DOUT with the
R10 4.7 kΩ pull-up to +3V3. R12 biases DIN HIGH. GPIO0 directly drives U2
RST: LOW enables TX, HIGH disables it. Initialize its output latch HIGH
before enabling the GPIO output. R11 is a 20 kΩ pull-up to +3V3 and disables
TX while GPIO0 is high impedance and +3V3 is valid. JP1 switches controller
power without disconnecting the signal pins; it does not guarantee TX disable.
VCC supplies only transceiver-local capacitors and receiver-threshold bias.
P1/P2 logic shares GND with the ESP32 and UART header.
Firmware must use this active-low convention.
X10A retains its separate UART isolation. J3 shares controller/P1/P2 ground. Use an isolated UART adapter when the programming
computer needs to remain isolated from that ground.

- **SW1 RESET** pulls EN low. **SW2 BOOT** pulls GPIO9 low; GPIO8 stays high.
  Hold BOOT, tap RESET, then release BOOT to force ROM download mode.
- **J3**, 2×2 male header at 2.54 mm pitch: 1 GND, 2 ESP TX/GPIO16,
  3 ESP RX/GPIO17, 4 +3V3 reference. Square pad marks pin 1.
  Cross TX/RX to a **3.3 V logic** USB-UART adapter. Power the board through
  P1/P2 with JP1 closed; leave the adapter's power output disconnected.
  J3 has no DTR/RTS automatic-reset circuit; use the buttons for recovery.
- Firmware must target ESP32-C6 and configure 8 MB flash with a matching
  partition table to use the full capacity. GPIO20/21/22 are unconnected;
  there are no external pump or temperature-sensor circuits.

## PCB and validation limits

The project-local module footprint comes from KiCad 10's ESP32-C6-MINI-1
land pattern, including all 53 numbered pads and nine exposed-pad solder lands.
Its custom antenna exclusion spans local X = −18.5 to +14 mm and
Y = −26 to −5.6 mm on both copper layers; the right courtyard boundary
is at X = +14 mm. These margins require RF validation and do not retain
the stock footprint's 15 mm lateral antenna clearance. The off-board
silkscreen outline is clipped. Keep the module antenna beyond the carrier
edge and keep the enclosure, cables and metal clear of the antenna. The PCB
has manual placement, routing and ground-zone work in progress; review the
current board and DRC report before fabrication.

The carrier uses 25 mil main 3.3 V feeds and 10 mil power branches. Its short
main-feed layer hop uses paired vias at each transition. Ground vias
stitch the module's ground-land region to both ground pours; C15 has
a nearby ground via and C16 has a solid ground connection. The [hardware notes](../../hardware/altherma/README.md)
describe the supply routing and regulator sense connection.

GND and X10A_GND are separate domains with a 1.5 mm functional-isolation
rule and copper exclusions. General hole clearance is 0.25 mm. Verify UART
ROM flashing and reset/boot operation on hardware before release.

Espressif recommends a 3.3 V source capable of at least 500 mA. U3 is rated
2 A; the upstream bus/active-inductor power budget still limits available load.
