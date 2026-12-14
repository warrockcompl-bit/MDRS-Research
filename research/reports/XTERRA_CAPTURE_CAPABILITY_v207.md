> Historical MDRS research note. External inputs, unpublished captures and manufacturer materials are not bundled. Historical findings are not new hardware validation.

# MDRS v0.207 — zero-purchase acquisition and ordinary-mode USB evidence

Owner explicitly excludes buying boards, donor units or other research parts. The daily monitor was successfully updated to omit purchase listings and retain technical sources and service responses only. Existing X-Terra Pro, capture files, public information and free tools are the research basis. Neither code recovery nor acceptance of a modified image is promised.

## Real capture results

`xterra_capture_inventory.py factory` uses the established descriptor-scoped, COBS/CRC-checked reconstruction, requiring all reference body digests to match. It adds full aggregate message shape accounting (no private response payloads, USB identifiers, credentials, or raw captures exported). All 236,098 captured packets were processed; 13,901 valid detector logical messages, as in v0.191. The full original default report remains byte-identical.

| Capture / phase | Received logical messages | Received logical bytes including message headers | Largest received logical message |
|---|---:|---:|---:|
| Downgrade / initial application | 2639 | 38147 | 41 |
| Downgrade / update mode | 781 | 9380 | 39 |
| Downgrade / final application | 70 | 659 | 39 |
| Upgrade / initial application | 2923 | 42786 | 41 |
| Upgrade / update mode | 781 | 9380 | 39 |
| Upgrade / final application | 56 | 541 | 39 |

Each upgrade-mode inbound logical stream contains only 9380 bytes (including headers), while the transmitted Control Pod body is 787456 bytes. Both sequences have the same 22 phase/direction/route/header/length classes. No direct full-image readback is present in these particular recorded sessions; this does not exclude other commands, interfaces, compression, or data sources. The opaque images remain the only validated full image bodies. No inference about security configuration or ability to patch the detector.

## New no-write diagnostic route

The same tool has an `ordinary` mode for a future capture that contains exactly one enumerated application PID 1320 target, without an updater session. It validates captured nonempty target HID reports and reconstructs logical messages; reports inbound/outbound counts, message-size distributions and header shapes only. It differentiates no logical messages from inbound traffic with no captured outbound. Neither result proves detection telemetry support or absence; that requires independent correlation with known physical stimulus. No native commands sent, no firmware update, no hardware changes. Ordinary-mode tests use synthetic PCAPNG; actual ordinary capture NOT_RUN. Do not treat this as proof of ADC access. Do not repeat the same downgrade/upgrade solely to acquire identical bodies.

Potential experiment, if owner later elects to perform it: shut down MUU, start USBPcap1 recording before plugging the detector into the previously identified port, wait at rest, use a known coin and blank control without changing firmware, stop capture and compare with ordinary-mode baseline. The root hub also carries other devices; keep raw capture private and avoid typing sensitive data. It is not necessary to purchase anything. If USB attachment prevents normal detection, record that limitation rather than assuming a telemetry absence. Official feature update source: https://usa.minelab.com/x-terra-pro-software-upgrade (confirms continuous Auto Noise Cancel as documented change; no supported data API described).

## Reproduction

```
python -B xterra_capture_inventory.py factory XTERRA-DOWNGRADE-20261204-095809.pcapng XTERRA-UPGRADE-20261204-100458.pcapng -o xterra_capture_inventory_v207.json
python -B -m unittest -q test_xterra_capture_inventory test_xterra_update_capture test_xterra_wire_review
python -B xterra_capture_inventory.py ordinary XTERRA-ORDINARY.pcapng -o ordinary.json
```

35 focused tests passed (9 new, 26 previous), default v0.191 report unchanged. No general firmware-format re-scan or repeat of the same acquisition search. No recovered executable or changed firmware. Next: use a genuinely new public implementation/source or ordinary-mode observations to establish whether there is an accessible stream; if there is not, mark that particular route unproductive. No purchase prerequisite. Upstream PDS pin retained; not independently reverified.
