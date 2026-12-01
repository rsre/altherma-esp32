# ESP32-C6-MINI-1 reference

U1 is a **soldered ESP32-C6-MINI-1-H8 module** with a PCB antenna and 8 MB
Quad SPI flash. Its specified ambient temperature range is −40 to +105 °C;
this is the module rating, not a temperature rating for the complete board.
The H8 uses the same MINI-1 pinout, land pattern and antenna exclusion as the
previous N4 selection, so the GPIO assignments and PCB routing are unchanged.
All pin numbers below are physical **module pads**, not development-board
header numbers or ESP32 chip-package pins.

## Sources and circuit provenance

- [Espressif module datasheet, local PDF](esp32-c6-mini-1_mini-1u_datasheet_en.pdf):
  pin layout/table, strapping pins, peripheral schematic, package and land pattern.
  [Official source](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf).
- [Espressif DevKitM-1 schematic, local PDF](esp32-c6-devkitm-1-schematics.pdf):
  module supply/decoupling, EN reset RC, BOOT switch and native USB-C circuit.
  [Official source](https://dl.espressif.com/dl/schematics/esp32-c6-devkitm-1-schematics.pdf).
- [Espressif hardware schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c6/schematic-checklist.html)
  and [PCB checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c6/pcb-layout-design.html).
- [AP63203 manufacturer datasheet, local PDF](../lcsc/AP63203.pdf): regulator pinout,
  output filter, soft start and thermal requirements.
The controller supply, reset and boot circuitry follow Espressif's references,
adapted for P1/P2 power and UART0 firmware installation. U3 AP63203 supplies
3.3 V directly from VRAW through JP3. See the
[LCSC sourcing notes](../../hardware/altherma/SOURCING.md).

## GPIO assignment

| Module pad | ESP32-C6 function | Altherma net / use |
| --- | --- | --- |
| 3 | 3V3 | +3V3 input; **never 5 V** |
| 8 | EN | ESP_EN; 10 kΩ pull-up, 1 µF delay, SW1 reset |
| 12 | GPIO0 | P1P2_TX to U15 |
| 13 | GPIO1 | P1P2_RX from U16 |
| 6 | GPIO3 | P1P2_ENABLE; directly drives U15 pin 3; LOW enables TX, HIGH disables; R11 pull-up |
| 15 | GPIO6 | Unused |
| 16 | GPIO7 | Unused |
| 17 | GPIO12 | Unused; marked unconnected |
| 18 | GPIO13 | Unused; marked unconnected |
| 22 | GPIO8 | BOOT_IO8, 10 kΩ pull-up; no external load |
| 23 | GPIO9 | BOOT_IO9, 10 kΩ pull-up and SW2 to GND |
| 24 | GPIO18 | X10A_TX to isolated UART |
| 25 | GPIO19 | X10A_RX from isolated UART |
| 26 | GPIO20 | ONEWIRE, five powered DS18B20 connectors (J3–J7) |
| 27 | GPIO21 | PUMP_PWM, inverted by Q5 |
| 28 | GPIO22 | PUMP_RELAY, through R49/Q4; HIGH turns the relay on |
| 30 | GPIO17 / RXD0 | UART0_RX, firmware installation header J15 pin 3 |
| 31 | GPIO16 / TXD0 | UART0_TX, firmware installation header J15 pin 2; ROM logging allowed |
| 5, 19, 29 | GPIO2, GPIO14, GPIO23 | Unused |
| 9, 10, 20 | GPIO4, GPIO5, GPIO15 | Reserved strapping pins; no application load |
| 1, 2, 11, 14, 36–53 | GND, including exposed pad 49 | All connected to GND |
| 4, 7, 21, 32–35 | NC | Leave unconnected |

## Power and programming

The P1/P2-derived AP63203 buck supplies +3V3_BUCK directly. JP3 connects
that rail to +3V3. Feedback and the two 22 µF output capacitors remain before
JP3, so opening the jumper disconnects the controller without opening feedback.
U7, D11, C30 and C34 are removed; C35 remains as 22 µF local decoupling.
USB power and data circuitry have been removed.
U15/U16 CA-IS3720HS carry the HBS logic signals between 3.3 V and HBS VCC.
Their grounds remain joined by the existing power return; the ESP32 is not
galvanically isolated from P1/P2. GPIO3 directly drives U15: LOW enables TX,
HIGH disables it. Initialize the output latch HIGH before enabling the output;
R11 is a 20 kΩ pull-up to 3.3 V and disables TX while GPIO3 is high impedance.
Q6, R54 and R55 are removed. Firmware must use this active-low convention.
X10A retains its separate UART isolation. J15, sensors and pump controls share
controller/P1/P2 ground. Use an isolated UART adapter when the programming
computer needs to remain isolated from that ground.

- **SW1 RESET** pulls EN low. **SW2 BOOT** pulls GPIO9 low; GPIO8 stays high.
  Hold BOOT, tap RESET, then release BOOT to force ROM download mode.
- **J15**: 1 GND, 2 ESP TX/GPIO16, 3 ESP RX/GPIO17, 4 +3V3 reference.
  Cross TX/RX to a **3.3 V logic** USB-UART adapter. Power the board through
  P1/P2 with JP3 fitted; leave the adapter's power output disconnected.
  J15 has no DTR/RTS automatic-reset circuit; use the buttons for recovery.
- Firmware must target ESP32-C6 and configure 8 MB flash with a matching
  partition table to use the full capacity. Set GPIO22 LOW before enabling it as an
  output; HIGH energizes onboard K1 through the R49/Q4 MOSFET driver. R50 holds the
  driver off while the MCU resets. Enforce a 60-second OFF interval before
  restart, including after boot (WITA manual §2.9). J11 supplies the 5 V coil;
  J10 carries mains live IN/OUT. See [relay wiring](../../hardware/altherma/PUMP-RELAY.md). No I²C expander initialization is required.

## PCB and validation limits

The project-local module footprint comes from KiCad 10's ESP32-C6-MINI-1
land pattern, including all 53 numbered pads, nine exposed-pad solder lands
and the antenna exclusion on both copper layers. Only the off-board
silkscreen outline is clipped. U1 is at (129, 51.2) mm; its antenna overhangs
the upper PCB edge at y = 45 mm. Keep the enclosure, cables and metal clear
of the antenna too. Ground pours and four ground vias serve the module body.

GND and X10A_GND are separate domains with a 3 mm functional-isolation
rule and copper exclusions. General hole clearance is 0.25 mm. Verify UART
ROM flashing and reset/boot operation on hardware before release.

Espressif recommends a 3.3 V source capable of at least 500 mA. U3 is rated
2 A; the upstream bus/active-inductor power budget still limits available load.
