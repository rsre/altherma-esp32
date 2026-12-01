# LCSC sourcing

All **88 fitted PCB component references** have an exact manufacturer part
number and LCSC order code, grouped into **39 purchasing lines**. The selections
were checked on **28 November 2026 (Europe/Madrid)** using LCSC's product-page
inventory data. The exact UTC timestamp, immediate stock, minimum quantities,
package specifications, datasheet URLs and source-page hashes are recorded in
[lcsc-parts.json](lcsc-parts.json). H8 module, HBS isolator, AP63203 and onboard pump-relay selections carry their own later check timestamps. Stock is a dated snapshot; recheck before
ordering a batch. No stock is reserved by this design.

Use [review/lcsc-bom.csv](review/lcsc-bom.csv) for grouped ordering and
[review/bom.csv](review/bom.csv) for individual references. The schematic and
PCB footprints carry hidden `Manufacturer`, `MPN`, `LCSC` and `LCSC URL` fields.
These selections concern LCSC's distributable parts; they do not establish
JLCPCB assembly availability or assembly-service eligibility.

The five temperature branches use J3–J7 with R61–R65. The two
additional branches reuse the existing JST EH connector and 100 Ω resistor
selections, sharing the existing purchasing lines.

The onboard pump relay uses GPIO22 through a new AO3400A MOSFET driver.
K1, Q4 and J10 were checked on 1 December 2026: immediate LCSC stock was
57, 566345 and 1165 respectively. Their own UTC timestamps and source hashes
are recorded in the manifest. C40/C41, D8 and R49 reuse existing selections.
See [pump relay wiring and validation limits](PUMP-RELAY.md). U6, R30, R31, C33 and J13 are omitted from the BOM.

## Substitutions that affect the design

