# Altherma controller hardware

The selected family is **D6V7**.

The schematic contains logical blocks for the controller, P1/P2 and bus power,
isolated X10A and direct HBS GPIO signaling.

Project history is in [CHANGELOG.md](../../CHANGELOG.md).

## Review files

- `review/schematic.pdf`: the current consolidated sheet.
- `review/bom.csv`: per-reference values, footprints, manufacturer MPNs and LCSC codes.
- `review/lcsc-bom.csv`: 33 grouped LCSC purchasing lines for 57 fitted references.
- [Sourcing notes](SOURCING.md) and `lcsc-parts.json`: checked stock, datasheets and substitution rationale.
- `review/netlist.xml`: exported by KiCad, independently consumed by the board builder.
- `review/drc.json` and `review/erc.json`: saved electrical/layout checks.
- `review/hardware-validation.json`: UART and power connectivity, X10A isolation,
  P1/P2 protection connectivity and a deliberately failing
  X10A (1.8 mm) clearance control.
- PCB SVG/PNG previews in `review/` show the current component placement.
- `review/footprints/`: SVG drawings of the C6 module, CA-IF42088 and RS logo footprints.
- `design.json`: input to the board placement script.

The saved PCB has 9 DRC errors, 2 warnings and 6 unrouted connections,
including the direct HBS signal paths, TP2 and existing +3V3 gaps at R16/C15.
Open findings include X10A isolation clearances, the H1 antenna/courtyard
overlap and C15's ground thermal. ERC passes. The schematic has TP1 only;
TP2 remains on the PCB and in the generator metadata, producing one extra-
footprint parity warning and a failing hardware connectivity check pending
synchronization. [review/drc.json](review/drc.json) records the current layout
and parity findings.

## Circuit

P1/P2 feeds a Schottky bridge and the CA-IF42088 active inductor.
The HBS target is 57.6 kbit/s. C1/C2 each provide 2.2 µF / 50 V X7R
AC coupling in 0805, one capacitor per bus leg. R14 = 33 kΩ sets a nominal
33 µs dynamic-termination interval. Effective capacitance and waveforms
require verification at the actual bus voltage.

A separate AP63203 buck converts VRAW directly to 3.3 V. The transceiver's internal VCC regulator
supplies its own circuit; it is not the ESP32 power source.
C6 is a general-purpose 330 µF / 35 V aluminium electrolytic reservoir on
VRAW. C9 is the local 10 µF ceramic input bypass for the buck converter.
C20 is a parallel 100 nF / 50 V X7R MLCC between C9 and U3, beside the
regulator's VIN/GND pins, for high-frequency input bypassing.
L1 is a 3.9 µH MNR4030T3R9MT shielded inductor in a 4 × 4 mm body,
matching the AP63203 recommended nominal inductance. See
[sourcing notes](SOURCING.md) for maximum resistance and current/thermal limits.

GPIO1 connects directly to U2 DIN (pin 2), GPIO6 reads U2's open-drain
DOUT (pin 1), and GPIO0 drives U2 RST (pin 3). R10 = 4.7 kΩ pulls DOUT
up to +3V3; R12 = 10 kΩ biases DIN HIGH and R11 = 20 kΩ biases RST HIGH.
All three pull-ups use the switched controller rail and share GND.
**LOW enables transmission; HIGH disables it.** Initialize GPIO0 HIGH before
enabling its output.

Chipanalog section 11.1 specifies TVS protection with series
4.7 Ω resistors and residual-current steering through the IC's internal
rail clamps.
C8 is **22 µF / 25 V in 1210** to leave effective-capacitance
margin for the VCC reservoir.

X10A is an **isolated UART data interface**. J2 pin 1 supplies the Daikin
side of **ISO6721BDR**, its decoupling and RX pull-up only. The controller
side uses 3.3 V from P1/P2. No DC/DC converter or other power-transfer
path connects X10A to the controller supply. The isolator translates between
5 V and 3.3 V and defaults high for UART idle. `X10A_GND` stays separate from
`GND`, with a 3 mm functional-isolation rule and copper exclusions.

U3 AP63203WU-7 supplies `+3V3_BUCK` directly from VRAW. Removing
JP1 disconnects controller power; U3 feedback and C11/C12 remain connected
before the jumper. C18 provides local
22 µF decoupling on the switched rail. JP1 switches controller power; the
HBS signal pins remain connected. R11 disables TX during reset while +3V3
is valid; opening JP1 does not guarantee a disabled transmitter.

