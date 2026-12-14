#!/usr/bin/env python3
"""Run the selected independent publication test suites or full historical set."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ['test_analyze.py', 'test_package_identity.py', 'test_package_inventory.py', 'test_variant_inventory.py', 'test_updater_pe.py', 'test_xterra_wire_review.py', 'test_adaptive_ground_tracking.py', 'test_ground_tracking_model.py', 'test_iq_template_fit.py', 'test_iq_calibration_v126.py', 'test_iq_calibration_guard.py', 'test_phase_separation_limits.py', 'test_classification_bench.py', 'test_bench_analysis.py', 'test_field_range_separation_v220.py', 'test_field_recorder.py', 'test_range_comparison_v225.py', 'test_ferrodsp_session_transfer.py', 'test_tx_spectrum.py', 'test_mis_calibration_refresh.py', 'test_mis_calibration_stress.py', 'test_mis_guarded_ground.py', 'test_mis_id_drift_v125.py', 'test_mis_local_calibration.py', 'test_mis_prefix_audit.py', 'test_mis_scale_audit.py']
NATIVE = ['test_mis_stream.py', 'test_mis_numeric.py', 'test_xterra_iq_decimator_v145.py', 'test_xterra_pcm_ingress.py', 'test_xterra_ref_stream.py', 'test_xterra_qr_v135.py', 'test_xterra_weighted_stream_v147.py']

EXTENDED = ['test_audit_v118.py', 'test_catalog_trace.py', 'test_compare.py', 'test_context_audit.py', 'test_cross_platform.py', 'test_crypto_trace.py', 'test_dataflow_trace.py', 'test_deep_pe.py', 'test_inner_integrity.py', 'test_integrity_audit.py', 'test_metadata_trace.py', 'test_nokta_audit.py', 'test_nokta_catalog_audit.py', 'test_nokta_family_audit.py', 'test_nokta_host_audit.py', 'test_nokta_identity.py', 'test_nokta_layout.py', 'test_nokta_recovery_audit.py', 'test_radio_evidence.py', 'test_staging_trace.py', 'test_transition_audit.py', 'test_xterra_capture_correlation_v158.py', 'test_xterra_capture_inventory.py', 'test_xterra_component_validity.py', 'test_xterra_control_timeline.py', 'test_xterra_control_timing.py', 'test_xterra_event_timing.py', 'test_xterra_format_controls.py', 'test_xterra_format_holdout.py', 'test_xterra_host_semantics.py', 'test_xterra_inventory_review_v154.py', 'test_xterra_ordinary_probe.py', 'test_xterra_phase_identity.py', 'test_xterra_product_type_review.py', 'test_xterra_session_review.py', 'test_xterra_settings_migration.py', 'test_xterra_shifted_overlap.py', 'test_xterra_status_review.py', 'test_xterra_tunnel_review.py', 'test_xterra_update_capture.py', 'test_xterra_usb_capture_review.py', 'test_xterra_usb_descriptor_audit.py', 'test_xterra_version_transport.py']

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("smoke", "native", "geometry", "extended", "chronology", "full"))
    args = parser.parse_args()
    cwd = ROOT / ({"geometry": "research/record_geometry", "chronology": "research/radio_chronology"}.get(args.suite, "lab"))
    files = {"smoke": SMOKE, "native": NATIVE, "extended": EXTENDED}.get(args.suite, [])
    env = dict(os.environ)
    for key in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS", "PYTHONPATH"):
        env.pop(key, None)
    env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONDONTWRITEBYTECODE="1",
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    return subprocess.call([sys.executable, "-m", "pytest", "-q", "-ra", "-p", "no:cacheprovider", *files], cwd=cwd, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
