# Agent instructions

## Current documentation and change history

Keep READMEs, technical notes, sourcing records, firmware instructions, schematic
and PCB annotations, and generator descriptions focused on the current design.
Describe fitted parts, active connections, current settings, operating requirements
and validation limits in the present tense.

Record meaningful hardware, software, layout and documentation changes in the
root [CHANGELOG.md](CHANGELOG.md) in the same change. Put previous configurations,
removed or renamed parts, former GPIO assignments, before/after comparisons and
migration instructions there. Do not accumulate change narratives in READMEs,
schematic notes, BOM comments or design files; link to the changelog instead.

Keep changelog entries newest first, group related changes by date, and distinguish
uncommitted work under `Unreleased`. Use Git history to verify earlier entries;
do not invent release versions, dates or validation results. Preserve current
design rationale, manufacturer attribution, inventory timestamps/source hashes,
revision fields and other audit data where they are needed. Comparisons with
external reference designs may describe the differences between the current
implementations without recounting this project's earlier iterations.

Documentation/history edits must not regenerate manually edited schematics or
PCBs, move components, alter connectivity or change routing. Update generated
documentation only when its source annotations change.

## Altherma hardware

These instructions apply to `hardware/altherma/` and its supporting scripts in
`hardware/tools/`. Run the commands below from the repository root.

### Schematic editing

The P1/P2 hardware and firmware target is 9.6 kbit/s (9600 bit/s) for
EAVX16S23DJ6V7. C1/C2 are single 22 µF / 50 V X7R 1812 coupling
capacitors, one per bus leg. C3/C4 are 470 nF active-inductor control
capacitors. R14 = 180 kΩ sets nominal 180 µs DTA timing. R13 = 240 Ω
is provisional static termination; verify combined loading on the installed
Daikin bus. Effective capacitance, bus voltage, waveforms and VRAW/3.3 V
load-transient margin require bench checks. The C1/C2 footprint layout
requires review; preserve placements and routing unless that work is requested.

Local circuit blocks use orthogonal wires and junction dots, including the
bridge, converters, controller and Daikin interfaces.
Use net labels only between different pages or distinct logical units. Draw
internal connections with wires and junctions, without naming every node.
Ground references use power symbols; preserve `GND` and `X10A_GND` as two separate electrical domains.

Keep visible component references consecutive within each prefix (C1, C2, ...;
R1, R2, ...). Renumber the schematic, PCB, BOM, sourcing records, recipes and
current documentation together, preserving UUIDs, placements and routing.
Record the old-to-new reference mapping in `CHANGELOG.md`.

`circuit_nets.py` defines the logical units and verifies complete pin groups
when KiCad assigns automatic names to unlabelled internal nets. The board and
isolation rules use the exported KiCad names; circuit recipes retain descriptive
names for maintenance.

Power routing uses 25 mil (0.635 mm) main feeds on +3V3, +3V3_BUCK,
HBS_VRAW and HBS_VCC, with 10 mil (0.254 mm) distribution/sense branches and
short U2 fine-pitch escapes. Keep all four rails in the `Power` netclass. Prefer
front-layer main feeds; necessary ESP32 main-feed layer transitions use paired
1.0 mm / 0.65 mm vias with nearby ground returns. Sense U3 feedback through R20 = 100 kΩ and R21 = 22.1 kΩ (both 1% 0603) at C11
before JP1, with a separate quiet connection. U3 is LMR51420YDDCR:
pin 1 GND, 2 SW, 3 VIN, 4 FB, 5 EN, 6 CB. L1 is a 3.3 µH
HCTC-4030-3R3-M with manufacturer 1.8 × 4.6 mm lands on 3.2 mm centers. Preserve module ground stitching,
solid local decoupling returns and the antenna/isolation exclusions. Keep
U3 pin 1 and C9/C18 ground solidly connected, with a broad local return and
nearby ground vias. HBS_VRAW uses paired 0.6 mm / 0.3 mm transition vias.
C18 is the 100 nF / 50 V MLCC input bypass, in parallel with C9 and placed
between C9 and U3 beside the regulator's VIN/GND pins.
The P1/P2 connector, bridge, TVS and AC-coupling input network uses the
`P1P2` netclass with 25 mil main routing and 10 mil U2 approaches where
fine-pitch pads or passive-component clearances limit width. The local AIO
connection uses 8 mil traces. HP/HN use 25 mil feeds, 18 mil sections through
the R9 pad corridor and 12 mil pin entries; HN retains one short 10 mil bend
between R9 and U2. Keep U2 pin 9
connected directly inward to its exposed ground pad.

