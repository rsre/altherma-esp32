# JLCPCB Gerber export

**Not for the current 9600 bit/s design.** This package is valid only for the
recorded source hashes below. Complete the current C1/C2 layout and validation
before generating fabrication files for the working design.

[altherma-jlcpcb-271c750.zip](altherma-jlcpcb-271c750.zip) contains the fabrication files for commit
`271c7504574d3c0a6958e87d744abe264f827923`. The design sources are clean at export.
PCB SHA-256: `650be262e792fb9f27b8f0c71af8d7da6e718a84f52757c91fe586270c7492e3`.

## Package

The ZIP contains twelve files at its root:

- Front/back copper, solder mask, silkscreen and solder paste: eight Gerbers.
- Board outline: `altherma-Edge_Cuts.gm1`.
- Separate plated/non-plated Excellon drills: `altherma-PTH.drl` and `altherma-NPTH.drl`.
- Gerber job metadata: `altherma-job.gbrjob`.

The PCB uses two copper layers and a nominal 1.6 mm thickness. Paste files are
included for stencil use. Individual files are in `gerbers/`; source/output
hashes, export commands/settings, validation reports and the drill report are
outside the upload ZIP. `manifest.json` identifies the exact input and output files.

Gerbers use X2 metadata, Protel extensions, 4.6 mm coordinates, absolute origin,
1:1 scale and soldermask subtraction from silkscreen. Excellon uses millimeters,
decimal coordinates, absolute origin, separate PTH/NPTH files and no Y mirroring.

## Validation

- ERC: **zero errors, 54 warnings** (50 footprint-filter mismatches,
  three four-way junction notifications and one single global label).
- PCB DRC: **zero layout errors, zero layout warnings and zero unrouted connections**.
- Schematic parity: **zero errors, 50 footprint-filter warnings**.
- Connectivity checks and the **1.5 mm X10A isolation negative control pass**;
  the deliberately inserted 1.0 mm gap is rejected on a temporary board.
- All **386 plated holes** (373 vias and 13 component holes) and **four NPTH
  mounting holes** match the board's coordinates and diameters. U2's exposed-pad
  center has no drill.
- Gerber headers, layer functions, job layer membership, archive CRC and member
  contents pass checks. No ERC/DRC categories or findings are ignored/excluded.

KiCad 10.0.8 refills existing zones only on a temporary copy. Its saved plot PCB
is byte-identical to the input PCB. The exporter leaves the repository schematic,
PCB placement/routing and project settings unchanged.

The footprint warnings concern local footprint names that do not match the
symbols' configured patterns. Full findings remain in `erc.json` and `drc.json`.
Geometric checks do not qualify electrical, thermal, surge, RF or assembly
behavior. Bench validation remains outstanding. No external CAM or visual
Gerber acceptance is claimed; inspect the upload in the fabricator's viewer
before ordering.

See the [current hardware notes](../../../README.md),
[sourcing notes](../../../SOURCING.md) and [CHANGELOG.md](../../../../../CHANGELOG.md)
for operating limits, component evidence and change history.
