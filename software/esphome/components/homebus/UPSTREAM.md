# Upstream source record

The maintained RMT transport and packet helpers in `homebus` derive from
[Greg Davill’s daikin-esp ESPHome component](https://github.com/gregdavill/daikin-esp/tree/8aa21f9f62a97f2832461fedd51e6c700d805b12/esphome/components/daikin_ducted).

- Source repository: `https://github.com/gregdavill/daikin-esp.git`
- Source commit: `8aa21f9f62a97f2832461fedd51e6c700d805b12`
- Retrieved: 2026-12-08
- Source directory: `esphome/components/daikin_ducted/`
- Upstream author: Greg Davill; the RMT files also credit Espressif Systems.
- Local modifications are recorded in [CHANGELOG.md](../../../../CHANGELOG.md).

The `homebus_rmt.h` and `homebus_rmt.cpp` files carry upstream Apache-2.0
SPDX notices, which are preserved. [LICENSE-Apache-2.0.txt](LICENSE-Apache-2.0.txt)
contains that license. The pinned upstream tree contains no repository-wide
LICENSE, COPYING or NOTICE file, and the other source files contain no license
header; this record does not assign them an inferred license.

## Original file hashes (SHA-256)

These hashes identify the retrieved originals, rather than the maintained files.

| File | Upstream SHA-256 |
| --- | --- |
| `__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `climate.py` | `410f17e89d2064ae8209ef9e0d55c0badc910904a3d053bce7e05ce4c718d827` |
| `daikin_ducted.cpp` | `03c00672c1b3b48f92c4a5e4a4890d03235028e80629b5862f63546c76511ec9` |
| `daikin_ducted.h` | `1b7b687220753ecf090711dbed4b428d447191582e3a0a4237d270977d7f2551` |
| `homebus_rmt.cpp` | `f425f000648dd3101c7c5306c9a88bf95d1776a89d1f363fcecc597e7f675887` |
| `homebus_rmt.h` | `440d0e27765929aa2510a7833aae90907334f624629d2f132708f19167b53c44` |
| `p1p2_pkt.h` | `bb9717e261837aff95e4838b3c76578c783015a64d72be086f228889f853b798` |

## Altherma protocol reference

[P1P2MQTT evidence](../../../docs/p1p2-protocol.md) records the separately
reviewed Altherma reference, its source hashes, E-series packet facts and
validation limits. The `daikin_altherma` component is independently implemented
from those facts. P1P2MQTT implementation sources are not included here.
