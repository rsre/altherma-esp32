# LCSC sourcing

All **55 purchased PCB component references** have an exact manufacturer part
number and LCSC order code, grouped into **32 purchasing lines**. The selections
were checked on **28 November 2026 (Europe/Madrid)** using LCSC's product-page
inventory data. The exact UTC timestamp, immediate stock, minimum quantities,
package specifications, datasheet URLs and source-page hashes are recorded in
[lcsc-parts.json](lcsc-parts.json). H8 module, AP63203, C6, C10, L1, coupling-capacitor, R14, D5 and J3 selections carry their own later check timestamps. Stock is a dated snapshot; recheck before
ordering a batch. No stock is reserved by this design.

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
| U2 | Chipanalog CA-IF42088 | [C39673499](https://www.lcsc.com/product-detail/C39673499.html) | QFN24 land pattern; R14 = 33 kΩ on DTA pin 24; 57.6 kbit/s target |
| U3 | Diodes AP63203WU-7 | [C780769](https://www.lcsc.com/product-detail/C780769.html) | Fixed 3.3 V buck from VRAW; TSOT26 pinout and land pattern |
| J3 | Ckmtw B-2100S04P-B110 | [C124362](https://www.lcsc.com/product-detail/C124362.html) | Straight male 2×2, 2.54 mm pitch and row spacing; 1 GND, 2 ESP TX, 3 ESP RX, 4 +3V3 reference |
| R9 | UNI-ROYAL 1206W4F820JT5E | [C17980](https://www.lcsc.com/product-detail/C17980.html) | 82 Ω ±1%, 250 mW, 1206; 1.8 mm copper pad gap for routing beneath the body |
| D5 | MDD SMBJ24A | [C123819](https://www.lcsc.com/product-detail/C123819.html) | 24 V standoff; 38.9 V tabulated clamp exceeds U2’s 28 V absolute maximum; complete surge protection remains unvalidated |
| L1 | MetalLions MNR4030T3R9MT | [C18222026](https://www.lcsc.com/product-detail/C18222026.html) | 3.9 µH ±20%; 4 × 4 × 3 mm; conservative Isat 3 A / Irms 2.1 A; DCR 57 mΩ typical, 74 mΩ maximum |
| SW1, SW2 | SHOU HAN TS5215A 160gf | [C412369](https://www.lcsc.com/product-detail/C412369.html) | Manufacturer-sized lands; top two contacts common, bottom two contacts common |
| C1/C2 | Samsung CL21B225KBYNNNE | [C2762602](https://www.lcsc.com/product-detail/C2762602.html) | 2.2 µF / 50 V X7R, imperial 0805; one per bus leg |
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

The CA-IF42088 manufacturer datasheet identifies pad 24 as DTA. The HBS
bitrate target is 57.6 kbit/s. C1/C2 each provide 2.2 µF / 50 V X7R coupling,
matching the nominal capacitor values in the CA typical application and
[MAX22088 evaluation-guide table 2 at 57.6 kbit/s](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088EVKIT.pdf#page=4).
The selected Samsung part is imperial 0805. Nominal capacitance does not
establish effective capacitance under bus DC bias; confirm signal amplitude
and pulse droop on the target equipment.

R14 uses UNI-ROYAL 0805W8F3302T5E ([C17633](https://www.lcsc.com/product-detail/C17633.html)),
33 kΩ ±1% in 0805. The manufacturer's relation tDTA = RDTA / 1 kΩ (µs)
gives approximately 33 µs, close to the 34 µs default with DTA unprogrammed.
This is a timing selection for bench validation, not a measured interval.
C3/C4 are 100 nF active-inductor capacitors, as recommended for 57.6 kbit/s;
R5 = 62 kΩ sets the nominal 1 µs slew time. C5/R4 provide active-inductor
damping and C6 is the 330 µF VRAW reservoir. The CA part specifies up to
300 mA from its active inductor and 90 mA from VCC; these are device limits,
not Daikin-port current ratings.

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
against the TVS standoff rating on the target unit. The downstream AP63203
has a 32 V recommended input maximum and C6 is rated 35 V; those limits also
require checking against the actual residual surge voltage. Complete surge
protection remains an unresolved validation item.

P1/P2 powers the controller; X10A supplies only its isolated UART side.
Firmware installation uses the J3 2×2, 2.54 mm male UART header with a
3.3 V logic adapter. Its standard KiCad land pattern uses 1.0 mm plated
holes and 1.7 mm pads. Pin 1 is square. The supplier listing confirms the
2.54 mm pitch and row spacing; the manufacturer PDF is unavailable to the
export tooling, so its recommended land pattern is not independently verified.

U3 AP63203WU-7 converts VRAW directly to 3.3 V. JP1 connects +3V3_BUCK to +3V3;
feedback stays on +3V3_BUCK before the jumper. C11/C12 provide 2 × 22 µF
ceramic output capacitance, with C17 providing 22 µF local bypass after JP1.
L1 uses the 3.9 µH value recommended for AP63203 in Table 2. At 24 V input,
it gives about 0.66 A nominal inductor ripple at 1.1 MHz in continuous conduction.
The [MNR40 manufacturer datasheet](../../docs/lcsc/MNR40-Series.pdf), pages 1
and 4–5, defines the package, lands and current ratings. Use 74 mΩ maximum
DCR, 3.0 A saturation and 2.1 A thermal-current figures; LCSC's 57 mΩ,
3.3 A and 2.3 A figures are typical values. The 2.1 A thermal figure provides
the buck datasheet's 35% current margin up to approximately 1.55 A load,
subject to temperature and layout. This selection serves the controller load;
continuous 2 A output is not validated, and the actual P1/P2 power budget is
model dependent. The 4 ms soft start
charges 66 µF nominal combined output/MCU bulk capacitance at about 54 mA
before load current (bias and tolerance reduce actual capacitance).

### AP63203 component audit

The fitted parts match the nominal selections in
[Table 2 and Figure 21, pages 12–14](https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf#page=12).
Voltage ratings below are those of the selected parts, not values prescribed
by Table 2. C9's 50 V rating exceeds the regulator's 32 V input range;
C10's 50 V rating covers the bootstrap differential voltage; C11/C12's
25 V ratings provide margin above the 3.3 V output.

| Function | Datasheet recommendation | Fitted implementation |
| --- | --- | --- |
| Input bypass | 10 µF nominal, low-ESR ceramic or suitable electrolytic | C9, 10 µF / 50 V X7R, Samsung CL32B106KBJNNNE, between VIN and GND |
| Additional high-frequency input bypass | Parallel ceramic bypass beside VIN/GND | C19, 100 nF / 50 V X7R, Yageo CC0805KRX7R9BB104 (C49678), 0805, between C9 and U3 |
| Bootstrap | 100 nF ceramic between BST and SW | C10, 100 nF / 50 V X7R, Samsung CL10B104KB8NNNC (C1591), imperial 0603 (1608 metric) |
| Output filter | 2 × 22 µF nominal, low-ESR ceramic | C11/C12, each 22 µF / 25 V X7R, Samsung CL32B226KAJNNNE, before JP1 |
| Feedback | Direct output sense for fixed 3.3 V AP63203 | U3 pin 1 on +3V3_BUCK; no external divider or feed-forward capacitor |
| Enable | EN may connect directly to VIN for automatic startup | U3 pins 2 and 3 share HBS_VRAW |
| Power ground | Ground return for IC and input/output bypass | U3 pin 4 and C9/C11/C12 returns share GND |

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
general-purpose reservoir. The controller's C16 = 100 nF and C17 = 22 µF
are the external supply-decoupling pair shown in the
[MINI-1 peripheral schematic, Figure 9-1, page 40](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf#page=40).
Effective capacitance and the actual controller supply transients need bench checks.

The PCB routing is edited manually. Its current DRC report, including unrouted
connections, governs layout status; nominal component agreement does not establish
compliance with the layout recommendations on page 15. Those recommendations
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
AP63203, TS5215A, MNR40, SMBJ TVS.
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
