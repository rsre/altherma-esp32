# LCSC sourcing — revision 0.6

All **145 fitted PCB component references** have an exact manufacturer part
number and LCSC order code, grouped into **53 purchasing lines**. The selections
were checked on **28 November 2026 (Europe/Madrid)** using LCSC's product-page
inventory data. The exact UTC timestamp, immediate stock, minimum quantities,
package specifications, datasheet URLs and source-page hashes are recorded in
[lcsc-parts.json](lcsc-parts.json). New USB selections carry their own later check timestamps. Stock is a dated snapshot; recheck before
ordering a batch. No stock is reserved by this design.

Use [review/lcsc-bom.csv](review/lcsc-bom.csv) for grouped ordering and
[review/bom.csv](review/bom.csv) for individual references. The schematic and
PCB footprints carry hidden `Manufacturer`, `MPN`, `LCSC` and `LCSC URL` fields.
These selections concern LCSC's distributable parts; they do not establish
JLCPCB assembly availability or assembly-service eligibility.

## Substitutions that affect the design

| References | Selected part | LCSC | Design consequence |
|---|---|---|---|
| U1 | Espressif ESP32-C6-MINI-1-N4 | [C5736265](https://www.lcsc.com/product-detail/C5736265.html) | C6 module and GPIO map retained |
| U2 | Chipanalog CA-IF42088 | [C39673499](https://www.lcsc.com/product-detail/C39673499.html) | Replaces MAX22088; verified QFN24 land pattern; R15 = 180 kΩ on DTA pin 24 |
| U7 | Diodes AP2114H-3.3TRG1 | [C150716](https://www.lcsc.com/product-detail/C150716.html) | Low-dropout 3.3 V / 1 A regulator; H pinout 1 GND, 2/tab OUT, 3 IN; C35 increased to 22 µF |
| D5 | MDD SMBJ16A | [C2993982](https://www.lcsc.com/product-detail/C2993982.html) | Replaces SMBJ24A; 16 V standoff / 26 V tabulated clamp for the CA part’s 28 V absolute maximum |
| L1 | MetalLions MNR6028T4R7MT | [C18222083](https://www.lcsc.com/product-detail/C18222083.html) | 4.7 µH ±20%, Isat ≥3 A, DCR ≤39 mΩ; manufacturer land dimensions |
| J14 | SHOU HAN TYPE-C 16PIN 2MD(073) | [C2765186](https://www.lcsc.com/product-detail/C2765186.html) | Replaces unavailable GCT connector; pin mapping, locating holes and shell slots checked against drawing |
| SW1, SW2 | SHOU HAN TS5215A 160gf | [C412369](https://www.lcsc.com/product-detail/C412369.html) | New manufacturer-sized lands; top two contacts common, bottom two contacts common |
| C1–C4 | PSA FS43X226K500ERG | [C22388553](https://www.lcsc.com/product-detail/C22388553.html) | Retains 22 µF / 50 V X7R; footprint grows from 1210 to 1812 |
| C30 | Rubycon 16ZLH470MEFC8X11.5 | [C109066](https://www.lcsc.com/product-detail/C109066.html) | 470 µF rating increased from 10 V to 16 V; same 8 mm body and 3.5 mm lead pitch |
| Q1–Q6 | Nexperia PMBT3904,215 | [C8667](https://www.lcsc.com/product-detail/C8667.html) | Same SOT23 base/emitter/collector mapping as the previous MMBT3904 |

U3 AP63205WU-7 ([C2071056](https://www.lcsc.com/product-detail/C2071056.html)),
U5 ISO6721BDR ([C5216430](https://www.lcsc.com/product-detail/C5216430.html)),
U6 TCA9534PWR ([C783615](https://www.lcsc.com/product-detail/C783615.html)) and
U8 USBLC6-2SC6 ([C7519](https://www.lcsc.com/product-detail/C7519.html)) remain.
The genuine JST EH headers keep their original land patterns.

## Electrical checks behind the selections

CA-IF42088 is not treated as a generic label replacement for MAX22088. Its
manufacturer datasheet identifies pad 24 as **DTA**, rather than NC. At the
9.6 kbit/s target, the recommended DTA resistance is 120–200 kΩ; R15 = 180 kΩ
sets a nominal 180 µs dynamic-termination interval. DIN/RST accept 3.3 V logic;
DOUT remains open drain with its 3.3 V pull-up. The 100 nF active-inductor
capacitors, threshold divider, 62 kΩ slew resistor and 330 µF VRAW reservoir
are retained. The CA part specifies up to 300 mA from its active inductor and
90 mA from its internal VCC LDO. These are device limits, not Daikin-port
current ratings. Validate threshold, termination timing and waveform margins
on the actual P1/P2 bus.

The CA part has a **28 V absolute maximum** on HP/VRAW. The previous
SMBJ24A can clamp at 38.9 V, so D5 is changed to **SMBJ16A** (16 V standoff,
26 V maximum tabulated clamp at the rated 10/1000 µs pulse). This selection
assumes the rectified bus stays at or below 16 V during normal operation;
confirm this on the exact unit. Measure actual clamp voltage, temperature
effects and layout overshoot against the 28 V limit. The tabulated TVS value
alone does not establish protection for every surge waveform. A higher bus
voltage requires redesigning the input protection, not refitting SMBJ24A.

Revision 0.6 retains P1/P2 controller power and isolated X10A data. The former
X10A converter reference **U4 is now a USB-powered converter**, and R79 is its
minimum load. U9 ADuM3160BRWZ-RL ([C284149](https://www.lcsc.com/product-detail/C284149.html))
isolates USB data; it does not transfer power internally despite some distributor
metadata saying otherwise. U4 WRB0505S-3WR2 ([C7500948](https://www.lcsc.com/product-detail/C7500948.html))
provides regulated isolated 5 V / 600 mA, with R79 providing at least the 30 mA
minimum load. R80–R83 are 24 Ω / 1% per ADI's full-speed reference circuit.

U10 LM393LVDR ([C2866330](https://www.lcsc.com/product-detail/C2866330.html)) monitors
both CC pins with open-drain outputs tied together. The LV variant has specified
low-voltage operation, ±3 mV offset over temperature and a high-impedance
power-on reset; LM393 and LM393B are not approved substitutions. U11 AP2112K-3.3TRG1
([C51118](https://www.lcsc.com/product-detail/C51118.html)) powers host-side USB
logic and the threshold divider. U12 TPS2552DBVR ([C46506](https://www.lcsc.com/product-detail/C46506.html))
has **active-low enable** and a 22.1 kΩ ILIM resistor (nominal ~1.17 A). TPS2553
has the opposite enable polarity and must not be fitted.

Revision 0.6 adds U13 TPS3808G09DBVR ([C24584](https://www.lcsc.com/product-detail/C24584.html))
and U14 SN74LVC1G126DBVR ([C7834](https://www.lcsc.com/product-detail/C7834.html)).
The supervisor monitors VBUS at 4.20 V nominal through a 40 kΩ / 10 kΩ
divider and releases its reset after at least 12 ms.
This also covers slow input ramps.
The active-high-OE buffer isolates the CC decision from the power switch during
startup. R75 = 100 kΩ pulls READY to the filtered supervisor supply; R76 + R84
provide 110 kΩ to ground. R78 = 1 kΩ / C49 = 1 µF slow that supply's rise and
R77 = 10 kΩ holds the switch disabled when U14 is high impedance. These parts
retain continuous current-advertisement monitoring; no host-side MCU is used.

The 20 kΩ + 20 kΩ / 10 kΩ divider sets 0.66 V nominal. The engineering
corner check assumes host 3.3 V within ±2%, 1% resistors plus 100 ppm/°C drift
over −40…85°C, and conservative comparator error/bias bounds. Qualification
must remain between default-current CC (up to 0.61 V) and 1.5 A CC (from 0.70 V).
Validate the assumed regulator error, threshold, source-current changes and
startup behavior over temperature; this is not a Type-C certification result.

USB-only power requires a source advertising at least 1.5 A and ≥4.75 V at the
loaded connector. The switched converter must receive ≥4.5 V. Budget 550 mA
total on the controller's 3.3 V rail; allow ~34 mA for R79 and regulator quiescent
current within the converter's 600 mA output limit. Nominal input demand is
about 0.9 A at this load under conservative efficiency assumptions, below the
switch limit and 1.5 A advertisement. Check actual efficiency, capacitor
charging, radio bursts and LDO heating. USB-A/default-current ports can carry
isolated data while P1/P2 powers the controller; U4 remains off.

AP2114**H** uses the existing SOT223 pad assignment. AP2114**HA** has a different
pinout and must not be fitted. Its output requires at least 4.7 µF effective
capacitance; C35 uses 22 µF / 25 V X7R in 1210 to leave bias/tolerance margin.
The USB/P1/P2 diode OR and regulator copper spreader remain. Verify LDO
heating and voltage margin under the intended enclosure conditions.

R1 uses Vishay's pulse-withstanding 0.75 W CRCW1206-HP series; R2/R3 use the
0.5 W UNI-ROYAL PS06 anti-surge series. Their selection does not certify the
whole board against a surge standard. D6/D7 remain SMAJ5.0A on the AC
coupling nodes, followed by R2/R3 and the transceiver's internal rail clamps,
as described in Chipanalog section 11.1. A direct comparison between the
TVS clamp and the pin absolute maximum does not describe this topology.
C10 grows to the existing 22 µF / 25 V 1210 selection used for C35, giving
more capacitance margin for absorbing residual surge current at VCC.
Capacitor voltage ratings are preserved or increased. Coupling-capacitor effective capacitance at bus bias, buck
stability and thermal behavior remain bench release checks.

## Parts outside the fitted PCB BOM

JP3 needs one **2.54 mm shunt**, [BOOMELE C5305](https://www.lcsc.com/product-detail/C5305.html),
in addition to its two-pin header. It is listed as an accessory in the sourcing
manifest. Fit it for P1/P2-powered operation. Test points, mounting holes and
the RS logo are PCB features and do not require component purchases.

Cable housings/crimp contacts, DS18B20 probes, external relay modules and the
pump are external assemblies. They are not implied by the PCB order list.

## Source documents and maintenance

The reviewed manufacturer PDFs are in [docs/lcsc](../../docs/lcsc/): CA-IF42088,
AP2114, USB connector, TS5215A, MNR6028, SMBJ TVS and the 1812 capacitor.
USB isolation references also include ADuM3160, LM393LV, AP2112, TPS2552,
TPS3808, SN74LVC1G126 and
the EVISUN WRB package/power specification. The WRB is fitted only in the USB
power path in revision 0.6.
LCSC part pages and datasheet URLs for every other selected line are in the
manifest. This design uses these manufacturer documents for electrical and
package compatibility, rather than a distributor's similarity score.

To reapply the existing reviewed selections without regenerating sheet wiring:

```sh
python3 hardware/tools/lcsc_bom.py
```

The normal design generator also applies these selections. This tool does not
refresh stock or approve a different MPN. Replacing a part requires checking
its ratings, pinout and mechanical drawing, updating the manifest/recipes and
PCB as needed, and repeating ERC/DRC and schematic parity checks.
