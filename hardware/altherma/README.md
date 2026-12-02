# Altherma controller hardware

The selected family is **D6V7**.

The editable schematic has four sheets:

- controller
- P1/P2 and bus power
- isolated X10A
- HBS digital signal interface

## Review files

- `review/schematic.pdf`: all four sheets.
- `review/bom.csv`: per-reference values, footprints, manufacturer MPNs and LCSC codes.
- `review/lcsc-bom.csv`: 31 grouped LCSC purchasing lines for 64 fitted references.
- [Sourcing notes](SOURCING.md) and `lcsc-parts.json`: checked stock, datasheets and substitution rationale.
- `review/netlist.xml`: exported by KiCad, independently consumed by the board builder.
- `review/drc.json` and `review/erc.json`: saved electrical/layout checks.
- `review/hardware-validation.json`: UART and power connectivity, X10A isolation,
  P1/P2 protection connectivity and a deliberately failing
  X10A (1.8 mm) clearance control.
- PCB SVG/PNG previews in `review/` show the current component placement.
- `review/footprints/`: SVG drawings of the C6 module, CA-IF42088 and RS logo footprints.
- `design.json`: input to the board placement script.

The PCB preserves the current manual component placements and is deliberately
**unrouted, without ground pours**. DRC therefore reports unconnected items;
routing and zone fill remain necessary before fabrication. The schematic is
the source of truth for connectivity.

These checks establish file/connectivity and geometric consistency, not measured
electrical performance or compatibility with every unit in the family.

## Open power-supply issue

[HBS-001: VCC external loading with a VRAW buck](HBS-POWER-SUPPLY-ISSUE.md)
records the manufacturer guidance, the same arrangement in Greg Davill's
design, and the proposed move of the HBS-side isolators/DOUT pull-up to
`+3V3_BUCK` before the controller jumper. The proposal is **not implemented**;
transmit disable during supply transitions remains unresolved. The note uses
the current consolidated schematic's references, including U5/U6 and JP1;
some descriptions below retain the former references.

## Circuit

P1/P2 feeds a Schottky bridge and the CA-IF42088 active inductor. A separate
AP63203 buck converts VRAW directly to 3.3 V. The transceiver's internal VCC regulator
supplies its own circuit; it is not the ESP32 power source. U15/U16 CA-IS3720HS devices carry DIN, RST and DOUT, matching Greg Davill's
fitted two-isolator arrangement. U15 translates transmit and reset from 3.3 V
to transceiver VCC; U16 returns receive data at 3.3 V. R16 pulls the
transceiver's open-drain DOUT up to HBS_VCC; R10 remains on the MCU receive
side. GPIO3 directly drives U15 pin 3; R11 is a 20 kΩ pull-up to 3.3 V, matching Greg’s value.
**LOW enables transmission; HIGH disables it.** Initialize GPIO3 HIGH before
enabling its output. R11 keeps transmission disabled while GPIO3 is high
impedance during reset. Q6, R54 and R55 are removed. The HS
parts default HIGH on input-power loss, keeping DIN idle and RST disabled. R15 = 180 kΩ
sets the CA-IF42088 DTA termination interval for the 9.6 kbit/s target. Coupling capacitors are paralleled to allow for DC bias;
their effective capacitance and the 9600-bit/s receive/transmit margins need
measurement on the actual bus.

D6/D7 are on the **AC coupling nodes**, ahead of R2/R3, rather than directly
on the IC pins. Chipanalog section 11.1 specifies TVS protection with series
4.7 Ω resistors and residual-current steering through the IC's internal
rail clamps. The earlier comparison of TVS clamp voltage directly with the
pin limit omitted that current-limiting stage. The topology is retained;
C10 is increased to **22 µF / 25 V in 1210** to leave effective-capacitance
margin for the VCC reservoir. Surge waveform, residual current and VCC
overshoot still require measurement.

The two CA-IS3720HS parts have separate supply pins for their 3.3 V and HBS
VCC sides, with C15-C18 providing local bypassing. Both sides use `GND`:
the existing P1/P2 controller power path joins their returns. They therefore
do not provide complete galvanic isolation of the ESP32 or UART header from
the bus. No isolated power converter or new ground domain has been added.

