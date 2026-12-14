"""Offline triage of MDRS USB inventory and optional local MUU diagnostic logs.
No USB access, network, vendor execution or raw log export. Numeric values in
logs are candidates, never verified hardware identities. Standard library only.
"""
import argparse
import json
import re
from pathlib import Path
from xterra_inventory_review import review as review_schema3

MAX_INPUT = 8 * 1024 * 1024
MAX_LOGS = 10
MODEL = re.compile(r"(?:VID_1C6E|PID_[0-9A-F]{4}|REV_[0-9A-F]{4}|MI_[0-9A-F]{2}|COL[0-9A-F]{2})")
CLASSES = {"HIDClass", "USB", "USBDevice", "Ports", "Unknown", "Bluetooth", "Other"}
MARKERS = {
    "hardware_version": "Received device hardware version",
    "software_version": "Received device SW version",
    "product_type": "Received device product type",
}


def read_text(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("Input exceeds 8 MiB")
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        return raw.decode('utf-16')
    return raw.decode('utf-8-sig', errors='strict')


def tokens(value):
    if not isinstance(value, str):
        raise ValueError("Invalid model token field")
    parts = value.split('&')
    if (not all(MODEL.fullmatch(p) for p in parts)
            or parts.count('VID_1C6E') != 1
            or len({p.split('_')[0] if '_' in p else 'COL' for p in parts}) != len(parts)):
        raise ValueError("Invalid or unexpected model token field")
    return parts


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    def bad_constant(_):
        raise ValueError("Nonfinite JSON constant")
    return json.loads(text, object_pairs_hook=pairs, parse_constant=bad_constant)


def token_map(value):
    return dict(part.split('_', 1) if '_' in part else ('COL', part[3:])
                for part in tokens(value))


def inventory_summary(data):
    if isinstance(data, dict) and type(data.get('schema')) is int and data['schema'] == 3:
        return inventory_summary_v3(data)
    return inventory_summary_v2(data)


def inventory_summary_v3(data):
    """Use the current validator, then normalize model-level evidence for legacy triage."""
    if data.get('sampling') != 'baseline_union_connected_series_disconnected_series':
        raise ValueError('Unknown schema 3 sampling method')
    validated = review_schema3(data)
    if validated['status'] not in ('MINELAB_VID_ASSOCIATED', 'INCONCLUSIVE'):
        raise ValueError('Expected completed inventory, not preflight or error')
    rows = []
    for row in data['observed']:
        model = token_map(row['model'])
        pid = model.get('PID')
        if pid is None:
            raise ValueError('Missing PID')
        props = []
        for prop in row['hardware_tokens']:
            hw = token_map(prop)
            # The physical HID inventory includes VID-only properties. They
            # corroborate the vendor but cannot identify a PID or revision.
            if hw == {'VID': '1C6E'}:
                continue
            if hw.get('PID') != pid:
                raise ValueError('Inconsistent hardware PID')
            props.append(prop)
        rows.append({'model': row['model'], 'class': row['class'],
                     'hardware_tokens': props, 'known_host_pid': row['known_host_pid'],
                     'disappeared_after_disconnect': row['stable'] and row['disappeared_after_disconnect']})
    legacy = {'schema': 2, 'sampling': 'baseline_union2_connected_intersection2_disconnected_union2',
              'status': data['status'], 'observed': rows,
              'other_new_usb_hid_nodes_count': data['other_new_usb_hid_nodes_count']}
    result = inventory_summary_v2(legacy)
    # Distinguish an observed collection from verified report exchange.
    result['inventory_schema'] = 3
    result['assessment'] = validated['assessment']
    result['native_link_verified'] = False
    if 'hid_probe' in validated:
        result['hid_probe'] = validated['hid_probe']
    return result


def inventory_summary_v2(data):
    if not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != 2:
        raise ValueError("Expected v0.83 schema 2 inventory")
    if data.get('sampling') != 'baseline_union2_connected_intersection2_disconnected_union2':
        raise ValueError("Unknown sampling method")
    observed = data.get('observed')
    other = data.get('other_new_usb_hid_nodes_count')
    if not isinstance(observed, list) or type(other) is not int or other < 0:
        raise ValueError("Invalid inventory structure")
    stable, unconfirmed = set(), set()
    interfaces = set()
    for row in observed:
        if not isinstance(row, dict) or type(row.get('disappeared_after_disconnect')) is not bool:
            raise ValueError("Invalid observation")
        model = token_map(row.get('model'))
        pid = model.get('PID')
        if pid is None:
            raise ValueError('Missing PID')
        device_class = row.get('class')
        if not isinstance(device_class, str) or device_class not in CLASSES:
            raise ValueError('Invalid class')
        if type(row.get('known_host_pid')) is not bool or row['known_host_pid'] != (pid in ('1320', '1321')):
            raise ValueError("Inconsistent known_host_pid flag")
        props = row.get('hardware_tokens')
        if not isinstance(props, list):
            raise ValueError("Invalid hardware_tokens")
        details = {key: {model[key]} if key in model else set()
                   for key in ('REV', 'MI', 'COL')}
        for prop in props:
            hw = token_map(prop)
            if hw.get('PID') != pid:
                raise ValueError('Inconsistent hardware PID')
            for key, values in details.items():
                if key in hw:
                    values.add(hw[key])
        if any(len(values) > 1 for values in details.values()):
            raise ValueError('Conflicting hardware tokens')
        interfaces.add((pid, *(next(iter(details[key]), '') for key in ('REV', 'MI', 'COL')),
                        device_class,
                        row['disappeared_after_disconnect']))
        target = stable if row['disappeared_after_disconnect'] else unconfirmed
        target.add(pid)
    status = 'MINELAB_VID_ASSOCIATED' if stable else 'INCONCLUSIVE'
    if data.get('status') != status:
        raise ValueError("Inconsistent inventory status")
    return {
        'status': status,
        'associated_pids': sorted(stable),
        'unconfirmed_pids': sorted(unconfirmed),
        'known_host_pid_observed': bool(stable & {'1320', '1321'}),
        'other_new_usb_hid_nodes_count': other,
        'interfaces': [{'pid': pid, 'usb_revision_hex': rev or None,
                        'interface_hex': mi or None, 'collection_hex': col or None,
                        'class': cls, 'disappeared_after_disconnect': associated}
                       for pid, rev, mi, col, cls, associated in sorted(interfaces)],
    }


def parse_candidate(field, suffix):
    # Deliberately reject ambiguous, extra or unbounded values; no raw text leaves parser.
    value = suffix.strip().removeprefix(':').strip()
    if field == 'software_version':
        m = re.fullmatch(r'([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})', value)
        if m and all(int(x) <= 255 for x in m.groups()):
            return '.'.join(str(int(x)) for x in m.groups())
    else:
        if re.fullmatch(r'[0-9]{1,5}', value):
            number = int(value)
            if number <= (255 if field == 'hardware_version' else 65535):
                return number
    return None


def log_summary(contents):
    result = {name: {'marker_count': 0, 'unparsed_count': 0, 'candidates': set()} for name in MARKERS}
    for content in contents:
        for line in content.splitlines():
            for field, marker in MARKERS.items():
                if marker not in line:
                    continue
                item = result[field]
                item['marker_count'] += 1
                value = parse_candidate(field, line.partition(marker)[2]) if line.count(marker) == 1 else None
                if value is None:
                    item['unparsed_count'] += 1
                else:
                    item['candidates'].add(value)
    for item in result.values():
        item['candidates'] = sorted(item['candidates'])
        item['status'] = ('CONFLICTING_CANDIDATES' if len(item['candidates']) > 1 else
                          'UNVERIFIED_CANDIDATE' if item['candidates'] else
                          'MARKER_ONLY' if item['marker_count'] else 'NOT_OBSERVED')
    return result


def build_report(inventory, logs=()):
    logs = list(logs)
    if len(logs) > MAX_LOGS:
        raise ValueError('At most ten log inputs')
    return {'schema': 1, 'usb': inventory_summary(inventory),
            'log_input_count': len(logs), 'log_candidates': log_summary(logs),
            'exact_model_revision': 'UNVERIFIED', 'dsp_executable': 'BLOCKED',
            'modified_image_acceptance': 'UNKNOWN', 'custom_write_ready': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('--log', action='append', type=Path, default=[])
    parser.add_argument('-o', '--output', type=Path)
    args = parser.parse_args()
    try:
        if len(args.log) > MAX_LOGS:
            raise ValueError('Too many log inputs')
        report = build_report(strict_json(read_text(args.inventory)), [read_text(p) for p in args.log])
        encoded = json.dumps(report, indent=2) + '\n'
        if args.output:
            # Exclusive creation prevents accidentally overwriting source evidence.
            with args.output.open('x', encoding='utf-8') as stream:
                stream.write(encoded)
        else:
            print(encoded, end='')
    except (ValueError, OSError, RecursionError, TypeError, KeyError):
        parser.exit(2, 'Unable to process inputs or create output; no raw diagnostic text exported.\n')


if __name__ == '__main__':
    main()
