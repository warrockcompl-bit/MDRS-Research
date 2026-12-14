#!/usr/bin/env python3
"""Offline intake of schema-3 inventory reports; never accesses USB or runs MUU."""
import argparse
import json
import re
from pathlib import Path

MODEL = re.compile(r'(?:VID_[0-9A-F]{4}|PID_[0-9A-F]{4}|REV_[0-9A-F]{4}|MI_[0-9A-F]{2}|COL[0-9A-F]{2})(?:&(?:VID_[0-9A-F]{4}|PID_[0-9A-F]{4}|REV_[0-9A-F]{4}|MI_[0-9A-F]{2}|COL[0-9A-F]{2}))*\Z')
SAFE = {'UNIDENTIFIED', 'DEVICE_DESCRIPTOR_FAILURE', 'SET_ADDRESS_FAILURE', 'PORT_RESET_FAILED', 'CONFIGURATION_DESCRIPTOR_FAILURE', 'UNKNOWN_DEVICE'}
FIELDS = {'model', 'bus', 'class', 'pnp_status', 'problem_code', 'hardware_tokens', 'connected_samples', 'longest_connected_run', 'first_sample', 'last_sample', 'stable', 'disappeared_after_disconnect', 'absent_at_end', 'minelab_vid', 'known_host_pid'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe_token(s):
    return isinstance(s, str) and (s in SAFE or MODEL.fullmatch(s) is not None)


HID_FIELDS = {'version_number', 'usage_page', 'usage', 'input_report_bytes', 'output_report_bytes', 'feature_report_bytes', 'link_collection_nodes'}
HID_ERROR_STAGES = {'WINDOWS_REQUIRED', 'ENUM_OPEN', 'ENUM_NEXT', 'DETAIL_SIZE', 'DETAIL_READ', 'DETAIL_FORMAT', 'ENUM_LIMIT', 'PATH_SCOPE', 'OPEN_METADATA', 'ATTRIBUTES', 'IDENTITY_MISMATCH', 'PREPARSED', 'CAPS', 'METADATA_FORMAT', 'UNEXPECTED'}


def review_hid_probe(probe, rows, n):
    require(isinstance(probe, dict), 'Invalid HID probe')
    status, pids = probe.get('status'), probe.get('pids')
    require(isinstance(pids, list) and all(p in ('1320', '1321') for p in pids) and pids == sorted(set(pids)), 'Invalid HID scope')
    empty = {'SKIPPED_BASELINE_MINELAB', 'SKIPPED_NO_STABLE_HID'}
    scoped = {'SKIPPED_PYTHON_UNAVAILABLE', 'PROBE_ERROR', 'PROBE_TIMEOUT', 'COLLECTED'}
    require(status in empty | scoped, 'Invalid HID probe status')
    require(bool(pids) == (status in scoped), 'Invalid HID scope status')
    require(set(probe) == ({'status', 'pids', 'metadata'} if status == 'COLLECTED' else {'status', 'pids'}), 'Unexpected HID probe fields')
    # Inventory stores last index and longest run, not the exact final two observations.
    # This is a consistency check, not authentication of the collection or exact run.
    for pid in pids:
        require(any(r['bus'] == 'HID' and r['known_host_pid'] and r['stable'] and r['last_sample'] == n-1 and 'PID_'+pid in r['model'].split('&') for r in rows), 'HID scope not supported by inventory')
    if status != 'COLLECTED':
        return {'status': status, 'associated_caps': 0}
    data = probe['metadata']
    require(isinstance(data, dict) and type(data.get('schema')) is int and data['schema'] == 1 and data.get('native_link_verified') is False, 'Invalid HID metadata schema')
    require(set(data) <= {'schema', 'status', 'collections', 'native_link_verified', 'error_stage', 'error_code'}, 'Unexpected HID metadata fields')
    collections = data.get('collections')
    require(isinstance(collections, list) and len(collections) <= 4096, 'Invalid HID collection list')
    def error_fields(obj):
        require(obj.get('error_stage') in HID_ERROR_STAGES, 'Invalid HID error stage')
        code = obj.get('error_code')
        require(code is None or type(code) is int and 0 <= code <= 0xffffffff, 'Invalid HID error code')
    ok = 0
    associated_caps = 0
    for row in collections:
        require(isinstance(row, dict) and row.get('vid') == '1C6E' and row.get('pid') in pids and row.get('known_host_pid') is True, 'Invalid HID identity')
        base = {'vid', 'pid', 'known_host_pid', 'status'}
        if row.get('status') == 'CAPS_OK':
            require(set(row) == base | HID_FIELDS and all(type(row[k]) is int and 0 <= row[k] <= 65535 for k in HID_FIELDS), 'Invalid HID capabilities')
            ok += 1
            if any(r['bus'] == 'HID' and r['stable'] and r['disappeared_after_disconnect'] and 'PID_'+row['pid'] in r['model'].split('&') and r['known_host_pid'] for r in rows):
                associated_caps += 1
        else:
            require(row.get('status') == 'ERROR' and set(row) == base | {'error_stage', 'error_code'}, 'Invalid HID error row')
            error_fields(row)
    if 'error_stage' in data:
        require(not collections and data.get('status') == 'ERROR', 'Inconsistent HID global error')
        error_fields(data)
    else:
        require('error_code' not in data, 'Unexpected global HID error code')
        expected = 'NO_CANDIDATES' if not collections else 'CAPS_OK' if ok == len(collections) else 'PARTIAL' if ok else 'ERROR'
        require(data.get('status') == expected, 'Inconsistent HID metadata status')
    return {'status': data['status'], 'associated_caps': associated_caps}


def review(report):
    require(isinstance(report, dict) and report.get('schema') == 3, 'Expected schema 3')
    status = report.get('status')
    rows = report.get('candidates')
    observed = report.get('observed')
    require(isinstance(rows, list) and isinstance(observed, list), 'Invalid candidate arrays')
    if status in {'ERROR', 'PREFLIGHT_OK'}:
        require(not rows and not observed and 'hid_probe' not in report, 'Non-inventory report contains candidates')
        return {'status': status, 'next': 'REVIEW_PREFLIGHT_OR_ERROR', 'native_link_verified': False}
    require(status in {'MINELAB_VID_ASSOCIATED', 'INCONCLUSIVE'}, 'Unknown status')
    samples = report.get('sample_counts')
    require(isinstance(samples, dict) and all(type(samples.get(k)) is int and samples[k] >= 2 for k in ('baseline', 'connected', 'disconnected')), 'Invalid sample counts')
    n = samples['connected']
    for row in rows:
        require(isinstance(row, dict) and set(row) == FIELDS, 'Unknown or missing candidate field')
        require(safe_token(row['model']) and row['bus'] in ('USB', 'HID'), 'Unsafe model or bus')
        require(row['class'] in ('HIDClass','USB','USBDevice','Ports','Unknown','Bluetooth','Other'), 'Unsafe class')
        require(row['pnp_status'] in ('OK','Error','Degraded','Unknown'), 'Unsafe status')
        require(row['problem_code'] is None or type(row['problem_code']) is int and 0 <= row['problem_code'] <= 99999, 'Invalid problem code')
        require(isinstance(row['hardware_tokens'], list) and all(safe_token(s) for s in row['hardware_tokens']), 'Unsafe hardware tokens')
        require(all(type(row[k]) is bool for k in ('stable','disappeared_after_disconnect','absent_at_end','minelab_vid','known_host_pid')), 'Invalid flags')
        h, run, first, last = (row[k] for k in ('connected_samples','longest_connected_run','first_sample','last_sample'))
        require(all(type(v) is int for v in (h, run, first, last)) and 0 <= first <= last < n and 1 <= run <= h <= last-first+1, 'Invalid candidate sample counts')
        require((h == 1) == (first == last), 'Inconsistent sample range')
        require(row['stable'] == (run >= 2), 'Inconsistent stability')
        require(not row['disappeared_after_disconnect'] or row['absent_at_end'], 'Inconsistent disconnect')
        tokens = row['model'].split('&')
        vendor = 'VID_1C6E' in tokens
        pid = vendor and bool({'PID_1320','PID_1321'}.intersection(tokens))
        require(row['minelab_vid'] == vendor and row['known_host_pid'] == pid, 'Inconsistent model identity')
    known = [r for r in rows if r['minelab_vid']]
    associated = [r for r in known if r['stable'] and r['disappeared_after_disconnect']]
    exact = [r for r in associated if r['known_host_pid']]
    other = [r for r in rows if not r['minelab_vid'] and r['stable']]
    require(observed == known, 'Inconsistent observed list')
    require(type(report.get('other_new_usb_hid_nodes_count')) is int and report['other_new_usb_hid_nodes_count'] == len(other), 'Inconsistent unknown count')
    require(status == ('MINELAB_VID_ASSOCIATED' if associated else 'INCONCLUSIVE'), 'Inconsistent report status')
    assessment = ('HOST_PID_CANDIDATE' if exact else 'MINELAB_OTHER_PID' if associated else 'MINELAB_TRANSIENT_OR_AMBIGUOUS' if known else 'OTHER_USB_CANDIDATES' if any(r['disappeared_after_disconnect'] for r in other) else 'TRANSIENT_OR_AMBIGUOUS' if rows else 'NO_NEW_USB_HID_NODES')
    require(report.get('assessment') == assessment, 'Inconsistent assessment')
    result = {'status': status, 'assessment': assessment, 'candidate_count': len(rows), 'next': 'REVIEW_HOST_PID_AND_PNP_STATUS' if exact else 'REVIEW_USB_ENUMERATION', 'native_link_verified': False}
    if 'hid_probe' in report:
        result['hid_probe'] = review_hid_probe(report['hid_probe'], rows, n)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('report', type=Path)
    a = p.parse_args()
    try:
        result = review(json.loads(a.report.read_text(encoding='utf-8-sig')))
    except (ValueError, OSError, TypeError) as e:
        p.exit(2, f'Invalid inventory: {type(e).__name__}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
