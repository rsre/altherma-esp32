# Altherma controller hardware — revision 0.6

Open `altherma.kicad_pro` in **KiCad 10**. The editable schematic has five sheets:
controller, P1/P2 and bus power, isolated X10A, external I/O and isolated USB. Symbols and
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

- `review/schematic.pdf`: all five sheets.
- `review/bom.csv`: per-reference values, footprints, manufacturer MPNs and LCSC codes.
- `review/lcsc-bom.csv`: 53 grouped LCSC purchasing lines for 145 fitted references.
- [Sourcing notes](SOURCING.md) and `lcsc-parts.json`: checked stock, datasheets and substitution rationale.
- `review/netlist.xml`: exported by KiCad, independently consumed by the board builder.
- `review/drc.json` and `review/erc.json`: saved electrical/layout checks.
- `review/usb-validation.json`: actual isolation connectivity, CC-threshold
  corners, startup interlock bounds, P1/P2 protection connectivity and a deliberately failing 1.8 mm clearance control.
- PCB SVG/PNG previews in `review/` show the current routing and placement.
- `review/footprints/`: SVG drawings of the C6 module, USB connector, CA-IF42088, USB isolation/power packages and RS logo footprints.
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

D6/D7 are on the **AC coupling nodes**, ahead of R2/R3, rather than directly
on the IC pins. Chipanalog section 11.1 specifies TVS protection with series
4.7 Ω resistors and residual-current steering through the IC's internal
rail clamps. The earlier comparison of TVS clamp voltage directly with the
pin limit omitted that current-limiting stage. The topology is retained;
C10 is increased to **22 µF / 25 V in 1210** to leave effective-capacitance
margin for the VCC reservoir. Surge waveform, residual current and VCC
overshoot still require measurement.

X10A is an **isolated UART data interface**. J2 pin 1 supplies the Daikin
side of **ISO6721BDR**, its decoupling and RX pull-up only. The controller
side uses 3.3 V from P1/P2 or USB. No DC/DC converter or other power-transfer
path connects X10A to the controller supply. The isolator translates between
5 V and 3.3 V and defaults high for UART idle. `X10A_GND` stays separate from
`GND`, with a 3 mm functional-isolation rule and copper exclusions. This is
not a mains isolation or mains switching board.

The AP63205's 5 V output directly supplies `+5V_SYS`. JP3 enables the P1/P2
supply through D11. USB supplies `+5V_MCU` through the **isolated** U4 converter
and D10. D10/D11 prevent backfeeding either supply. JP3 may remain fitted with
USB connected; remove it for USB bench power independent of the P1/P2 feed.
U7 AP2114H-3.3TRG1 supplies 3.3 V to the ESP32-C6-MINI-1-N4 and peripherals.
The GPIO map, native Serial/JTAG and BOOT/RESET procedure remain unchanged.
U1 moves to (129, 51.2) mm to preserve its antenna exclusion beside the USB port.

USB data crosses **U9 ADuM3160BRWZ-RL**, configured for 12 Mbit/s full speed.
Each of its four data pins has a 24 Ω series resistor; the C6 retains its
22 Ω resistors. USB connector ground/shield, CC resistors, U8 ESD protection,
U10/U11/U12 and the input side of U4 use `USB_H_GND`. They are separate from
controller `GND` and `X10A_GND`. U4 and U9 are the only USB barrier-crossing
components. Board rules and copper exclusions maintain **3 mm functional
clearance**, with explicit millimetre units and unused connector pins assigned
to the computer domain. This does not certify a mains isolation rating.

U4 WRB0505S-3WR2 supplies regulated 5 V / 600 mA. R79 = 150 Ω / 0.25 W provides
its minimum load (about 33 mA / 0.17 W), including when P1/P2 power holds D10 off.
USB-only operation budgets **550 mA total on 3.3 V**, including sensors and the
isolator. Converter input voltage must stay at least 4.5 V; require **4.75 V
at the loaded USB connector** to leave power-switch/trace-drop margin.

U10 LM393LV continuously compares both CC voltages with a nominal **0.66 V**
reference from U11's host-side 3.3 V supply. Either CC exceeding the threshold
pulls `USB_H_CC_OK_N` low. U14 passes that signal to U12 TPS2552 only after the startup
interlock releases. U12's 22.1 kΩ ILIM resistor sets
approximately **1.17 A** input current limiting and controlled startup. The
USB power nets use a 0.65 mm routing class, with local pad neck-downs. The
startup interlock uses U13 TPS3808G09 and U14 SN74LVC1G126. R77 pulls the
switch enable high while U14 is disabled. R73 now pulls the comparator output
to host 3.3 V. No MCU firmware is needed for qualification.
C40/C41 are 4.7 µF / 25 V parts to retain capacitance margin for U11.
This is a 5 V sink with passive Rd resistors; it does not request a PD voltage.

