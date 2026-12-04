# LCSC sourcing

All **65 fitted PCB component references** have an exact manufacturer part
number and LCSC order code, grouped into **32 purchasing lines**. The selections
were checked on **28 November 2026 (Europe/Madrid)** using LCSC's product-page
inventory data. The exact UTC timestamp, immediate stock, minimum quantities,
package specifications, datasheet URLs and source-page hashes are recorded in
[lcsc-parts.json](lcsc-parts.json). H8 module, HBS isolator, AP63203 and C8 selections carry their own later check timestamps. Stock is a dated snapshot; recheck before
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
| U2 | Chipanalog CA-IF42088 | [C39673499](https://www.lcsc.com/product-detail/C39673499.html) | QFN24 land pattern; R14 = 180 kΩ on DTA pin 24 |
| U5, U6 | Chipanalog CA-IS3720HS | [C428882](https://www.lcsc.com/product-detail/C428882.html) | Same fitted two-channel parts as Greg Davill; default HIGH, 2.5–5.5 V supplies; separate +3V3 and +3V3_BUCK supply pins |
| U3 | Diodes AP63203WU-7 | [C780769](https://www.lcsc.com/product-detail/C780769.html) | Fixed 3.3 V buck from VRAW; TSOT26 pinout and land pattern |
| R9 | UNI-ROYAL 1206W4F820JT5E | [C17980](https://www.lcsc.com/product-detail/C17980.html) | 82 Ω ±1%, 250 mW, 1206; 1.8 mm copper pad gap for routing beneath the body |
| D5 | MDD SMBJ16A | [C2993982](https://www.lcsc.com/product-detail/C2993982.html) | 16 V standoff / 26 V tabulated clamp for the CA part’s 28 V absolute maximum |
| L1 | MetalLions MNR6028T4R7MT | [C18222083](https://www.lcsc.com/product-detail/C18222083.html) | 4.7 µH ±20%, Isat ≥3 A, DCR ≤39 mΩ; manufacturer land dimensions |
| SW1, SW2 | SHOU HAN TS5215A 160gf | [C412369](https://www.lcsc.com/product-detail/C412369.html) | Manufacturer-sized lands; top two contacts common, bottom two contacts common |
| C1–C4 | PSA FS43X226K500ERG | [C22388553](https://www.lcsc.com/product-detail/C22388553.html) | 22 µF / 50 V X7R in 1812; two parallel capacitors per bus leg |
| C8 | Nichicon UVZ1V331MPD | [C445105](https://www.lcsc.com/product-detail/C445105.html) | General-purpose 330 µF / 35 V electrolytic; 10 × 12.5 mm body, 5 mm lead spacing; CP10 footprint |

U4 ISO6721BDR ([C5216430](https://www.lcsc.com/product-detail/C5216430.html))

## Electrical checks behind the selections

C8 uses the standard VZ series, with no low-ESR requirement. The
[Nichicon datasheet](../../docs/lcsc/Nichicon-VZ.pdf) specifies 350 mA RMS
ripple current at 120 Hz / 105 °C and 1000-hour endurance at 105 °C
(CAT.8100Z). These manufacturer ratings govern the selection; the distributor's
10000-hour catalog entry is retained separately in the sourcing snapshot.
C11 remains the 10 µF / 50 V X7R ceramic input bypass beside U3.

U1 uses the MINI-1 pin definitions, recommended land pattern and antenna
exclusion in the [Espressif module datasheet](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf).
The controller uses a 3.3 V supply and Espressif's reset/boot arrangement.

The CA-IF42088 manufacturer datasheet identifies pad 24 as **DTA**. At the
9.6 kbit/s target, the recommended DTA resistance is 120–200 kΩ; R14 = 180 kΩ
sets a nominal 180 µs dynamic-termination interval. U5 directly drives DIN/RST at 3.3 V. DOUT remains open drain and uses R15 to +3V3_BUCK ahead of U6. The 100 nF active-inductor
capacitors, threshold divider, 62 kΩ slew resistor and 330 µF VRAW reservoir
complete the transceiver circuit. The CA part specifies up to 300 mA from its active inductor and
90 mA from its internal VCC LDO. These are device limits, not Daikin-port
current ratings.

U5 and U6 use the exact C428882 part in [Greg Davill's assembly BOM](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/BOM-hb-bob-r1p0.csv).
The [manufacturer datasheet](../../docs/lcsc/CA-IS3720.pdf) identifies the
SOIC8 pin map (1 VDDA, 2 VI1, 3 VI2, 4 GNDA, 5 GNDB, 6 VO2, 7 VO1, 8 VDDB),
2.5–5.5 V supplies and HIGH default outputs on input-power loss while the
output-side supply is valid. U5 carries
DIN and RST toward U2; U6 carries DOUT back to the MCU, with its spare input
grounded and spare output unconnected. C15-C18 are 100 nF local bypasses.
R15 = 20 kΩ pulls DOUT up to +3V3_BUCK. GPIO0 directly drives U5 pin 3,
with R11 = 20 kΩ pulling the input up to 3.3 V during reset. LOW enables transmission; HIGH disables it. Firmware must
initialize GPIO0 HIGH before enabling its output. The P1/P2 power return joins
both isolator grounds; this is not whole-board galvanic isolation.

The CA part has a **28 V absolute maximum** on HP/VRAW. D5 is **SMBJ16A** (16 V standoff,
26 V maximum tabulated clamp at the rated 10/1000 µs pulse). This selection
assumes the rectified bus stays at or below 16 V during normal operation;
confirm this on the exact unit. Measure actual clamp voltage, temperature
effects and layout overshoot against the 28 V limit. The tabulated TVS value
alone does not establish protection for every surge waveform.

P1/P2 powers the controller; X10A supplies only its isolated UART side.
Firmware installation uses J3 UART with a 3.3 V logic adapter.

U3 AP63203WU-7 converts VRAW directly to 3.3 V. JP1 connects +3V3_BUCK to +3V3;
feedback stays on +3V3_BUCK before the jumper. C13/C14 provide 2 × 22 µF
ceramic output capacitance, with C24 providing 22 µF local bypass after JP1.
The 4.7 µH inductor is within the manufacturer’s 2.2–10 µH application
range; Table 2 gives 3.9 µH as a typical AP63203 choice. At 24 V input,
4.7 µH gives about 0.55 A nominal ripple at 1.1 MHz. The 4 ms soft start
charges 76 µF nominal combined output/MCU bulk capacitance at about 63 mA
before load current (bias and tolerance reduce actual capacitance).

R1 uses Vishay's pulse-withstanding 0.75 W CRCW1206-HP series; R2/R3 use the
0.5 W UNI-ROYAL PS06 anti-surge series. D6/D7 are SMAJ5.0A on the AC
coupling nodes, followed by R2/R3 and the transceiver's internal rail clamps,
as described in Chipanalog section 11.1.

C10 is 22 µF / 25 V in 1210, providing capacitance margin for absorbing
residual surge current at VCC.

Coupling-capacitor effective capacitance at bus bias, buck stability and thermal behavior remain bench release checks.

## Parts outside the fitted PCB BOM

JP1 needs one **2.54 mm shunt**, [BOOMELE C5305](https://www.lcsc.com/product-detail/C5305.html),
in addition to its two-pin header. It is listed as an accessory in the sourcing
manifest. Fit it for P1/P2-powered operation.

Test points, mounting holes and the RS logo are PCB features and do not require component purchases.

External assemblies not implied by the PCB order list:

- Cable housings/crimp contacts

## Source documents and maintenance

The reviewed manufacturer PDFs are in [docs/lcsc](../../docs/lcsc/): CA-IF42088,
AP63203, CA-IS3720, TS5215A, MNR6028, SMBJ TVS and the 1812 capacitor.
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
