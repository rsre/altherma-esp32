# Altherma controller hardware — revision 0.4

Open `altherma.kicad_pro` in **KiCad 10**. The editable schematic has four sheets:
controller, P1/P2 and bus power, isolated X10A, and external I/O. Symbols and
footprints resolve through the project-local `sym-lib-table` and `fp-lib-table`.
Local circuit blocks use orthogonal wires and junction dots, including the
bridge, converters, relay drivers, sensor bus and controller-to-expander I²C.
Named labels retain the existing net names and sheet-to-sheet connections.
If the previously empty project is already open, reopen it to load the generated files.

This is an **engineering draft**, not a fabrication release. The selected family
is **D6V7/D9W7**; the complete indoor-unit model/PCB revision, available port
current, relay-module model and pump electrical specification remain to be
verified. The 135 × 135 mm review outline deliberately leaves working room;
enclosure dimensions and final connector placement are not settled.

## Review files

- `review/schematic.pdf`: all four sheets.
- `review/bom.csv`: per-reference values, footprints, manufacturer MPNs and LCSC codes.
- `review/lcsc-bom.csv`: 43 grouped LCSC purchasing lines for 109 fitted references.
- [Sourcing notes](SOURCING.md) and `lcsc-parts.json`: checked stock, datasheets and substitution rationale.
- `review/netlist.xml`: exported by KiCad, independently consumed by the board builder.
- `review/drc.json` and `review/erc.json`: saved electrical/layout checks.
- PCB SVG/PNG previews in `review/` show the current routing and placement.
- `review/footprints/`: SVG drawings of the C6 module, USB connector, CA-IF42088 and RS logo footprints.
- `design.json`: input to the board placement script.

KiCad 10.0.8 validation of the routed draft reports **0 ERC violations,
0 DRC violations, 0 unconnected items and 0 schematic-parity differences**.
These checks establish file/connectivity and geometric consistency, not measured
electrical performance or compatibility with every unit in the family.

## Circuit

P1/P2 feeds a Schottky bridge and the CA-IF42088 active inductor. A separate
AP63205 buck converts VRAW to 5 V. The transceiver's internal VCC regulator
supplies its own circuit; it is not the ESP32 power source. The receive signal
is pulled up to 3.3 V. RST has a pull-up to the transceiver's own supply;
Q6 pulls it low only when firmware drives GPIO3 high. Its base pull-down keeps
transmission disabled while the MCU is unpowered or starting. R15 = 180 kΩ
sets the CA-IF42088 DTA termination interval for the 9.6 kbit/s target. Coupling capacitors are paralleled to allow for DC bias;
their effective capacitance and the 9600-bit/s receive/transmit margins need
measurement on the actual bus.

X10A is an **isolated UART data interface**. J2 pin 1 supplies the Daikin
side of **ISO6721BDR**, its decoupling and RX pull-up only. The controller
side uses 3.3 V from P1/P2 or USB. No DC/DC converter or other power-transfer
path connects X10A to the controller supply. The isolator translates between
5 V and 3.3 V and defaults high for UART idle. `X10A_GND` stays separate from
`GND`, with a 3 mm functional-isolation rule and copper exclusions. This is
not a mains isolation or mains switching board.

The AP63205's 5 V output directly supplies `+5V_SYS`; the redundant source-OR
diode D8 has been removed. JP3 enables the P1/P2 supply through D11; USB-C J14
supplies `+5V_MCU` through D10. D10/D11 prevent backfeeding USB VBUS or the
P1/P2-derived rail. JP3 may remain fitted with USB connected; remove it to
power the controller from USB independently of the P1/P2 supply. U7, an
AP2114H-3.3TRG1, supplies 3.3 V to the ESP32-C6-MINI-1-N4 and peripherals.
The C6 has native USB Serial/JTAG, 22 Ω data resistors, USBLC6-2SC6 protection,
and separate BOOT/RESET buttons. See the [C6 reference](../../docs/esp32-c6-mini-1.md).

Revision 0.4 removes U4, R22, C22, D8 and D9 from revision 0.3. Reference
numbers are retained for the remaining parts. The board outline and GPIO
assignment are unchanged.

The TCA9534 at I²C address **0x20** drives four NPN relay-input sinks. External
relay modules take power from `VRELAY_EXT`, supplied at J11, rather than
from either Daikin interface. A separate transistor provides inverted,
open-collector PWM from a native ESP32 GPIO.

Three powered DS18B20 connectors share one 1-Wire bus. Each branch has a
100 Ω series resistor, with one common 4.7 kΩ pull-up. Identify sensors by
ROM address; validate the pull-up and cable topology for the intended lengths.

