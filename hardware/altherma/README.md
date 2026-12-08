# Altherma controller hardware

The selected family is **D6V7**.

The schematic contains logical blocks for the controller, P1/P2 and bus power,
isolated X10A and direct HBS GPIO signaling.

Project history is in [CHANGELOG.md](../../CHANGELOG.md).

## Review files

- `review/schematic.pdf`: the current consolidated sheet.
- `review/bom.csv`: per-reference values, footprints, manufacturer MPNs and LCSC codes.
- `review/lcsc-bom.csv`: 34 grouped LCSC purchasing lines for 56 purchased references; JP1 is a PCB solder bridge.
- [Sourcing notes](SOURCING.md) and `lcsc-parts.json`: checked stock, datasheets and substitution rationale.
- `review/netlist.xml`: exported by KiCad, independently consumed by the board builder.
- `review/drc.json` and `review/erc.json`: saved electrical/layout checks.
- [Regulator validation](review/regulator-validation.json): source hashes,
  pinout/footprint checks, generator checks and current unrouted status.
- `review/hardware-validation.json`: UART and power connectivity, X10A isolation,
  P1/P2 protection connectivity and a deliberately failing
  X10A (1.0 mm) clearance control.
- PCB top/bottom SVG previews in `review/` show the current component placement.
  R20/R21 and L1 use the front layer. The C1/C2 area requires layout work;
  use the current DRC report for clearance and unrouted findings.
- [JLCPCB fabrication package](fabrication/jlcpcb/271c750/README.md): a
  source-hashed export for its recorded commit. Its sources do not match the
  current 9600 bit/s design; do not manufacture this design from that package.
- `review/footprints/`: SVG drawings of the C6 module, CA-IF42088 and RS logo footprints. The RS logo uses a 6 mm nominal height.
- `design.json`: input to the board placement script.