| References | Selected part | LCSC | Design consequence |
| --- | --- | --- | --- |
| U1 | Espressif ESP32-C6-MINI-1-H8 | [C42403058](https://www.lcsc.com/product-detail/C42403058.html) | 8 MB flash; −40 to +105 °C module rating; same MINI-1 pinout, footprint and GPIO map |
| U2 | Chipanalog CA-IF42088 | [C39673499](https://www.lcsc.com/product-detail/C39673499.html) | Replaces MAX22088; verified QFN24 land pattern; R15 = 180 kΩ on DTA pin 24 |
| U15, U16 | Chipanalog CA-IS3720HS | [C428882](https://www.lcsc.com/product-detail/C428882.html) | Same fitted two-channel parts as Greg Davill; default HIGH, 2.5–5.5 V supplies; separate 3.3 V and HBS VCC supply pins |
| U3 | Diodes AP63203WU-7 | [C780769](https://www.lcsc.com/product-detail/C780769.html) | Fixed 3.3 V buck replaces the 5 V buck plus LDO; same TSOT26 pinout and land pattern |
| D5 | MDD SMBJ16A | [C2993982](https://www.lcsc.com/product-detail/C2993982.html) | Replaces SMBJ24A; 16 V standoff / 26 V tabulated clamp for the CA part’s 28 V absolute maximum |
| L1 | MetalLions MNR6028T4R7MT | [C18222083](https://www.lcsc.com/product-detail/C18222083.html) | 4.7 µH ±20%, Isat ≥3 A, DCR ≤39 mΩ; manufacturer land dimensions |
| SW1, SW2 | SHOU HAN TS5215A 160gf | [C412369](https://www.lcsc.com/product-detail/C412369.html) | New manufacturer-sized lands; top two contacts common, bottom two contacts common |
| C1–C4 | PSA FS43X226K500ERG | [C22388553](https://www.lcsc.com/product-detail/C22388553.html) | Retains 22 µF / 50 V X7R; footprint grows from 1210 to 1812 |
| K1 | Omron G5RL-1A-E-HR-DC5 | [C113250](https://www.lcsc.com/product-detail/C113250.html) | 5 V / 80 mA coil, normally-open high-inrush contacts; six-pin manufacturer footprint |
| Q4 | Alpha & Omega AO3400A | [C20917](https://www.lcsc.com/product-detail/C20917.html) | Logic-level MOSFET replaces the relay-input NPN; G/S/D = 1/2/3; R49 now 100 Ω, R50 remains 100 kΩ; R51 removed |
| J10 | KEFA KF128-7.62-2P | [C474956](https://www.lcsc.com/product-detail/C474956.html) | 7.62 mm mains screw terminal replaces the three-pin relay-module connector; live input / switched-live output |
| Q5 | Nexperia PMBT3904,215 | [C8667](https://www.lcsc.com/product-detail/C8667.html) | Pump PWM only; unchanged SOT23 base/emitter/collector mapping |

U5 ISO6721BDR ([C5216430](https://www.lcsc.com/product-detail/C5216430.html))

## Electrical checks behind the selections

U1's H8 selection uses the same pin definitions and recommended land pattern
as the N4 in the [Espressif module datasheet](https://documentation.espressif.com/esp32-c6-mini-1_mini-1u_datasheet_en.pdf).
The 3.3 V supply, reset/boot circuitry, antenna exclusion and routing are retained.
Firmware must configure 8 MB flash and a matching partition table to use the
additional capacity. The higher module temperature rating does not establish
the board's operating temperature range. LCSC's live product-page inventory
reported 295 immediately available units at the U1 check timestamp in the manifest.

CA-IF42088 is not treated as a generic label replacement for MAX22088. Its
manufacturer datasheet identifies pad 24 as **DTA**, rather than NC. At the
9.6 kbit/s target, the recommended DTA resistance is 120–200 kΩ; R15 = 180 kΩ
sets a nominal 180 µs dynamic-termination interval. U15 drives DIN/RST at HBS_VCC;
DOUT remains open drain and uses R16 to HBS_VCC ahead of U16. The 100 nF active-inductor
capacitors, threshold divider, 62 kΩ slew resistor and 330 µF VRAW reservoir
are retained. The CA part specifies up to 300 mA from its active inductor and
90 mA from its internal VCC LDO. These are device limits, not Daikin-port
current ratings.

U15 and U16 use the exact C428882 part in [Greg Davill's assembly BOM](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/BOM-hb-bob-r1p0.csv).
The [manufacturer datasheet](../../docs/lcsc/CA-IS3720.pdf) identifies the
SOIC8 pin map (1 VDDA, 2 VI1, 3 VI2, 4 GNDA, 5 GNDB, 6 VO2, 7 VO1, 8 VDDB),
2.5–5.5 V supplies and HIGH default outputs on input-power loss. U15 carries
DIN and RST toward U2; U16 carries DOUT back to the MCU, with its spare input
grounded and spare output unconnected. C15-C18 are 100 nF local bypasses.
R16 = 20 kΩ pulls DOUT up to HBS_VCC. GPIO3 now directly drives U15 pin 3,
with R11 = 20 kΩ pulling the input up to 3.3 V during reset. Q6, R54 and R55
are removed. LOW enables transmission; HIGH disables it. Firmware must
initialize GPIO3 HIGH before enabling its output. The existing power return joins
both isolator grounds; this is not whole-board galvanic isolation.
The manifest records the new part's own stock timestamp and source hash.

The CA part has a **28 V absolute maximum** on HP/VRAW. D5 is **SMBJ16A** (16 V standoff,
26 V maximum tabulated clamp at the rated 10/1000 µs pulse). This selection
assumes the rectified bus stays at or below 16 V during normal operation;
confirm this on the exact unit. Measure actual clamp voltage, temperature
effects and layout overshoot against the 28 V limit. The tabulated TVS value
alone does not establish protection for every surge waveform.

P1/P2 powers the controller; X10A supplies only its isolated UART side.
The USB connector, isolated converter, USB data isolator and qualification
circuits have been removed from the schematic, PCB and purchasing lists.
Firmware installation uses J15 UART0 with a 3.3 V logic adapter.

U3 now uses AP63203WU-7 for direct 3.3 V conversion. U7, D11, C30 and C34
and the LDO copper spreader are removed. JP3 connects +3V3_BUCK to +3V3;
feedback stays on +3V3_BUCK before the jumper. C13/C14 retain 2 × 22 µF
ceramic output capacitance, with C35 providing 22 µF local bypass after JP3.
The existing 4.7 µH inductor is within the manufacturer’s 2.2–10 µH application
range; Table 2 gives 3.9 µH as a typical AP63203 choice. At 24 V input,
4.7 µH gives about 0.55 A nominal ripple at 1.1 MHz. The 4 ms soft start
charges 76 µF nominal combined output/MCU bulk capacitance at about 63 mA
before load current (bias and tolerance reduce actual capacitance). Verify
startup, ripple and Wi-Fi/sensor load transients on hardware.

LCSC’s live product page reported **zero immediate stock** for C780769 at the
new record’s timestamp. Recheck or obtain that exact MPN before ordering;
the older selection timestamps remain unchanged.

R1 uses Vishay's pulse-withstanding 0.75 W CRCW1206-HP series; R2/R3 use the
0.5 W UNI-ROYAL PS06 anti-surge series. D6/D7 remain SMAJ5.0A on the AC
coupling nodes, followed by R2/R3 and the transceiver's internal rail clamps,
as described in Chipanalog section 11.1.

C10 grows to the existing 22 µF / 25 V 1210 selection used for C35, giving
more capacitance margin for absorbing residual surge current at VCC.

Capacitor voltage ratings are preserved or increased.

Coupling-capacitor effective capacitance at bus bias, buck stability and thermal behavior remain bench release checks.

## Parts outside the fitted PCB BOM

JP3 needs one **2.54 mm shunt**, [BOOMELE C5305](https://www.lcsc.com/product-detail/C5305.html),
in addition to its two-pin header. It is listed as an accessory in the sourcing
manifest. Fit it for P1/P2-powered operation.

Test points, mounting holes and the RS logo are PCB features and do not require component purchases.

External assemblies not implied by the PCB order list:

- Cable housings/crimp contacts
- DS18B20 probes
- External regulated 5 V coil supply
- Mains fuse/holder, disconnect, neutral/PE terminals, enclosure and strain relief
- Pump

## Source documents and maintenance

The reviewed manufacturer PDFs are in [docs/lcsc](../../docs/lcsc/): CA-IF42088,
AP63203, CA-IS3720, TS5215A, MNR6028, SMBJ TVS, the 1812 capacitor, G5RL,
AO3400A and KF128. The WITA manual is in [docs/pump](../../docs/pump/).
PDFs for removed USB components and the former LDO are retained as historical references.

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