Both 3.3 V rails, HBS_VRAW and HBS_VCC use 25 mil (0.635 mm) main feeds and
10 mil (0.254 mm) distribution branches or short fine-pitch escapes at U2.
The `Power` netclass supplies the main-route defaults. HBS_VRAW uses a
bottom-layer feed to C6 through paired 0.6 mm / 0.3 mm vias. The local buck
connections use traces and local copper zones. U3 pin 4 and C9/C20 ground
pads use solid plane connections; C20 sits closer to U3 than the 10 µF C9.
HBS_VCC connects U2 pin 17 to C7/C8 and R6, with a short 10 mil escape
before the 25 mil local distribution path.
The ESP32 feed uses the front layer with a short bottom-layer hop around the
reset-capacitor pads; each transition has two 1.0 mm / 0.65 mm vias and nearby
ground returns. U3's feedback senses the output before JP1 through a separate
0.2 mm trace mainly on the bottom layer, with two 0.6 mm / 0.3 mm transition
vias. Twelve ground-stitching vias surround the module's ground lands,
with local ground vias for C16/C17 and solid ground connections for C16/C17/C18.
See [Espressif's power-layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c6/pcb-layout-design.html#power-supply).

The P1/P2 connector input network uses 25 mil main feeds through J1, the
D1–D4 bridge, D5–D7 protection and C1/C2 AC coupling. AIO between R2, R13
and U2 pin 11 uses 8 mil traces. HP and HN use 25 mil feeds and 18 mil
sections through the R9 pad corridor, narrowing to 12 mil at U2; HN has
one short 10 mil bend between R9 and U2. Other U2 approaches use 10 mil
where fine-pitch pads and adjacent passives limit clearance. The `P1P2`
netclass supplies 25 mil routing defaults. U2 pin 9 connects directly
inward to its exposed ground pad. D5 is an SMBJ24A with 24 V standoff;
its 38.9 V rated clamp exceeds U2's 28 V absolute maximum. Complete surge
protection requires validation; see [sourcing limits](SOURCING.md#electrical-checks-behind-the-selections).

Firmware installation uses J3 UART with 3.3 V logic. Connect adapter GND to
pin 1, adapter RX to pin 2 (ESP TX), and adapter TX to pin 3 (ESP RX). Pin 4 is
a 3.3 V reference; leave the adapter's power output disconnected. Power the
board from P1/P2 with JP1 fitted. Hold BOOT, tap RESET, then release BOOT to
enter ROM download mode. J3 has no automatic DTR/RTS reset circuit.
The UART header shares controller/P1/P2 ground; use an isolated UART adapter
when isolation from the programming computer is required. X10A remains a
separate ground domain with 3 mm functional clearance and copper exclusions.

## Connections

| Connector | Pins | Function |
| --- | --- | --- |
| J1 | 1 P1, 2 P2 | Polarity-independent HBS data and power |
| J2 | 1 +5 V, 2 Daikin TX, 3 Daikin RX, 4 NC, 5 X10A GND | Five-pin JST EH X10A carrier connector |
| JP1 | 1 +3V3_BUCK, 2 +3V3 | Fit a shunt for P1/P2 controller power |
| J3 | 1 GND, 2 TX, 3 RX, 4 +3V3 reference | UART firmware installation; 3.3 V logic adapter |

## Test points

| Point | Connection | Purpose |
| --- | --- | --- |
| TP1 | +3V3_BUCK, before JP1 | Check the buck output independently of the controller, including with JP1 open |
| TP2 | P1P2_RX, directly from U2 DOUT | Inspect U2 DOUT and the ESP32 receive input |

J3 pin 1 provides controller/HBS GND and pin 4 provides +3V3 after JP1.

## GPIO and startup

| ESP32 GPIO | Use |
| --- | --- |
| 1 | P1/P2 transmit (module pad 13) |
| 6 | P1/P2 receive (module pad 15) |
| 0 | P1/P2 enable (module pad 12): active LOW, directly drives U2 RST (pin 3); R11 pulls up to 3.3 V; initialize HIGH |
| 18 | X10A transmit |
| 19 | X10A receive |
| 3 / 7 | Unused |
| 21 | Unused |
| 22 | Unused |
| 20 | Unused |
| 4 / 5 / 15 | Reserved strapping pins; no application loads |
| 8 / 9 | Boot pull-ups; GPIO9 has the BOOT button |
| 12 / 13 | Unused; USB pins marked unconnected |
| 16 / 17 | UART0 TX / RX firmware installation header |

P1/P2 receive pulses require HBS decoding; they are not conventional full-bit
UART symbols. Firmware protocol support for the exact unit must be confirmed.

## Checked references

- [ESP32-C6 reference and module pin map](../../docs/esp32-c6/esp32-c6-mini-1.md),
  including local copies of Espressif's module datasheet and DevKitM-1 schematic,
  and the regulator datasheet. The controller reset/boot and decoupling are
  adapted from Espressif's reference; P1/P2 supplies the controller and J3
  provides UART firmware installation.
- [LCSC sourcing notes and manufacturer PDFs](SOURCING.md): CA-IF42088,
  AP63203, ISO6721, the inductor,
  connectors, switches and passives.
- [AP63203 datasheet](../../docs/lcsc/AP63203.pdf),
  3.3 V fixed-output circuit and inductor/output-capacitor selection.
- [ISO6721 manufacturer datasheet](https://www.ti.com/lit/ds/symlink/iso6721.pdf).
- [ESPAltherma](https://github.com/raomin/ESPAltherma), five-pin X10A convention,
  and [Greg Davill's HBS project](https://gregdavill.com/posts/daikin-esp-001/),
  used as functional references; no third-party PCB files were copied into this design.
