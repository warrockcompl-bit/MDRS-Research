> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.44 — synthetic baseline tracking trade-off

Scope: a new offline, first-order complex I/Q experiment, not a reconstruction of a commercial detector. Existing `tx_spectrum.py` covers TX spectrum, not RX baseline subtraction. No change to the v0.35 purchase ranking or prior evidence.

## Reference review
- https://github.com/takzen/metal-detector-dsp — previously known; README describes I/Q, filtering and ground phase rotation; notebooks could not be fetched in this session.
- https://github.com/takzen/metal-detector-studio — previously known; requires compatible raw telemetry, not established for our three devices.
- https://github.com/Ronin0000/OpenDD-MF — previously known; architecture reference, not a compatible image.
- https://github.com/takzen/spectral-g4-showcase — public architecture showcase; no public firmware release established. Do not import its claims as commercial-detector specifications.
- https://github.com/pingpongshow/MDX-1 — search result describes portable simulator and experimental unbuilt hardware; full page could not be fetched. Not tested.
No external code copied or executed. No extra dependencies. A minimal independent model is justified by the specific closed-form comparison below and unavailable reference notebook source.

## Reproduce
`python ground_tracking_model.py` produces `ground_tracking_synthetic_v044.json`.
`python -m unittest -v test_ground_tracking_model` — 5/5 PASS in this iteration.

At each sample, residual e=x-b and b_next=b+alpha*e, alpha=1-exp(-1/(rate*tau)). For a normalized step, residual at sample k is exp(-k/(rate*tau)). For a ramp with slope m, residual magnitude at sample k is |m|/rate*(1-(1-alpha)^k)/alpha. Both are checked independently by tests. Rate=200 Hz is an assumed baseband rate, not a measured ADC rate. Ground and target experiments are separate, noiseless, linear and normalized. At 0.5 s target dwell the mean amplitude retention for tau=0.2/1/5 s is 37.177/78.891/95.210 percent. Ground ramp end residual for the same tau values is 0.040502/0.200500/0.998018 normalized units (30 s ramp, slope 0.2 units/s). Do not infer depth, target ID, actual sweep speed or ground suppressor behavior from these values.

## Next evidence gate
Test a target-aware baseline update against a fixed tracker on the same synthetic mixed ground+target samples, including false freezes, target contamination, weak signals and changing ground. This can demonstrate an algorithmic trade-off only; physical raw I/Q or suitable replay data is needed for actual device validation. Vendor firmware access and raw telemetry remain blocked. No detector writes or vendor executable runs. Prior unchanged tests not repeated.
