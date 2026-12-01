# WITA Delta MIDI 40 onboard relay

K1 switches the pump's 230 V live conductor. The pump is an electronic,
permanent-magnet circulator rated **1 × 230 V / 50 Hz, 3–23 W** by
[WITA](https://www.wita.de/en/produkt/wita-delta-midi-40/).
Its running power does not establish its startup peak current. WITA's
[installation manual, §2.9](../../docs/pump/WITA-Delta-MIDI-40-60.pdf)
requires **at least one minute disconnected before reactivation**, so the
pump's inrush limiter works. No numerical startup-current waveform was found
in that manual. The relay selection provides inrush margin; actual pump
switching endurance and fuse coordination remain hardware validation items.

## Wiring

| Connection | Wire |
| --- | --- |
| J10.1 | Externally fused 230 V live input |
| J10.2 | Switched live to the pump's L terminal |
| Off-board neutral terminal | Supply N directly to pump N |
| Off-board protective-earth terminal | Supply PE directly to pump PE |
| J11.1 | External regulated +5 V for the relay coil |
| J11.2 | External 5 V return, connected to controller GND |

J10 is a two-position **KEFA KF128-7.62-2P screw terminal**, replacing the
former three-pin JST logic connector. Its wire entry faces the bottom PCB edge.
It is neither the old relay-module interface nor a low-voltage signal output.
Neutral and PE have no PCB connection. WITA specifies at least 0.75 mm² pump
cable and ferrules for fine-stranded conductors (§10.1). KEFA specifies
6–7 mm stripping and a maximum 0.4 Nm screw torque in its
[manufacturer drawing](../../docs/lcsc/KF128-7.62.pdf).

Use a suitably rated enclosed, strain-relieved installation with a disconnect
that isolates mains for servicing. K1 opens live only; it is not an all-pole
service isolator. Provide an **external time-delay, high-breaking-capacity
250 VAC fuse of at most 1 A** ahead of J10.1, with breaking capacity suitable
for the installation. This is the intended protection envelope for this small
pump circuit, not a verified fuse/pump coordination result. Confirm the
selected fuse's time-current/I²t behavior against measured startup and fault
conditions before release; do not increase it to the relay's contact rating.
No fuse, neutral terminal or PE terminal is fitted on this PCB.

## Coil and control

- K1: Omron **G5RL-1A-E-HR-DC5**, LCSC C113250, normally open.
- Coil: nominal **5 V, 80 mA / 400 mW**, 62.5 Ω at 23 °C.
- J11 supply: regulated 5 V, allow **at least 150 mA** for coil tolerance and margin.
  It supplies the coil only; P1/P2 continues to power the controller. Use an
  appropriately isolated low-voltage supply; J11 return joins controller/HBS GND.
- Q4: **AO3400A** N-MOSFET, pad 1 gate / 2 source / 3 drain. Its on-resistance
  is specified at VGS = 2.5 V, suitable for the 3.3 V GPIO gate drive.
- R49: 100 Ω gate resistor. R50: 100 kΩ gate-to-ground pull-down. R51 removed.
- D8: SS14 flyback diode, cathode to +5 V / coil pin 1, anode to Q4 drain /
  coil pin 8. C40 (22 µF / 25 V) and C41 (100 nF) bypass the external supply.
- GPIO22 HIGH energizes K1; LOW, reset or loss of controller drive releases it.
  Initialize the output latch LOW before enabling output mode.

Firmware must keep the relay off for **60 seconds after any off transition**.
Also start a fresh 60-second off interval after boot/reset: the prior pump
state and off-time are then unknown. The repository currently contains
firmware requirements only, so this timer is not an implemented feature.
Loss and restoration of the independent coil supply while GPIO22 stays HIGH
can reclose the relay without an MCU-observed off transition. The supply is
not monitored by this circuit: after such a supply interruption, ensure the
pump remains off for a full minute before restoring operation. A guaranteed
automatic lockout across coil-supply interruptions would need supply sensing
or an independent hardware timer.

J12 remains a separate open-collector PWM output. The basic Delta MIDI 40
name does not establish that the optional WITA PWM module is fitted. This
change controls mains; it does not validate J12's compatibility with that module.

## Relay, footprint and PCB constraints

The [Omron datasheet](../../docs/lcsc/G5RL.pdf) gives the HR relay a 16 A /
250 VAC **resistive** rating and high-inrush ratings up to 100 A under its
specified test conditions. Those ratings do not rate this PCB for 16 A or
establish endurance with this EC pump. Coil/contact internal clearance and
creepage are 8 mm. The assembled product is still an engineering draft.

The local six-pin footprint is drawn from Omron's page 5 **bottom view**,
mirrored into a top-view footprint. Coil pins are 1 and 8; COM pins 3 and 6
are paired internally; NO pins 4 and 5 are paired internally. Both physical
pins of each contact are wired on the schematic and PCB. Pad centres use
20 mm coil-to-COM and 5 mm COM-to-NO spacing, two rows 7.5 mm apart;
finished drill 1.3 mm, copper pad diameter 2.0 mm.

The mains corner is in the lower-left of the two-layer PCB:

- Custom rule: **8 mm copper clearance between either mains net and every
  other named net**, including GND, X10A and the external coil supply.
- Copper/track/via exclusions form the top and right boundaries on both layers.
  Both controller ground pours have a matching notch, excluding the mains corner.
- COM–NO copper spacing: **3 mm**, including opposite contact lands on K1.
- Mains tracks: **1.5 mm minimum**; mains copper to board edge: **3 mm minimum**.
- Mounting hardware, enclosure and cable routing must preserve the mains-to-
  low-voltage separation. The nearest corner mounting hole is outside the
  live routing area; do not introduce conductive mounting hardware across it.

These are conservative project geometry targets for an enclosed, dry,
non-condensing indoor installation (pollution degree 2, altitude ≤2000 m).
They do not establish conformity to a product safety standard, insulation
class, overvoltage category or fault-current rating. The PCB material CTI,
manufacturing tolerances, enclosure, field wiring and applicable equipment
standard still need assessment before manufacture/use on mains.

ERC, PCB DRC/parity and complete pin-group checks are repeatable in the
repository. The negative control also deliberately places a **4.8 mm** mains/
GND gap and verifies that the **8 mm** rule rejects it. These checks do not
replace startup-current, contact-arcing/EMI, temperature, fault-protection,
insulation and endurance tests with the actual pump. No untested mains
snubber or MOV is fitted; any suppression network must be selected and
validated from measured switching transients.
