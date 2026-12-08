# Changelog

Significant project changes, newest first. Dated entries summarize Git history;
commit IDs identify the detailed changes. Current operation and circuit details
belong in the READMEs, sourcing notes and design files.

## Unreleased

### 2026-12-08

- Set the HBS hardware target to 9600 bit/s, matching the existing EAVX16S23DJ6V7
  firmware. Change C1/C2 from 2.2 µF / 50 V X7R 0805 to one PSA
  FS43X226K500ERG 22 µF / 50 V X7R 1812 per bus leg; change C3/C4 from
  100 nF to Samsung CL21B474KBFNNNE 470 nF / 50 V X7R 0805. Change R14
  from 33 kΩ to 180 kΩ (nominal 180 µs DTA), sharing R4's existing part,
  and R13 from 1 kΩ to provisional 240 Ω static termination. Retain R5 = 62 kΩ
  and R9 = 82 Ω. The capacitor/static-termination choices use MAX22088 EV-kit
  guidance; CA-IF42088 timing uses its own 120–200 kΩ recommendation.
- Synchronize the active schematic, placed PCB packages/values, recipes,
  sourcing/BOM records, hardware checks and current documentation. Preserve
  component and pad UUIDs, all placements, copper and isolation domains.
  As requested, leave the larger C1/C2 footprint layout work outstanding;
  the source-hashed fabrication export is not for the current design.
  Record actual ERC/DRC/connectivity results separately without claiming a
  fabrication-ready board or physical validation.
- Record dated LCSC evidence and source hashes for the new passive selections.
  Require effective-capacitance, pulse-droop, installed termination loading,
  VRAW/3.3 V startup, Wi-Fi load-transient and thermal checks. The CA table
  gives 150 mA at 400 nF and 120 mA at 500 nF; no exact 470 nF limit or
  actual Daikin current allowance is established.
- Verify zero ERC errors (54 warnings), zero schematic-parity errors
  (50 footprint-filter warnings), nominal component/BOM consistency, hardware
  connectivity and the X10A isolation negative control. The preserved board
  geometry has 45 DRC errors, 18 warnings and two unrouted C2 connections;
  C1/C2 require placement, local routing and clearance work. The initial board
  check already reports the U1 pad 11 incomplete thermal connection. Firmware
  host sanitizer tests and both existing 9600 bit/s profile checks pass; no
  device is flashed and no new fabrication export is generated.

- Add the isolated GPIO18/19 X10A ESPHome component at 9600 baud, 8E1,
  using ESPAltherma **beta** commit
  `f1fbfca4b4c870b9424f0894e5c9cae8fc1babb9` and the EPGA D /
  EAB-EAV-EAVZ D(J) 11–16 kW definition for EAVX16S23DJ6V7. Replace the
  unconfigured X10A firmware path with nonblocking diagnostic reads; both
  profiles poll X10A, including the P1/P2 receive-only profile. Preserve all
  hardware sources, placements, connectivity, isolation domains and routing.
- Expose 204 X10A register entities (175 selected-family fields and 29 alternate
  layout labels), with beta's 29 recommended readings enabled by default;
  add 18 power/energy/cycle statistics, 16 software-gated lifetime meters and
  10 link/identification diagnostics. The complete firmware defines 273 entities,
  92 enabled by default. Keep unknown, short, unsupported and stale readings
  unavailable instead of treating them as zero/false measurements.
- Port beta's signed conversion 119, bounded field decoding, register-layout
  evidence checks, AS/model diagnostics, pre/post-poll restart guard and RTC
  daily statistics. Gate lifetime reads through 19 exact software/address maps,
  reject unloaded zero totals and retain monotonic counter values within a boot.
  Include only read commands 40/4C/49/52; X10A writes remain outside the component.
- Enable electrical-power/COP estimates with the owner's confirmed 230 V,
  single-phase and 3 + 3 kW backup-heater settings; make the assumed power factor
  1 and 100 W auxiliary demand explicit. Use Home Assistant time in Europe/Madrid
  for daily statistics and suppress energy integration across missing readings.
- Preserve the MIT license, original source hashes, pinned catalog and an
  independent reproducible importer. Adapt Arduino formatting/math dependencies
  to ESP-IDF and package beta implementation resources as private component
  files. Document current entities, operating settings and validation limits.
- Extend sanitizer checks with X10A framing, query echo/noise, 10000 malformed
  streams, signed conversion, upstream EPGA layout-fixture replay, restart
  holding, software-gated/monotonic meters, identification retries, reply
  deadlines, stale expiry, power/COP and integration gaps. No local appliance,
  electrical waveform or simultaneous live P1/P2/X10A validation is claimed.

- Identify the firmware target as EAVX16S23DJ6V7, EPGA D / EAB-EAV-EAVZ
  D(J) 11–16 kW, from the user's model information. Change both firmware
  profiles and driver defaults from 57600 to 9600 bit/s as explicitly requested.
  Update the root firmware instruction and target documentation; leave hardware
  design sources, annotations, recipes, validation snapshots and fabrication
  packages unchanged. Their 57600 bit/s annotations require separate reconciliation.
- Replace the experimental ducted-AC climate/fan/filter mappings with an
  independent Altherma E-series component and move the Greg Davill-derived
  RMT/CRC support into a shared `homebus` component. Decode E-series water,
  tank, room, outside and refrigerant temperatures, flow and operating flags.
  Expose experimental parameter switches and setpoint numbers with explicit
  read/write IDs; their applicability to this exact model remains unverified.
- Discover a free F0/F1 auxiliary slot only after five completed unanswered
  polls. Schedule polling/other responses 100/30 ms after capture completion,
  cancel on new bus activity or more than 5 ms lateness, compare local packet
  readback, and latch control off on ownership/readback/capture errors.
  Use a 1 ms application loop interval; physical timing/coexistence need bench checks.
- Require observed controller feedback before accepting writes; retain reported
  bus state until feedback changes. Encode 8/16-bit E-series parameters, request
  exchanges via 0x30, pad unused tuples with FF, limit each parameter to one
  write per 10 s and expire queued/unconfirmed commands after 60 s without
  automatic retries or reboot persistence. Do not send ducted 0x38 HVAC writes.
- Extend sanitizer tests with E-series offsets and encoding, F0/F1 occupancy,
  passive operation, reply deadlines, traffic cancellation, readback failures,
  feedback/range/rate checks and 10000 malformed packets. Keep existing codec
  and CRC checks. No appliance, X10A or live electrical validation is claimed.

- Review Arnold Niessen's P1P2MQTT at commit
  `56fa520da628e480125ab091a955b59ac53c95c3` and record source hashes,
  E-series/ducted protocol differences, auxiliary-slot timing, model-specific
  control IDs and validation limits in `software/docs/p1p2-protocol.md`.
  Record its 9600 bit/s Daikin bus initialization as conflicting evidence
  against the repository's 57600 bit/s target; retain both firmware profiles'
  required 57600 bit/s setting pending resolution. Do not copy its implementation
  or alter hardware sources, placements, connectivity or routing.
- Correct signed f8.8 temperature decoding: `FA C0` now yields -5.25 °C
  rather than +250.75 °C. Move Greg Davill's existing CRC table into the
  shared packet header and check it against the documented 0xD9 reflected
  generator with known vectors and 4000 polynomial comparisons. Keep the
  ducted packet offsets and experimental controls explicitly unverified
  for Altherma; no E-series write support or physical validation is claimed.

- Add ESPHome 2026.11.2 firmware for the ESP32-C6-MINI-1-H8, based on
  Greg Davill's `daikin_ducted` component at upstream commit
  `8aa21f9f62a97f2832461fedd51e6c700d805b12`. Vendor the maintained component
  with source hashes, author attribution and the RMT Apache-2.0 notices.
- Adapt the ESP32-C3 reference to the C6 with 8 MB flash, GPIO1 TX,
  GPIO6 RX and active-LOW GPIO0 transmit enable. Replace fixed 9600 bit/s
  timing with configurable 9600/57600 bit/s RMT timing; both board profiles
  target 57600 bit/s. Use the C6's native RMT symbol-block size.
- Initialize the transmit-enable latch HIGH before enabling its output,
  bracket transmissions with LOW/HIGH and disable TX on errors/shutdown.
  Replace shared ping-pong RX buffers with a bounded queue of copied captures;
  reject malformed/oversize captures and bound protocol reads and unit-name logs.
