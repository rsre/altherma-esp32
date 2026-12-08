# LCSC sourcing

All **56 purchased PCB component references** have an exact manufacturer part
number and LCSC order code, grouped into **34 purchasing lines**. Inventory is
a dated snapshot in [lcsc-parts.json](lcsc-parts.json), with per-line UTC
timestamps, immediate stock, minimum quantities, specifications and source hashes.
U3 has a check from **6 December 2026**; L1 and R20/R21 have checks from
**7 December 2026 (Europe/Madrid)**. Recheck before ordering;
no stock is reserved. LCSC availability does not establish JLCPCB assembly stock.

Use [review/lcsc-bom.csv](review/lcsc-bom.csv) for grouped ordering and
[review/bom.csv](review/bom.csv) for individual references. The schematic and
PCB footprints carry hidden `Manufacturer`, `MPN`, `LCSC` and `LCSC URL` fields.
These selections concern LCSC's distributable parts; they do not establish
JLCPCB assembly availability or assembly-service eligibility.

The BOM covers the Daikin P1/P2 and X10A interfaces, controller and UART
programming connection. Selection history and earlier configurations are
recorded in [CHANGELOG.md](../../CHANGELOG.md).

## Selected parts and design requirements

| References | Selected part | LCSC | Design consequence |
| --- | --- | --- | --- |
| U1 | Espressif ESP32-C6-MINI-1-H8 | [C42403058](https://www.lcsc.com/product-detail/C42403058.html) | 8 MB flash; −40 to +105 °C module rating; MINI-1 land pattern and antenna exclusion |
| U2 | Chipanalog CA-IF42088 | [C39673499](https://www.lcsc.com/product-detail/C39673499.html) | QFN24 land pattern; R14 = 180 kΩ on DTA pin 24; 9.6 kbit/s target |
| U3 | Texas Instruments LMR51420YDDCR | [C5383002](https://www.lcsc.com/product-detail/C5383002.html) | 1.1 MHz PFM synchronous buck; R20/R21 set nominal 3.315 V; TI DDC0006A lands |
| R20/R21 | UNI-ROYAL 100 kΩ / 22.1 kΩ, 1%, 0603 | [C25803](https://www.lcsc.com/product-detail/C25803.html) / [C25961](https://www.lcsc.com/product-detail/C25961.html) | Feedback divider senses C11 before JP1 |
| J3 | Ckmtw B-2100S04P-B110 | [C124362](https://www.lcsc.com/product-detail/C124362.html) | Straight male 2×2, 2.54 mm pitch and row spacing; 1 GND, 2 ESP TX, 3 ESP RX, 4 +3V3 reference |
| R9 | UNI-ROYAL 1206W4F820JT5E | [C17980](https://www.lcsc.com/product-detail/C17980.html) | 82 Ω ±1%, 250 mW, 1206; 1.8 mm copper pad gap for routing beneath the body |
| D5 | MDD SMBJ24A | [C123819](https://www.lcsc.com/product-detail/C123819.html) | 24 V standoff; 38.9 V tabulated clamp exceeds U2’s 28 V absolute maximum; complete surge protection remains unvalidated |
| L1 | YOUCHI HCTC-4030-3R3-M | [C56277581](https://www.lcsc.com/product-detail/C56277581.html) | 3.3 µH ±20%; 4 × 4 × 3 mm; Isat 8 A typical / Irms 7.5 A typical; DCR 32 mΩ typical, 35 mΩ maximum |
| SW1, SW2 | SHOU HAN TS5215A 160gf | [C412369](https://www.lcsc.com/product-detail/C412369.html) | Manufacturer-sized lands; top two contacts common, bottom two contacts common |
| C1/C2 | PSA FS43X226K500ERG | [C22388553](https://www.lcsc.com/product-detail/C22388553.html) | 22 µF / 50 V X7R, imperial 1812; one per bus leg; local PCB layout requires work |
| C3/C4 | Samsung CL21B474KBFNNNE | [C13967](https://www.lcsc.com/product-detail/C13967.html) | 470 nF / 50 V X7R, 0805; active-inductor control |
| R13 | UNI-ROYAL 1206W4F2400T5E | [C17961](https://www.lcsc.com/product-detail/C17961.html) | 240 Ω ±1%, 250 mW, 1206; provisional static termination |
| R14 | UNI-ROYAL 0805W8F1803T5E | [C17501](https://www.lcsc.com/product-detail/C17501.html) | 180 kΩ ±1%, 0805; nominal 180 µs DTA |
| C6 | Nichicon UVZ1V331MPD | [C445105](https://www.lcsc.com/product-detail/C445105.html) | General-purpose 330 µF / 35 V electrolytic; 10 × 12.5 mm body, 5 mm lead spacing; CP10 footprint |

U4 ISO6721BDR ([C5216430](https://www.lcsc.com/product-detail/C5216430.html))

## Electrical checks behind the selections

C6 uses the standard VZ series, with no low-ESR requirement. The
[Nichicon datasheet](../../docs/lcsc/Nichicon-VZ.pdf) specifies 350 mA RMS
ripple current at 120 Hz / 105 °C and 1000-hour endurance at 105 °C
(CAT.8100Z). These manufacturer ratings govern the selection; the distributor's
10000-hour catalog entry is retained separately in the sourcing snapshot.
C9 remains the 10 µF / 50 V X7R ceramic input bypass beside U3.

U1 uses the MINI-1 pin definitions, recommended land pattern and antenna
exclusion in the [Espressif module datasheet](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf).
The controller uses a 3.3 V supply and Espressif's reset/boot arrangement.

The CA-IF42088 manufacturer datasheet identifies pad 24 as DTA and supports
9.6 kbit/s. C1/C2 each provide one 22 µF / 50 V X7R 1812 coupling capacitor.
The [PSA manufacturer catalog](../../docs/lcsc/PSA-MLCC.pdf) and LCSC selection
identify FS43X226K500ERG. Effective capacitance under bus DC bias, signal
amplitude and pulse droop require checks on the target equipment.

C3/C4 = 470 nF, C1/C2 = 22 µF, R13 = 240 Ω remote-side static termination
and R9 = 82 Ω dynamic termination follow the
[MAX22088 evaluation-guide table 2 at 9.6 kbit/s](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088EVKIT.pdf#page=4).
These are reference values for a different transceiver, not validation of the
CA implementation or the installed Daikin topology. R13 is provisional: verify
combined termination loading with the existing Daikin controllers before
accepting its population/value. The MAX guide also calls for manufacturer
consultation below 20 kbit/s; it is not an unconditional low-rate approval.

R14 uses UNI-ROYAL 0805W8F1803T5E ([C17501](https://www.lcsc.com/product-detail/C17501.html)),
180 kΩ ±1% in 0805. The [CA manufacturer section 10.6](../../docs/lcsc/CA-IF42088.pdf#page=16)
recommends 120–200 kΩ at 9.6 kbit/s. Its relation tDTA = RDTA / 1 kΩ (µs)
gives nominal 180 µs; this is a timing selection for bench validation, not a
measured interval. R5 = 62 kΩ sets nominal 1 µs edges. C5/R4 provide
active-inductor damping and C6 is the 330 µF VRAW reservoir.

The [CA active-inductor load table](../../docs/lcsc/CA-IF42088.pdf#page=14)
lists maximum transient load currents of 150 mA at 400 nF and 120 mA at
500 nF; it does not specify an exact 470 nF limit. These are VRAW-side device
limits, not ESP32 3.3 V current ratings or Daikin-port current allowances.
Verify bus-current allowance, VRAW/3.3 V startup, Wi-Fi bursts, droop, damping
and thermals with the actual board. U2 VCC supplies transceiver-local loads
only and has a separate 90 mA device limit.

[Dated LCSC evidence and source hashes](../../docs/lcsc/hbs-9600-sources.json)
cover C1/C2, C3/C4 and R13; R14 shares the R4 part and its existing dated
snapshot. The 1812 C1/C2 footprint layout requires work before fabrication.

The P1/P2 GPIO interface uses direct, non-inverting connections. R10 = 4.7 kΩ
pulls U2 DOUT up to the switched +3V3 rail. R12 = 10 kΩ biases DIN HIGH;
R11 = 20 kΩ biases RST HIGH while +3V3 is valid. GPIO0 drives U2 pin 3:
LOW enables transmission; HIGH disables it. Initialize GPIO0 HIGH before
enabling its output. JP1 switches controller power without disconnecting the
HBS signal pins; power-off behavior and bus margins require bench verification.
VCC supplies only transceiver-local capacitors and threshold bias.

D5 is the unidirectional **SMBJ24A**, fitted across the rectified supply with
its cathode on BUS_POS and anode on BUS_NEG. The
[MDD family datasheet](../../docs/lcsc/SMBJ-MDD.pdf) specifies **24 V standoff**,
26.7–29.5 V breakdown at 1 mA, and **38.9 V maximum clamp at 15.5 A** for a
10/1000 µs pulse (600 W rating). The 24 V marking is not its clamp voltage.
The CA-IF42088 specifies **28 V absolute maxima** for HP–GND, HP–HN and
VRAW–GND. D5's rated clamp exceeds these limits; this selection alone does
not establish U2 pin protection. R1 and internal protection participate in
the surge path, but actual pin voltages, current sharing, temperature and
layout overshoot require validation. Verify normal rectified bus voltage
against the TVS standoff rating on the target unit. The downstream LMR51420
has a 36 V recommended input maximum and 38 V absolute maximum; C6 is rated
35 V. These limits also require checking against the actual residual surge voltage. Complete surge
protection remains an unresolved validation item.

P1/P2 powers the controller; X10A supplies only its isolated UART side.
Firmware installation uses the J3 2×2, 2.54 mm male UART header with a
3.3 V logic adapter. Its standard KiCad land pattern uses 1.0 mm plated
holes and 1.7 mm pads. Pin 1 is square. The supplier listing confirms the
2.54 mm pitch and row spacing; the manufacturer PDF is unavailable to the
export tooling, so its recommended land pattern is not independently verified.

U3 LMR51420YDDCR converts VRAW to nominal 3.315 V using R20 = 100 kΩ
and R21 = 22.1 kΩ (both 1%). R20 senses C11 before JP1; R21 returns to quiet
GND. The 0.6 V reference and resistor tolerances give approximately 3.212–3.420 V
before ripple, transients and temperature effects. EN is tied to VIN. JP1 switches
the controller rail; feedback stays connected when it opens.

R20/R21 use imperial 0603 (1608 metric), 1.6 × 0.8 mm bodies and the local
R0603 IPC nominal footprint with its matching STEP reference. Their 100 mW
ratings at 70 °C and 75 V maximum working voltage exceed the nominal divider
stresses: approximately 74 µW / 2.715 V on R20 and 16 µW / 0.6 V on R21.
The manufacturer PDF covers body dimensions and ratings on pages 4–5.

L1 is 3.3 µH, with manufacturer typical 8 A saturation current at 30% inductance
drop and 7.5 A thermal current at 40 °C rise. The table is referenced to 25 °C;
a separate thermal note also cites 20 °C. Its saturation column headed “Max.”
lists 7.5 A, below the typical figure; this does not establish a guaranteed hot
minimum. U3's tabulated high-side peak limit reaches 5.1 A; verify hot saturation,
thermal rise and fault behavior. At 24 V input, 3.315 V output
and 1.1 MHz, nominal continuous-mode ripple is about 0.79 A peak-to-peak.
The regulator rating does not establish a 2 A board or Daikin-port output rating.
The upstream U2 and 35 V C6 constrain the system below U3's 36 V input capability.

### LMR51420 component audit

The [TI datasheet](../../docs/lcsc/LMR51420.pdf), table 9-2 and sections
9.2.2.4–9.2.2.7, supplies nominal filter and bypass guidance. The placed TI
DDC-6 footprint follows the DDC0006A land example: 1.1 × 0.6 mm lands,
0.95 mm pitch and 2.7 mm between pad-row centers. L1 follows the
[YOUCHI drawing](../../docs/lcsc/HCTC-4030.pdf#page=3): 1.8 × 4.6 mm
lands on 3.2 mm centers, with a 1.4 mm gap and 5 mm overall span. Its local
STEP model uses a nominal 4 × 4 mm body and 3 mm maximum height, with
illustrative terminals and chamfers. The electrical table on PDF page 4 lists
32 mΩ typical / 35 mΩ maximum DCR and 60 V typical withstand voltage.

| Function | Fitted implementation |
| --- | --- |
| Input bypass | C9, 10 µF / 50 V X7R, plus C18, 100 nF / 50 V X7R, beside VIN/GND |
| Bootstrap | C10, 100 nF / 50 V X7R between U3 CB pin 6 and SW pin 2 |
| Inductor | L1, 3.3 µH YOUCHI HCTC-4030-3R3-M |
| Output filter | C11, 22 µF / 25 V X7R before JP1; C16, 22 µF after JP1 |
| Feedback | R20, 100 kΩ from C11 to U3 pin 4; R21, 22.1 kΩ from pin 4 to GND |
| Enable | U3 EN pin 5 tied directly to VIN pin 3 on HBS_VRAW |
| Power ground | U3 pin 1, input/output capacitor returns and R21 return share GND |

TI's 1.1 MHz table uses 2 × 10 µF nominal output capacitance. The fitted
22 µF plus controller bulk require effective-capacitance and transient checks.
The typical 4 ms soft start charges the nominal combined 44 µF to 3.315 V at
about 36 mA before load current. Actual bus startup and power allowance remain
model dependent. C9 is out of stock in the latest availability check.

The PCB regulator connections are routed, with L1 and R20/R21 on the front
layer. The current checked board has zero unrouted connections. Confirm quiet
feedback behavior and regulator return paths during electrical validation.
The DRC report governs remaining layout findings. No bench stability, thermal,
surge or RF validation is claimed.

[Samsung's input-capacitor data](https://product.samsungsem.com/mlcc/CL32B106KBJNNN.do)
and [output-capacitor data](https://product.samsungsem.com/mlcc/CL32B226KAJNNN.do)
confirm the selected capacitance, ±10% tolerance, dielectric and voltage ratings.
The [Samsung bootstrap-capacitor specification](https://product.samsungsem.com/mlcc/CL10B104KB8NNN.do)
confirms 100 nF, ±10%, 50 V and X7R in a 1.6 × 0.8 mm body. C10 uses the
local C0603 footprint with its matching 0603 STEP model and a centered reference
field sized for the space between its pads.
This verifies nominal part selection and schematic topology. Effective capacitance
under DC bias, input ripple-current heating and transient stability require
manufacturer characteristic data and bench verification. C6 is the upstream
general-purpose reservoir. The controller's C15 = 100 nF and C16 = 22 µF
are the external supply-decoupling pair shown in the
[MINI-1 peripheral schematic, Figure 9-1, page 40](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf#page=40).
Effective capacitance and the actual controller supply transients need bench checks.

The PCB routing is edited manually. Its current DRC report, including unrouted
connections, governs layout status; nominal component agreement does not establish
compliance with the TI layout recommendations in section 9.4. Those recommendations
include a short input switching loop, nearby bootstrap capacitor, quiet output
sense connection, capacitor ground vias and a broad ground plane under U3.

R1 uses Vishay's pulse-withstanding 0.75 W CRCW1206-HP series; R2/R3 use the
0.5 W UNI-ROYAL PS06 anti-surge series. D6/D7 are SMAJ5.0A on the AC
coupling nodes, followed by R2/R3 and the transceiver's internal rail clamps,
as described in Chipanalog section 11.1.

C8 is 22 µF / 25 V in 1210, providing capacitance margin for absorbing
residual surge current at VCC.

D5–D7 are unidirectional TVS parts. Their schematic symbols and PCB pad
functions identify pin 1 as cathode (K) and pin 2 as anode (A).
D5's cathode connects to BUS_POS and its anode to BUS_NEG; D6/D7 cathodes
connect to the AC-coupling protection nodes and their anodes to GND.

Coupling-capacitor effective capacitance at bus bias, buck stability and thermal behavior remain bench release checks.

## Parts outside the fitted PCB BOM

JP1 is a normally closed copper solder bridge and needs no purchased header
or shunt. Cut the bridge to disconnect controller power; solder it to reconnect.
Mounting holes and the RS logo also need no component purchases.

External assemblies not implied by the PCB order list:

- Cable housings/crimp contacts

## Source documents and maintenance

The reviewed manufacturer PDFs are in [docs/lcsc](../../docs/lcsc/): CA-IF42088,
LMR51420, HCTC-4030, TS5215A, SMBJ TVS.
The LMR51420 PDF is TI SLUSEF6C; the YOUCHI HCTC-4030 PDF is V1.0,
2026-09-30, with the package/land drawing on PDF page 3. Supplier page and
manufacturer-PDF hashes are retained in the manifest.
The [power-converter source index](../../docs/lcsc/README.md) links the local
TI, YOUCHI and UNI-ROYAL PDFs and their retrieval/hash records.
The [MAX22088 reference](../../docs/max22088.pdf) remains useful for
comparison with Greg Davill's HBS circuit; the fitted transceiver is CA-IF42088.

LCSC part pages and datasheet URLs for every other selected line are in the
manifest. This design uses these manufacturer documents for electrical and
package compatibility.

To reapply the existing reviewed selections without regenerating sheet wiring:

```sh
python3 hardware/tools/lcsc_bom.py
```

The normal design generator also applies these selections. This tool does not
refresh stock or approve a different MPN. Replacing a part requires checking
its ratings, pinout and mechanical drawing, updating the manifest/recipes and
PCB as needed, and repeating ERC/DRC and schematic parity checks.
