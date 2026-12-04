# JLCPCB Gerber export

**Review only — this board is not ready for fabrication.**

Base commit: `7e8e0fdc8651d7c6f99827a4909dfb7d1c16d2e8`. Working-tree PCB changes included: True.
The exact input PCB SHA-256 is `8e492d8b1b884f165578eec82bcf5ad56ac74ce574cff75f39f542afb7cb7a44`.
The export contains that saved board geometry;
existing copper zones are refilled on a temporary copy. Repository schematic,
PCB, routing and outline files are unchanged.

The DRC report has **9 errors, 5 warnings and
11 unrouted connections**. Outline findings: 2.
Finding types: {'items_not_allowed': 2, 'clearance': 1, 'hole_clearance': 1, 'courtyards_overlap': 1, 'npth_inside_courtyard': 1, 'invalid_outline': 2, 'starved_thermal': 1, 'track_dangling': 3, 'via_dangling': 1, 'connection_width': 1}.
See `drc.json` for affected items and unrouted connections. Schematic parity
has no findings. Fix the remaining issues and regenerate before ordering.
The exported outline follows the source exactly; a successful plot alone
does not establish a valid board profile.

## Package

`altherma-jlcpcb-7e8e0fd-working-8e492d8b-REVIEW.zip` contains twelve files at the archive root:

- Front/back copper, solder mask, silkscreen and solder paste: eight Gerbers.
- Board outline: `altherma-Edge_Cuts.gm1`.
- Separate plated/non-plated Excellon drills: `altherma-PTH.drl` and `altherma-NPTH.drl`.
- KiCad Gerber job metadata: `altherma-job.gbrjob`.

The same files are available under `gerbers/`. DRC, drill report and manifest
remain outside the upload ZIP. `manifest.json` records source/output hashes,
plot settings and verification limits.

## Export settings and checks

KiCad 10.0.8 exports RS-274X Gerbers with X2 metadata, Protel extensions,
4.6 millimeter coordinates, absolute origin and 1:1 scale. Solder mask is
subtracted from silkscreen. Excellon uses millimeters, decimal coordinates,
absolute origin, no Y mirroring and separate PTH/NPTH files. Paste layers
are included for stencil use. These settings follow
[JLCPCB's KiCad export guide](https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9).

All nine Gerber layer functions/headers and archive contents are checked.
The 53 plated and 4 non-plated drill locations
and diameters match the board within Excellon's coordinate precision.
This verifies file consistency, not fabrication readiness. No external CAM
review or visual Gerber review is claimed; inspect the full set in a Gerber
viewer after fixing the source board.