- Include experimental auxiliary-controller replies at address 0xF0 and a
  passive profile that refuses control and leaves TX disabled. Retain the
  ducted-AC message mappings, 18–28 °C setpoints and 10 ms response delay as
  unverified for the Altherma D6V7. Leave X10A unimplemented and its GPIOs unused.
- Add encrypted Home Assistant API/OTA access, ignored WiFi/key configuration,
  UART0 logging, diagnostics and board-specific setup/flashing instructions.
  Replace the software placeholder and README's tentative ESPHome note.
- Add isolated configuration/build checks and sanitizer-backed decoder tests
  covering 8,000 round trips, framing/parity/truncation/capacity cases and
  10,000 malformed captures. Keep physical signaling, D6V7 protocol mappings,
  controller coexistence and response timing explicitly unvalidated.

- Replace the 1ff427d-working-2ef054d6 JLCPCB export with the production
  Gerber/Excellon package under hardware/altherma/fabrication/jlcpcb/271c750/,
  generated from clean commit 271c7504574d3c0a6958e87d744abe264f827923.
  Input PCB SHA-256 is
  650be262e792fb9f27b8f0c71af8d7da6e718a84f52757c91fe586270c7492e3.
- Include nine Gerber layers, separate PTH/NPTH drills and Gerber job metadata
  in a flat 12-file ZIP. Preserve source/output hashes, export settings,
  drill report and full electrical/layout/connectivity checks outside the ZIP.
  Refill existing zones on a temporary copy; the plot PCB is byte-identical
  to the saved source. Preserve schematic, PCB placement/routing and settings.
- Verify zero ERC errors (54 warnings), zero layout DRC errors or warnings,
  zero unrouted connections and zero schematic-parity errors (50 footprint-filter
  warnings), with no ignored checks or exclusions. Connectivity and the 1.5 mm
  isolation negative control pass. Match all 386 plated holes (373 vias and
  13 component holes) and four NPTH holes to the board, verify the absent U2
  center drill, Gerber headers/layer functions, job layer membership and ZIP
  CRC/member contents. No external CAM, visual Gerber or bench acceptance is claimed.

### 2026-12-07

- Save the manually edited regulator placement/routing and ground stitching,
  with 354 track segments and 284 vias. Keep the saved JP1 geometry and
  ESP32 footprint-library antenna/courtyard/silkscreen edits. Record JP1's
  placed-footprint/library difference as a visible warning.
- Synchronize the manually removed C12 output capacitor with the BOM,
  sourcing manifest, recipes, validation and documentation. C11 supplies
  22 µF before JP1, with controller bulk after JP1; effective capacitance,
  stability and load-transient behavior remain unvalidated.
- Close the capacitor reference gap while preserving component/pad UUIDs,
  placements, wires, tracks, vias and zones: C13→C12, C14→C13, C15→C14,
  C16→C15, C17→C16, C18→C17 and C19→C18. Synchronize schematic/PCB
  references, recipes, BOMs, sourcing records and current docs together.
  The BOM contains 34 purchasing lines for 56 purchased references.
- Refresh the schematic, routing export, PCB previews and source-hashed
  validation. Verify zero ERC errors (54 warnings), zero geometric DRC errors
  (one JP1 library warning), zero schematic-parity errors (50 footprint-filter
  warnings) and zero unrouted connections. Connectivity and the 1.5 mm
  isolation negative control pass. Preserve the fabrication snapshot with its
  source hashes; a matching export and bench validation remain outstanding.

- Replace L1 PROD PSPMAA0503-3R3M-ANP (C436534) with YOUCHI
  HCTC-4030-3R3-M (C56277581), retaining 3.3 µH ±20%. Reduce nominal
  body area by about 43%, from 5.4 × 5.2 mm to 4 × 4 mm, at 3 mm maximum
  height. Use the manufacturer 1.8 × 4.6 mm lands on 3.2 mm centers.
  Preserve L1's component/pad UUIDs, nets, manually saved position, orientation
  and front side, and preserve all existing copper without routing.
- Update the L1 recipe, footprint, simplified STEP envelope, schematic and PCB
  annotations, BOMs and sourcing evidence. Add YOUCHI HCTC-4030 V1.0
  (2026-09-30) with its source hash; retain audited PROD PDF source records.
  Manufacturer data gives 32/35 mΩ typical/maximum DCR, 8 A typical
  saturation current at 30% inductance drop and 7.5 A typical thermal current.
  Record the ambiguous saturation-column heading and thermal ambient notes;
  hot saturation, fault and thermal validation remain outstanding.
- Verify zero ERC errors (55 warnings), zero geometric DRC errors (three
  warnings), zero schematic-parity errors (51 footprint-filter warnings) and
  14 unrouted connections. Preserve all 355 existing track/via objects.
  Connectivity and the 1.5 mm X10A isolation negative control pass. Exercise
  the updated generators in a temporary directory and verify model dimensions.

- Reduce R20/R21 from 0805 to imperial 0603 (1608 metric): R20 uses
  UNI-ROYAL 0603WAF1003T5E (C25803), replacing 0805W8F1003T5E
  (C149504); R21 uses 0603WAF2212T5E (C25961), replacing
  0805W8F2212T5E (C17552). Keep 100 kΩ / 22.1 kΩ, 1% tolerance,
  nominal 3.315 V output, component/pad UUIDs, positions and front side.
  Their 1.6 × 0.8 mm bodies occupy about 49% less area. Use a local
  KiCad IPC nominal R0603 footprint and matching 0603 STEP reference.
- Refresh feedback-resistor stock/specification evidence, BOMs, source notes,
  previews and electrical/layout reports. Confirm 100 mW / 75 V ratings
  against less than 0.1 mW total nominal divider dissipation. Retain the
  shared manufacturer PDF, which covers 0603 dimensions and ratings.
  Preserve all copper; the 14 unrouted connections remain open. Synchronize
  affected placement metadata with the manually saved front-layer PCB positions.

- Replace U3 AP63203WU-7 (LCSC C780769) with Texas Instruments
  LMR51420YDDCR (C5383002), a 1.1 MHz PFM synchronous buck. Preserve the
  schematic/PCB component identities, physical-pad UUIDs and footprint center.
  Physical pin functions change as follows: 1 FB → GND, 2 EN → SW,
  3 VIN unchanged, 4 GND → FB, 5 SW → EN, 6 BST → CB. Rename the automatic
  bootstrap net Net-(U3-BST) → Net-(U3-CB). Use TI DDC0006A lands:
  1.1 × 0.6 mm pads, 0.95 mm pitch and 2.7 mm row-center spacing.
- Add consecutive references R20 = 100 kΩ and R21 = 22.1 kΩ, both 1% 0805,
  for nominal 3.315 V output. Sense C11 before JP1 and return the divider to
  GND. Existing component references are unchanged; no renumbering is required.
- Replace L1 MNR4030T3R9MT, 3.9 µH, with PROD Tech
  PSPMAA0503-3R3M-ANP (C436534), 3.3 µH. Its typical 6 A saturation rating
  provides nominal margin above U3's tabulated 5.1 A maximum peak limit;
  hot saturation/fault behavior remains a bench check. Add the manufacturer's
  1.8 × 2.5 mm lands on 4 mm centers and a matching local STEP envelope.
  Preserve L1's center and pad UUIDs; place it on B.Cu with provisional
  bottom-layer feedback-resistor placements. Update recipes, libraries, board,
  sourcing manifest, BOMs and the model builder together (34 lines, 57 parts).
- Correct stale schematic/PCB supplier fields on R13 from the R2/R3 anti-surge part to
  its existing 1 kΩ UNI-ROYAL 1206W4F1001T5E selection (C4410), matching the
  schematic/BOM. Keep R13's value, geometry, placement and connectivity intact.
- Remove 13 regulator-area track segments, two output-sense vias and four
  incompatible local copper zones. Preserve 608 existing track/via objects,
  all ground vias, unrelated footprint geometry, antenna and isolation
  exclusions. Clear derived zone fills; add no routing or pours. Leave 14
  connections unrouted as requested. The fabrication snapshot is not suitable
  for the changed design; complete the regulator layout before a new export.
