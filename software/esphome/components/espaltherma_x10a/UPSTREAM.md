# ESPAltherma beta source record

The X10A component uses the **beta** branch of
[raomin/ESPAltherma](https://github.com/raomin/ESPAltherma/tree/beta), pinned to
`f1fbfca4b4c870b9424f0894e5c9cae8fc1babb9`, retrieved 2026-12-08.
Raomin and the credited upstream contributors provide the model definitions,
converters, catalog, layout checking, identification, restart guard and statistics
under the [MIT license](LICENSE-MIT.txt). Preserve that license with distributions,
including the copied EPGA fixture under `software/tests/fixtures/`.

[upstream.json](upstream.json) records the source commit and SHA-256 of each
reviewed original. The definition is
`definitions/Altherma(EPGA D EAB-EAV-EAVZ D(J) series 11-16kW).h`.
The static `profile.json` contains this family's meaningful fields and alternate
layout labels, with the original recommended flags. The firmware does not fetch
upstream code or definitions at build/run time.

The `beta_*.tcc` files contain the pinned catalog, definition type, conversion,
layout, detection, survey, statistics and unit-guard code. They are private
implementation resources guarded by `ESPALTHERMA_X10A_PRIVATE`, because ESPHome
copies and automatically includes component headers. Public ESPHome headers
therefore do not instantiate beta implementation functions in multiple units.

The converter uses bounded formatting, decimal EEPROM digit strings, standard
C++ math names and no Arduino Serial trace dependency. The transport is an independent nonblocking
ESPHome UART adapter, rather than the Arduino blocking serial/MQTT application.
The lifetime address table is a read-only projection of `control.h`:
`beta_readonly_meters.tcc` contains software IDs and meter addresses, with no
curve, RAM-write or EEPROM-write implementation.

The model is explicitly selected by the owner. Beta model scoring reports
identification diagnostics from the polled registers; it does not switch the
configured family. Beta layout corrections remap a registry only after the
upstream evidence threshold. Entity identities remain stable; a label absent
from the corrected layout becomes unavailable, and alternate labels have their
own entities.

Local adaptations and meaningful changes belong in
[CHANGELOG.md](../../../../CHANGELOG.md). Current operating requirements and
validation limits are in [X10A documentation](../../../docs/x10a.md).

## Reproducing imported assets

From `software/`, with a local checkout/archive of the pinned beta sources:

```sh
python3 tools/import_espaltherma_beta.py /path/to/ESPAltherma-beta --check
```

The importer verifies original hashes, compiles the small catalog exporter,
reproduces the flattened private headers, selected profile, read-only meter
addresses and EPGA replay fixture, and compares their contents. Omit `--check`
to write these generated assets. This workflow does not modify hardware files.

The catalog, layout and statistics implementations retain upstream attribution
through this record and the MIT license. The upstream fixture describes a
separate EPGA16DAV3 / EAVH16S18DA6V; replaying it does not validate this owner's
EAVX16S23DJ6V7 or this PCB's electrical interface.
