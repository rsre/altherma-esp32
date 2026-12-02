# HBS-001: External loads on VCC while a buck converter uses VRAW

**Status: buck-powered HBS logic implemented; added guard removed; bench validation pending.**

Recorded and implemented 2 December 2026. This is a response to manufacturer
supply guidance, not a measured failure. The editable, consolidated schematic
is authoritative. The PCB has been synchronized without adding tracks, vias
or pours; the restored direct DIN/RST connections still need routing.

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
| Removed DIN/RST buffer | Former U7, 74LVC2G126DC-Q100H | Removed with its supporting guard parts |
| Removed controller-rail supervisor | Former U8, TPS3808G33DBVR | Removed with its supporting guard parts |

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
C15–C18 remain local 100 nF bypasses. Opening JP1 leaves the HBS sides of U5/U6 powered when the buck
is valid, while removing controller and guard power.

U2.17, C9/C10 and R6's receiver-threshold divider remain on **5 V HBS_VCC**.
U2.19 remains tied to VRAW to enable the internal regulator. Moving the
threshold divider to 3.3 V would change analogue receive thresholds.
The VCC net contains only U2.17, C9.1, C10.1 and R6.1. The guard's
R19/R22 input-bias resistors are removed, along with U7/U8. External ICs
and the DOUT pull-up use the buck supply.

Both grounds of each HBS isolator remain **GND**. The shared P1/P2 power
return still bypasses whole-system galvanic isolation. **X10A_GND remains
separate**; X10A supply and isolation circuits are unchanged.

## Direct signal connections and removed guard

U5.7 connects directly to U2.2 (HBS_DIN). U5.6 connects directly to U2.3
(HBS_RST). R11 remains 20 kΩ from P1P2_ENABLE to switched +3V3. GPIO0 is
active LOW for transmission and must initialize HIGH before its output is enabled.

The preceding implementation added U7 (74LVC2G126DC-Q100H), U8
(TPS3808G33DBVR), R17/R18/R19/R22 and C19/C22 for power-transition gating.
Those eight parts have now been removed at the user's request to simplify
the circuit. The schematic, PCB, recipes, BOM and checks follow the direct
connections. No replacement guard or new regulator is fitted.

## Recorded power-transition uncertainty

CA-IS3720HS defaults HIGH on loss of its input-side supply **while its
output-side supply is valid**. Its functional table marks outputs
undetermined when the output-side supply is unpowered and warns about
input-protection-diode back-powering.
[CA-IS372x table 9-1, printed page 18](https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250123/CAIS372xdatasheetVersion1.08en20241217.pdf#page=18),
[local copy](../../docs/lcsc/CA-IS3720.pdf).

A fully unpowered board does not present the same case as loss of the buck
rail while U2 still receives bus power. VCC can be present while 3.3 V is
starting or collapsing. R11 biases U5's input, rather than U2's RST pin.
The direct interface therefore does not establish a guaranteed RST HIGH
through every power transition. No unintended transmission or other failure
has been measured on this hardware; the removed guard was precautionary.
Its omission records an unverified behavior, not a demonstrated fault or a
claim that the two particular guard ICs are mandatory.

## Logic basis and remaining validation

CA-IS3720 supports 2.5–5.5 V supplies. At 3.3 V the stated HIGH output is
at least VDDO − 0.4 V. CA-IF42088 requires HIGH at 1.4 V and LOW at 0.4 V.
The isolator's full-load maximum LOW is also 0.4 V, so its full-load limit
alone establishes no additional LOW noise margin. Actual DIN/RST input
loading is small; measure levels with the final hardware and conditions.
DOUT is open drain and R16 follows U6's input supply. R16 remains 20 kΩ;
its rise time and leakage margin at 9.6 kbit/s remain to be checked.

Fresh-netlist checks cover the five moved connections, direct DIN/RST,
retained VCC bias, UART and separate X10A ground. ERC, PCB parity and DRC
results are saved in `review/`. Source regeneration is checked in a temporary
copy; edited native sources are not regenerated. Existing unrelated PCB
placement and copper are retained; no tracks, vias or pours were added.

Remaining hardware work is routing the direct DIN/RST paths and measuring
power sequencing, signal levels, pull-up rise time and Daikin bus current
allowance. Observe VRAW, VCC, both 3.3 V rails, DIN and RST during startup,
shutdown, brownout, JP1 changes, reset and Wi-Fi load transients. Record
results before treating HBS-001 as electrically validated.

J3's 3.3 V pin is a reference, not an alternate power input. The normal
configuration uses the P1/P2 supply and JP1.