- Save TI LMR51420, PROD PSPMAA series/package and UNI-ROYAL resistor
  datasheets with source hashes and dated sourcing evidence. Update hardware,
  controller, comparison and sourcing notes; refresh schematic/PCB previews,
  netlist, routing export and validation reports. Keep source-hashed review
  evidence and manufacturer PDFs intact.
- Verify zero ERC errors (55 warnings), zero geometric DRC errors (three
  warnings), 14 unrouted connections and zero schematic-parity errors
  (51 footprint-filter warnings). Connectivity, divider bounds and the 1.5 mm
  X10A isolation negative control pass. Exercise generators only in an isolated
  temporary directory; do not regenerate over the manually edited design.
  No bench, thermal, surge, RF or fabrication acceptance is claimed.

### 2026-12-05

- Save manual PCB edits removing 424 stitching vias (28 vias remain),
  rerouting the bottom-layer HBS_VRAW feed and adding the bottom-layer
  input-network copper-pour exclusion. Retain the component placements.
  Fresh DRC reports zero errors and unrouted connections, one dangling-via
  warning and 50 footprint-filter parity warnings. The current fabrication
  package predates these layout edits and requires regeneration for this PCB.
- Add docs/lcsc/CA-IF42088_English.pdf as a local datasheet reference.
- Use unidirectional TVS graphics and K/A pin names for D5 SMBJ24A and
  D6/D7 SMAJ5.0A. Keep the local TVS symbol identity, pin 1 cathode,
  pin 2 anode, component/pin UUIDs, positions and all wiring unchanged.
  Update the local library, schematic cache and generator source together.
- Synchronize automatic net names Net-(D6-A1) -> Net-(D6-K) and
  Net-(D7-A1) -> Net-(D7-K) in PCB metadata, netclass assignments,
  XML netlist and the routing export. Preserve physical connectivity,
  placement, tracks, vias and copper geometry for the symbol correction.
- Refresh the schematic PDF and ERC/DRC snapshots. Verify unchanged complete
  pin groups and generator/library/cache agreement, zero ERC/DRC errors and
  zero unrouted connections. The 54 ERC and 50 footprint-filter parity
  warnings remain visible, with no ignored checks.
- Enable all nine formerly ignored ERC/DRC check categories as warnings, with
  no ERC or DRC exclusions. Fresh checks report zero errors and zero unrouted
  connections, 54 ERC warnings (50 footprint filters, three four-way junctions,
  one single global label), and 50 schematic-parity footprint-filter warnings.
  Refresh the current ERC/DRC snapshots without suppressing these findings.
- Record the removal of the 0.6 mm / 0.3 mm GND via at U2's exposed-pad center
  (125.3018, 67.4870 mm). The PCB has no drill in this soldering surface;
  remaining ground connectivity passes DRC. The saved PCB also omits a
  zero-radius keepout fillet setting; placement and routing are retained.
- Replace the b525863 fabrication export with
  hardware/altherma/fabrication/jlcpcb/1ff427d-working-2ef054d6/, generated
  from the current working tree based on 1ff427d. Input PCB SHA-256 is
  2ef054d6d91e920affc47bb74435b38363aa4e92f942005d68dd9158f029dc7c.
  Preserve source/project hashes and full warning reports in the package.
- Verify all 465 plated holes (452 vias and 13 component holes), four NPTH
  holes, absent QFN center drill, Gerber layer headers, ZIP CRC and member
  hashes. Refill only a temporary copy; the resulting plot PCB is byte-identical
  to the input PCB. No external CAM acceptance is claimed.
- Add a full PCB design review covering reference circuits, component ratings,
  placement/routing, JLCPCB fabrication/assembly and all 32 LCSC purchasing lines.
  Record 20 findings with priorities, evidence and release checks.
- Preserve fresh ERC, refilled-copy DRC/parity, connectivity and isolation
  negative-control results, geometry measurements, source hashes and supplier
  snapshots alongside the report. Record zero immediate LCSC stock for U3
  AP63203WU-7 and distinguish catalog presence from assembly allocation.
- Leave schematic, PCB geometry, routing, component selections and current
  fabrication exports unchanged.

## 2026-12-05

- Generate the JLCPCB Gerber/Excellon package from commit b525863,
  including its via stitching, with input PCB SHA-256
  c182028f9da8d4dc79fde31bc9b38db8e9246ad30855992942f67cc58219b3ea.
  Keep only hardware/altherma/fabrication/jlcpcb/b525863/, replacing
  the e85941b export, and update the package link and current DRC report.
- Include nine Gerber layers, separate PTH/NPTH drills and Gerber job
  metadata in a flat 12-file ZIP, with source/output hashes, settings,
  drill report and DRC outside the archive. Refill existing zones on a
  temporary copy; preserve repository schematic, PCB placement and routing.
- Verify zero DRC errors, warnings, unrouted connections or parity findings.
  Match all 466 plated and four non-plated hole locations/diameters to the
  board; check Gerber headers, layer functions, archive CRC and member
  hashes. KiCad normalizes a zero-radius keepout fillet in the temporary
  plot copy; loaded keepout geometry and settings remain equivalent.
  No external CAM or visual Gerber validation is claimed.

- Save manual C2, D5, D7, R1, R3 and R9 placement adjustments; retain
  tracks, vias, board outline and component identities. Refill existing
  zones on the checked copy and refresh the routing export, PCB previews
  and DRC report without changing placement or routing.
- Schematic parity passes with no unrouted connections or DRC warnings.
  Two clearance errors remain between R1 pad 2 (HP) and AIO traces:
  0.0944 mm and 0.1343 mm against the required 0.1500 mm. The unchanged
  schematic retains passing ERC and hardware-connectivity results.
  The existing e85941b Gerber package does not include these placement
  edits and requires regeneration for this layout.

- Keep only the current e85941b JLCPCB export; remove the superseded
  7e8e0fd-working-8e492d8b review package. Add agent instructions to keep
  a single current export on future regenerations, preserving its source
  hashes and validation metadata. Older committed exports remain in Git.

- Generate a JLCPCB Gerber/Excellon package from commit e85941b,
  input PCB SHA-256
  f506a8a04be028b5dd42738d38f707e4c98223cb51a71c718435e6899d3657b9.
  Store it under hardware/altherma/fabrication/jlcpcb/e85941b/ and link
  the current hardware notes to its package instructions.
- Include nine Gerber layers, separate PTH/NPTH Excellon drills and Gerber
  job metadata in a flat 12-file ZIP. Record source/output hashes, plot
  settings, drill report and DRC outside the archive. Refill existing zones
  only on a temporary copy; preserve repository schematic and PCB files.
- Verify zero DRC errors, warnings, unrouted connections or schematic-parity
  findings. Match all 57 plated and four non-plated hole locations/diameters
  to the PCB, check Gerber headers/layer functions and ZIP member contents,
  and verify archive CRC and SHA-256. No external CAM or visual Gerber
  review is claimed; electrical and RF validation limits still apply.

- Mark all four unconnected mechanical mounting holes as board-only, retaining
  their BOM/placement-file exclusions, UUIDs, positions and drill geometry.
  Rename the lower-left duplicate H4 (UUID
  6598cc64-737f-47bd-8420-b1628f41e01e) to H3; retain H1, H2 and the
  lower-right H4. No schematic or electrical component references change.
- Refresh the routing export, PCB previews and DRC report. Schematic parity
  and layout DRC pass with no findings, warnings or unrouted connections.
  Verify that only mounting-hole attributes and the H3 reference change;
  all other board geometry, placement, routing and zone data are preserved.

- Save manual X10A supply/UART routing, BOOT/+3V3/HBS_VCC connections
  and an additional via. Narrow U1's antenna rule area from local
  X = −21.6…+21.6 mm to −18.5…+14 mm, keeping its Y limits and all
  copper/component prohibitions. Move the right antenna courtyard boundary
  to +14 mm; preserve pad geometry and module placement. Synchronize
  the footprint-library generator and document the custom RF margins.
- Refresh the routing export, footprint/PCB previews and DRC report. No
  DRC layout errors, warnings or unrouted connections remain; five
  mounting-hole parity findings remain. The unchanged schematic retains
  passing ERC and hardware-connectivity results. RF performance with
  the narrower antenna clearance is not validated.

