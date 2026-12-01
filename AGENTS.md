# Agent instructions

## Altherma hardware

These instructions apply to `hardware/altherma/` and its supporting scripts in
`hardware/tools/`. Run the commands below from the repository root.

### Schematic editing

Local circuit blocks use orthogonal wires and junction dots, including the
bridge, converters, pump relay driver, sensor bus and direct GPIO pump control.
Use net labels only between different pages or distinct logical units. Draw
internal connections with wires and junctions, without naming every node.
Ground references use power symbols; preserve `GND` and `X10A_GND` as two separate electrical domains.

`circuit_nets.py` defines the logical units and verifies complete pin groups
when KiCad assigns automatic names to unlabelled internal nets. The board and
isolation rules use the exported KiCad names; circuit recipes retain descriptive
names for maintenance.

### Logo maintenance

The normal design and board generators include `Altherma:RS_Logo_12mm_SilkScreen`.
To regenerate just the logo and update its footprint on the existing routed PCB,
run this with KiCad's Python:

```sh
python3 hardware/tools/logo_footprint.py --place
```

### Regeneration and validation

U2, L1, K1 and J10 use local STEP package models generated from the manufacturer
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

```sh
python3 hardware/tools/build_design.py --controller-only
# Use a Python interpreter with KiCad's pcbnew module available:
python3 hardware/tools/build_board.py
```

`--controller-only` rebuilds the controller sheet while preserving
the edited P1/P2, X10A and I/O sheets. Omitting
it regenerates all five sheets from the recipes and discards manual layouts.
`c6_controller.py` defines the controller; `hbs_isolators.py` defines the fitted
HBS signal isolators. Keep their two supply references on GND while the existing
shared-ground P1/P2 power path is retained; do not claim whole-board galvanic
isolation. `c6_routing.py` pre-routes the
main regulator connections before general routing.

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

Hardware validation can be repeated after exporting the KiCad XML netlist. The
negative control uses a temporary board and leaves the design unchanged. It also
checks UART connectivity, HBS signal paths/default-high parts, X10A isolation
and the P1/P2 protection path:

```sh
# Use KiCad's Python for the temporary-board DRC control:
python3 hardware/tools/check_hardware.py --negative-control
```

The clearance values in `altherma.kicad_dru` include explicit `mm` units.
Do not remove those units: the negative control must report a 3 mm minimum
against its intentionally inserted 1.8 mm gap.

### Pump mains section

`pump_relay.py` defines K1, its external 5 V coil driver and J10 live contacts.
Preserve the 8 mm mains-to-low-voltage rule, both-layer keepouts and notched
GND pours, 3 mm open-contact and board-edge spacing, and 1.5 mm mains tracks.
J10 is live IN / OUT; neutral and PE bypass the board. Keep J11 coil power
separate from Daikin power. Read `hardware/altherma/PUMP-RELAY.md` before
changing this circuit. `check_hardware.py --negative-control` must reject
both the existing 1.8 mm X10A gap and a 4.8 mm mains/GND gap. Firmware
requirements include WITA's 60-second minimum OFF interval before restart.
