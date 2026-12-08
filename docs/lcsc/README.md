# Power converter source documents

U3 is Texas Instruments LMR51420YDDCR. R20/R21 are 1% 0603 resistors
setting nominal 3.315 V;
L1 is YOUCHI HCTC-4030-3R3-M. The regulator PCB area is
routed; bench validation remains outstanding. Current ratings and validation limits are in the
[sourcing notes](../../hardware/altherma/SOURCING.md).

| Local manufacturer document | Scope |
| --- | --- |
| [LMR51420.pdf](LMR51420.pdf) | SLUSEF6C; DDC0006A land example on PDF page 31 ([source](https://www.ti.com/lit/ds/symlink/lmr51420.pdf)) |
| [HCTC-4030.pdf](HCTC-4030.pdf) | YOUCHI V1.0, 2026-09-30; package and lands on PDF page 3; electrical ratings on page 4 ([source](https://datasheet.lcsc.com/datasheet/pdf/f3f380454244923a38550af8ef2d978d.pdf)) |
| [UNI-ROYAL-Chip-Resistors.pdf](UNI-ROYAL-Chip-Resistors.pdf) | 0603 dimensions and ratings for R20/R21, pages 4–5 ([source](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf)) |

[Source records](power-converter-sources.json) preserve retrieval timestamps,
manufacturer attribution and SHA-256 hashes. Other PDFs in this directory
support the source-hashed design-review evidence; use the current sourcing
manifest to identify fitted parts. Design changes are in
[CHANGELOG.md](../../CHANGELOG.md).

[HBS 9600 bit/s source records](hbs-9600-sources.json) cover the coupling,
active-inductor and static-termination selections. [PSA MLCC catalog](PSA-MLCC.pdf)
supports the fitted FS43X226K500ERG 1812 coupling capacitors. Nominal values,
combined Daikin termination loading and bus-powered transients require bench
validation; the C1/C2 PCB layout requires work before fabrication.