X10A is an **isolated UART data interface**. J2 pin 1 supplies the Daikin
side of **ISO6721BDR**, its decoupling and RX pull-up only. The controller
side uses 3.3 V from P1/P2. No DC/DC converter or other power-transfer
path connects X10A to the controller supply. The isolator translates between
5 V and 3.3 V and defaults high for UART idle. `X10A_GND` stays separate from
`GND`, with a 3 mm functional-isolation rule and copper exclusions. This PCB
has no mains connections or external pump/sensor circuits.

U3 AP63203WU-7 supplies `+3V3_BUCK` directly from VRAW. Fit JP3 to connect
that output to `+3V3` for the ESP32-C6-MINI-1-H8 and peripherals. Removing
JP3 disconnects controller power; U3 feedback and C13/C14 remain connected
before the jumper. U7, D11, C30 and C34 are removed. C35 remains as local
22 µF decoupling on the switched rail. USB power and data circuitry have
been removed; GPIO12/13 are unconnected.

Firmware installation uses J15 UART0 with 3.3 V logic. Connect adapter GND to
pin 1, adapter RX to pin 2 (ESP TX), and adapter TX to pin 3 (ESP RX). Pin 4 is
a 3.3 V reference; leave the adapter's power output disconnected. Power the
board from P1/P2 with JP3 fitted. Hold BOOT, tap RESET, then release BOOT to
enter ROM download mode. J15 has no automatic DTR/RTS reset circuit.
The UART header shares controller/P1/P2 ground; use an isolated UART adapter
when isolation from the programming computer is required. X10A remains a
separate ground domain with 3 mm functional clearance and copper exclusions.

The board contains only the Daikin interfaces, controller power and UART
programming/debug access. The former pump relay, PWM output, external coil
supply and five DS18B20 branches are removed. GPIO20, GPIO21 and GPIO22
(module pads 26–28) are unused and marked unconnected.

## Connections

| Connector | Pins | Function |
| --- | --- | --- |
| J1 | 1 P1, 2 P2 | Polarity-independent HBS data and power |
| J2 | 1 +5 V, 2 Daikin TX, 3 Daikin RX, 4 NC, 5 X10A GND | Five-pin JST EH X10A carrier connector |
| JP3 | 1 +3V3_BUCK, 2 +3V3 | Fit a shunt for P1/P2 controller power |
| J15 | 1 GND, 2 TX, 3 RX, 4 +3V3 reference | UART0 firmware installation; 3.3 V logic adapter |

## Test points

| Point | Connection | Purpose |
| --- | --- | --- |
| TP1 | +3V3_BUCK, before JP3 | Check the buck output independently of the controller, including with JP3 open |
| TP2 | P1P2_RX, after U16 | Inspect the HBS receive pulses delivered to the ESP32 |

J15 pin 1 provides controller/HBS GND and pin 4 provides +3V3 after JP3.
The dedicated points cover the buck output and HBS receive signal; supply
and ground probe access uses J15. These exposed copper pads require no
purchased components. J15 remains the programming UART interface.

## GPIO and startup

| ESP32 GPIO | Use |
| --- | --- |
| 0 | P1/P2 transmit |
| 1 | P1/P2 receive |
| 3 | P1/P2 enable: active LOW, directly drives U15 pin 3; R11 pulls up to 3.3 V; initialize HIGH |
| 18 | X10A transmit |
| 19 | X10A receive |
| 6 / 7 | Unused |
| 21 | Unused |
| 22 | Unused |
| 20 | Unused |
| 4 / 5 / 15 | Reserved strapping pins; no application loads |
| 8 / 9 | Boot pull-ups; GPIO9 has the BOOT button |
| 12 / 13 | Unused; USB pins marked unconnected |
| 16 / 17 | UART0 TX / RX firmware installation header |

P1/P2 receive pulses require HBS decoding; they are not conventional full-bit
UART symbols. Firmware protocol support for the exact unit must be confirmed.