- Save the revised logo position/orientation and U1 editor metadata. Align
  the CP10 library polarity mark with the placed C6 footprint; retain its
  pad dimensions, pitch and drill sizes. Preserve all component pads,
  copper routing, vias and board outline.
- Refresh the routing export, PCB previews and DRC report. Two DRC errors
  remain (antenna exclusion and courtyard overlap), with no warnings,
  four unrouted connections and five mounting-hole parity findings. The
  unchanged schematic retains passing ERC and hardware-connectivity results.

- Save manual U4, H2 and logo placement edits, X10A TX/RX and +3V3
  routing refinements, two relocated vias, board-outline adjustments and
  the C6 polarity-mark position. Preserve the saved geometry during checks.
- Refresh the routing export, PCB previews and DRC report. The saved layout
  has three DRC errors, one warning, four unrouted connections and five
  mounting-hole parity findings. The unchanged schematic retains passing
  ERC and hardware-connectivity results.

## 2026-12-04

- Save manual J3-area +3V3 rerouting and UART TX/RX trace refinements,
  retaining component placements, vias and board outline. Refresh routing
  export, PCB previews and the DRC report from the saved layout. The board
  retains 19 DRC errors, 5 warnings, four unrouted connections and five
  mounting-hole parity findings; the unchanged schematic retains passing
  ERC and hardware-connectivity results.

- Replace the J3 1×4 UART header with a 2×2, 2.54 mm straight male header,
  Ckmtw B-2100S04P-B110 (LCSC C124362). Use an odd/even two-row schematic
  symbol and local Header2x2 footprint with the matching STEP model. Keep
  pin 1 GND, pin 2 ESP TX, pin 3 ESP RX and pin 4 +3V3 reference, including
  existing symbol/footprint/pad UUIDs and the PCB pin-1 position/orientation.
- Reposition only J3's schematic stubs/labels and fields for the two-row
  symbol. Update its sourcing timestamp/evidence, BOMs, design metadata,
  recipe, reference style, pinout documentation and validation expectation.
  The supplier catalogue verifies 2.54 mm pin/row pitch; recommended lands
  remain unverified because its PDF cannot be retrieved. Use standard KiCad
  1.0 mm holes and 1.7 mm pads; remove the unused Header4 library footprint.
- Preserve surrounding component placement and routing. Pins 2–4 move with
  the new footprint and require checking/routing in the manual layout.
  Existing Gerber snapshots require regeneration for this connector change.
- Verify passing ERC, unchanged electrical pin groups, sourcing/BOM agreement
  and the 1.5 mm isolation negative control. Preserve the saved board's
  19 DRC errors, 5 warnings, 8 unrouted connections and 5 mounting-hole
  parity findings; no additional findings appear with the new header.
- Include the subsequent manual J3 placement and three added routing
  segments, along with board-outline edits. Refresh the PCB previews,
  routing export and DRC report from that saved layout: 19 errors,
  5 warnings, four unrouted connections and the same five mounting-hole
  parity findings remain. Preserve placements and routing during checks.

- Reduce the X10A-to-controller functional-isolation clearance from 3 mm to
  1.5 mm, retaining separate GND/X10A_GND domains and explicit millimeter
  units in the rule. Update the board generator and current documentation.
- Change the temporary isolation DRC control to insert a 1.0 mm gap and
  require the reported minimum to be 1.5000 mm. Preserve all component
  placements and routing while refilling existing zones for the new clearance.
- Verify schematic parity, hardware connectivity and the revised clearance
  negative control. Keep the latest saved layout's other 10 DRC errors,
  11 warnings and 15 unrouted connections visible in the report. Refresh
  the board previews and routing export. Existing Gerber packages remain
  pinned to their recorded source/rule hashes and require regeneration for
  the 1.5 mm rule.

- Generate a JLCPCB Gerber/Excellon review package from the saved working
  PCB based on 7e8e0fd, input SHA-256
  8e492d8b1b884f165578eec82bcf5ad56ac74ce574cff75f39f542afb7cb7a44. Store it under
  hardware/altherma/fabrication/jlcpcb/7e8e0fd-working-8e492d8b/.
  Include nine Gerber layers, separate PTH/NPTH drills and Gerber job metadata
  in a flat ZIP, with a source/output manifest, drill report and DRC outside it.
- Use Protel extensions, X2 layer metadata, 4.6 mm Gerber coordinates and
  absolute-origin decimal Excellon output. Refill existing zones on a temporary
  copy; preserve repository schematic, PCB geometry and routing. Match all
  53 plated and 4 non-plated hole locations/diameters to the board and
  verify the archive's file contents and checksums.
- Mark this export review-only: it has 9 DRC errors, 5 warnings,
  2 malformed-outline findings and 11 unrouted connections. Schematic
  parity passes. No external CAM or visual Gerber validation is claimed.

- Reduce the RS logo uniformly to half width and half height: 12 mm to 6 mm
  nominal height, with visible artwork changing from 11.256 × 11.9976 mm to
  5.628 × 5.9988 mm. Scale its filled silkscreen contours, stroke and
  courtyard about the footprint origin, retaining its angle and UUIDs.
  Include the subsequently saved LOGO1 placement and manual H2,
  footprint-geometry, ground-fill and board-outline edits; retain all copper
  routing and component values.
- Use RS_Logo_6mm_SilkScreen in the library, reference style and generator.
  Update the logo-placement helper to accept existing size variants, and
  replace the 12 mm library footprint and footprint preview with 6 mm files.
  Refresh routing export and PCB previews. No component purchases change.
- Verify exact 0.5 artwork scaling and agreement with the SVG generator;
  schematic parity passes. DRC retains the saved board's 22 errors,
  2 warnings and two unrouted connections, including its pre-existing
  malformed outline and copper-to-edge findings; no new violations appear.

- Save manual +3V3 distribution rerouting and revised layer-transition vias,
  including two additional 0.6 mm / 0.3 mm vias. Include the latest saved
  P1P2_TX, P1P2_RX and P1P2_ENABLE routing edits, ground-fill update and H2
  mounting-hole relocation. Component values and all other footprint
  identities and placements remain unchanged.
- Refresh the routing export, PCB previews and DRC report. Schematic parity
  passes. The H2 placement has five DRC errors: antenna exclusion, courtyard
  overlaps with U1/C14/J3 and a plated hole inside H2's courtyard. The same
  two unrouted connections remain: ESP_EN at U1 pin 8 and HBS_VCC at R6
  pad 1. The unchanged schematic retains passing ERC and connectivity results.

- Save manual refinements to the controller power/reset and boot placement,
  JP1, P1/P2/HBS and X10A blocks, VRAW reservoir, mounting holes and logo,
  with revised routing, vias and zone geometry. Component values and all
  schematic pin groups remain unchanged; preserve the saved board geometry.
- Refresh PCB previews, routing export and the layout report. Schematic parity,
  hardware connectivity and the X10A clearance negative control pass; the
  unchanged schematic retains its passing ERC result. There are no DRC
  layout violations. Two unrouted connections remain: ESP_EN at U1 pin 8
  and HBS_VCC at R6 pad 1.

- Save the compacted PCB outline, lower mounting-hole and logo placements,
  revised buck and P1/P2/HBS component organization, relocated reset/boot
  buttons, routing, vias, zones and editor routing presets. Component values
  and schematic pin groups remain unchanged; preserve all saved geometry.
- Refresh the PCB previews, routing export and DRC report. Schematic parity,
  hardware connectivity and the X10A clearance negative control pass; the
  unchanged schematic retains its passing ERC result. The current PCB has
  8 DRC errors, 2 warnings and eleven unrouted connections. Findings include
  X10A clearances, H1 antenna/courtyard and R5/C6 courtyard overlaps, C15/C18
  ground thermals, dangling tracks and incomplete power/reset/boot routing.

- Save manual schematic organization of the external module decoupling:
  place C17 beside C16 and share wired supply/ground connections. Remove
  the redundant ground symbol; all component values and pin groups remain
  unchanged.
- Save the reorganized buck, P1/P2 input/protection and HBS placement,
  revised controller decoupling/reset placements, boot-switch relocation,
  routing, vias and zone geometry. Preserve the saved board while refreshing
  the schematic PDF/netlist, PCB previews, routing export and check reports.
