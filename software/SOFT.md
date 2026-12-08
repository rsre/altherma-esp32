# ESPHome firmware

The firmware targets **EAVX16S23DJ6V7**, in the EPGA D / EAB-EAV-EAVZ D(J)
11–16 kW family supplied by the owner. It runs on ESP32-C6-MINI-1-H8 with
8 MB flash and uses **9,600 bit/s P1/P2**. The Home Assistant API and OTA
updates use encryption; WiFi credentials and keys stay in ignored local secrets.

The RMT transport derives from [Greg Davill's ESPHome component](https://github.com/gregdavill/daikin-esp/tree/main/esphome).
The independent Altherma E-series protocol component uses documented packet facts
from [Arnold Niessen's P1P2MQTT](https://github.com/Arnold-n/P1P2MQTT).
The isolated X10A UART uses the [ESPAltherma beta sensor integration](docs/x10a.md),
including the selected EPGA family definition, layout checks and derived statistics.
[Source attribution](esphome/components/homebus/UPSTREAM.md), the
[protocol specification and limits](docs/p1p2-protocol.md), and
[project changelog](../CHANGELOG.md) give the supporting records.

**Exact-model compatibility is unverified.** No EAVX16S23DJ6V7 bus capture or
appliance test is available. The entities use experimental names, and the
configured parameter/readback IDs are generic E-series candidates. This firmware
is suitable for software review and bench testing, not a claim of working
appliance control.

## Profiles and entities

| Configuration | Behavior |
| --- | --- |
| [altherma.yaml](esphome/altherma.yaml) | Experimental E-series control after automatic free-slot discovery; X10A diagnostic polling |
| [altherma-passive.yaml](esphome/altherma-passive.yaml) | P1/P2 receive-only, transmit enable HIGH; X10A diagnostic polling |

Telemetry includes leaving/return water, tank, outside, room and refrigerant
temperatures, water flow, compressor, circulation pump and defrost flags.
Availability depends on the packets emitted by the appliance and connected
sensors. Disconnected probes can produce numeric readings; their interpretation
needs checking against the installation.

The active profile exposes parameter switches for water-circuit, room-heating
and DHW enable, plus room-heating, DHW and leaving-water heating/cooling setpoints.
These are separate hydronic settings. Number ranges in YAML are local command
bounds, not manufacturer limits.
Leaving-water absolute setpoints may be inapplicable in weather-dependent mode.
Mode selection, schedules, installer settings, restarts, forced defrost, counters
and X10A are not exposed as controls.

X10A adds 204 register entities covering temperatures, flow, pressure, inverter,
heater/pump/valve state, setpoints, errors and identification. The 29 readings
recommended by the beta EPGA definition are enabled by default; the other register
entities are disabled diagnostics that can be enabled in Home Assistant. It also
exposes 18 power/energy/cycle statistics, 16 software-gated lifetime meters and
10 link/identification diagnostics. The full firmware defines 273 entities,
92 enabled by default. Unsupported values remain unknown.

Power and COP estimates use the owner's confirmed 230 V single-phase supply and
3 + 3 kW backup-heater steps, with assumed power factor 1 and 100 W auxiliary
demand. Daily statistics use Home Assistant time in Europe/Madrid. The
[X10A guide](docs/x10a.md) covers estimates, counter gating and beta behavior.
Both profiles poll X10A at 9600 8E1. Set `x10a_polling: "false"` under substitutions
to disable X10A requests; the passive profile is otherwise passive only on P1/P2.

## Control behavior

The adapter observes `0xF0` and `0xF1` polls and waits for **five completed
unanswered polls** before claiming a supported slot on a subsequent poll.
It does not assume that `0xF1` exists. Polling responses are scheduled 100 ms
after capture completion; other supported responses use 30 ms. The RMT idle
capture interval adds approximately 1.25 ms after the final signal transition.
Replies are discarded if bus activity changes or the main loop is more than
5 ms late. The application requests a 1 ms loop interval, but software scheduling
and physical reply timing still require measurement.

The adapter compares received local packet readback with its transmission.
Another response on its slot, missing/mismatched readback, capture corruption,
queue drops, or loss of the auxiliary session latches control off until restart.
It continues receiving telemetry. These checks reduce avoidable interference;
software tests do not establish collision-free operation on a live installation.

A command requires an active slot and an observed, in-range controller feedback
parameter. It is queued until the controller requests the matching parameter
exchange, and each parameter permits at most one write per 10 seconds. State
comes from controller feedback, never a successful local transmission. Queued or
unconfirmed commands expire after 60 seconds; there are no automatic retries or
saved commands across reboot. `P1P2 Control Ready` indicates slot readiness;
an individual control can still refuse a write when its feedback is unseen.
`P1P2 Bus Status`, `P1P2 Control Fault` and logs report the session state.

Parameter IDs are explicit in YAML. Validate each write ID and its separate
feedback ID against captures before relying on the corresponding control.
Seeing a parameter or a valid CRC does not prove its meaning or writability.

## Hardware settings

HBS uses half-bit pulses; a conventional UART cannot directly decode them.
The RMT clock is 8 MHz with 833 ticks per bit: 104.125 µs, approximately
9,603.84 bit/s (0.04% above the target). Serial programming/logging baud is
independent. Fitted coupling and DTA timing, signal thresholds and live bus
waveforms remain bench checks. Hardware sources and fabrication snapshots are
unchanged by the firmware work; their rate annotations are tracked separately
in the changelog.

| ESP32 GPIO | Connection | Firmware behavior |
| --- | --- | --- |
| 1 (module pad 13) | U2 DIN, P1/P2 TX | Idle HIGH; RMT pulse output in active mode |
| 6 (module pad 15) | U2 DOUT, P1/P2 RX | RMT input and falling-edge activity detection |
| 0 (module pad 12) | U2 RST, P1/P2 enable | LOW enables transmission; HIGH disables it |
| 16 / 17 | UART0 TX / RX at J3 | Programming and 115200 baud logs |
| 18 / 19 | Isolated X10A TX / RX through U4 | 9600 baud, 8E1 diagnostic reads |

GPIO0's latch is loaded HIGH before enabling its output. Transmission is enabled
only around a packet, and disabled on completion, TX error and orderly shutdown.
R11 pulls RST up while +3V3 is valid; firmware cannot enforce the pin level with
controller power absent. JP1 switches controller power without disconnecting
HBS GPIOs. GPIO4/5/8/9/15 retain their boot/strapping roles, GPIO20/21/22 are
unused, and no status LED is configured. P1/P2 uses controller GND; X10A_GND
is a separate domain. See the [hardware instructions](../hardware/altherma/README.md).

## Configure and build

Run from `software/`. The build is pinned to ESPHome 2026.11.2 with ESP-IDF
5.5.6. Use a Python version supported by that ESPHome release. The first
compilation needs network access to download build dependencies.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp esphome/secrets.example.yaml esphome/secrets.yaml
openssl rand -base64 32
```

Edit `esphome/secrets.yaml` with WiFi credentials and the generated API key.
The same unique key protects API and OTA connections. Replace the example's
placeholder key. Secrets, the virtual environment and ESPHome outputs are ignored
by Git.

```sh
esphome config esphome/altherma.yaml
esphome compile esphome/altherma.yaml
```

Both profiles use the same device name and build directory. The last compiled
profile supplies `firmware.factory.bin` and `firmware.ota.bin` under
`esphome/.esphome/build/altherma-esp32/build/`. Use `altherma-passive.yaml`
in the commands to build the passive profile. The 8 MB flash layout contains
two application partitions for OTA.

## Install and inspect

Start hardware verification with the passive profile. Use a 3.3 V logic UART
adapter at J3, cross TX/RX, and power the board from P1/P2 with JP1 closed.
J3 pin 4 is a +3V3 reference, not a 5 V power input.

| J3 pin | Signal | Adapter connection |
| --- | --- | --- |
| 1 | GND | GND |
| 2 | ESP TX / GPIO16 | RX |
| 3 | ESP RX / GPIO17 | TX |
| 4 | +3V3 reference | Leave unconnected |

Hold BOOT, tap RESET, then release BOOT to enter download mode. Replace the
example port with the adapter's actual port:

```sh
esphome run esphome/altherma-passive.yaml --device /dev/cu.usbserial-XXXX
```

J3 shares P1/P2 ground; use an isolated programming adapter when isolation from
the computer is required. Pair the device with Home Assistant's ESPHome
integration using the API key. View network logs with:

```sh
esphome logs esphome/altherma-passive.yaml --device altherma-esp32.local
```

`homebus` DEBUG messages contain bytes before CRC checks. VERBOSE logging shows
rejected HBS captures. For initial acceptance, verify GPIO0 stays HIGH in passive
mode, framing/CRC at 9,600 bit/s, telemetry agreement with the appliance display,
and the parameter changes emitted when settings are changed on the main panel.
Check occupied slots, reply timing, local readback and enable/DIN waveforms
before testing writes. Validate one control and its feedback at a time.

Install the experimental active profile intentionally with:

```sh
esphome run esphome/altherma.yaml --device altherma-esp32.local
```

The active profile begins auxiliary discovery after boot. It replies to supported
requests once a slot is claimed, even when no Home Assistant command is queued.

## Development checks

```sh
python3 tests/check_firmware.py
python3 tests/check_firmware.py --compile
```

The checker uses temporary configuration copies and disposable keys, never local
WiFi secrets or a connected device. It runs address/undefined-behavior sanitizers
for 8,000 HBS round trips at 9.6/57.6 kbit/s, parity/framing/bounds cases,
10,000 malformed captures, signed temperatures, 4,000 CRC polynomial comparisons,
and Altherma telemetry/parameter/session tests with 10,000 malformed packets.
The 57.6 kbit/s cases exercise the generic codec; the firmware accepts 9.6 kbit/s.
A C++ compiler is required. `--compile` also builds both ESP32-C6 profiles.
X10A checks cover framing/checksums, echo/noise handling, signed conversions,
the upstream EPGA register-layout fixture, restart handling, gated lifetime
meters, stale readings, and power/COP integration across missing data. Pinned
beta assets have a reproducible [source importer](esphome/components/espaltherma_x10a/UPSTREAM.md).

These checks establish software behavior with synthetic packets and upstream
fixtures. They do not
validate EAVX16S23DJ6V7 field meanings, appliance acceptance, electrical behavior,
physical collision handling or live X10A operation.
