# ESP32-C6-MINI-1 reference — Altherma revision 0.4

U1 is a **soldered ESP32-C6-MINI-1-N4 module** with a PCB antenna and 4 MB
flash. It replaces the socketed C3 SuperMini. The MINI-1U external-antenna
variant and SuperMini development boards are not the specified assembly.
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
- [AP2114 manufacturer datasheet, local PDF](lcsc/AP2114.pdf): regulator pinout,
  ceramic-capacitor stability, dropout and thermal requirements.
- [ST USBLC6-2 datasheet](https://www.st.com/resource/en/datasheet/usblc6-2.pdf):
  SOT23-6 pinout and ESD routing.
- [SHOU HAN connector drawing, local PDF](lcsc/TYPE-C-16PIN-2MD073.pdf):
  TYPE-C 16PIN 2MD(073), checked against the USB4105-compatible land pattern.

The controller circuit follows these references; it is adapted to this
board's P1/P2 and USB supplies and is not a verbatim copy of the DevKit. U7 is an
AP2114H-3.3TRG1 rather than the DevKit's SGM2212. The [LCSC sourcing revision](../hardware/altherma/SOURCING.md) also replaces
the HBS transceiver and power regulator. Revision 0.4 removes the X10A
power converter while retaining the UART isolator and USB power.

## GPIO assignment

| Module pad | ESP32-C6 function | Altherma net / use |
|---|---|---|
| 3 | 3V3 | +3V3 input; **never 5 V** |
| 8 | EN | ESP_EN; 10 kΩ pull-up, 1 µF delay, SW1 reset |
| 12 | GPIO0 | P1P2_TX |
| 13 | GPIO1 | P1P2_RX |
| 6 | GPIO3 | P1P2_ENABLE; high enables the Q6 reset sink |
| 15 | GPIO6 | I2C_SDA, TCA9534 at address 0x20 |
| 16 | GPIO7 | I2C_SCL |
| 17 | GPIO12 | ESP_USB_DM, through R37 = 22 Ω |
| 18 | GPIO13 | ESP_USB_DP, through R38 = 22 Ω |
| 22 | GPIO8 | BOOT_IO8, 10 kΩ pull-up; no external load |
| 23 | GPIO9 | BOOT_IO9, 10 kΩ pull-up and SW2 to GND |
| 24 | GPIO18 | X10A_TX to isolated UART |
| 25 | GPIO19 | X10A_RX from isolated UART |
| 26 | GPIO20 | ONEWIRE, three powered DS18B20 connectors |
| 27 | GPIO21 | PUMP_PWM, inverted by Q5 |
| 30 | GPIO17 / RXD0 | UART0_RX, recovery header J15 pin 3 |
| 31 | GPIO16 / TXD0 | UART0_TX, recovery header J15 pin 2; ROM logging allowed |
| 5, 19, 28, 29 | GPIO2, GPIO14, GPIO22, GPIO23 | Unused |
| 9, 10, 20 | GPIO4, GPIO5, GPIO15 | Reserved strapping pins; no application load |
| 1, 2, 11, 14, 36–53 | GND, including exposed pad 49 | All connected to GND |
| 4, 7, 21, 32–35 | NC | Leave unconnected |

The previous C3 X10A GPIO4/5 and pump GPIO10 assignments must change in
firmware. C6-MINI-1 does not expose GPIO10. GPIO12/13 are reserved for USB,
and GPIO16/17 for recovery; neither UART0 signal controls a relay or pump.

## Power and programming

The P1/P2-derived AP63205 buck directly supplies +5V_SYS. X10A does not
feed the controller supply. U4, R22, C22, D8 and D9 have been removed.
JP3 feeds that rail through D11 to +5V_MCU. J14 VBUS feeds +5V_MCU through D10.
U7 regulates +5V_MCU to +3V3. The extra diodes prevent USB power reaching
+5V_SYS or P1/P2 and prevent P1/P2 power reaching USB VBUS.
C30's 470 µF reservoir stays on +5V_SYS, behind D11 relative to USB.

Fit JP3 for normal P1/P2-powered operation. It may remain fitted when USB is
connected; removing it disconnects the P1/P2 feed to the MCU rail for USB
bench work. Grounds are still connected: USB is **not isolated from P1/P2**.
The X10A primary remains galvanically isolated from the controller domain.
J2 pin 1 supplies only that side of U5 and its pull-up/decoupling; it does
not power the ESP32. USB-powered programming remains available with P1/P2
disconnected. X10A UART communication requires its interface supply.

- **J14** is native USB Serial/JTAG, not a USB-to-UART bridge. CC1/CC2 each
  have 5.1 kΩ to GND; U8 protects D+/D− and VBUS. The connector shield is GND.
- **SW1 RESET** pulls EN low. **SW2 BOOT** pulls GPIO9 low; GPIO8 stays high.
  Hold BOOT, tap RESET, then release BOOT to force ROM download mode.
- **J15**: 1 GND, 2 ESP TX/GPIO16, 3 ESP RX/GPIO17, 4 +3V3 reference.
  Cross TX/RX to a **3.3 V logic** USB-UART adapter. Power the board through
  USB or its P1/P2 feed; leave the adapter's power output disconnected.
  J15 has no DTR/RTS automatic-reset circuit; use the buttons for recovery.
- Firmware must target ESP32-C6. Preserve the expander's safe initialization:
  output register 0x01 = 0x00 before configuration register 0x03 = 0xF0.

## PCB and validation limits

The project-local module footprint comes from KiCad 10's ESP32-C6-MINI-1
land pattern, including all 53 numbered pads, nine exposed-pad solder lands
and the antenna exclusion on both copper layers. Only the off-board
silkscreen outline is clipped. U1 is at (120, 51.2) mm; its antenna overhangs
the upper PCB edge at y = 45 mm. Keep the enclosure, cables and metal clear
of the antenna too. Ground pours and four ground vias serve the module body.

USB's main run is pre-routed as paired 0.20 mm tracks with a 0.16 mm edge gap,
with short contact fanouts and crossover vias at the receptacle. This is
**not a controlled-impedance fabrication specification**: check the actual
stackup, 90 Ω differential impedance, skew and USB enumeration before release.
The USB connector's alignment holes require 0.15 mm local copper clearance;
other holes keep the 0.25 mm rule.

Espressif recommends a 3.3 V source capable of at least 500 mA. U7 is rated
1 A, but Daikin-port capacity is still unverified and may limit the complete
system. Check rail startup and Wi-Fi bursts on P1/P2 and USB. Measure LDO
heating under sustained radio traffic and in the intended enclosure; the
output-tab copper spreader does not establish a continuous-current rating.
Verify USB inrush/current negotiation and the chosen host supply. KiCad
ERC/DRC checks establish connectivity and geometry, not these measurements.

Revision 0.2 used TLV1117LV33DCYR and a GCT receptacle. Revision 0.3 uses
the LCSC selections above; C35 is now 22 µF / 25 V X7R. Revision 0.4 uses
P1/P2 or USB for controller power, with X10A retained for isolated UART
data only. The GPIO map and boot/reset procedure are unchanged.