- ERC, schematic parity, hardware connectivity and the X10A clearance negative
  control pass. The saved layout has 20 DRC errors, 8 warnings and ten
  unrouted connections. Findings include X10A clearances, HBS_VRAW vias near
  the ESP32 exposed ground pad, H1 antenna/courtyard overlap, C15/C18 ground
  thermals and incomplete power/boot routing.

- Remove the additional ESP32 supply capacitor C17 (10 µF). Keep C16
  (100 nF) and original C18 (22 µF), matching the external module circuit
  in ESP32-C6-MINI-1/1U datasheet v1.5, §9, Figure 9-1, page 40.
- Renumber original C18→C17, C19→C18 and C20→C19 across the schematic,
  PCB, BOMs, sourcing records, recipes, validation and current documentation.
  Preserve retained UUIDs, positions and routing. Remove four dedicated
  schematic branch wires, two redundant junctions and two PCB capacitor
  stubs; retain the nearby ground via. No new routing or zones are added.
- Synchronize metadata, recipes and current documentation with the saved
  manual JP1 solder-bridge replacement and TP1/TP2 removals. Exclude JP1
  from purchased parts and remove its header/shunt sourcing. Support its
  library-qualified footprint in the board generator. The BOM contains
  55 purchased references in 32 ordering lines. The nominal output/controller
  bulk capacitance is 66 µF, corresponding to about 54 mA of charging current
  over the buck's 4 ms soft start, before load current and bias derating.

- Validate that all retained pin groups, footprint/pad identities, placements,
  track/via geometry and zone boundaries are preserved. ERC, schematic parity,
  hardware connectivity and the X10A clearance negative control pass. Isolated
  recipe generation agrees on every reference, UUID, value, footprint and pin
  group. DRC retains the latest saved layout's 6 errors, 17 warnings and four
  unrouted connections. Refill existing zones and refresh review exports and previews.

- Save manual schematic cleanup: move SW1 and its junction, remove the TP2
  P1P2_RX test-point symbol and stub, and consolidate wires. All retained
  components, values and pin groups remain electrically unchanged.
- Refresh the schematic PDF, XML netlist, ERC, PCB parity and hardware-check
  records. ERC passes. The unchanged PCB retains TP2, producing one extra-
  footprint parity warning; design metadata/recipes also retain TP2, so the
  hardware connectivity validator fails pending synchronization. Existing PCB
  layout findings remain 9 errors, 2 warnings and six unrouted connections.

- Change D5 from MDD SMBJ16A (C2993982) to unidirectional SMBJ24A
  (C123819), keeping its SMB footprint, cathode/anode connections, UUIDs,
  placement and all PCB copper. Update native part fields, recipes, value
  checks, sourcing evidence, BOMs, current documentation and review exports.
- Document D5's 24 V standoff, 26.7–29.5 V breakdown and 38.9 V maximum
  clamp at 15.5 A for a 10/1000 µs pulse. The rated clamp exceeds U2's
  28 V absolute maximum; complete surge protection remains unvalidated.
  Include the downstream 32 V recommended buck-input limit and 35 V
  reservoir rating in the required residual-surge checks.

- Include saved manual PCB edits: relocate C1/C2 and TP2, revise the P1/P2
  coupling and +3V3_BUCK routing, and add one via. Preserve this saved geometry
  while refreshing the PCB previews, routing export and layout report.
- Verify D5's retained footprint and pin connections. Schematic parity,
  hardware connectivity and the X10A clearance negative control pass;
  the unchanged schematic retains its passing ERC result. The current board
  has 9 DRC errors, 2 warnings and six unrouted connections, including TP2.

- Set the HBS target to 57.6 kbit/s. Replace the two parallel 22 µF / 50 V
  1812 capacitors per bus leg with one 2.2 µF / 50 V X7R 0805 capacitor per
  leg: Samsung CL21B225KBYNNNE (LCSC C2762602). Retain original C1 and C3
  identities/centers; remove original C2/C4 and their redundant branches.
  Record the selected part's own stock timestamp and evidence hashes.
- Change R14 from 180 kΩ to 33 kΩ, UNI-ROYAL 0805W8F3302T5E (C17633),
  retaining its footprint, UUID and placement. Its nominal 33 µs DTA interval
  is close to the CA-IF42088's 34 µs unprogrammed default. Keep the 100 nF
  active-inductor capacitors and 62 kΩ slew resistor. Update current rate,
  coupling and timing notes; actual bus bias/waveforms still need verification.
- Keep references consecutive with this old-to-new capacitor mapping:
  C3→C2, C5→C3, C6→C4, C7→C5, C8→C6, C9→C7, C10→C8, C11→C9,
  C12→C10, C13→C11, C14→C12, C15→C13, C16→C14, C17→C15, C18→C16,
  C19→C17, C20→C18, C21→C19, C22→C20. Preserve all remaining symbol,
  footprint and pad identities and placements; resistor references stay unchanged.
- Remove two obsolete PCB branches and retarget four existing pad connections
  to the smaller 0805 lands. Preserve all other copper, vias and zone boundaries.
  Rename automatic net Net-(C7-Pad1) to Net-(C5-Pad1) consistently. Update
  recipes, pin/value checks, sourcing records, BOMs, current instructions and
  comparison notes; retire the unused PSA capacitor datasheet. The BOM has
  57 fitted references in 33 purchasing lines.
- Verify pin groups, values, sourcing/BOM consistency, 0805 lands/model, retained
  geometry, sequential references and isolated recipe generation. ERC, schematic
  parity, hardware connectivity and the X10A clearance negative control pass.
  DRC retains the same 12 errors and 2 warnings, with five unrouted connections.
  Refresh existing fills, schematic PDF/netlist, reports, routing export and
  PCB previews. The isolator removal is committed separately as d647b54.

- Include the latest manual schematic organization of the X10A and buck
  blocks and R11 pull-up, preserving the direct-GPIO pin groups. Refresh
  the schematic PDF/netlist, ERC and PCB parity report for this saved sheet.

- Remove U5/U6 CA-IS3720HS signal isolators, their C15–C18 bypass capacitors
  and the redundant R15 receiver pull-up. Connect GPIO1 directly to U2 DIN
  (pin 2), GPIO6 to open-drain DOUT (pin 1), and GPIO0 to RST (pin 3).
  Retain R10 = 4.7 kΩ for RX, R12 = 10 kΩ for TX idle and R11 = 20 kΩ
  for transmit disable, all pulled up to switched +3V3. Document that their
  HIGH bias requires valid controller power and that JP1 does not disconnect
  the signal pins or guarantee transmitter disable with the controller off.
- Keep references sequential while retaining all surviving symbol, footprint
  and pad identities, PCB placements and text styles. Capacitor mapping:
  C19→C15, C20→C16, C21→C17, C22→C18, C23→C19, C24→C20, C25→C21,
  C26→C22. Resistor mapping: R16→R15, R17→R16, R18→R17, R19→R18, R20→R19.
  Keep C1–C14, R1–R14 and U1–U4 unchanged.
- Prune 52 PCB trace branches serving the deleted components. Preserve the
  remaining copper, all vias, zone boundaries and isolation/antenna rules;
  leave the three new direct HBS signal connections unrouted. Update recipes,
  checks, sourcing records, BOMs, current instructions, reference comparison
  and review exports. The BOM contains 59 fitted references in 32 purchasing
  lines. Retire the unused isolator symbol definitions and local datasheet.
- Verify direct pin groups and pull-up rails, sequential references, retained
  geometry, manifest/BOM consistency and isolated recipe generation. ERC,
  schematic parity, hardware connectivity and the X10A clearance negative
  control pass. DRC retains the same 12 errors and 2 warnings from the saved
  manual layout; unrouted connections increase from 2 to 5. No PCB routing
  or additional ground pours are generated.

- Save the subsequent manual PCB rearrangement with the wider U2 input
  approaches: reduce the outline from approximately 66.04 × 71.12 mm to
  49.39 × 63.53 mm, move the buck/UART/X10A sections, mounting holes and
  logo, and retain the associated trace/via and copper-zone edits. Preserve
  the saved geometry while refilling existing zones and refreshing review
  reports, routing export and PCB previews.
- Record the current layout findings separately from the earlier passing
  input-routing checks: schematic parity and ERC pass; DRC reports 12 errors,
  2 warnings and 2 unrouted connections. Findings include 3 mm X10A isolation
  violations, H1 in the antenna exclusion/courtyard, C21's starved ground
  thermal, silkscreen issues and incomplete +3V3 connections at R17/C21.
  Keep these layout findings open; the connectivity/X10A negative control
  verifies the schematic topology and rule enforcement, not a clean PCB.

