# HBS-001: External loads on VCC while a buck converter uses VRAW

**Status: implemented in schematic and PCB connectivity; bench validation pending.**

Recorded and implemented 2 December 2026. This is a response to manufacturer
supply guidance, not a measured failure. The editable, consolidated schematic
is authoritative. The PCB has been synchronized without adding tracks, vias
or pours; the new guard connections still need routing.

## Finding and source evidence

| Rail | CA-IF42088 function |
| --- | --- |
| VRAW, U2.18 | Bus-derived active-inductor output; voltage depends on bus and load; specified capability up to 300 mA |
| VCC, U2.17 | Nominal 5 V output of the internal LDO supplied from VRAW; specified external-load capability up to 90 mA |

These are device capabilities under specified conditions, not independent
current budgets or guaranteed current available from the Daikin port.
CA-IF42088 datasheet **§10.3, printed page 14**, advises against powering
external loads from VCC when an external LDO or DC/DC converter uses VRAW.
The original circuit powered HBS-side isolators from VCC while U3 used VRAW.
A small load does not establish an exception to that guidance.
[Manufacturer datasheet](https://www.chipanalog.com/Public/Uploads/uploadfile/files/20250215/CAIF42088datasheetVersion1.00cn.pdf#page=14),
[local copy](../../docs/lcsc/CA-IF42088.pdf).

Greg Davill's HBS r1.0/controller r1p1 combination uses the original arrangement:
VRAW feeds the controller AOZ1280 buck, while VCC powers HBS-side isolators,
the activity buffer and indicator circuitry. This was checked against the
[HBS schematic](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/hb-bob-r1p0.pdf)
and [controller schematic](https://github.com/gregdavill/daikin-esp/blob/main/pcb/esp-daikin/esp-daikin-r1p1-sch.pdf).
The MAX22088 datasheet gives this explicit instruction on printed page 13:

> Do not use VCC to power external loads if an external LDO or DC-DC converter is connected at VRAW.

[MAX22088 manufacturer datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088.pdf#page=13).

Greg's working hardware is evidence of operation in his setup, not an
exemption from manufacturer guidance. The cited guidance does not explain
the failure mechanism; instability, overheating or communication failure
has not been demonstrated in our hardware.

## Reference mapping

| Function | Current consolidated schematic | Former generated reference |
| --- | --- | --- |
| HBS transceiver | U2, CA-IF42088 | U2 |
| 3.3 V buck | U3, AP63203WU-7 | U3 |
| X10A isolator | U4, ISO6721BDR | U5 |
| HBS transmit/RST isolator | U5, CA-IS3720HS | U15 |
| HBS receive isolator | U6, CA-IS3720HS | U16 |
| Controller power jumper | JP1 | JP3 |
| Programming UART header | J3 | J15 |
| DIN/RST buffer | U7, 74LVC2G126DC-Q100H | Newly fitted; former LDO U7 was removed |
| Controller-rail supervisor | U8, TPS3808G33DBVR | Newly fitted |

Metadata, recipes, BOM and validation now follow these visible references.
The old unreferenced peripheral sheet files are not part of the active flat
schematic and must not be used to infer current connectivity.

## Implemented supply change

Reuse **+3V3_BUCK before JP1** for the HBS-side digital circuits. There is
no additional regulator or isolated power converter.

| Connection | Previous supply | Implemented supply |
| --- | --- | --- |
| U5.8, HBS-side output supply | HBS_VCC | +3V3_BUCK |
| C16.1, U5 output-side bypass | HBS_VCC | +3V3_BUCK |
| U6.1, HBS-side input supply | HBS_VCC | +3V3_BUCK |
| C17.1, U6 input-side bypass | HBS_VCC | +3V3_BUCK |
| R16.1, 20 kΩ DOUT pull-up | HBS_VCC | +3V3_BUCK |

U5.1, U6.8, C15/C18, R11 and the ESP32 remain on switched **+3V3 after JP1**.
The new guard also uses this switched rail. C15–C18 remain local 100 nF
bypasses. Opening JP1 leaves the HBS sides of U5/U6 powered when the buck
is valid, while removing controller and guard power.

U2.17, C9/C10 and R6's receiver-threshold divider remain on **5 V HBS_VCC**.
U2.19 remains tied to VRAW to enable the internal regulator. Moving the
threshold divider to 3.3 V would change analogue receive thresholds.
The only additional VCC connections are **R19/R22**, local 100 kΩ DIN/RST
input-bias resistors. No external IC power input or DOUT pull-up uses VCC.
This is not zero loading on VCC: confirm the manufacturer's distinction
between transceiver-local bias and external system loads if clarification
is required. The MAX22088/CA-IF42088 application already uses VCC for the
local threshold network and internal-clamp reservoir.

Both grounds of each HBS isolator remain **GND**. The shared P1/P2 power
return still bypasses whole-system galvanic isolation. **X10A_GND remains
separate**; X10A supply and isolation circuits are unchanged.

## Why changing the five supply connections alone was insufficient

CA-IS3720HS HIGH-default behavior needs a valid output-side supply. When
that supply is absent its output state is undefined; the functional table
also warns about back-powering through input protection diodes.
[CA-IS372x functional table, printed page 18](https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250123/CAIS372xdatasheetVersion1.08en20241217.pdf#page=18),
[local copy](../../docs/lcsc/CA-IS3720.pdf).

VCC can exist while the buck is starting or collapsing. RST LOW enables
transmission; U2 must not depend on an undefined U5 output in that interval.
R11 pulls **U5's input** HIGH, not U2's RST pin. Firmware cannot enforce
levels while its own supply is invalid. Pulling an unpowered U5 output up
to 5 V directly would require an injection/back-power analysis.

## Implemented hardware guard

U7 isolates U5's outputs from the transceiver inputs while disabled or
unpowered. U8 supervises the controller rail and ESP_EN.

| Pin / component | Connection and purpose |
| --- | --- |
| U5.7 → U7.2 | HBS_DIN_ISO, buffered transmit data |
| U5.6 → U7.5 | HBS_RST_ISO, buffered active-LOW transmit enable |
| U7.6 → U2.2 | HBS_DIN; R19 = 100 kΩ to HBS_VCC gives idle HIGH |
| U7.3 → U2.3 | HBS_RST; R22 = 100 kΩ to HBS_VCC gives transmit disabled |
| U7.1 and U7.7 | Common active-HIGH output enable, HBS_DRIVE_OK |
| U8.1 | Open-drain RESET_N drives HBS_DRIVE_OK |
| U8.3 | MR_N follows ESP_EN, so reset disables the buffer |
| U8.5 and U8.6 | Sense and supply from +3V3; G33 threshold nominally 3.07 V |
| U8.4 | CT intentionally unconnected; 20 ms typical release delay |
| R17 / R18 | 10 kΩ to +3V3 / 100 kΩ to GND on HBS_DRIVE_OK |
| U7.8 / U7.4 | +3V3 / GND; C19 = 100 nF bypass |
| U8.6 / U8.2 | +3V3 / GND; C22 = 100 nF bypass |

U7 is specifically **Nexperia 74LVC2G126DC-Q100H**, VSSOP8/SOT765-1.
Its Schmitt inputs tolerate the slow open-drain enable edge; its disabled
outputs tolerate up to 5.5 V and its Ioff circuitry supports partial power
down. These properties are required; a similarly named buffer from another
manufacturer is not automatically equivalent.
[Manufacturer datasheet](https://assets.nexperia.com/documents/data-sheet/74LVC2G126_Q100.pdf),
[local copy](../../docs/lcsc/74LVC2G126-Q100.pdf).

U8 is **TPS3808G33DBVR**, SOT23-6, with active-LOW manual reset and open-drain
reset output. A valid rail and released ESP_EN allow the reset output to
release after its delay. R17 then enables both buffers. R18 defines LOW
when the enable pull-up has no supply. Disabled/unpowered U7 leaves R19/R22
to hold DIN/RST HIGH, including with JP1 open. The guard preserves the
firmware's **active-LOW GPIO3 convention**.
[Manufacturer datasheet](https://www.ti.com/lit/ds/symlink/tps3808.pdf),
[local copy](../../docs/lcsc/TPS3808.pdf).

## Logic and loading basis

CA-IS3720 accepts 2.5–5.5 V supplies. At 3.3 V its stated HIGH output is at
least VDDO − 0.4 V, above U7's input HIGH requirement. DOUT is open drain,
so R16 follows U6's input supply. R16 remains 20 kΩ; verify its rise time
and leakage at the 9.6 kbit/s target.

CA-IF42088 DIN/RST specify HIGH at 1.4 V and LOW at 0.4 V. Each 100 kΩ
pull-up sinks about 50 µA when driven LOW at nominal 5 V. Including input
leakage, this remains below U7's 100 µA LOW-output test load, for which the
3.3 V electrical table gives a maximum LOW of 0.1 V. The buffers avoid relying
on the isolator's full-load 0.4 V LOW limit meeting the transceiver limit
with no additional margin.

Using a conservative 10 µA disabled/unpowered output leakage plus 1 µA
transceiver input leakage, a 100 kΩ ±1% pull-up drops at most about 1.11 V.
At VCC = 4.5 V that leaves approximately 3.39 V, above the 1.4 V HIGH
requirement. R17/R18 give approximately 3.0 V on a healthy 3.3 V rail,
above the buffer's 2.0 V input HIGH requirement.

The 5 V pull-ups supply small currents into the buffer output when it is
enabled HIGH at 3.3 V; the powered controller rail must absorb that load.
They do not feed a powered-down output protection diode through a simple
unprotected buffer: U7's specified Ioff/high-impedance behavior is essential.
These static estimates do not establish transient sequencing performance.

## Validation and remaining work

Fresh-netlist pin-group checks verify the five moved connections, the guard,
retained VCC bias, UART paths and separate X10A ground. ERC, PCB parity and
DRC results are in `review/`. Source regeneration is checked in a temporary
copy; it is not run over the edited flat schematic or manually routed board.
No new PCB routing was added. Existing isolator-supply copper was reassigned
where still valid, and obsolete direct U5-to-U2 DIN/RST traces were removed.

Before closing HBS-001:

1. Route and review the new guard, local bypasses and bias paths.
2. Check retained VCC bias loading against manufacturer guidance, seeking
   clarification if the distinction remains ambiguous.
3. Measure VRAW, VCC, +3V3_BUCK, +3V3, DIN and RST during slow/fast ramps,
   brownout, shutdown, supply interruption/recovery, JP1 changes, reset and
   Wi-Fi load transients. Include the supervisor's propagation delay and
   rapid supply collapse; do not infer glitch-free behavior from ERC/DRC.
4. Check for back-powering, unintended bus drive, receive pull-up rise time,
   logic margins and real Daikin current allowance on the target D6V7.
5. Record hardware results and close the issue only when these pass.

J3's 3.3 V pin is a reference, not an alternate power input. The sequencing
analysis assumes the normal P1/P2 supply and JP1 configuration. Arbitrary
external rail injection is not validated by this circuit change.