## Connections

Pin numbers refer to the carrier footprint, not a cable colour convention.
Verify the mating-side numbering before making the X10A harness.

| Connector | Pins | Function |
|---|---|---|
| J1 | 1 P1, 2 P2 | Polarity-independent HBS data and power |
| J2 | 1 +5 V, 2 Daikin TX, 3 Daikin RX, 4 NC, 5 X10A GND | Five-pin JST EH X10A carrier connector |
| J3 / J4 / J5 | 1 +3.3 V, 2 DQ, 3 GND | Tank input / tank output / room DS18B20 |
| J7 / J8 / J9 / J10 | 1 VRELAY_EXT, 2 CTRL, 3 GND | Thermostat / SG1 / SG2 / spare or pump relay module |
| J11 | 1 VRELAY_EXT, 2 GND | External relay-module supply, nominal 5 V |
| J12 | 1 PWM open collector, 2 GND | Pump signal; external pull-up required |
| J13 | P4, P5, P6, P7 | Spare expander I/O; 3.3 V logic |
| JP3 | 1 +5V_SYS, 2 DAIKIN_5V_FEED | Fit a shunt for P1/P2 power; diode-isolated from USB |
| J14 | USB-C | Native USB Serial/JTAG and USB power |
| J15 | 1 GND, 2 TX, 3 RX, 4 +3V3 reference | UART0 recovery; 3.3 V logic adapter |

J7–J10 are **logic connections to separately powered relay modules**. They
are not dry contacts, coil drivers or mains terminals. Use active-low module
inputs drawing at most 20 mA per control; the onboard 10 kΩ pull-ups hold the
control lines inactive when the NPNs are off. Relay contacts, contact ratings and
the thermostat/SG terminal wiring are external to this PCB.

J12 is a sinking output: GPIO high pulls PWM low. Its provisional design
envelope is an external pull-up of at most 24 V and sink current at most 10 mA.
Confirm the pump's voltage, PWM frequency, polarity, stopped-duty convention
and signal-ground requirements before using it.

## GPIO and startup

| ESP32 GPIO | Use |
|---|---|
| 0 | P1/P2 transmit |
| 1 | P1/P2 receive |
| 3 | P1/P2 enable: high pulls CA-IF42088 RST low through Q6; low disables transmission |
| 18 | X10A transmit |
| 19 | X10A receive |
| 6 / 7 | I²C SDA / SCL |
| 21 | Pump PWM |
| 20 | DS18B20 1-Wire |
| 4 / 5 / 15 | Reserved strapping pins; no application loads |
| 8 / 9 | Boot pull-ups; GPIO9 has the BOOT button |
| 12 / 13 | Native USB D− / D+ |
| 16 / 17 | UART0 TX / RX recovery header |

The expander powers up as inputs; 100 kΩ base pull-downs keep relay sinks off.
Initialize its output register **0x01 to 0x00**, then its configuration register
**0x03 to 0xF0**, to make P0–P3 outputs without turning them on. A high output
energizes the corresponding active-low external relay module. P4–P7 remain inputs.
The expander retains outputs if only the MCU resets: software startup recovery
and the system's required fault behavior must be reviewed. This draft has no
independent relay watchdog.

P1/P2 receive pulses require HBS decoding; they are not conventional full-bit
UART symbols. Firmware protocol support for the exact unit must be confirmed.

## Power and release checks

The CA-IF42088 active-inductor output has a 300 mA ceiling at VRAW,
minus internal current. This is not a guarantee of the Daikin bus's available
current. P1/P2 supplies the buck, controller and sensors during normal
operation. X10A supplies only its own side of the UART isolator. USB can
power the controller for programming and bench use; UART communication still
requires the X10A interface supply to be present. External relay modules
retain their separate supply at J11.

Before fabrication/release, confirm:

1. Complete unit model/PCB revision and X10A cable orientation; voltage and
   available continuous/transient P1/P2 current with the original controller
   still connected, and X10A voltage/current for the isolator only.
2. Startup, Wi-Fi transmit bursts and brownout behavior on P1/P2 and USB,
   including hot-plug/source handover. Check buck ripple/loop behavior and P1/P2 signal
   integrity with the added load; scope both grounds using suitable isolation.
3. Rectified bus voltage at or below D5’s 16 V standoff; actual surge clamp
   voltage below the CA-IF42088’s 28 V limit, including temperature and overshoot.
   Effective capacitance of the selected 50 V coupling MLCCs at bus bias,
   active-inductor settings, receiver thresholds and transmit margin at 9600 bit/s.