- Narrow the local AIO connection between R2, R13 and U2 pin 11 to 8 mil
  (0.2032 mm). Reroute HP and HN with 25 mil (0.635 mm) feeds and 18 mil
  (0.4572 mm) sections through the R9 pad corridor. Use 12 mil (0.3048 mm)
  pin entries; retain a short 10 mil (0.254 mm) HN bend where the R9 pad
  and U2 fan-in constrain clearance. Keep the 0.15 mm clearance rules.
- Move the local ground via from (124.4092, 87.592) mm to
  (123.35, 87.592) mm to clear the wider HP path. Preserve component
  positions, pad/net assignments, other routing, zone boundaries and U2's
  direct pin-9-to-exposed-pad ground connection. Update current routing
  notes and agent instructions with the local width exceptions.
- Verify all intended AIO/HP/HN pin groups through the new routing, and
  check the relocated via drill against every SMD paste land. ERC, DRC,
  schematic parity, hardware connectivity and the X10A clearance negative
  control pass; there are zero unrouted connections. Refresh existing
  copper fills, review reports, routing export and PCB previews.

- Reroute U3's output feedback from the front-layer 25 mil path to a separate
  0.2 mm path mainly on the bottom layer, with two 0.6 mm / 0.3 mm transition
  vias. Keep the sense connection on +3V3_BUCK before JP1 and preserve all
  component placements. Include the associated ground-via adjustments and
  refreshed existing copper fills, routing export and PCB previews. DRC and
  schematic parity pass with zero findings and zero unrouted connections.
  Update the current routing description to reflect the completed feedback route.

- Refine the manual buck layout: straighten the 25 mil +3V3_BUCK trace
  around C12, reshape the SW copper zone, add a short C12-to-SW trace,
  adjust the local GND-zone boundary and move one ground via 0.1016 mm.
  Preserve component positions and the saved pad/teardrop settings; retain
  the project's 0.9 × 0.95 mm undrilled pad-edit defaults. Refresh existing
  fills, the routing export and PCB previews. DRC and schematic parity pass
  with zero findings and zero unrouted connections.

- Extend the buck's local front-layer GND zone 0.254 mm to the right and
  refresh its fill plus the surrounding ground plane. Preserve all component
  placements, pads, tracks and vias; update PCB review exports. DRC and
  schematic parity pass with zero findings and zero unrouted connections.

- Include the latest manual buck layout: move U3, L1, C8 and C11–C14/C26,
  retain the revised traces, and preserve local HBS_VRAW, +3V3_BUCK, SW and
  GND copper zones plus the current zone defaults. Refill existing zones
  without moving components or changing routing; refresh the routing export,
  PCB previews and electrical reports. The completed saved board passes ERC,
  DRC and schematic parity with zero findings and zero unrouted connections;
  hardware connectivity and the 3 mm X10A clearance negative control pass.

- Reduce C12's bootstrap capacitor from 0805 Yageo CC0805KRX7R9BB104
  (C49678) to imperial 0603 Samsung CL10B104KB8NNNC (C1591), retaining
  100 nF / 50 V X7R and the direct BST-to-SW connection. Preserve its PCB
  center, orientation, footprint/pad identities and all existing routing.
  Add the local C0603 land pattern, matching 3D-model reference, smaller
  centered PCB reference text and generator support. Update schematic/PCB
  sourcing fields, BOMs and the timestamped stock/specification record;
  66 fitted references now use 33 purchasing lines.
- Verify C12's 0603 lands/model and unchanged BST/SW topology, footprint/pad
  identities, placements and existing tracks/vias. ERC, schematic parity,
  hardware connectivity and the X10A clearance negative control pass. After
  refilling existing zones, DRC matches the saved layout: 11 unrouted items
  and one existing dangling-track warning. Refresh review exports and keep
  the silkscreen reference within the board's minimum height/stroke limits.
- Add C26, a 100 nF / 50 V X7R 0805 MLCC in parallel with C11 on HBS_VRAW
  and GND. Reuse Yageo CC0805KRX7R9BB104 (C49678) and its existing dated
  sourcing line. Keep capacitor references sequential through C26; no existing
  capacitor is renamed. The BOM now has 66 fitted references in 32 purchasing lines.
- Place C26 between C11 and U3, beside VIN/GND. Shift C11 1.905 mm right to
  provide courtyard clearance; preserve all other placements and existing tracks.
  Wire the schematic directly into the local input/ground rails with junction
  dots, and move the two value fields below the ground rail for readability.
  Update the circuit recipes, net-group definitions and hardware checks.
- Verify C26 shares C11/U3 VIN and GND, all existing tracks are retained and
  no new clearance/courtyard findings appear. ERC, schematic parity, connectivity
  and X10A negative control pass. PCB routing has 11 unconnected items,
  including the new VIN branch, and the pre-existing dangling-track warning.
  Refresh BOMs, netlist, schematic PDF, routing export and PCB previews.
- Audit the remaining buck components against AP63203 Figure 21, Table 2 and
  capacitor-selection guidance. C11 (10 µF / 50 V X7R), C12 (100 nF / 50 V X7R)
  and C13/C14 (2 × 22 µF / 25 V X7R) already match the nominal recommendations.
  Verify direct feedback before JP1, EN-to-VIN and the BST-to-SW capacitor;
  record DC-bias, ripple-heating and unfinished-layout validation limits.
- Align C12/C13/C14 recipe annotations with the fitted selections and extend
  hardware checks to reject wrong buck capacitor values, insufficient voltage
  ratings, misplaced bootstrap connections and incorrect feedback/enable nets.
- Run the extended buck checks and reject an intentionally incorrect 10 nF
  bootstrap capacitor in a temporary netlist. ERC, schematic parity and the
  X10A negative control pass; the saved layout still has its existing 10
  unrouted connections and one dangling-track warning. No further component
  substitutions or PCB edits are needed for nominal capacitor agreement.
- Match AP63203 Table 2 by changing L1 from 4.7 µH MNR6028T4R7MT to
  3.9 µH MNR4030T3R9MT (LCSC C18222026). Reduce its body from 6 × 6 mm
  to 4 × 4 mm, with 3.0 mm maximum height. Preserve its placement, angle,
  footprint/pad identities, schematic wiring and existing PCB tracks.
- Use the manufacturer land pattern (1.1 × 3.7 mm pads, 1.9 mm gap), a
  matching local STEP model and the current MNR40 datasheet. Update recipes,
  reference styles, sourcing, BOMs and design fields; retire the MNR6028
  footprint/model/datasheet. Record 57 mΩ typical / 74 mΩ maximum DCR and
  conservative 3.0 A saturation / 2.1 A thermal ratings. Document the controller
  load scope and lack of validation for sustained 2 A output.
- Preserve the latest manual buck-area placement and routing edits, including
  its incomplete routes, while refreshing the schematic, routing and PCB review
  files. Keep component-selection validation separate from the existing layout
  findings.
- Verify exact manufacturer lands, sourcing/BOM consistency, model references
  and library generation. ERC, schematic parity, connectivity and the X10A
  negative control pass. DRC findings are unchanged from the saved manual
  layout: 10 unrouted connections and one dangling +3V3_BUCK track warning.

- Change C8 from the low-impedance Rubycon 35ZLH330MEFC10X12.5 (C75177)
  to the general-purpose Nichicon UVZ1V331MPD (C445105). Keep 330 µF / 35 V,
  the CP10 footprint, polarity, placement and copper unchanged. Remove the
  low-ESR requirement from its value; retain C11 as the local ceramic buck bypass.
- Update C8's schematic/PCB fields, recipe, design data, both BOMs and sourcing
  snapshot. Record the replacement's own stock timestamp and evidence hashes;
  use the manufacturer's 1000-hour / 105 °C endurance rating rather than the
  distributor's 10000-hour listing. Include the current Nichicon VZ datasheet.
- Refresh the netlist, schematic PDF and review reports. ERC, DRC, schematic
  parity, hardware connectivity and the X10A clearance negative control pass;
  verify C8's fields agree across the design, manifest and BOMs.

