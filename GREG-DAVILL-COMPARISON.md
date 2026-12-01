# Comparison with Greg Davill's Daikin design

This compares our Altherma controller with Greg Davill's
[HomeBus breakout r1.0](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/hb-bob-r1p0.pdf)
and [ESP32 controller r1p1](https://github.com/gregdavill/daikin-esp/blob/main/pcb/esp-daikin/esp-daikin-r1p1-sch.pdf).
Our current circuit is recorded in the [schematic](hardware/altherma/review/schematic.pdf),
[design data](hardware/altherma/design.json) and
[sourcing manifest](hardware/altherma/lcsc-parts.json).

The tables describe the fitted designs. The analysis distinguishes existing
choices from possible further changes; proposals below have not been applied.

## System differences

| Area | Greg's design | Our design |
| --- | --- | --- |
| Controller | ESP32-C3-MINI-1 | ESP32-C6-MINI-1-H8, with a different GPIO assignment |
| Board arrangement | Separate HBS breakout and ESP32 controller | One board containing the controller, HBS, X10A and pump/sensor interfaces |
| HBS transceiver | MAX22088 | Chipanalog CA-IF42088 |
| Isolation location | Two fitted CA-IS3720HS devices on transmit, receive and reset signals | Same two fitted CA-IS3720HS devices; additional X10A isolation |
| Controller supply | AOZ1280 buck converts VRAW directly to 3.3 V | AP63203 converts VRAW directly to 3.3 V |
| Supply connection | Controller powered through its VRAW header | P1/P2 supply through the 3.3 V buck; JP3 disconnects controller power |
| X10A | No interface | Isolated UART using ISO6721, including 5 V/3.3 V translation |
| Temperature sensors | No dedicated connections | Five powered DS18B20 connectors sharing one 1-Wire bus |
| Pump control | No dedicated outputs | Onboard high-inrush pump mains relay and one open-collector PWM output |
| Indicators | Power and communication LEDs, with buffered activity indication | Those LEDs and their buffer are omitted |
| Programming | UART test points and boot test point | UART0 header J15, BOOT and RESET buttons |

Both designs fit the two HBS signal isolators. Greg's
[assembly BOM](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/BOM-hb-bob-r1p0.csv)
lists C428882, the same CA-IS3720HS selection used here. With the controller
powered through the breakout's VRAW/GND connection, tracing Greg's schematics
shows a shared controller/HBS return. Our controller and UART0 header also
share HBS ground. The fitted signal isolators therefore do not establish
whole-board galvanic isolation in this power configuration. Our X10A interface
has a separate ground domain.

Both designs leave native USB unconnected. Transmit enable also matches:
GPIO drives the isolator directly, with a **20 kΩ input pull-up**; LOW enables
transmission. Q6, R54 and R55 are absent from our current design.

## P1/P2 circuit differences

| Circuit | Greg's design | Our design |
| --- | --- | --- |
| Rectifier | Two BAT54S dual Schottky packages | Four individual SS14 diodes |
| Main TVS | 24 V bidirectional TVS across the incoming bus | D5, SMBJ16A unidirectional TVS across the rectified supply |
| AC coupling | One 10 µF capacitor per bus leg | Two parallel 22 µF capacitors per leg: 44 µF nominal |
| Signal protection | BSD9C051V bidirectional TVSs on the IC side of the 4.7 Ω resistors; schematic labels say 5.6 V | D6/D7, SMAJ5.0A unidirectional TVSs on the coupling side of those resistors |
| VRAW reservoir | 220 µF | C8, 330 µF / 35 V |
| Transceiver VCC reservoir | 10 µF plus 1 µF | C10/C9, 22 µF plus 1 µF |
| DTA configuration | No dedicated DTA resistor shown | R15, 180 kΩ, configures the CA-IF42088 termination interval |

## Per-item analysis

### 1. Controller module

The C6 is our controller selection; HBS communication itself does not require
it. The module change requires its own pin mapping, boot straps, footprint and
antenna layout. Our H8 variant has 8 MB flash, which firmware must configure
correctly. Greg's C3 firmware cannot simply be built with unchanged GPIO
assignments. See the [C6 reference and pin map](docs/esp32-c6/esp32-c6-mini-1.md).

### 2. Board arrangement

Combining the interfaces removes the inter-board HBS/controller cables and
connectors. It also puts more functions and their routing on one PCB. This is
an integration choice: Greg's modular boards are sufficient for his HBS-only
application. Our PCB layout and antenna/isolation exclusions need their own
review; copying the circuit does not transfer his layout validation.

### 3. HBS transceiver

CA-IF42088 is our sourced alternative to MAX22088. A material pin difference
is **pad 24: DTA on CA-IF42088, NC on MAX22088**. Our R15 configures that pin.
Both parts specify **28 V absolute maximum on HP/VRAW**, so a lower voltage
tolerance of the CA part is not the reason for our different TVS selection.
Manufacturer sources: [CA-IF42088](docs/lcsc/CA-IF42088.pdf),
[MAX22088](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088.pdf).

### 4. HBS signal isolators and grounds

The two CA-IS3720HS devices now match Greg's fitted arrangement. U15 carries
DIN and RST toward the transceiver; U16 returns DOUT. Their separate supply
pins also provide the required logic-level translation. The HIGH-default
variant preserves DIN idle and disables transmission if the input-side supply
is lost. [Isolator datasheet](docs/lcsc/CA-IS3720.pdf).

Their presence does not remove the shared power-return connection described
above. Full controller-to-HBS isolation would require a different power and
ground architecture; adding more signal isolators alone would not achieve it.

### 5. Buck converter

AP63203 was selected as the fixed-3.3 V sibling of our former AP63205 5 V
buck, preserving the footprint and most power-stage layout when the LDO was
removed. Both current designs now convert VRAW directly to 3.3 V.

| Characteristic | AOZ1280CI | AP63203WU-7 |
| --- | --- | --- |
| Rectification | External Schottky diode | Integrated synchronous MOSFET |
| Output setting | External feedback divider | Fixed 3.3 V |
| Operating input range | 3–26 V | 3.8–32 V |
| Rated output current | 1.2 A | 2 A |
| Typical quiescent current | 1 mA | 22 µA |
| Switching frequency | 1.5 MHz | 1.1 MHz |

The AP63203 reduces external component count and idle consumption. These
ratings do not imply that our Daikin bus can supply 2 A, or that whole-board
power consumption improves in the same ratio as quiescent current. Switching
losses, load, input voltage and the upstream power budget still matter.
Sources: [AOZ1280CI datasheet](https://www.aosmd.com/sites/default/files/res/datasheets/AOZ1280CI.pdf),
[AP63203 family datasheet](docs/lcsc/AP63203.pdf).

The AP63203 choice was made for circuit continuity and simplicity. Our dated
manifest records zero immediate LCSC stock at its check timestamp; this is
not a statement of live availability. See [sourcing notes](hardware/altherma/SOURCING.md).

### 6. Supply connection and disconnect

JP3 connects +3V3_BUCK to the controller's +3V3 rail. Feedback and C13/C14
remain before the jumper, allowing the buck to regulate with JP3 open. It is
a controller power disconnect, not a power-source selector. X10A and the UART
adapter are not alternate controller supplies. This replaces the separate
VRAW interconnection used by Greg's two-board arrangement.

### 7. X10A interface

X10A is an added function for our Altherma application. ISO6721 translates
between the interface's 5 V side and the controller's 3.3 V side. X10A powers
only its own side of the isolator; it does not power the ESP32. Its return
stays separate from controller/HBS GND, with a 3 mm functional-clearance rule.
See the [interface and connector description](hardware/altherma/README.md).

### 8. Temperature sensors

Our five connectors support powered, three-wire DS18B20 probes on one shared
1-Wire bus. They add connectors, branch resistors and supply load absent from
Greg's design. Firmware identifies probes by ROM address. Cable topology,
length and pull-up strength need validation for the installation; five
connectors do not establish unrestricted cable length or independent buses.

### 9. Pump control

Our board adds K1, an Omron G5RL-1A-E-HR-DC5 normally-open high-inrush
relay, to switch the WITA Delta MIDI 40 pump's 230 V live conductor. GPIO22
drives Q4 (AO3400A) through a 100 Ω gate resistor, with a 100 kΩ pull-down
and SS14 flyback diode. The 5 V / 80 mA coil uses the external J11 supply;
it adds no coil load to Greg's P1/P2 power topology. J10 is now a 7.62 mm
mains screw terminal, with an 8 mm mains-to-low-voltage copper rule and
segregated ground pours. Neutral, PE, fuse and service disconnect are external.

These are additional Altherma application functions; Greg has no pump output.
The PWM output remains a separate open-collector signal requiring an external
pull-up. WITA requires at least one minute OFF before restarting. Actual pump
inrush, contact endurance and external fuse coordination need bench testing;
the relay's 16 A resistive rating does not rate this PCB for 16 A. The former
port expander remains removed. See [pump relay design and limitations](hardware/altherma/PUMP-RELAY.md).

### 10. Indicators

Greg's LEDs and activity buffer aid debugging. Omitting them reduces component
count and continuous indicator load, but removes immediate visual power and
traffic indication. They are not required for protocol operation; our UART
header and test points provide electrical access for diagnosis.

### 11. Programming

Both designs use UART access rather than connected native USB. J15 and the
BOOT/RESET buttons provide a convenient installation interface on our board.
Use 3.3 V logic, cross TX/RX, and power the board through P1/P2 with JP3 fitted;
J15's 3.3 V pin is a reference. There is no automatic DTR/RTS reset circuit.
The programming ground shares HBS ground, so this header does not isolate a
connected computer. J15 also provides GND and controller +3V3 probe access,
so separate ground/controller-supply pads are omitted. TP1 provides access
to the buck output before JP3; TP2 exposes HBS receive after U16. See the [programming procedure](docs/esp32-c6/esp32-c6-mini-1.md).

### 12. Rectifier

Both implementations are four-junction Schottky bridges. Two BAT54S packages
each contain two diodes; our four SS14 packages each contain one. In either
case, load current crosses two junctions. Halving package count does not
halve the bridge voltage drop.

Greg's selected BAT54S is rated 30 V / 200 mA per diode; our selected SS14 is
rated 40 V / 1 A. The SS14 arrangement trades considerably more board area
for current and surge margin. Its current rating does not increase available
P1/P2 power. Actual losses must be compared at the same current and temperature,
not using forward-voltage limits specified at different test currents.
Sources: [selected BAT54S](https://www.lcsc.com/product-detail/C916425.html),
[selected SS14](https://www.lcsc.com/product-detail/C2480.html).

A two-package bridge remains a possible size reduction, subject to checking
startup/inrush and operating current against package and diode limits. It has
not been substituted in our design.

### 13. Main bus TVS

Our D5 is after the bridge, across BUS_POS/BUS_NEG, so its unidirectional
polarity suits the fixed supply polarity. Greg's bidirectional device is
across the incoming pair, preserving polarity-independent wiring there.
Putting a unidirectional TVS directly across that pair could forward-bias it
when the connection is reversed.

SMBJ16A has **16 V standoff** and a **26 V maximum tabulated clamp at its rated
10/1000 µs pulse current**. It does not clamp at 16 V. Our selection is a
conservative external clamp choice, conditional on normal rectified bus
voltage staying at or below 16 V. Both transceivers have a 28 V HP/VRAW
absolute maximum; the difference is not forced by different chip voltage
limits. See the [MDD TVS datasheet](docs/lcsc/SMBJ-MDD.pdf) and the transceiver
sources in item 3.

R1 and the internal protection also participate in surge handling. A TVS part
number alone does not establish pin protection: pulse current, temperature,
layout overshoot and the normal bus voltage must fit the complete circuit.
Neither Greg's 24 V label nor our 16 V label is the actual surge clamp voltage.

### 14. Signal TVSs: part, position and polarity

Greg's schematic labels these devices 5.6 V, but his assembly BOM selects
**BSD9C051V**, listed as a **5 V standoff bidirectional TVS**. Our SMAJ5.0A
is also a 5 V standoff device, with unidirectional behavior and a much larger
package. Treating this as simply a 5.6 V versus 5 V threshold difference would
be misleading. [Greg's fitted signal TVS](https://www.lcsc.com/product-detail/C151980.html),
[our fitted signal TVS](https://www.lcsc.com/product-detail/C113952.html).

Our TVSs precede the 4.7 Ω resistors. Chipanalog section 11.1 describes external
TVSs, series current limiting and internal clamps that steer residual current
to VCC/GND. C10 helps absorb current entering VCC. Greg places his signal
clamps on the IC side of those resistors. These complete protection paths
need comparison; larger TVSs alone do not prove better protection.
[CA-IF42088 application information](docs/lcsc/CA-IF42088.pdf).

Both TVS polarities protect against transients of either sign. A unidirectional
TVS forward-conducts for a negative excursion, giving a much tighter negative
clamp than its positive avalanche clamp. A bidirectional TVS allows swings
of both signs up to its avalanche thresholds. A normal below-ground signal
must not be clipped by a unidirectional device.
[TI explanation](https://www.ti.com/lit/an/slvae37/slvae37.pdf).

An alternating differential HBS signal does not by itself require each line
to go negative relative to GND. AIO/BIO are biased around VCC/2 when idle.
For D6/D7, check the actual coupling-node voltage range, signal loading and
surge behavior before changing polarity or assuming the present protection
is validated. [CA-IF42088 operating description](docs/lcsc/CA-IF42088.pdf).

### 15. AC coupling

C1/C2 form one parallel pair and C3/C4 form the other: **44 µF nominal per
bus leg**, compared with Greg's 10 µF. They block bus DC while passing the
data pulses. Parallel connection increases capacitance; each capacitor
still needs its own full applied-voltage rating.

The extra capacitance was included as margin for ceramic-capacitor DC-bias
loss. Actual effective capacitance depends on the selected part and its
operating voltage; the nominal 44 µF is not a measured value.
[Murata explanation of DC-bias derating](https://www.murata.com/en-eu/support/faqs/capacitor/ceramiccapacitor/char/0005).

At 9.6 kbit/s, longer pulses need sufficient coupling capacitance to limit
droop. Analog Devices' MAX22088 evaluation-kit table 2 recommends 22 µF per
leg at 9.6 kbit/s, versus 2.2 µF at higher rates. This is useful reference
guidance, not a guarantee for our CA-IF42088 circuit or a demonstration that
Greg's tested 10 µF choice is unsuitable.
[MAX22088 evaluation-kit guide](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088EVKIT.pdf).

A **single 22 µF / 50 V capacitor per leg** is a candidate for removing two
components, subject to effective-capacitance and waveform checks. The need
for our full 44 µF has not been established by measurement. This proposal
has not been applied: all four 22 µF capacitors remain fitted.

### 16. VRAW reservoir

C8 is 330 µF rather than Greg's 220 µF. More capacitance provides more local
charge for load transients at the same voltage, while increasing startup
charging demand. It does not increase the bus's sustainable current or energy
supply. Its interaction with the active inductor and buck startup needs
measurement under the actual ESP32/sensor load; the larger value alone does
not establish improved stability. Our 35 V rating is recorded in the BOM.

### 17. Transceiver VCC reservoir

Our 22 µF plus 1 µF provides more nominal capacitance than Greg's 10 µF plus
1 µF. The larger C10 leaves margin for DC-bias loss and absorption of residual
surge current steered into VCC. It supplies local transceiver/isolator-side
loads, not the ESP32's main 3.3 V rail. Check effective capacitance and VCC
overshoot as part of signal-protection validation.
[CA-IF42088 section 11.1](docs/lcsc/CA-IF42088.pdf),
[sourcing rationale](hardware/altherma/SOURCING.md).

### 18. Dynamic-termination configuration

R15 = 180 kΩ configures CA-IF42088's DTA pin for a nominal 180 µs interval,
within its 120–200 kΩ recommendation for 9.6 kbit/s. Greg's MAX22088 has no
corresponding DTA resistor in the schematic. This is a transceiver-specific
adaptation, so removing R15 just to match his component count would discard
our intended termination timing.
[CA-IF42088 dynamic-termination section](docs/lcsc/CA-IF42088.pdf).

### 19. Transmit-enable path and pull-up: now matched

GPIO3 now drives U15 pin 3 directly. R11 is **20 kΩ**, matching Greg's input
pull-up value, using our existing 0805 selection C4328. LOW enables the
transmitter; HIGH disables it. Initialize the GPIO output latch HIGH before
enabling its output. The Q6 inversion stage is removed.

At 3.3 V, the resistor draws approximately **165 µA while the GPIO is LOW**,
compared with 330 µA for 10 kΩ. It provides the default HIGH when the GPIO
is high impedance. Using the isolator's 20 µA input-leakage limit alone,
20 kΩ gives a 0.4 V drop, leaving about 2.9 V at nominal supply, above its
2.0 V HIGH-input requirement. This is a nominal-supply leakage check, not a
complete power-sequencing or noise-margin test.
[Isolator electrical specifications](docs/lcsc/CA-IS3720.pdf).

The value change does not alter logic polarity. Current control requirements
are recorded in [software notes](software/SOFT.md); no firmware implementation
is currently included in this repository.

### 20. Firmware and target equipment

Greg documents working ESPHome firmware for his ducted system, including FXMQ
control messages. Our target is the Altherma D6V7, with additional sensors and
pump functions. His working protocol implementation is useful reference
material, but does not establish compatibility with this unit, our GPIO map
or the added outputs. Firmware implementation and hardware integration tests
remain separate work. [Greg's project description](https://gregdavill.com/posts/daikin-esp-001/).