4. C6 antenna clearance beyond the upper PCB edge, enclosure/cable clearance,
   module soldering and exposed-pad assembly. Verify USB enumeration, actual
   stackup/90 Ω differential impedance, current draw and inrush. Check the
   LDO's temperature and voltage margin on each supply. The module requires
   3.3 V; it is not a 5 V SuperMini carrier.
5. Exact relay and pump specifications, external contact wiring, fault states,
   sensor cable performance, connector parts and enclosure constraints. Check
   the USB shell stakes and locating pegs on the intended 1.6 mm PCB stackup.
6. Buck hot-loop/feedback layout, final trace widths and ground returns, EMC,
   and manufacturer review of the QFN exposed-pad paste and via treatment.
   The draft uses four 0.3 mm exposed-pad ground vias; specify suitable filling
   or assembly treatment to avoid solder loss.

No Gerbers or manufacturing release are generated while these items are open.

## Libraries and provenance

The CA-IF42088 symbol is a project definition.
The C6 footprint uses the standard 53-pad land pattern with only its off-board
silkscreen clipped; the antenna keepout is preserved. The AP2114H symbol
uses the pin-compatible LD1117 drawing, with its own manufacturer datasheet.
The CA QFN, MNR inductor and SHOU HAN switch/USB lands are checked against
manufacturer drawings; the new coupling capacitors use standard 1812 lands.
Other footprints/symbols are derived from the installed
KiCad 10 libraries, preserving their geometry and standard 3D-model references.
See the [KiCad library license](https://www.kicad.org/libraries/license/).
KiCad 10's standard 3D models are optional and are not vendored here. The
installed model set lacks the C6 module model, so the PNG preview shows its
land pattern; the footprint's standard model reference remains assigned.

`Altherma:RS_Logo_12mm_SilkScreen` is generated from [extra/RS.svg](../../extra/RS.svg)
as filled vector polygons. LOGO1 is placed at (170, 55) mm in the upper-right
area of the front silkscreen. Its nominal height is 12 mm; the footprint is
excluded from the BOM and placement exports. The normal design and board
generators include it. To regenerate just the logo and update its footprint on
the existing routed PCB, run this with KiCad's Python:

```sh
python3 hardware/tools/logo_footprint.py --place
```

Checked references:

- [ESP32-C6 reference and module pin map](../../docs/esp32-c6-mini-1.md),
  including local copies of Espressif's module datasheet and DevKitM-1 schematic,
  and the regulator datasheet. The controller reset/boot, decoupling and native
  USB circuit are adapted from Espressif's reference, with P1/P2/USB diode power OR.
  Old [C3 SuperMini documentation](../../docs/esp32-c3/esp32-c3-supermini-pinout.md)
  is retained only as historical reference.
- [LCSC sourcing notes and manufacturer PDFs](SOURCING.md): CA-IF42088,
  AP2114H, the inductor, connectors, switches and passives.
- [AP63205 datasheet](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf),
  5 V fixed-output reference circuit.
- [ISO6721](https://www.ti.com/lit/ds/symlink/iso6721.pdf) and
  [TCA9534](https://www.ti.com/lit/ds/symlink/tca9534.pdf) manufacturer datasheets.
- [ESPAltherma](https://github.com/raomin/ESPAltherma), five-pin X10A convention,
  and [Greg Davill's HBS project](https://gregdavill.com/posts/daikin-esp-001/),
  used as functional references; no third-party PCB files were copied into this design.

## Regeneration

The KiCad files are ordinary editable sources. **Do not regenerate over manual
edits:** both build scripts replace their corresponding deliverables.

```sh
python3 hardware/tools/build_design.py --controller-only
# Use a Python interpreter with KiCad's pcbnew module available:
python3 hardware/tools/build_board.py
```

`--controller-only` preserves the edited P1/P2, X10A and I/O sheets. Omitting
it regenerates all four sheets from the recipes and discards manual layouts.
`c6_controller.py` defines the controller; `c6_routing.py` pre-routes USB and
the main regulator connections before general routing.

`KICAD_SHARE` can override the installed symbol/footprint root; `KICAD_CLI`
can select the CLI executable. On this Mac, KiCad Python is at
`/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3`.

`build_board.py` exports `review/altherma.dsn`. Route that file in KiCad or a
local Specctra-compatible router, preserving the isolation rule areas and
custom clearance rule. Import a router session and add ground pours with:

```sh
python3 hardware/tools/finish_board.py --session /path/to/result.ses
kicad-cli sch erc hardware/altherma/altherma.kicad_sch
kicad-cli pcb drc hardware/altherma/altherma.kicad_pcb \
  --refill-zones --save-board --schematic-parity
```

Review all regenerated geometry and repeat the electrical/layout checks.