- Include the latest manual PCB save: narrow the two rectifier-return
  segments from D5 pin 2 toward U2 pin 8 from 25 mil to 10 mil and retain
  the updated footprint field IDs. Update the current routing note and
  refresh the filled board, routing export, previews and electrical reports.
  ERC, DRC and schematic parity pass with zero findings; connectivity and
  the 3 mm X10A negative control pass.

- Widen the P1/P2 connector, bridge, TVS and AC-coupling input network to
  25 mil (0.635 mm), with 10 mil (0.254 mm) U2 approaches where component
  clearances limit width. Cover J1, D1–D7, C1–C4 and R1/R2/R3/R9/R13.
- Adjust the two bridge-output corridors and U2 fan-in paths without moving
  components. Remove the redundant outward U2 pin 9 ground branch, widen
  its existing direct connection to the exposed pad to 10 mil, and move
  the adjacent ground-stitching via clear of the wider input route.
- Add a P1P2 netclass and matching generator/routing-export defaults for
  all ten input nets; retain the schematic's existing automatic net names.
- Verify all input pin groups through routes at least 10 mil wide, with
  67 segments at 25 mil and 17 segments at 10 mil. ERC, DRC, schematic parity
  and the 3 mm X10A negative control pass. Preserve footprint identities,
  placements, both ground-zone boundaries and all unrelated routing; refresh
  the routing export, reports and PCB previews.

- Widen HBS_VCC routing through C9/C10 and R6 to 25 mil (0.635 mm), keeping
  a short 10 mil (0.254 mm) escape from U2 pin 17 for fine-pitch clearance.
  Add HBS_VCC to the Power netclass and routing export; preserve all component
  placements, net connections and other routing. ERC, DRC and schematic parity
  pass; refresh the routing export and PCB review files.
- Widen HBS_VRAW main routing to 25 mil (0.635 mm), retaining short 10 mil
  escapes at U2's fine-pitch VRAW/EN pads. Feed C8 on the bottom layer through
  paired 0.6 mm / 0.3 mm vias; widen the existing C8–C11–U3 input path.
  Add HBS_VRAW to the Power netclass and routing export.
- Fix U3 pin 4's starved ground thermal: the inherited 0.5 mm gap/spoke
  settings left only one connected spoke on its 0.6 mm-high pad. Use solid
  U3/C11 ground connections, a 25 mil local return and two nearby ground vias.
  Give U2 pin 20 a solid connection and local ground via beside the VRAW
  transition. Preserve component positions and all unrelated routing.
- Validate the widened VRAW route, solid ground returns and drill-to-paste
  separation. ERC, DRC, connectivity and schematic parity pass with zero
  findings; the 3 mm X10A negative control passes. Refresh routing and review
  files. Include the latest manual C11/ground-via placement, R12/P1P2 routing
  adjustments and removal of the dangling ESP_EN stub.