### Logo maintenance

The normal design and board generators include `Altherma:RS_Logo_6mm_SilkScreen`.
To regenerate just the logo and update its footprint on the existing routed PCB,
run this with KiCad's Python:

```sh
python3 hardware/tools/logo_footprint.py --place
```

### Regeneration and validation

U2 and L1 use local STEP package models generated from the manufacturer
drawings. To rebuild only these models, use Python with `OCP` (`cadquery-ocp`)
installed:

```sh
python3 hardware/tools/build_component_models.py
```

Keep their `${KIPRJMOD}/lib/3dmodels/` references in the footprint library,
the placed PCB footprints and library generators consistent. The ESP32 model is an
unchanged manufacturer file; its path and alignment are set in `build_design.py`.

The KiCad files are ordinary editable sources. **Do not regenerate over manual
edits:** both build scripts replace their corresponding deliverables.
The current schematic uses a single root sheet. `--controller-only` requires
a split hierarchy and refuses the flattened design. Edit the active sheet
directly. GPIO1/GPIO0 directly drive U2 DIN/RST; GPIO6 reads U2 DOUT.
J3 is a 2×2, 2.54 mm male UART header: pin 1 GND, pin 2 ESP TX, pin 3
ESP RX, pin 4 +3V3 reference. Preserve its odd/even pin numbering and square
pin-1 marker. R10/R11/R12 pull the three logic signals up to switched +3V3. VCC supplies only
transceiver-local capacitors and threshold bias.

```sh
python3 hardware/tools/build_design.py --controller-only
# Use a Python interpreter with KiCad's pcbnew module available:
python3 hardware/tools/build_board.py
```

`--controller-only` rebuilds the controller sheet while preserving
the edited P1/P2, X10A and HBS sheets. Omitting
it regenerates all four sheets from the recipes and discards manual layouts.
`c6_controller.py` defines the controller and its RX/TX pull-ups;
`hbs_interface.py` defines the direct-HBS transmit-enable pull-up.
P1/P2 logic shares GND with the controller; preserve the separate X10A_GND
domain. JP1 switches controller power without disconnecting HBS GPIOs;
R11 provides TX disable only while +3V3 is valid. JP1 is a normally closed
solder bridge with no purchased header or shunt. The module uses external
C15 = 100 nF and C16 = 22 µF decoupling; C17 is the EN capacitor.
`c6_routing.py` pre-routes the main regulator connections before general routing.

`KICAD_SHARE` can override the installed symbol/footprint root; `KICAD_CLI`
can select the CLI executable. On this Mac, KiCad Python is at
`/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3`.

`build_board.py` exports `review/altherma.dsn`. Route that file in KiCad or a
local Specctra-compatible router, preserving the isolation rule areas and
custom clearance rule. Import a router session and add ground pours with:

```sh
python3 hardware/tools/finish_board.py --session /path/to/result.ses
kicad-cli sch erc hardware/altherma/altherma.kicad_sch
kicad-cli pcb drc hardware/altherma/altherma.kicad_pcb \
  --refill-zones --save-board --schematic-parity
```

Review all regenerated geometry and repeat the electrical/layout checks.

Keep only one current JLCPCB Gerber/drill export package under
`hardware/altherma/fabrication/jlcpcb/`. Replace superseded exports when
generating a new package; retain source commit/hash and validation metadata
in the current package. Previous exports remain available through Git history.

Hardware validation can be repeated after exporting the KiCad XML netlist. The
negative control uses a temporary board and leaves the design unchanged. It also
checks UART connectivity, HBS signal paths/default-high parts, X10A isolation
and the P1/P2 protection path:

```sh
# Use KiCad's Python for the temporary-board DRC control:
python3 hardware/tools/check_hardware.py --negative-control
```

The clearance values in `altherma.kicad_dru` include explicit `mm` units.
Do not remove those units: the negative control must report a 1.5 mm minimum
against its intentionally inserted 1.0 mm gap.

### Daikin-only scope

The project contains controller, P1/P2, X10A and HBS interface blocks. GPIO20/21/22
are unused and marked unconnected. Keep the 1.5 mm X10A isolation rules.
Preserve manual PCB placements and routing; do not route
or add ground pours unless the user asks for that work. Checks should report
unrouted connections honestly, while verifying ERC and schematic parity.
