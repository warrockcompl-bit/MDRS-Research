> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.223 — fixed stock-settings pilot and operator report

Parent v0.222 verified using its canonical manifest, archive SHA-256, CRC and project-rules SHA-256. No modification of the detector, DSP or firmware. The exact v220 plan describes A = Recovery 2 / B = Recovery 3, but the original new-session CLI requested arbitrary A/B descriptions. The operator could therefore inadvertently record a differently labeled comparison against the same frozen plan.

## Changes

- For the exact v220 plan (identified by SHA-256, not filename), the new-session CLI assigns Recovery 2 and Recovery 3 automatically. Only common conditions and geometry are entered. Other plans preserve their original interactive behavior. Existing sessions and imports retain their recorded labels; a mismatch is surfaced as a warning, not silently relabeled or treated as a confirmed physical setting. The lower-level `create()` API remains compatible with prior inputs.
- The range/separation pilot additionally exports `summary.txt` (UTF-8). It shows complete paired counts for A and B, signed B−A count, A-only and B-only outcomes for each metric and condition. An incomplete pair is not counted. Zero completed pairs appear as missing, not as zero detection performance. The controls' direction is explained separately from the coin trials; near-limit coin loss is never hidden by a separation gain. The recorded result is descriptive only and does not qualify an improvement.
- `verify_export()` regenerates and checks the exact summary bytes if present. Historical exports without the derived summary continue to verify, so absence of the optional summary is not itself an integrity failure. Existing plan/schedule/observation/report bytes, JSON schema, inference policy, and launcher remain unchanged.

Run the existing `START_XTERRA_RANGE_SEPARATION_PILOT.cmd` with the detector disconnected from USB if/when a physical comparison is desired. The console prints the exported summary path. No new equipment is needed. No physical measurements, Windows execution or firmware acceptance were performed. The physical geometry and settings still depend on operator adherence; synthetic controls do not establish detector performance.

## Verification scope

Focused regression of all field modules, including the exact v220 pilot and historical export verification. Five new tests cover CLI creation/resume, separate range loss and separation gain, incomplete pairs, changed/missing derived summaries, and older nonstandard labels. The previous full-tree GCC/Clang matrix is retained as v0.222 evidence; full-tree rerun NOT_RUN for this delta. New independent executable/format evidence is not available in this stage. Recovery remains BLOCKED; do not repeat already closed scans simply to create a checkpoint.