- Apply [Espressif's power-layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c6/pcb-layout-design.html#power-supply)
  to the two-layer carrier: use continuous 25 mil (0.635 mm) main paths on
  +3V3_BUCK and +3V3, with 10 mil (0.254 mm) distribution/sense branches.
  Restore a Power netclass with 25 mil routing and 1.0 mm / 0.65 mm preferred
  vias; carry the same main width into the routing export.
- Keep the main feed predominantly on the front layer. Bypass the narrow
  reset-capacitor corridor with a short bottom-layer hop, using two power vias
  at each transition and nearby ground returns. Adjust the buck trunk around
  the isolator pad row without moving components or changing other signals.
- Route U3 feedback separately from C13, before JP1, with a 10 mil sense
  connection and small vias whose drills stay outside solder-paste lands.
  Add 12 module ground-stitching vias, local C22/C23 ground vias and solid
  module/C22/C23/C24 ground connections; refill the existing ground pours.
- Update the Power netclass/export defaults, 10 mil template pad connections,
  ground-connection defaults and current hardware notes. Preserve every
  footprint identity, position and value, all original non-power tracks/vias,
  both ground domains and the antenna/isolation exclusions.
- Verify uninterrupted 25 mil paths, 10 mil branch widths, intended via nets
  and drill-to-paste separation. ERC, connectivity, schematic parity and the
  3 mm X10A negative control pass; no unconnected items or new DRC findings
  remained at this stage, apart from the pre-existing dangling ESP_EN stub
  subsequently removed above. Refresh the routing export and PCB previews/reports.

- Include subsequent manual PCB placement, routing, ground-via, zone-fill and
  text adjustments. Refresh the routing export, both PCB SVG views, top render
  and DRC report from the saved board. No unconnected items or schematic-parity
  findings remain. DRC reports one warning: a 0.2816 mm dangling ESP_EN track
  at (119.5536, 60.6532) mm; that stub remains in this snapshot.

- Fit the 37 remaining PCB reference fields for capacitors, diodes, ICs,
  connectors, switches, the inductor, test points and hidden mechanical/logo
  references. Preserve the completed 0805/1206 styles and all visibility/layers.
- Use 0.8 mm-high × 0.6 mm-wide text with a 0.1 mm stroke for larger packages.
  Use smaller text for the regulator, QFN and headers, with offsets that avoid
  pads, the exposed pad, pin-one dividers and capacitor polarity graphics.
  Keep TP1/TP2 at 0.5 mm high × 0.4 mm wide beside their pads: their footprint
  interiors are occupied by the probe pads.
- Share package-specific styles in `hardware/tools/footprint_references.py`
  across the library, board and standalone logo generators. Update the local
  footprint reference defaults without changing their pads or graphics.
- Verify glyph bounds and pad clearance, preserving all component positions,
  UUIDs, other fields and copper. Scratch-generated libraries match all 21
  styles. DRC findings decrease from 28 to 8 with no new findings; four
  unconnected items remain and schematic parity is clear. Refresh the top PCB
  previews and DRC report.

## 2026-12-03

- Size all 30 R0805/C0805 reference fields to 0.5 mm high by 0.4 mm wide
  with a 0.08 mm stroke. Center the text across each body, perpendicular to
  the pad-to-pad axis, so it fits within the 2 × 1.25 mm body and clears both
  pads. Preserve reference visibility, the 1206 style, placements and copper.
  Update both local footprints and generators, and lower the project minimum
  text height from 0.8 mm to 0.5 mm for this smaller style. Refresh top PCB
  previews and the DRC report; findings decrease from 46 to 28 with no new
  findings. Four unconnected items remain and schematic parity is clear.
- Size the R1206 reference fields for R1, R2, R3, R9 and R13 to 0.8 mm high
  by 0.6 mm wide with a 0.1 mm stroke. Center the text along each resistor's
  body and preserve field visibility, including R1's hidden reference.
  Apply the style to the local footprint and both generators.
- Preserve the manual layout, component geometry and copper. Verify the text
  fits within the 3.2 × 1.6 mm bodies and clears both pads. Against the manual
  layout at the start of the 1206 edit, DRC findings decrease from 49 to 46,
  with no new findings; four unconnected items remain and schematic parity
  is clear. Refresh the top
  PCB previews and DRC report.
- Include saved manual PCB placement/orientation edits for C22, C23, J3 and
  C8, associated copper updates, refreshed ground fill and silkscreen/text
  adjustments. Preserve those edits while fitting the passive references.

- Compact capacitor references to C1–C25 and resistor references to R1–R20;
  all other visible component prefixes are already consecutive. Keep C9/C10
  unchanged. Apply the numbering to the schematic, PCB, BOMs, sourcing records,
  recipes, validation and current documentation; refresh review exports.
- Capacitor mapping: C20 → C19, C21 → C20, C23 → C21, C31 → C22,
  C32 → C23, C35 → C24, C36 → C25.
- Resistor mapping: R15 → R14, R16 → R15, R20 → R16, R21 → R17,
  R32 → R18, R33 → R19, R34 → R20.
- Preserve component UUIDs, values, placements, connectivity and all copper.
  Require consecutive references in the hardware validator. ERC, schematic
  parity, pin-group checks, scratch recipe regeneration and the 3 mm X10A
  clearance negative control pass. The 107 layout DRC violations and four
  unconnected items have the same finding identities as before renumbering.

- Reconnect R6's threshold-divider supply to HBS_VCC at U2 VCC and its
  decoupling capacitors. Preserve the C9/C10 references and PCB identities
  after the schematic editor save. Match the PCB's J3 value to `UART` in the
  schematic. Refresh the review PDF, netlist and reports.
  ERC and schematic parity report zero findings; layout DRC still reports
  107 violations and four unconnected items.

- Reorganize the consolidated schematic into framed controller, P1/P2,
  HBS-isolator, X10A and buck blocks. Simplify headings and the J3 UART value;
  move the VCC capacitors into the P1/P2 block, preserving C9/C10 references
  and their existing PCB-linked identities.
  Refresh the schematic PDF, exported netlist and electrical/layout reports.
  Checks identify one ERC warning: R6's HBS_VCC label is separated from
  U2 VCC and the two capacitors. PCB parity has four findings for the J3 value
  and VCC net; the PCB is unchanged by this schematic-layout change.
- Add this changelog and instructions for separating current documentation from
  project history.
- Move historical circuit, sourcing and firmware notes into this file. Describe
  current parts, supplies and signal paths in the design annotations and records.
- Clarify the schematic's VCC capacitor block as transceiver decoupling; VCC
  remains enabled for the transceiver and its local analogue configuration.

- Continue manual PCB placement, routing, ground-via and silkscreen work, with
  refreshed review files and schematic-parity checks (`0c7efd5`, `dd901a4`,
  `7242691`). The RESET/BOOT printed labels use the SW1/SW2 schematic references.
- Save the GND zone fill and reduce its clearance from 0.5 mm to 0.25 mm to
  allow copper connections through narrower spaces (`3e71901`, `dd901a4`).
- Configure PCB Editor preferences for inches, a 10 mil grid and a 5 mil
  alternate grid; set project dimension defaults to inches (`3e71901`).
  Editor preferences are local KiCad settings, separate from the project file.
- Remove eleven obsolete datasheets for USB isolation/power qualification,
  earlier regulators, temperature sensors and the discarded signal guard.
  Keep fitted-part documents, ESP32 references and MAX22088 comparison material;
  repair documentation links (`7242691`).
- Delete the unused `hbs.kicad_sch`, `p1p2.kicad_sch` and `x10a.kicad_sch`
  files and the standalone HBS supply-issue note. Keep the consolidated root
  schematic as the active source (`a72554d`).
- Simplify hardware and firmware documentation (`5ec6c12`).

## 2026-12-02

- Restrict the board to Daikin P1/P2 and X10A control. Remove the pump relay,
  PWM output, external coil supply and five DS18B20 sensor branches; leave
  GPIO20/21/22 unused (`5b74424`).
- Consolidate the schematic onto one sheet. References become U4 for the
  X10A isolator, U5/U6 for the HBS isolators, JP1 for controller power and J3
  for programming; the former references were U5, U15/U16, JP3 and J15
  respectively (`2e6565b`).
- Change R9 from 0805 to 1206 while retaining 82 Ω ±1%. Select UNI-ROYAL
  1206W4F820JT5E, LCSC C17980; increase the pad gap from 0.8 mm to 1.8 mm for
  routing under the resistor (`d004c39`).
- Document the transceiver guidance against VCC-powered external loads when
  a separate regulator uses VRAW. Move U5.8, U6.1, C16/C17 and R16 from
  HBS_VCC to +3V3_BUCK before JP1 (`d004c39`, `0c36ba2`). Keep VCC for the
  transceiver's local decoupling and receiver-threshold divider.
- Add a supervised DIN/RST guard using U7, 74LVC2G126DC-Q100H; U8,
  TPS3808G33DBVR; R17/R18/R19/R22; and C19/C22. The intent was to bias the
  transceiver inputs HIGH while the controller supply was invalid. Remove
  that guard during simplification and restore direct U5-to-U2 DIN/RST
  connections (`0c36ba2`, `c7e9f1e`). No hardware sequencing validation was
  established by those changes.
- Correct the added R13's copied 4.7 Ω supplier fields to the intended
  1 kΩ ±1%, 250 mW, 1206 part: UNI-ROYAL 1206W4F1001T5E, LCSC C4410,
  across HBS_AIO/HBS_BIO (`c7e9f1e`).
- Move P1/P2 TX from module pad 12/GPIO0 to pad 13/GPIO1, RX from
  pad 13/GPIO1 to pad 15/GPIO6, and enable from pad 6/GPIO3 to
  pad 12/GPIO0. Preserve active-LOW transmit enable (`dda8b15`).

## 2026-12-01

- Add an onboard high-inrush relay and coil driver for the WITA Delta MIDI 40
  pump, with a mains live-in/live-out connector and dedicated clearance rules
  (`954915b`). This pump circuit is subsequently removed on 2026-12-02.

## 2026-11-30

- Fit two CA-IS3720HS HBS signal isolators following Greg Davill's assembly.
  Keep the shared-ground P1/P2 power path (`ddace26`).
- Replace the AP63205 5 V buck plus AP2114H LDO power path with a single
  AP63203 3.3 V buck, keeping the TSOT26 buck footprint.
  Keep feedback before the controller disconnect jumper, two 22 µF buck
  output capacitors and the 22 µF C35 controller-rail reservoir (`307b577`).
- Remove the Q6 inverter and R54/R55 base resistors. Drive the transmit
  isolator directly from GPIO3 at that stage, changing the firmware convention
  from HIGH-to-enable to LOW-to-enable (`f546f3a`).
- Match Greg's 20 kΩ transmit-enable input pull-up. Expand the per-item design
  comparison, including the protection paths and C10's 22 µF/25 V VCC
  reservoir (`3ad0a39`).
- Remove redundant supply/ground test points available at the UART header.
  Rename the remaining buck-output and receive-signal probes TP1 and TP2
  (`c741ae7`).

## 2026-11-29

- Keep one external pump-relay channel and expand the temperature-sensor
  connectors from three to five (`fffca25`, `e6d245e`). These peripheral
  functions are subsequently removed on 2026-12-02.
- Replace local net-label connections with orthogonal wires and junctions;
  reserve labels for page/logical-block boundaries and use ground symbols
  for the two ground domains (`44037fa`, `bd1dd2e`, `1758de8`, `474a791`).
- Synchronize the PCB, design metadata and validation with the authoritative
  schematic; correct the bridge polarity and related wiring (`65b0cce`,
  `814bbb6`, `5248777`, `ac63184`, `be87083`).
- Remove the port expander and drive the then-existing pump control directly
  from GPIO22 (`23b272d`).
- Select the ESP32-C6-MINI-1-H8 with 8 MB flash and the same MINI-1 land pattern
  as the earlier N4 selection (`cc4dbb5`).
- Add local ESP32, CA-IF42088 and MNR6028 3D-model support and footprint
  alignment (`418e530`).
- Remove USB power/data circuitry and its isolation/qualification components.
  Use the UART0 header and BOOT/RESET buttons for firmware installation
  (`031cb14`).
- Move hardware maintenance instructions into root `AGENTS.md` (`4b5460e`).

## 2026-11-28

- Add reviewed LCSC selections, manufacturer data, inventory snapshots and
  ordering BOMs (`16b69b8`).
- Select CA-IF42088 in place of MAX22088 and configure its DTA pin with
  180 kΩ. Change D5 from SMBJ24A to SMBJ16A for its lower tabulated clamp;
  use manufacturer-sized switch/inductor lands and 1812 footprints for the
  22 µF/50 V coupling capacitors instead of the unsourced 1210 parts.
  Set C35 to 22 µF to provide effective-capacitance margin for the then-fitted
  AP2114H's 4.7 µF minimum (`16b69b8`).
- Develop P1/P2-or-USB controller power, with X10A powering only its own
  interface. Add isolated USB power/data and startup qualification, then
  correct the USB wiring (`110b482`, `03f0b10`, `a64c078`). USB circuitry is
  subsequently removed on 2026-11-29.
- Organize and clean project documentation (`abf1627`, `1749421`, `9631d67`).

## 2026-11-27

- Create the repository and initial Altherma controller schematic, PCB and
  supporting references (`091d0ce`, `9d025dd`, `483d429`).
- Add the RS logo footprint and refine the schematic layout (`ce9ed8f`,
  `e31aed9`).
- Migrate the controller to ESP32-C6-MINI-1 and collect manufacturer references
  alongside the design (`2360d29`, `9a7b835`, `af2bf51`).
