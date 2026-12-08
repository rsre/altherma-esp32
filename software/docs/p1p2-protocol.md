# Altherma P1/P2 protocol and validation limits

The target is **EAVX16S23DJ6V7**, EPGA D / EAB-EAV-EAVZ D(J), 11–16 kW,
as supplied by the owner. The firmware runs at **9,600 bit/s**. Its independent
E-series implementation uses packet facts documented by Arnold Niessen's
[P1P2MQTT](https://github.com/Arnold-n/P1P2MQTT). The reviewed reference contains
no exact EAVX16S23DJ6V7 capture or model-specific parameter profile. Generic
E-series mappings remain experimental until checked on this installation.

## Transport and measurements

| Item | Implementation |
| --- | --- |
| HBS symbols | Start 0; eight bits LSB first; even parity; stop 1; half-bit low pulse for zero |
| Timing | RMT at 8 MHz, 833 ticks per bit, 9,600 bit/s target |
| Header | Direction, peripheral address, packet type |
| CRC | Reflected generator `0xD9`, initial value zero |
| Main peripheral | Address `0x00`, the heat pump |
| Auxiliary slots | `0xF0` and `0xF1`, used only when polled and observed free |
| Capture limit | 32 bytes; E-series protocol packets accepted up to 24 bytes |
| Temperature format | Signed big-endian f8.8 for direct `0x11` temperature fields |
| Flow format | Big-endian unsigned integer in tenths of L/min at `0x13` payload offsets 8–9 |
| Auxiliary parameter IDs | Little-endian 16-bit integers |
| Parameter values | One byte in `0x35`, little-endian 16-bit values in `0x36` |

Byte offsets below count from the payload, after the three header bytes.

| Packet | Payload offsets | Interpretation |
| --- | --- | --- |
| `00 00 11` | 0–1 | Wall-controller room temperature |
| `40 00 11` | 0, 2, 4, 6 | Leaving water, DHW tank, outside unit, return water; two bytes each |
| `40 00 11` | 8, 10, 12, 14 | Mid-water, refrigerant, room, filtered outside; two bytes each |
| `40 00 13` | 8–9 | Water flow |
| `40 00 10` | 18 bit 0, 18 bit 3, 17 bit 1 | Compressor, circulation pump, defrost |

The `0x11` response requires at least 16 payload bytes; operating flags require
the documented 20-byte payload. Short packets cannot supply missing fields.
For f8.8, `15 80` represents 21.5 °C and `FA C0` represents −5.25 °C.
The room/tank/other fields can vary with installed sensors and controller mode;
raw packet validity does not establish correct sensor meaning.

## Experimental controls

| Setting | Packet type | Write ID | Feedback ID | Local command bounds |
| --- | --- | --- | --- | --- |
| Water circuit enable | `0x35` | `0x002F` | `0x002E` | 0/1 |
| Room heating enable | `0x35` | `0x0031` | `0x0030` | 0/1 |
| DHW enable | `0x35` | `0x0040` | `0x003F` | 0/1 |
| Room heating setpoint | `0x36` | `0x0000` | `0x0000` | 10–30 °C |
| DHW setpoint | `0x36` | `0x0003` | `0x0004` | 30–60 °C |
| Leaving-water heating setpoint | `0x36` | `0x0006` | `0x0006` | 25–55 °C |
| Leaving-water cooling setpoint | `0x36` | `0x0007` | `0x0007` | 5–22 °C |

These IDs and bounds are explicit YAML settings. Bounds limit software commands;
they do not specify appliance operating limits. The E-series reference reports
model-dependent IDs and distinct room/water control modes. In particular,
weather-dependent operation can make absolute leaving-water writes inapplicable.
An observed feedback ID is required, but does not prove that the configured
write ID has the intended meaning. Validate both against the main panel.

Only main-controller requests provide parameter feedback. Local echoes and
another auxiliary device's write responses cannot confirm appliance state.
Queued writes are advertised via the appropriate byte in the 14-byte `0x30`
response payload. When requested, `0x35`/`0x36` replies carry ID/value tuples;
unused tuples contain `FF`. A successful local transmission is not an appliance
acknowledgment. Matching subsequent controller feedback clears the pending
confirmation; mismatched feedback is reported as the observed state.

There is no automatic retry. Queued and unconfirmed commands expire after
60 seconds. A parameter is written at most once per 10 seconds, including when
a command supersedes one already staged. Pending commands do not survive restart.

Supported auxiliary replies are `0x30` (exchange requests), `0x31` (copied
identity/time payload with auxiliary identity byte `0x10`), `0x32` (copy),
`0x35`–`0x3D` (parameter tuples/padding), and `0x3E` (schedule acknowledgment).
Only `0x35` and `0x36` expose writes. No installer/UI control, schedule editing,
field-setting writes, restart, forced defrost, counter polling or mode-selection
control is implemented. `0x38` carries E-series counter tuples/padding; it never
carries ducted-AC HVAC commands.

## Scheduling and coexistence checks

Each supported slot must have five completed unanswered `0x30` polls, using
a 200 ms observation window per poll. A valid response resets that slot's count.
A subsequent poll can claim the free slot. An unpolled `0xF1` is never assumed
available. The adapter does not take over the main-controller role.

Polling replies use 100 ms and other replies use 30 ms after RMT capture
completion. Capture uses a 12-bit idle threshold, approximately 1.25 ms after
the final transition. These capture-relative timings are not exact wire-end
timestamps. A 1 ms application loop supports deadline checks; a response more
than 5 ms late is discarded. A GPIO falling-edge generation counter also rejects
responses when any new bus traffic starts, including packets not yet captured.
The transport checks generation and RX idle again immediately before enabling TX.

The full local readback must match the transmitted packet within 100 ms of the
transmit attempt. Missing/mismatched readback, another response on the claimed
slot, packet corruption, receive drops or 30 seconds without an addressed
auxiliary request latches control off until restart. Passive telemetry remains
available. CRC/length errors during discovery reset learning.

These are software safeguards with synthetic tests. They cannot establish
physical collision freedom, the absence of electrical interference, or reliable
EAVX16S23DJ6V7 handshake behavior. Check enable/DIN timing, packet readback,
occupied slots and appliance response on a bench. The fitted coupling/DTA network
and hardware annotations/fabrication evidence are not changed by firmware work.
The separate [X10A component](x10a.md) provides ESPAltherma beta telemetry over
the isolated UART; heating controls use P1/P2.

## Sources and provenance

Reference repository: `https://github.com/Arnold-n/P1P2MQTT.git`.
Reviewed commit: `56fa520da628e480125ab091a955b59ac53c95c3`.
Retrieved: 2026-12-08. Author: Arnold Niessen and the credited contributors.

The following links are pinned to that commit:

- [Physical encoding](https://github.com/Arnold-n/P1P2MQTT/blob/56fa520da628e480125ab091a955b59ac53c95c3/doc/PhysicalFormat/README.md).
- [Generic Daikin packet format and data types](https://github.com/Arnold-n/P1P2MQTT/blob/56fa520da628e480125ab091a955b59ac53c95c3/doc/LogicalFormat/README-Daikin.md).
- [Altherma E-series packet observations](https://github.com/Arnold-n/P1P2MQTT/blob/56fa520da628e480125ab091a955b59ac53c95c3/doc/LogicalFormat/Daikin-protocol-EHYHBX08AAV3.md).
- [Bus initialization](https://github.com/Arnold-n/P1P2MQTT/blob/56fa520da628e480125ab091a955b59ac53c95c3/examples/P1P2Monitor/P1P2Monitor.ino) and [timing/model parameters](https://github.com/Arnold-n/P1P2MQTT/blob/56fa520da628e480125ab091a955b59ac53c95c3/examples/P1P2Monitor/P1P2Config.h).
- [License record](https://github.com/Arnold-n/P1P2MQTT/blob/56fa520da628e480125ab091a955b59ac53c95c3/LICENSE.md): CC BY-NC-ND 4.0 with project-specific exceptions. P1P2MQTT source is used for reference and is not vendored into this firmware.

Local firmware provenance is recorded in
[UPSTREAM.md](../esphome/components/homebus/UPSTREAM.md).
Changes to this project belong in [CHANGELOG.md](../../CHANGELOG.md).

### Reference source hashes (SHA-256)

| Reference path | SHA-256 |
| --- | --- |
| `doc/PhysicalFormat/README.md` | `c19980a5dd51c8afefa31096f5b303f7aad555f3664b41344ac985c6df9e2b2a` |
| `doc/LogicalFormat/README-Daikin.md` | `9d0c2b6c6fb2166719843682400f9e5805b17b78540b689a4b3df5b6e68c5c40` |
| `doc/LogicalFormat/Daikin-protocol-EHYHBX08AAV3.md` | `00f005f27b14cae9c877ed7c383cf1d05a178170d4b1463bfc54f0c7ae779bb3` |
| `examples/P1P2Monitor/P1P2Monitor.ino` | `6c918d87efe4145bdd49f74d90eed5612cff5d3584a2aaf6c8d53041ab0275e6` |
| `examples/P1P2Monitor/P1P2Config.h` | `1fb7891213f4f290e43af4fff2fd6770daff9983141e9a48e6c3eeacb4f1331d` |
| `LICENSE.md` | `d834a1d02d9dfa6067be948188ba175e57ca38af9d7e4d6a6e1ef4a7aae25650` |
