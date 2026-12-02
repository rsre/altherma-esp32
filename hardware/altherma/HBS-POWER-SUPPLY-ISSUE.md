# HBS-001: External loads on VCC while a buck converter uses VRAW

**Status: open — proposed change, not implemented or validated.**

Recorded 2 December 2026. This note documents a datasheet-guidance concern and
an alternative supply arrangement. It does not record a measured failure.
The schematic, PCB, circuit recipes and BOM have not been changed for this
proposal. PCB routing is outside this documentation task.

## Finding and source evidence

The CA-IF42088 provides two different power rails:

| Rail | Function |
| --- | --- |
| VRAW, U2 pin 18 | Bus-derived output of the active-inductor circuit; voltage varies with bus voltage and load; specified capability up to 300 mA |
| VCC, U2 pin 17 | Nominal 5 V output of the internal linear regulator supplied from VRAW; specified external-load capability up to 90 mA |

These are device capabilities under specified conditions, not guaranteed
available current from the Daikin port or independent current budgets.
CA-IF42088 datasheet **§10.3, printed page 14**, advises against powering
external loads from VCC when an external LDO or DC/DC converter uses VRAW.
The simultaneous presence of our external buck and VCC-powered isolators
therefore needs review. The load being small does not establish an exception
to the guidance. [CA-IF42088 manufacturer datasheet](https://www.chipanalog.com/Public/Uploads/uploadfile/files/20250215/CAIF42088datasheetVersion1.00cn.pdf#page=14),
[local copy](../../docs/lcsc/CA-IF42088.pdf).

Greg Davill's HBS r1.0/controller r1p1 combination uses the same arrangement:
VRAW feeds the controller's AOZ1280 buck, while VCC powers the HBS sides of
the two CA-IS3720 isolators, the activity buffer and indicator circuitry.
This was checked by tracing the published
[HBS schematic](https://github.com/gregdavill/daikin-esp/blob/main/pcb/hb-bob/hb-bob-r1p0.pdf)
and [controller schematic](https://github.com/gregdavill/daikin-esp/blob/main/pcb/esp-daikin/esp-daikin-r1p1-sch.pdf).
His MAX22088 datasheet has an explicit instruction on printed page 13:

> Do not use VCC to power external loads if an external LDO or DC-DC converter is connected at VRAW.

[MAX22088 manufacturer datasheet, Internal Voltage Regulator](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX22088.pdf#page=13).

This is a concern shared by both circuit arrangements. Greg's working
implementation is useful evidence of operation in his setup, but does not
establish a manufacturer-approved exemption. The cited guidance does not
identify the underlying failure mechanism; instability, overheating or
communication failure has not been demonstrated in our hardware.

## Current circuit and reference mapping

The following connections were checked against an XML netlist exported from
`altherma.kicad_sch` on 2 December 2026, after its consolidation onto one sheet.
That editable schematic is the source of truth. Some generated files and
older documentation still use the former references.

| Function | Current schematic | Former generated reference |
| --- | --- | --- |
| HBS transceiver | U2, CA-IF42088 | U2 |
| 3.3 V buck | U3, AP63203WU-7 | U3 |
| X10A isolator | U4, ISO6721BDR | U5 |
| HBS transmit/RST isolator | U5, CA-IS3720HS | U15 |
| HBS receive isolator | U6, CA-IS3720HS | U16 |
| Controller power jumper | JP1 | JP3 |
| Programming UART header | J3 | J15 |

Existing power paths are:

- `HBS_VRAW`: U2.18 → U3 input/enable, C8 bulk reservoir, C11 input bypass,
  and U2's internal-regulator enable at pin 19.
- `+3V3_BUCK`: U3's regulated output, C13/C14, TP1 and JP1.1.
- `+3V3`: JP1.2 → ESP32 and controller-side interface circuits, including
  U5.1, U6.8, C15/C18 and R11.
- `HBS_VCC`: U2.17 → C9/C10, U5.8, U6.1, C16/C17, R16.1 and R6.1.
  R6 feeds the receiver-threshold divider.

Both grounds of each HBS isolator already join `GND`. The existing P1/P2
power return therefore bypasses whole-system galvanic isolation. X10A's
`X10A_GND` is a separate domain and is outside this proposed change.

## Proposed supply change

Reuse **`+3V3_BUCK`, before JP1**, for the HBS-side digital circuits.
This retains the existing direct VRAW-to-3.3 V buck conversion and proposes
no additional regulator.

| Connection | Current rail | Proposed rail |
| --- | --- | --- |
| U5 pin 8, HBS-side output supply | HBS_VCC | +3V3_BUCK |
| C16 pin 1, U5 HBS-side bypass | HBS_VCC | +3V3_BUCK |
| U6 pin 1, HBS-side input supply | HBS_VCC | +3V3_BUCK |
| C17 pin 1, U6 HBS-side bypass | HBS_VCC | +3V3_BUCK |
| R16 pin 1, DOUT pull-up | HBS_VCC | +3V3_BUCK |

Retain the bypass capacitors locally at their associated supply pins, with
unchanged ground returns. R16 stays 20 kΩ in the initial proposal; its
rise time and leakage margin still need validation.

Keep these connections on their existing rails:

- U2.17 and C9/C10 remain the internal **5 V HBS_VCC** rail.
- R6 and the receiver-threshold divider remain on **HBS_VCC**. Changing
  their source to 3.3 V would change the analogue receive thresholds.
- U5.1, U6.8, C15/C18, R11 and the ESP32 remain on switched **+3V3**.
- U2.19 remains connected as required to enable its internal regulator.
- X10A supplies, isolation and grounds remain unchanged.

Do not move every HBS_VCC connection as a group. The proposal moves only
the five listed digital-supply/pull-up connections. It leaves transceiver
configuration/bias circuitry on VCC; whether that retained loading is
consistent with the manufacturer's intended distinction between local bias
and external system loads should be confirmed during review.

Using the rail **before JP1** is deliberate: opening JP1 disconnects the
controller, while the HBS sides of U5/U6 can remain powered. With a valid
HBS-side supply, the fitted HIGH-default U5 can keep DIN idle and RST high
when its controller-side supply is absent. Feeding both sides from switched
+3V3 would lose this behavior when JP1 is open.

## Logic-level basis and limits

The CA-IS3720 supports 2.5–5.5 V supplies. Its 3.3 V electrical table specifies
an output HIGH of at least VDDO − 0.4 V at the stated load, a maximum LOW
of 0.4 V, and input HIGH/LOW levels of 2.0/0.8 V.
[CA-IS372x datasheet, §7.8.2, printed page 10](https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250123/CAIS372xdatasheetVersion1.08en20241217.pdf#page=10),
[local copy](../../docs/lcsc/CA-IS3720.pdf).

CA-IF42088's digital input HIGH requirement is 1.4 V; LOW is specified at
0.4 V. DOUT is open drain, allowing its pull-up to use the receiver's logic
supply. [CA-IF42088 electrical characteristics, printed page 8](https://www.chipanalog.com/Public/Uploads/uploadfile/files/20250215/CAIF42088datasheetVersion1.00cn.pdf#page=8).

These specifications support 3.3 V operation as a candidate. At nominal
3.3 V, VDDO − 0.4 V is 2.9 V, above the 1.4 V HIGH requirement. The listed
0.4 V LOW limits meet at the boundary, so they do not establish additional
LOW noise margin at the isolator's full stated test load. Actual DIN/RST
loading is small; verify voltage margins with the final loading, tolerances,
temperature, ground offsets and switching transients.

The DOUT pull-up must move with U6's input-side supply. Leaving it at 5 V
would expose a 3.3 V-powered isolator input to a different rail and require
an input-overvoltage/back-power analysis. Validate R16's rise time and input
leakage at the intended 9.6 kbit/s bus operation.

## Unresolved item: transmit disable during power transitions

**The supply reassignment alone is not a complete validated fix.**

The HIGH-default isolator behavior requires its output-side supply to be
valid. With the output-side supply unpowered, CA-IS372x specifies an
undetermined output state. Its functional table also warns of back-powering
through input protection diodes. [CA-IS372x functional table, printed page 18](https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250123/CAIS372xdatasheetVersion1.08en20241217.pdf#page=18).

U2's VCC may be present before the AP63203 output is valid, or remain present
while that output falls. U5's proposed output supply would then be absent
or crossing undervoltage lockout while the transceiver is still powered.
RST LOW enables transmission. RST must remain positively HIGH throughout
those intervals; DIN must also have a defined idle state. Firmware cannot
provide this guarantee while its own supply is invalid.

R11 pulls the **controller-side input U5.3** up to switched +3V3. It is not
a pull-up directly on **U2.3 / U5.6 (HBS_RST)** and does not guarantee that
node's state when U5's output supply is invalid.

A hardware solution for this interval has **not been selected**. Determine
whether suitable biasing, isolation of an unpowered output, supply supervision
or enable gating is required. Any proposed pull-up must be checked for
unpowered-pin injection and back-powering; a pull-up to 5 V is not automatically
safe for an isolator output supplied from 3.3 V. If a robust arrangement
cannot be established, revisit the supply proposal rather than marking it fixed.

## Work required before closing HBS-001

1. Review the supply and logic proposal against manufacturer guidance,
   including retained VCC bias loads and all unpowered-pin limits. Obtain
   manufacturer clarification if the allowed loading remains ambiguous.
2. Select and document hardware that keeps RST disabled and DIN defined
   during startup, shutdown, brownout, failed buck supply and JP1 changes.
3. Recalculate supply/load, logic, leakage and pull-up timing margins over
   the intended operating conditions. Account for the real Daikin bus budget.
4. If implementing, edit the authoritative schematic using direct local
   wires and ground symbols. Update the PCB net assignment without routing
   unless separately requested. Preserve X10A's separate ground domain.
5. Reconcile renamed references and the consolidated sheet with
   `design.json`, the generators, sourcing/BOM records and pin-group checks;
   otherwise regeneration or validation can recreate the old supply arrangement.
6. Export a fresh netlist; verify the five moved connections, retained
   analogue rails, UART and Daikin paths. Run ERC, PCB parity and applicable
   DRC checks. Report unrouted connections separately from geometry errors.
7. On hardware, observe VRAW, VCC, +3V3_BUCK, +3V3, DIN and RST through
   slow/fast power ramps, supply interruption/recovery, JP1 open/closed,
   MCU reset and Wi-Fi load transients. Verify no unintended bus drive or
   back-powering, and verify transmit/receive margins on the target D6V7.
8. Record the implemented circuit and test results, then update this status.

ERC/DRC alone cannot establish safe power sequencing or manufacturer approval
of the supply arrangement. This issue remains open until the hardware
requirements and relevant validation are satisfied.