Review reports are validation snapshots. The current schematic and PCB checks
are in `review/erc.json`, `review/drc.json` and `review/hardware-validation.json`.
ERC reports zero errors and 54 warnings. Schematic parity reports zero errors
and 50 footprint-filter warnings. Saved-board DRC reports 45 errors and
18 warnings, plus two unrouted C2 connections. The 1812 coupling-capacitor
footprint placement requires clearance and connectivity work before fabrication;
see the detailed report for the affected parts and copper. Connectivity and the
X10A isolation negative control pass separately. Bench validation remains outstanding.
H1–H4 are board-only mechanical holes, excluded from the BOM and placement
files. The custom antenna clearance requires RF validation;
see the [module layout notes](../../docs/esp32-c6/esp32-c6-mini-1.md#pcb-and-validation-limits).
[Layout and validation details](review/hbs-9600-validation.json) record source
hashes, preserved geometry and the outstanding layout findings.

## Circuit

P1/P2 feeds a Schottky bridge and the CA-IF42088 active inductor.
The HBS target is 9.6 kbit/s (9600 bit/s), matching the firmware. C1/C2
each provide 22 µF / 50 V X7R AC coupling in 1812, one capacitor per bus
leg. C3/C4 are 470 nF / 50 V X7R active-inductor control capacitors.
R14 = 180 kΩ sets a nominal 180 µs dynamic-termination interval; R9 = 82 Ω
provides dynamic termination. R13 = 240 Ω is provisional static termination
and requires a combined-loading check with the installed Daikin controllers.
The capacitor and static-termination choices follow MAX22088 evaluation-guide
9.6 kbit/s guidance and require CA-IF42088/Daikin bench validation.
Check effective coupling capacitance, pulse droop, threshold margins,
VRAW/3.3 V startup and Wi-Fi load transients; see [sourcing limits](SOURCING.md).
The larger C1/C2 footprints require local layout work before fabrication.

A separate LMR51420YDDCR buck converts VRAW directly to 3.3 V. The transceiver's internal VCC regulator
supplies its own circuit; it is not the ESP32 power source.
C6 is a general-purpose 330 µF / 35 V aluminium electrolytic reservoir on
VRAW. C9 is the local 10 µF ceramic input bypass for the buck converter.
C18 is a parallel 100 nF / 50 V X7R MLCC between C9 and U3, beside the
regulator's VIN/GND pins, for high-frequency input bypassing.
L1 is a YOUCHI HCTC-4030-3R3-M 3.3 µH molded inductor with a
4 × 4 mm nominal body and 3 mm maximum height. R20 = 100 kΩ and R21 = 22.1 kΩ, both 1% 0603, set nominal
3.315 V through U3's 0.6 V feedback reference. See
[sourcing notes](SOURCING.md) for ratings, source drawings and validation limits.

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
`GND`, with a 1.5 mm functional-isolation rule and copper exclusions.

U3 LMR51420YDDCR supplies `+3V3_BUCK` directly from VRAW. JP1 is a normally
closed copper solder bridge. Cutting it disconnects controller power; U3 feedback and C11 remain connected
before the jumper. C15 (100 nF) and C16 (22 µF) provide external module
decoupling on the controller rail, matching the
[MINI-1 datasheet, §9, Figure 9-1, page 40](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf#page=40). JP1 switches controller power; the
HBS signal pins remain connected. R11 disables TX during reset while +3V3
is valid; opening JP1 does not guarantee a disabled transmitter.

Both 3.3 V rails, HBS_VRAW and HBS_VCC use 25 mil (0.635 mm) main feeds and
10 mil (0.254 mm) distribution branches or short fine-pitch escapes at U2.
The `Power` netclass supplies the main-route defaults. HBS_VRAW uses a
bottom-layer feed to C6 through paired 0.6 mm / 0.3 mm vias. The local buck
connections are routed. U3 pin 1 requires a broad local GND return to C9/C18;
VIN is pin 3 and EN is pin 5. L1 and R20/R21 use front-layer placements.
HBS_VCC connects U2 pin 17 to C7/C8 and R6, with a short 10 mil escape
before the 25 mil local distribution path.
The ESP32 feed uses the front layer with a short bottom-layer hop around the
reset-capacitor pads; each transition has two 1.0 mm / 0.65 mm vias and nearby
ground returns. U3's feedback divider must sense C11 before JP1 through a separate
quiet connection, with R21 returning to local GND. Ground-stitching vias surround the module's ground lands,
with a nearby ground via for C15 and solid ground connections for C15/C16.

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

J3 is a 2×2, 2.54 mm male UART header for firmware installation with 3.3 V
logic. Connect adapter GND to
pin 1, adapter RX to pin 2 (ESP TX), and adapter TX to pin 3 (ESP RX). Pin 4 is
a 3.3 V reference; leave the adapter's power output disconnected. Power the
board from P1/P2 with JP1 closed. Hold BOOT, tap RESET, then release BOOT to
enter ROM download mode. J3 has no automatic DTR/RTS reset circuit.
The UART header shares controller/P1/P2 ground; use an isolated UART adapter
when isolation from the programming computer is required. X10A remains a
separate ground domain with 1.5 mm functional clearance and copper exclusions.

## Connections

| Connector | Pins | Function |
| --- | --- | --- |
| J1 | 1 P1, 2 P2 | Polarity-independent HBS data and power |
| J2 | 1 +5 V, 2 Daikin TX, 3 Daikin RX, 4 NC, 5 X10A GND | Five-pin JST EH X10A carrier connector |
| JP1 | 1 +3V3_BUCK, 2 +3V3 | Normally closed copper bridge; cut to disconnect power, solder to reconnect |
| J3 | 1 GND, 2 TX, 3 RX, 4 +3V3 reference | 2×2, 2.54 mm male UART header; 3.3 V logic adapter |

## Probe access

Orient the connector so the square pin-1 pad is at the upper left:

```text
1 GND     2 ESP TX
3 ESP RX  4 +3V3 reference
```

J3 pin 1 provides controller/HBS GND and pin 4 provides +3V3 after JP1.
Probe +3V3_BUCK at C11 or JP1 pad 1; probe P1P2_RX at R10 pad 2.
There are no dedicated test-point pads.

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
  LMR51420, ISO6721, the inductor,
  connectors, switches and passives.
- [LMR51420 datasheet](../../docs/lcsc/LMR51420.pdf),
  3.3 V fixed-output circuit and inductor/output-capacitor selection.
- [ISO6721 manufacturer datasheet](https://www.ti.com/lit/ds/symlink/iso6721.pdf).
- [ESPAltherma](https://github.com/raomin/ESPAltherma), five-pin X10A convention,
  and [Greg Davill's HBS project](https://gregdavill.com/posts/daikin-esp-001/),
  used as functional references; no third-party PCB files were copied into this design.
