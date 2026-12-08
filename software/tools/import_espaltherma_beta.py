#!/usr/bin/env python3
"""Reproduce the pinned beta assets from a local upstream checkout/archive; no network."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "esphome/components/espaltherma_x10a"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="directory containing the pinned ESPAltherma beta sources")
    parser.add_argument("--check", action="store_true", help="compare generated assets without writing repository files")
    args = parser.parse_args()
    manifest = json.loads((TARGET / "upstream.json").read_text())
    for name, expected in manifest["original_sources"].items():
        path = args.source / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            parser.error(f"Source mismatch: {name}; use commit {manifest['commit']}")
    outputs = {}
    for name in ("catalog.h", "catalog_data.h", "labeldef.h", "layoutfix.h", "stats.h", "survey.h", "detect.h", "unitguard.h"):
        outputs[TARGET / "beta" / name] = (args.source / "include" / name).read_bytes()
    converters = (args.source / "include/converters.h").read_text()
    converters = "// ESP-IDF adaptation; see UPSTREAM.md for the pinned beta source and changes.\n" + converters
    converters = converters.replace("char buff[64];", "").replace('Serial.print("Converting from:");', "(void)0;")
    converters = re.sub(r"^\s*Serial\.printf\([^\n]*\);", "\n            (void)0;", converters, flags=re.M)
    converters = converters.replace("strlcat(def->asString, (char*)data, num);", 'snprintf(def->asString, sizeof(def->asString), "%.*s", num, (const char *)data);')
    converters = converters.replace('sprintf(def->asString,"{0:%d}{1:%d}", num, num2);', 'snprintf(def->asString, sizeof(def->asString), "%d%d", num, num2);')
    converters = converters.replace("(uint)(double)data[0]", "(unsigned int)data[0]")
    converters = converters.replace("sprintf(def->asString,", "snprintf(def->asString, sizeof(def->asString),")
    converters = re.sub(r"\bisnan\(", "std::isnan(", converters)
    outputs[TARGET / "beta/converters.h"] = converters.encode()
    outputs[TARGET / "LICENSE-MIT.txt"] = (args.source / "LICENSE").read_bytes()
    outputs[ROOT / "tests/fixtures/real_epga_series.h"] = (args.source / "test/test_layoutfix/real_epga_series.h").read_bytes()
    compiler = shutil.which("clang++") or shutil.which("g++")
    if compiler is None:
        parser.error("A C++ compiler is required to export the pinned catalog")
    with tempfile.TemporaryDirectory(prefix="espaltherma-import-") as temporary:
        binary = Path(temporary) / "export-profile"
        subprocess.run([compiler, "-std=c++17", "-Wno-missing-field-initializers", "-I", str(args.source / "include"),
                        str(ROOT / "tools/export_espaltherma_profile.cpp"), "-o", str(binary)], check=True)
        profile = json.loads(subprocess.check_output([str(binary)]))
    unique = {}
    for field in profile["fields"]:
        key = field["reg"], field["label"]
        if key not in unique or field["primary"]:
            unique[key] = field
    profile["fields"] = list(unique.values())
    profile["source_commit"] = manifest["commit"]
    outputs[TARGET / "profile.json"] = (json.dumps(profile, indent=2) + "\n").encode()
    meters = ('// Read-only address subset from ESPAltherma beta control.h; see UPSTREAM.md.\n#pragma once\n#include <cstdint>\n'
              'struct MeterProfile { const char *software; uint16_t heat; uint16_t water_bar; uint16_t counters[15]; };\n'
              'static const MeterProfile METER_PROFILES[] = {\n')
    for item in profile["meters"]:
        meters += '  {"' + item["software"] + '",' + str(item["heat_address"]) + ',' + str(item["water_bar_address"]) + ',{' + ','.join(map(str, item["counters"])) + '}},\n'
    outputs[TARGET / "beta/readonly_meters.h"] = (meters + '};\n').encode()
    private_names = [path.name for path in outputs if path.parent.name == "beta"]
    flattened = {}
    for path, data in outputs.items():
        if path.parent.name == "beta":
            value = data.decode()
            for name in private_names:
                value = value.replace('"' + name + '"', '"beta_' + name[:-2] + '.tcc"')
            path = TARGET / ("beta_" + path.stem + ".tcc")
            data = ("#ifdef ESPALTHERMA_X10A_PRIVATE\n" + value + "\n#endif  // ESPALTHERMA_X10A_PRIVATE\n").encode()
        flattened[path] = data
    for path, data in flattened.items():
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"Generated asset differs: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print(f"Pinned beta assets {'match' if args.check else 'written'}: {len(profile['fields'])} fields, {len(profile['meters'])} read-only meter maps")


if __name__ == "__main__":
    main()
