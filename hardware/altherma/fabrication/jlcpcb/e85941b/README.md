# JLCPCB Gerber export

Source commit: `e85941b21a045f89000ac4c84c51fd0cb4fd0404`. Working-tree design changes included: False.
Input PCB SHA-256: `f506a8a04be028b5dd42738d38f707e4c98223cb51a71c718435e6899d3657b9`.
Existing copper zones are refilled on a temporary copy. Repository schematic,
PCB geometry, routing, outline and existing zone fills are unchanged.

The exported snapshot passes DRC and schematic parity: **zero errors,
zero warnings and zero unrouted connections**. See `drc.json`.

## Package

[altherma-jlcpcb-e85941b.zip](altherma-jlcpcb-e85941b.zip) contains twelve files at the archive root:

- Front/back copper, solder mask, silkscreen and solder paste: eight Gerbers.
- Board outline: `altherma-Edge_Cuts.gm1`.
- Separate plated/non-plated Excellon drills: `altherma-PTH.drl` and `altherma-NPTH.drl`.
- KiCad Gerber job metadata: `altherma-job.gbrjob`.

The same files are under `gerbers/`. DRC, drill report and manifest remain
outside the upload ZIP. `manifest.json` records source/output hashes,
plot settings and verification limits.

## Export settings and checks

KiCad 10.0.8 exports RS-274X Gerbers with X2 metadata, Protel extensions,
4.6 millimeter coordinates, absolute origin and 1:1 scale. Solder mask is
subtracted from silkscreen. Excellon uses millimeters, decimal coordinates,
absolute origin, no Y mirroring and separate PTH/NPTH files. Paste layers
are included for stencil use. These settings follow
[JLCPCB's KiCad export guide](https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9).

All nine Gerber layer functions/headers and archive contents are checked.
The 57 plated and 4 non-plated drill locations and diameters
match the board within Excellon's coordinate precision. Board geometry is
unchanged by export. No external CAM or visual Gerber review is claimed.
Inspect the archive in a Gerber viewer before ordering.

Design validation limits, including RF performance with the custom antenna
clearance and the P1/P2 surge protection, are documented in the
[current hardware notes](../../../README.md) and
[sourcing notes](../../../SOURCING.md). DRC passing does not validate
those electrical or RF characteristics.
