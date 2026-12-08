#!/usr/bin/env python3
"""Check isolated firmware copies with disposable credentials; never flash a device."""

import argparse
import base64
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(command, log):
    print("Running:", " ".join(map(str, command)), flush=True)
    with log.open("w") as output:
        result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        print("\n".join(log.read_text().splitlines()[-80:]))
        raise SystemExit(result.returncode)
    print("Passed", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compile", action="store_true", help="also build both ESP32-C6 profiles")
    args = parser.parse_args()
    esphome = shutil.which("esphome")
    compiler = shutil.which("clang++") or shutil.which("g++")
    if not esphome or not compiler:
        parser.error("Install requirements.txt and a C++ compiler (clang++ or g++)")
    with tempfile.TemporaryDirectory(prefix="altherma-check-") as temporary:
        work = Path(temporary)
        firmware = work / "esphome"
        shutil.copytree(
            ROOT / "esphome", firmware,
            ignore=shutil.ignore_patterns(".esphome", "secrets.yaml", "__pycache__"),
        )
        key = base64.b64encode(secrets.token_bytes(32)).decode()
        (firmware / "secrets.yaml").write_text(
            'wifi_ssid: "validation-only"\n'
            'wifi_password: "validation-only-password"\n'
            f'api_encryption_key: "{key}"\n'
        )
        for name in ("homebus_codec", "p1p2_protocol", "altherma_protocol", "x10a_protocol"):
            binary = work / f"{name}-test"
            extra = []
            if name == "x10a_protocol":
                extra = ["-Wno-unused-function", str(ROOT / "esphome/components/espaltherma_x10a/x10a_core.cpp")]
            run([
                compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror",
                "-fsanitize=address,undefined", "-g",
                "-I", str(ROOT / "esphome/components/homebus"),
                str(ROOT / f"tests/{name}_test.cpp"), *extra, "-o", str(binary),
            ], work / "host-build.log")
            run([str(binary)], work / "host-test.log")
            print((work / "host-test.log").read_text().strip(), flush=True)
        for profile in ("altherma.yaml", "altherma-passive.yaml"):
            run([esphome, "config", str(firmware / profile)], work / "config.log")
            if args.compile:
                run([esphome, "compile", str(firmware / profile)], work / "build.log")
    print("All firmware checks passed. No device was flashed.")


if __name__ == "__main__":
    main()
