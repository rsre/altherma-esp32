# Comparison with Greg Davill's Daikin design

This compares our Altherma controller with Greg Davill's
[HomeBus breakout r1.0](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/hb-bob-r1p0.pdf)
and [ESP32 controller r1p1](https://github.com/gregdavill/daikin-esp/blob/main/pcb/esp-daikin/esp-daikin-r1p1-sch.pdf).
Our current circuit is recorded in the [schematic](hardware/altherma/review/schematic.pdf),
[design data](hardware/altherma/design.json) and
[sourcing manifest](hardware/altherma/lcsc-parts.json).

The tables describe the fitted designs. The analysis distinguishes existing
choices from possible further changes; proposals below have not been applied.
Project history is recorded in [CHANGELOG.md](CHANGELOG.md).

## HBS digital-supply difference

Greg powers his HBS-side signal isolators from transceiver VCC while his
buck uses VRAW. Our ESP32 GPIOs connect directly to U2 DIN, RST and DOUT;
R10/R11/R12 pull the logic signals up to switched +3V3 after JP1. VCC is
local to transceiver decoupling and threshold bias. Both the shared-ground
power path and direct GPIO connections are non-isolated. Power sequencing
and bus margins remain unmeasured.

## System differences

| Area | Greg's design | Our design |
| --- | --- | --- |
| Controller | ESP32-C3-MINI-1 | ESP32-C6-MINI-1-H8, with a different GPIO assignment |
| Board arrangement | Separate HBS breakout and ESP32 controller | One board containing the controller, HBS and X10A interfaces |
| HBS transceiver | MAX22088 | Chipanalog CA-IF42088 |
| Isolation location | Two fitted CA-IS3720HS devices on transmit, receive and reset signals | Direct HBS GPIO connections; separate X10A UART isolation |
| HBS digital supply | Transceiver VCC | Direct ESP32 3.3 V logic; R10/R11/R12 pull-ups after JP1 |
| Controller supply | AOZ1280 buck converts VRAW directly to 3.3 V | LMR51420YDDCR converts VRAW directly to 3.3 V |
| Supply connection | Controller powered through its VRAW header | P1/P2 supply through the 3.3 V buck; JP1 disconnects controller power |
| X10A | No interface | Isolated UART using ISO6721, including 5 V/3.3 V translation |
| Temperature sensors | No dedicated connections | No dedicated connections |
| Pump control | No dedicated outputs | No dedicated outputs |
| Indicators | Power and communication LEDs, with buffered activity indication | Those LEDs and their buffer are omitted |
| Programming | UART test points and boot test point | 2×2, 2.54 mm UART0 header J3, BOOT and RESET buttons |

Greg fits two HBS signal isolators, listed as C428882 in his
[assembly BOM](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/BOM-hb-bob-r1p0.csv).
With his controller powered through VRAW/GND, tracing the two reference
schematics shows a shared controller/HBS return. Our HBS GPIOs connect
directly and share GND with P1/P2; X10A has a separate ground domain.

Both designs leave native USB unconnected. Both use a 20 kΩ transmit-enable
pull-up and active-low control. Greg drives an isolator input; our GPIO0
drives U2 RST directly.

## P1/P2 circuit differences

| Circuit | Greg's design | Our design |
| --- | --- | --- |
| Rectifier | Two BAT54S dual Schottky packages | Four individual SS14 diodes |
| Main TVS | 24 V bidirectional TVS across the incoming bus | D5, SMBJ24A unidirectional TVS across the rectified supply |
| AC coupling | One 10 µF capacitor per bus leg | One 22 µF / 50 V X7R 1812 capacitor per leg; 9.6 kbit/s target |
| Signal protection | BSD9C051V bidirectional TVSs on the IC side of the 4.7 Ω resistors; schematic labels say 5.6 V | D6/D7, SMAJ5.0A unidirectional TVSs on the coupling side of those resistors |
| VRAW reservoir | 220 µF | C6, 330 µF / 35 V |
| Transceiver VCC reservoir | 10 µF plus 1 µF | C8/C7, 22 µF plus 1 µF |
| AIO/BIO parallel resistor | R13, 1 kΩ across AIO/BIO | R13, provisional 240 Ω across the transceiver AIO/BIO nodes; verify installed bus loading |
| DTA configuration | No dedicated DTA resistor shown | R14, 180 kΩ, sets nominal 180 µs termination for the 9.6 kbit/s target |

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
is **pad 24: DTA on CA-IF42088, NC on MAX22088**. Our R14 configures that pin.
Both parts specify **28 V absolute maximum on HP/VRAW**, so a lower voltage
tolerance of the CA part is not the reason for our different TVS selection.
Manufacturer sources: [CA-IF42088](docs/lcsc/CA-IF42088.pdf),
[MAX22088](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088.pdf).

### 4. HBS signal isolators and grounds

Greg uses two CA-IS3720HS devices for DIN, RST and DOUT. Our GPIO1/GPIO0
connect directly to U2 DIN/RST; GPIO6 reads open-drain DOUT through a
4.7 kΩ pull-up to switched +3V3. R11 holds RST HIGH while that rail is valid.
The direct interface has no isolator default-output behavior when the
controller loses power. JP1 switches its supply without disconnecting GPIOs.
Full controller-to-HBS isolation would require isolated power and separate
grounds in addition to signal isolation. X10A retains its separate UART
isolation circuit and functional-isolation layout rules.

### 5. Buck converter

Both designs convert VRAW directly to 3.3 V. Our LMR51420YDDCR uses
integrated synchronous rectification and an external feedback divider;
Greg uses AOZ1280CI with an external Schottky diode.

| Characteristic | AOZ1280CI | LMR51420YDDCR |
| --- | --- | --- |
| Rectification | External Schottky diode | Integrated synchronous MOSFET |
| Output setting | External feedback divider | R20/R21 feedback divider; nominal 3.315 V |
| Operating input range | 3–26 V | 4.5–36 V |
| Rated output current | 1.2 A | 2 A |
| Typical quiescent current | 1 mA | 40 µA, non-switching PFM variant |
| Switching frequency | 1.5 MHz | 1.1 MHz |

The regulator ratings do not establish the available Daikin-port current or
whole-board consumption. Switching losses, load, input voltage and the upstream
power budget still matter. The saved PCB has zero unrouted connections;
manufacturing and bench validation remain open.
Sources: [AOZ1280CI datasheet](https://www.aosmd.com/sites/default/files/res/datasheets/AOZ1280CI.pdf),
[LMR51420 datasheet](docs/lcsc/LMR51420.pdf).
See [sourcing notes](hardware/altherma/SOURCING.md) for dated inventory.

### 6. Supply connection and disconnect

JP1 connects +3V3_BUCK to the controller's +3V3 rail. Feedback and C11
remain before the jumper, allowing the buck to regulate with JP1 open. It is
a controller power disconnect, not a power-source selector. X10A and the UART
adapter are not alternate controller supplies. This replaces the separate
VRAW interconnection used by Greg's two-board arrangement.

### 7. X10A interface

X10A is an added function for our Altherma application. ISO6721 translates
between the interface's 5 V side and the controller's 3.3 V side. X10A powers
only its own side of the isolator; it does not power the ESP32. Its return
stays separate from controller/HBS GND, with a 1.5 mm functional-clearance rule.
See the [interface and connector description](hardware/altherma/README.md).

### 8. Temperature sensors

Neither board has dedicated external thermometer connections. Our GPIO20
is unused; application telemetry comes through the Daikin interfaces.

### 9. Pump control

Neither board provides external pump control. Our GPIO21/22 are unused. The
board contains no pump mains circuit or associated mains-specific PCB rules;
X10A has separate functional isolation.

### 10. Indicators

Greg's LEDs and activity buffer aid debugging. Omitting them reduces component
count and continuous indicator load, but removes immediate visual power and
traffic indication. They are not required for protocol operation; our UART
header and test points provide electrical access for diagnosis.

### 11. Programming

Both designs use UART access rather than connected native USB. J3 and the
BOOT/RESET buttons provide a convenient installation interface on our board.
Use 3.3 V logic, cross TX/RX, and power the board through P1/P2 with JP1 closed;
J3's 3.3 V pin is a reference. There is no automatic DTR/RTS reset circuit.
The programming ground shares HBS ground, so this header does not isolate a
connected computer. J3 also provides GND and controller +3V3 probe access,
so separate test-point pads are omitted. Probe the buck output at C11
or JP1 pad 1, and U2 DOUT at R10 pad 2. JP1 is a normally closed solder bridge.
See the [programming procedure](docs/esp32-c6/esp32-c6-mini-1.md).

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

Both designs specify a **24 V standoff** main TVS. Our MDD SMBJ24A has
26.7–29.5 V breakdown and a **38.9 V maximum tabulated clamp at 15.5 A**
for a 10/1000 µs pulse. It does not clamp at 24 V. Both transceivers have
a 28 V HP/VRAW absolute maximum; our D5's rated clamp exceeds that limit.
The shared nominal standoff voltage does not establish equivalent surge
performance, since polarity, placement and the surrounding circuit differ.
See the [MDD TVS datasheet](docs/lcsc/SMBJ-MDD.pdf) and the transceiver
sources in item 3.

R1 and the internal protection also participate in surge handling. Our
selection does not establish complete pin protection: pulse current,
temperature, layout overshoot and the normal bus voltage require checks
against the complete circuit. The buck input and reservoir voltage ratings
also require validation against residual surges; see
[sourcing limits](hardware/altherma/SOURCING.md#electrical-checks-behind-the-selections).

### 14. Signal TVSs: part, position and polarity

Greg's schematic labels these devices 5.6 V, but his assembly BOM selects
**BSD9C051V**, listed as a **5 V standoff bidirectional TVS**. Our SMAJ5.0A
is also a 5 V standoff device, with unidirectional behavior and a much larger
package. Treating this as simply a 5.6 V versus 5 V threshold difference would
be misleading. [Greg's fitted signal TVS](https://www.lcsc.com/product-detail/C151980.html),
[our fitted signal TVS](https://www.lcsc.com/product-detail/C113952.html).

Our TVSs precede the 4.7 Ω resistors. Chipanalog section 11.1 describes external
TVSs, series current limiting and internal clamps that steer residual current
to VCC/GND. C8 helps absorb current entering VCC. Greg places his signal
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

Our C1 and C2 are each 22 µF / 50 V X7R in 1812, one per bus leg,
compared with Greg's 10 µF per leg. They block bus DC while passing data.
The project target is 9.6 kbit/s. Analog Devices' MAX22088 evaluation-guide
table 2 specifies 22 µF coupling, 470 nF active-inductor capacitors and
240 Ω remote static termination at this rate; our C3/C4 and provisional R13
follow those values. The MAX guide is supporting reference guidance; it does
not validate our CA implementation or the actual Daikin bus. Combined bus
loading and the larger C1/C2 footprint layout require verification.
[MAX22088 evaluation-kit guide](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088EVKIT.pdf#page=4).

Each capacitor needs its full applied-voltage rating. Effective capacitance
under DC bias and the resulting pulse droop require manufacturer-characteristic
and bench checks. [Murata DC-bias explanation](https://www.murata.com/en-eu/support/faqs/capacitor/ceramiccapacitor/char/0005).

### 16. VRAW reservoir

C6 is 330 µF rather than Greg's 220 µF. More capacitance provides more local
charge for load transients at the same voltage, while increasing startup
charging demand. It does not increase the bus's sustainable current or energy
supply. Its interaction with the active inductor and buck startup needs
measurement under the actual ESP32 load; the larger value alone does
not establish improved stability. C6 is a general-purpose Nichicon VZ
electrolytic rated at 35 V, with no low-ESR requirement.

### 17. Transceiver VCC reservoir

Our 22 µF plus 1 µF provides more nominal capacitance than Greg's 10 µF plus
1 µF. The larger C8 leaves margin for DC-bias loss and absorption of residual
surge current steered into VCC. It supplies the transceiver's local analogue configuration;
the external logic ICs and DOUT pull-up use the buck rail. Check effective capacitance and VCC
overshoot as part of signal-protection validation.
[CA-IF42088 section 11.1](docs/lcsc/CA-IF42088.pdf),
[sourcing rationale](hardware/altherma/SOURCING.md).

### 18. Dynamic-termination configuration

R14 = 180 kΩ configures CA-IF42088 DTA for a nominal 180 µs interval
at the 9.6 kbit/s target, within the manufacturer's recommended 120–200 kΩ
range. Greg's MAX22088 has no corresponding DTA resistor in its schematic.
Our selection follows the CA relation tDTA = RDTA / 1 kΩ (µs) and still
requires waveform verification.
[CA dynamic-termination section](docs/lcsc/CA-IF42088.pdf#page=16).

### 19. Transmit-enable path and pull-up

GPIO0 drives U2 RST (pin 3) directly. R11 is 20 kΩ, matching Greg's
pull-up value but serving the transceiver input directly. LOW enables TX;
HIGH disables it. Initialize the GPIO output latch HIGH before enabling its
output. At 3.3 V the pull-up supplies approximately 165 µA while GPIO0 is LOW.
Its reset-time HIGH bias requires valid +3V3. JP1 opens controller power;
it does not disconnect the GPIOs or guarantee a disabled transmitter.
Power sequencing, input leakage and noise margins require bench verification.

Current control requirements are recorded in [software notes](software/SOFT.md);
no firmware implementation is currently included in this repository.

### 20. Firmware and target equipment

Greg documents working ESPHome firmware for his ducted system, including FXMQ
control messages. Our target is the Altherma D6V7, using P1/P2 and X10A. His working
protocol implementation is useful reference material, but does not establish
compatibility with this unit or our GPIO map. Firmware implementation and hardware integration tests
remain separate work. [Greg's project description](https://gregdavill.com/posts/daikin-esp-001/).