## Power and release checks

The CA-IF42088 active-inductor output has a 300 mA ceiling at VRAW,
minus internal current. This is not a guarantee of the Daikin bus's available
current. P1/P2 supplies the buck and controller, including during firmware
installation. X10A supplies only its own side of the UART isolator; X10A
communication requires that interface supply to be present. No external coil supply or pump-control wiring remains.

The analog threshold corner calculation assumes a measured host 3.3 V error
within ±2%; its regulator and startup/temperature behavior still require bench
validation.

## Libraries and provenance

The CA-IF42088, CA-IS3720 and ISO6721 symbols use physical pin numbering from their
manufacturer datasheets.
The C6 footprint uses the standard 53-pad land pattern with only its off-board
silkscreen clipped; the antenna keepout is preserved. The AP63203 uses
the fixed-3.3 V KiCad regulator symbol and manufacturer pin assignment.
The CA QFN, MNR inductor and SHOU HAN switch lands are checked against
manufacturer drawings; the new coupling capacitors use standard 1812 lands.
Other footprints/symbols are derived from the installed
KiCad 10 libraries, preserving their geometry and standard 3D-model references.
See the [KiCad library license](https://www.kicad.org/libraries/license/).
The ESP32-C6-MINI-1 uses the project-local
[STEP model](lib/3dmodels/ESP32-C6-MINI-1.step), downloaded unchanged from
[Espressif](https://www.espressif.com/sites/default/files/3dmodel/ESP32-C6-MINI-1.STEP).
The footprint library references it through `${KIPRJMOD}`; U1 on the PCB embeds
the same model for portability.
Its body and antenna align with the module footprint, including the antenna
overhang.

U2 and L1 also use project-local STEP models in `lib/3dmodels/`, assigned in
both the footprint library and the PCB. These are simplified package models
based on the [CA-IF42088 drawing, page 22](../../docs/lcsc/CA-IF42088.pdf)
and [MetalLions MNR6028 drawing, page 1](../../docs/lcsc/MNR6028.pdf):

- U2: 4 × 4 mm QFN-24, 0.5 mm pin pitch, 2.7 mm exposed pad and 0.8 mm maximum height.
- L1: 6 × 6 mm body, 2.8 mm maximum height, and two 1.55 × 4.9 mm bottom terminals.

The models show package envelopes and terminals; cosmetic details are
illustrative. Available KiCad 10 standard models use their footprint references.

`Altherma:RS_Logo_12mm_SilkScreen` is generated from [extra/RS.svg](../../extra/RS.svg)
as filled vector polygons. LOGO1 is placed at (170, 55) mm in the upper-right
area of the front silkscreen. Its nominal height is 12 mm; the footprint is
excluded from the BOM and placement exports.

Checked references:

- [ESP32-C6 reference and module pin map](../../docs/esp32-c6/esp32-c6-mini-1.md),
  including local copies of Espressif's module datasheet and DevKitM-1 schematic,
  and the regulator datasheet. The controller reset/boot and decoupling are
  adapted from Espressif's reference; P1/P2 supplies the controller and J15
  provides UART firmware installation.
  Old [C3 SuperMini documentation](../../docs/esp32-c3/esp32-c3-supermini-pinout.md)
  is retained only as historical reference.
- [LCSC sourcing notes and manufacturer PDFs](SOURCING.md): CA-IF42088,
  AP63203, CA-IS3720HS, ISO6721, the inductor,
  connectors, switches and passives.
- [AP63203 datasheet](../../docs/lcsc/AP63203.pdf),
  3.3 V fixed-output circuit and inductor/output-capacitor selection.
- [ISO6721 manufacturer datasheet](https://www.ti.com/lit/ds/symlink/iso6721.pdf).
- [ESPAltherma](https://github.com/raomin/ESPAltherma), five-pin X10A convention,
  and [Greg Davill's HBS project](https://gregdavill.com/posts/daikin-esp-001/),
  used as functional references; no third-party PCB files were copied into this design.