U13 senses VBUS through R85 + R87 (20 kΩ each) and R86 (10 kΩ),
with a 4.20 V nominal threshold. CT is left open for a 12–28 ms release delay. U14 has active-high output enable and a ground
pull-down. Its output stays high impedance before release, leaving R77 to
disable U12. R78 = 1 kΩ and C49 = 1 µF slow U13's supply rise; R75 pulls READY
to that filtered supply, with R76 + R84 pulling it down. This holds READY low
during early power-up, including before the supervisor can assert RESET.
The analytical check bounds reference settling at 3.65 ms, supply rise at
≥107 µs/V (15 µs/V required), early READY below 0.8 V and released READY above
2.0 V. These bounds use the documented rail, capacitor and leakage assumptions.
The bounded VBUS thresholds are ≥3.963 V falling and ≤4.556 V rising,
including tolerance, hysteresis and sense loading. This leaves the host LDO
regulated before the 12 ms interval begins, even on a slow input ramp.
Verify power-up, brownout and source-current changes on hardware.

- **Type-C source advertising 1.5 A or 3 A:** isolated USB power and data.
- **USB-A/default-current source:** isolated USB data while P1/P2 powers the board;
  the isolated converter stays off. A USB-C connector alone does not imply 1.5 A.
- **USB without P1/P2:** powers/programs the controller on a qualified source;
  the P1/P2 transceiver remains unpowered and bus communication is unavailable.

The ESP32, sensors, relay controls and J15 recovery header remain P1/P2-referenced.
An ordinary USB-UART adapter at J15, grounded test equipment or other external
wiring can bypass the isolation provided at J14. Use J14 for isolated programming.
See the [C6 reference](../../docs/esp32-c6-mini-1.md).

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
| J14 | USB-C | Isolated full-speed Serial/JTAG; isolated power with Type-C ≥1.5 A source |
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
operation. X10A supplies only its own side of the UART isolator. Qualified Type-C USB can
power the controller for programming and bench use; UART communication still
requires the X10A interface supply to be present. External relay modules
retain their separate supply at J11.

Before fabrication/release, confirm:

1. Complete unit model/PCB revision and X10A cable orientation; voltage and
   available continuous/transient P1/P2 current with the original controller
   still connected, and X10A voltage/current for the isolator only.
2. Startup, Wi-Fi transmit bursts and brownout behavior on P1/P2 and USB,
   including hot-plug/source handover, converter startup and removal of the
   CC current advertisement. Verify default-current ports leave U4 disabled,
   including startup, when U13/U14 must block enable until the C48 reference
   has settled. Check that the interlock reasserts below the supervisor threshold. Check buck ripple/loop behavior and P1/P2 signal
   integrity with the added load; scope both grounds using suitable isolation.
3. Rectified bus voltage at or below D5’s 16 V standoff; actual surge clamp
   voltage below the CA-IF42088’s 28 V limit, including temperature and overshoot.
   Verify D6/D7, R2/R3 and the internal clamps as a complete protection path,
   including residual current and VCC overshoot. Confirm C10 retains at least
   10 µF effective capacitance at operating bias.
   Effective capacitance of the selected 50 V coupling MLCCs at bus bias,
   active-inductor settings, receiver thresholds and transmit margin at 9600 bit/s.
4. C6 antenna clearance beyond the upper PCB edge, enclosure/cable clearance,
   module soldering and exposed-pad assembly. Verify USB enumeration through U9, actual
   stackup/90 Ω differential impedance, current draw and inrush. Check the
   0.66 V CC threshold across source tolerances and temperature, loaded VBUS
   ≥4.75 V and converter output ≥4.5 V at the maximum intended load. Check the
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

The CA-IF42088, ADuM3160, LM393LV, TPS2552, TPS3808, LVC1G126 and WRB symbols are project
definitions with physical pin numbering from manufacturer datasheets. The
WRB footprint follows its manufacturer drawing; SOIC16W and SOT23-5 use
standard KiCad lands.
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
land pattern; the footprint's standard model reference remains assigned. The
project-local WRB footprint has no 3D model; its body outline and dimensions
are present on the fabrication/courtyard layers.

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
  AP2114H, ADuM3160, WRB0505S-3WR2, LM393LV, AP2112, TPS2552,
  TPS3808, SN74LVC1G126, the inductor,
  connectors, switches and passives.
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

`--controller-only` rebuilds the controller and USB sheets while preserving
the edited P1/P2, X10A and I/O sheets. Omitting
it regenerates all five sheets from the recipes and discards manual layouts.
`c6_controller.py` defines the controller; `usb_isolation.py` defines USB; `c6_routing.py` pre-routes USB and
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

USB validation can be repeated after exporting the KiCad XML netlist. The
negative control uses a temporary board and leaves the design unchanged. It also
checks USB pair separation, the startup interlock, and the P1/P2 protection path:

```sh
# Use KiCad's Python for the temporary-board DRC control:
python3 hardware/tools/check_usb_isolation.py --negative-control
```

The clearance values in `altherma.kicad_dru` include explicit `mm` units.
Do not remove those units: the negative control must report a 3 mm minimum
against its intentionally inserted 1.8 mm gap. The analog threshold corner
calculation assumes a measured host 3.3 V error within ±2%; its regulator
and startup/temperature behavior still require bench validation.
