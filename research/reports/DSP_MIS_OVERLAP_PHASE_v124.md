> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.124 — signed overlap and continuous phase bounds
Base v0.123; frozen C99, thresholds, hardware procedures and source data unchanged. No GLOBAL_PROJECT_STANDARD.md present; PROJECT_RULES.md read. User has no physical device yet and will notify when available. No new vendor firmware, measured multi-target captures or independent validation.

## A — signed overlap and peak fragmentation
Reuse the v0.102 construction (450 deterministic same-soil coin/other pairs, 385-sample detrended Hann crops; coin peak 2x frozen limit; other 2/6/20x). Five offsets 0/32/64/128/256, relative polarity +1/-1: 13,500 mixtures. Two methods, 27,000 mixture-method decisions, plus 1,234 single-sweep-method evaluations. No excluded crops. These are digital superpositions, not physically interacting objects. Fixed parameters selected for exploratory audit, not optimized on results.
Align all causal FIR scores by delaying shorter filters to the 96-sample group delay of longest filter; this is a separate diagnostic bank, not a production change. Additional short-filter delays 72/48 samples. No future samples used by alignment. Compare peak representative of merged runs (16 quiet-sample gap, retrospective maximum) and local maxima with 16 samples on both sides and earliest plateau tie-break. Local peak output available only 16 samples after peak index; combined nominal group-delay/confirmation is 112 samples, not measured reaction latency. No future padding. Match two distinct peak indices within +/-16 samples of the isolated aligned score maxima. These are synthetic anchors, not known physical positions. The methods do not classify peaks by object type. Even zero crop offset may give distinct anchors. Sign inversion of the second crop is a controlled sensitivity case, not a measured target orientation.

| Offset | Ratio | merged + | local + | merged - | local - |
|---:|---:|---:|---:|---:|---:|
|64|10|0|23|0|36|
|128|10|1|175|2|194|
|256|10|359|431|264|387|
|128|3|37|136|41|239|
|128|1|315|320|366|367|

All counts out of 450. Single measured coin sweeps: any peaks 225/225 for both, multiple peaks 100/225 merged and 225/225 local. Other metal multiple 109/218 and 214/218; empty any 6/174 both. A peak is not a target; the apparent separation improvement is confounded by fragmentation. Reject local maxima as a standalone object counter or replacement detector. Preserve raw detection; no physical separation claim.

## B — continuous phase-error envelope
For each valid complex FIR response q, frozen axis projection after a constant phase rotation theta equals a*cos(theta)+b*sin(theta), with a=Re(q)*u+Im(q)*v, b=Re(q)*v-Im(q)*u. Over symmetric |theta|<=d<=90 degrees, absolute magnitude min=max(0,|a|cos(d)-|b|sin(d)); max=hypot(a,b) if atan2(|b|,|a|)<=d, otherwise |a|cos(d)+|b|sin(d). A sweep maximum of upper bounds is its exact maximum over angles; maximum of lower bounds is a sufficient but not necessary lower bound on sweep maximum. Thus quiet guarantee is exact (up to float rounding), alarm guarantee conservative (one fixed witness window). Unresolved means not uniformly guaranteed by these two bounds, not a confirmed loss; when a nominally quiet sweep has upper>threshold, some angle causes an alarm. No angle fitting or threshold selection. 1089 reused sweeps times 7 angle intervals = 7623 sweep/interval evaluations. Nominal counts reproduced all five groups. All 225 coin sweeps (including 76 deep) retain a fixed-window alarm over all tested constant rotations up to +/-5 degrees. This is not a tolerance spec for X-Terra Pro or a guarantee under time-varying phase: rotation applied consistently to the entire sweep.

| +/- angle | Empty guaranteed quiet | Empty guaranteed alarm | Empty unresolved |
|---:|---:|---:|---:|
|0|168|6|0|
|0.1|166|6|2|
|0.25|163|6|5|
|0.5|160|4|10|
|1|147|3|24|
|2|105|3|66|
|5|61|2|111|

At +/-5 degrees guaranteed quiet per soil: Coop 59/62, Rocky 1/50, UnCoop 1/62. The possible alarm upper count 113/174 is across individually chosen phases, not an assertion that a single common phase causes 113 alarms. Baseline 6/174 already fails difficult-soil acceptance; phase stability alone cannot solve it. Do not tune operational thresholds on this archive again. Need independent phase/ground calibration and actual I/Q.

## Reproduction and disposition
`python mis_overlap_audit.py /path/MIS2019.zip --output fresh-overlap.json`
`python mis_phase_margin.py /path/MIS2019.zip --output fresh-phase.json`
`python -m pytest -q test_mis_overlap_phase_v124.py test_mis_joint_audit.py test_mis_calibration_stress.py test_mis_sample_benchmark.py test_mis_spatial_audit.py` — 53 PASS (12 new). Independent numerical grid checks 256 random coefficient pairs x 8 angular spans x 4097 points; prefix invariance and delayed peak confirmation tested. Source archive pinned, raw data not redistributed, outputs exclusive-create. No hardware accesses. Prior ARM/regression retained for unchanged production files. Native capture, factory DSP and verified recovery BLOCKED. Next priority independent raw data or specific new firmware evidence; no user action or delivery question.
