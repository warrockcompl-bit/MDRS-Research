> Historical MDRS research note. This is not a new hardware validation. External datasets and private inputs are not bundled.

# MDRS v0.224 — repeated field pilots

The existing range/separation launcher opened a single fixed database forever, even after 40 observations had been recorded. It now delegates to `range_sessions.py`, using the same digest-pinned 20-pair Recovery 2/3 plan and the existing recorder/export implementation.

- First launch creates a uniquely named local SQLite session with a recorded randomly generated 64-bit seed. A single incomplete session resumes automatically; multiple incomplete sessions are listed for explicit selection. The old fixed-name session remains discoverable and unchanged.
- When all sessions are complete, choose `n` for a new session, `p` for a descriptive comparison, or `q` to exit. No existing database is replaced; each new session has its own seed and operator-entered common conditions. A new schedule does not demonstrate physical independence.
- Comparison shows each session's separate condition-level results and flags identical schedule/observation bytes. No pooling, qualification of improvement or physical independence claim. `python -B range_sessions.py --compare` also reads incomplete sessions without appending observations or exporting new files.
- Each recognized session is validated before selection. Corruption is surfaced, not silently skipped. Other pilots and historical exports remain unchanged. Two concurrent first launches can create separate sessions; the inventory will surface both incomplete sessions for explicit selection rather than overwrite either. Existing recorder concurrency guards still apply per database.

The original plan bytes, report schema, inference policy, A/B settings, firmware and detector behavior are unchanged. Physical tests require the detector disconnected from USB. No new firmware evidence, new hardware activity or purchases. Windows launcher not executed; Python CLI exercised locally with synthetic data.
