> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.220 — range/separation exploratory pilot

Reconstructed the recorded intent of the earlier incomplete v0.220 session (20 paired placements / 5 conditions, with an isolated near-limit coin). Its original source files were not available, so this is not represented as a byte-identical recovery. Previous JSON evidence-validation candidate is merged by verified base/file hashes. No changes to the detector or DSP.

## Optional zero-cost physical procedure

Run `START_XTERRA_RANGE_SEPARATION_PILOT.cmd` from the extracted archive on Windows, with detector **USB disconnected**. This is a separate session from earlier pilots. The launcher binds plan bytes to the recorded SHA-256, seed 220, and a distinct SQLite file. Use the same coin, nail and coil throughout. A = Recovery 2, B = Recovery 3; use the same Park mode, frequency, sensitivity, discrimination, tone, GB, noise-cancel state, sweep length/speed, coil orientation and height for both settings. Record the actual values and geometry in setup notes. No equipment purchases required.

Five conditions, four placements per condition, randomized paired A/B order with each setting first twice:

| Condition | Preparation |
|---|---|
| `blank_control` | No metal in the scored sweep area |
| `iron_only` | Nail only |
| `coin_alone_near_limit` | Coin only, at a predefined marginal distance determined in separate unscored A familiarization sweeps |
| `coin_near_iron_wider_gap` | Coin and nail at a predefined larger gap |
| `coin_near_iron_tighter_gap` | Same coin and nail at a predefined smaller gap |

Choose the two distinct gaps and marginal distance during unscored preparation; write down the actual dimensions before scoring. Do not select or retune them in response to scored outcomes. If a location does not allow reproducible geometry, note that rather than invent results. Reposition between independent placements; preserve geometry inside each A/B pair. `q` stops and exports the committed prefix. A partial pair is not counted as a missed detection. If stopped in the middle of a pair, restore the original geometry before resuming.

Read each stratum separately: `signal` tracks any response, `dig_candidate` tracks the declared nonferrous/mixed response policy. A larger-gap or tighter-gap gain does not erase a near-limit coin loss. Neither proves localization or a measured depth increase. Four placements per condition are exploratory; no confidence or qualification claim is produced. The exact v220 plan is automatically descriptive in both the recorder and standalone analyzer. It has no valid pre-v219 export history. Earlier four historical plans retain compatibility. The 1600-pair v188 confirmation plan is unchanged.

No actual physical observations, Windows launcher execution or firmware recovery were performed. Existing results are synthetic software tests, not detection performance.
