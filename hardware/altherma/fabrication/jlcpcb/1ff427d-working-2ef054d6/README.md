# JLCPCB Gerber export

The package contains the source-hashed PCB snapshot based on commit
`1ff427df2f7d9a93ccc6fbe3574f217219e5518c`. Uncommitted design changes are included.
Input PCB SHA-256: `2ef054d6d91e920affc47bb74435b38363aa4e92f942005d68dd9158f029dc7c`.
**Current fabrication status: this package predates the working-tree design.**
Validate and export a matching package before fabrication. See the [current hardware notes](../../../README.md).

Project settings SHA-256: `6d61dd3a785ae59e5ffa275e6b61a8efcc506296c749504a0afa4da05269c96a`.

U2's exposed pad contains no center drill. The package has **465 plated holes**
(452 vias and 13 component holes) and **four non-plated mounting holes**.
All exported drill coordinates and diameters match the board.

## Package

[altherma-jlcpcb-1ff427d-working-2ef054d6.zip](altherma-jlcpcb-1ff427d-working-2ef054d6.zip) contains twelve files at the archive root:

- Front/back copper, solder mask, silkscreen and solder paste: eight Gerbers.
- Board outline: `altherma-Edge_Cuts.gm1`.
- Separate plated/non-plated Excellon drills: `altherma-PTH.drl` and `altherma-NPTH.drl`.
- Gerber job metadata: `altherma-job.gbrjob`.

Individual files are under `gerbers/`. The source hashes, output hashes, export
settings, drill report and electrical/layout reports are outside the upload ZIP.

## Validation

All ERC and DRC categories are enabled; both reports contain empty `ignored_checks`
lists. The project has no ERC or DRC exclusions.

- ERC: **zero errors, 54 warnings** (50 footprint-filter mismatches,
  three four-way junction notifications and one single global label).
- PCB DRC: **zero layout errors, zero layout warnings and zero unrouted connections**.
- Schematic parity: **zero errors, 50 footprint-filter warnings**.

The filter warnings concern local footprint names that do not match the symbols'
configured name patterns. They are reported explicitly in `erc.json` and `drc.json`;
the package is not represented as warning-free. Geometric checks do not qualify
all electrical, RF or assembly behavior.

KiCad 10.0.8 refills existing zones only on a temporary copy. Its saved plot PCB
is byte-identical to the input PCB. The exporter leaves the repository schematic,
PCB placement/routing and project settings unchanged. The project settings used
for this package have all formerly ignored rule categories set to warning.

Gerbers use X2 metadata, Protel extensions, 4.6 mm coordinates, absolute origin,
1:1 scale and soldermask subtraction from silkscreen. Excellon uses millimeters,
decimal coordinates, absolute origin, separate PTH/NPTH files and no Y mirroring.
Paste layers are included for stencil use. These settings follow
[JLCPCB's KiCad export guide](https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9).

Gerber headers/layer functions, drill locations/sizes, archive CRC and member
hashes are checked. The U2 center location is absent from both drill files.
No external CAM or visual Gerber acceptance is claimed. Inspect the uploaded
archive in a Gerber viewer before ordering.

Current electrical/RF limits and open manufacturing work are in the
[hardware notes](../../../README.md), [sourcing notes](../../../SOURCING.md)
and [design review snapshot](../../../review/design-review-2026-12-05.md).
Changes and resolved findings are recorded in [CHANGELOG.md](../../../../../CHANGELOG.md).
