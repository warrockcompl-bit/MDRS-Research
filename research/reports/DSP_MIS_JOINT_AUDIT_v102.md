> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# v0.102 — combined offline decision audit

Purpose: resolve three practical failure modes in frozen v0.92/v0.101 before changing production C99: alarm fragmentation and masking, confidence/abstention, and sequential frequency acquisition. The original MIS2019 SHA256 was checked by each replay. No thresholds, model type or C99 code changed. Repeated measurement of four specimens, not independent physical validation. No device accessed, no firmware write or recovery claim.

## A — separation and event fragmentation

617 recorded single-object/blank sweeps (225 coins, 218 other metal, 174 blank). Count threshold runs and merge those separated by at most 0/16/48 quiet samples. Same first alarm, not a new detector; closure delayed by gap+1 quiet samples. Multiple runs: coins 185/87/36 of 225; other 179/93/62 of 218; empty alarm 6/174 at all gaps. The raw FIR alarm count is not a target count; location ground truth unavailable.

Counterfactual: select 385 samples about strongest response's group-delay-corrected center in each metal sweep, remove linear endpoint trend and Hann taper. All 443 crops available. Form 450 deterministic within-soil coin/other pairings (one ball bearing and one ring pull per coin). Set isolated projected peak coin to 2x frozen threshold and other to 2/6/20x. Sum digitally, offset second crop by 0/32/64/128/256 samples. 6,750 mixes, 20,250 gap-rule evaluations. No independent blank added; crops contain residual ground and noise, transformed and scaled. No physical interaction, unknown polarity/orientation, no mapping of samples to centimeters. Anchor is isolated causal score maximum, not actual object position; shifts are crop offsets (anchor differences may vary with filter width). A strict two-run proxy requires each isolated maximum's sample index inside a different grouped alarm interval in the mix. Not proof of two detected objects; even zero shift can produce two runs if isolated anchors differ. Each isolated control exceeds threshold. No inference of separation for Minelab.

At gap 16, two-run proxy counts out of 450 per cell:

| Shift samples | Equal peaks | Other 3x | Other 10x |
|---:|---:|---:|---:|
|0|3|1|0|
|32|18|0|0|
|64|85|0|0|
|128|376|28|0|
|256|450|440|192|

The narrower gap produces spurious fragments even on single-object sweeps; no gap qualified. Any-alarm is not necessarily coin detection. Full per-cell results and pair indices stored.

## B — confidence and temporal agreement

443 sweeps, held soil and held soil+specimen, one/two channels; fixed 8 and 32 sample v0.101 deadlines, unchanged training-only nearest centroid. Reuse margin 0.25 from v0.98; compare no rejection, margin, agreement across deadlines, both. No selection of new hyperparameters on test. Verify 3,544 baseline predictions and first alarm flags against archived v0.101. All methods leave raw alarms independent of classification. Held-soil+specimen, single channel:

| Policy | Correct / accepted | Abstain | Coin called other |
|---|---:|---:|---:|
|32 baseline|295/443|0|62|
|margin|133/226|217|31|
|agreement|217/325|118|37|
|both|95/167|276|21|

Dual channel baseline 281/443 correct; margin 156/263; agreement 175/307; both 110/200. No reliably improving selective classifier. A large confidence margin is not a calibrated probability, and agreement is not independent evidence. Do not use any of these to mute alarms.

## C — sequential acquisition counterfactual

Same simultaneous MIS2019 recordings; pretend second frequency unavailable until after first+32 deadline. Use first-channel existing feature; second channel uses next complete non-overlapping window of same selected FIR length, beginning after deadline plus 0/16/64 samples. Assume ideal frequency switch, no retuning transients; actual Minelab switching capability, sample rate, settling and phase calibration unknown. Train each mode separately using original splits. Compare synchronous 1/2 channel at +32, 1,772 reference decisions and alarm flags verified. All 443 per mode available. Held-soil+specimen results:

| Mode | Correct /443 | Deep coin correct /76 | Median additional samples |
|---|---:|---:|---:|
|one|295|50|32|
|simultaneous two|281|66|32|
|sequential 0|265|66|225|
|sequential 16|262|63|241|
|sequential 64|282|60|289|

Held-soil known specimens: 314,355,381,375,378 correct respectively. Sequential result does not transfer to unknown objects and adds substantial acquisition latency; no promotion. Frequencies are 4.77 and 12.40 kHz of research apparatus, not Pro's 5/15 kHz. No device feature established.

## D — external leads screened

- https://parts.minelab.com/category-s/303.htm — official public X-Terra Pro parts page lists eight mechanical/cover items; no main PCB listing or readable component identification. Prices members-only. No further purchase needed.
- https://doi.org/10.1002/mma.5387 — mathematical characterization of multiple conducting/permeable objects, not a captured adjacent coin/iron time-series corpus. Physical superposition can be more complex than digital addition.
- https://zenodo.org/records/11371962 — ~200 numerical MPT models, 494.6 MB; not independent coil sweep measurements. https://zenodo.org/records/4616496 — 58.3 MB numerical geometry/spectral examples; overlaps with existing MPT research. Neither resolves this experiment's physical ground truth; no download requested now.
- https://research.manchester.ac.uk/en/publications/on-the-magnetic-polarizability-tensor-of-us-coinage/ — independent coin spectroscopy publication; no downloadable raw data verified in searches. Potential future lead, not acquired.
- No public exact-model executable decoder or new main PCB image acquired in this search. Preserve physical inventory v0.83 and evidence gate v0.79. Avoid rerunning unchanged firmware scans.

## Replay and decision

`python mis_event_audit.py MIS2019.zip --output new_event.json`
`python mis_confidence_audit.py MIS2019.zip --output new_confidence.json`
`python mis_sequential_audit.py MIS2019.zip --output new_sequential.json`

`python -m unittest test_mis_joint_audit test_mis_causal_id test_specimen_generalization test_mis_multifrequency_id test_mis_target_id test_mis_sample_benchmark` — 55 tests PASS (13 new). All output files are exclusive-create; source archives read-only. Freeze classifier and C99. No qualification of new algorithms. Priority: actual exact-model inventory and firmware access; physical coin/iron separation with independently known geometry, or independent raw I/Q data. No claim to have exhausted internet resources. No paid tools or files requested.
