"""Check saved gallery images, provenance, researched-case coverage, and renderer state."""

import argparse
import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import psutil
from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]


def semantics(case):
    keys = ['a', 'q', 'c', 'cd', 'cj', 'g', 'x', 'order', 'shape']
    keys.append(('fcp', 'nra', 'pd')[case['a']])
    return {key: case[key] for key in keys}


def audit(directory, *, metadata_only=False):
    directory = directory.resolve()
    manifest = json.loads((directory / 'cases.json').read_text())
    records = [json.loads(p.read_text()) for p in sorted((directory / 'settings').glob('*.json'))]
    by_id = {r['case']['id']: r for r in records}
    errors, images, checked_sources, allrgb_checks = [], {}, set(), {}
    pixel_hashes_checked = 0
    for record in records:
        case = record['case']
        prefix = case['id']
        starts = record['starts']
        if len(starts) != 24 or len(set(starts)) != 24 or any(not 0 <= s < 4096**2 for s in starts):
            errors.append(f'{prefix}: expected 24 distinct starting labels within the image.')
        if case['shape'] != [4096, 4096] or case['starts_count'] != 24:
            errors.append(f'{prefix}: unexpected shape or start count in settings.')
        if not (directory / record['thumbnail']).is_file():
            errors.append(f'{prefix}: missing thumbnail.')
        for name, source_hash in record['source_sha256'].items():
            if source_hash in checked_sources:
                continue
            path = directory / 'sources/by_hash' / f'{source_hash}.py'
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != source_hash:
                errors.append(f'{prefix}: missing or changed source version for {name}.')
            checked_sources.add(source_hash)
        path = directory / record['image']
        if record['image'] in images:
            if images[record['image']]['pixel_sha256'] != record['image_sha256']:
                errors.append(f'{prefix}: aliases disagree about the image hash.')
            continue
        try:
            with Image.open(path) as image:
                if image.format != 'PNG' or image.mode != 'RGB' or image.size != (4096, 4096):
                    errors.append(f'{prefix}: expected a 4096 by 4096 RGB PNG.')
                embedded = json.loads(image.info['Rainbow Smoke settings'])
                owner = by_id.get(embedded['id'])
                if owner is None or owner['image'] != record['image']:
                    errors.append(f'{prefix}: embedded settings do not identify the image owner.')
                elif semantics(embedded) != semantics(owner['case']):
                    errors.append(f'{prefix}: embedded parameters differ from the owner settings.')
                if not metadata_only:
                    actual_hash = hashlib.sha256(image.tobytes()).hexdigest()
                    if actual_hash != record['image_sha256']:
                        errors.append(f'{prefix}: decoded PNG pixels do not match the recorded hash.')
                    pixel_hashes_checked += 1
                    if case['c'] == 'allrgb' and case['a'] not in allrgb_checks:
                        pixels = np.asarray(image)
                        packed = pixels[:, :, 0].astype(np.uint32) << 16
                        packed |= pixels[:, :, 1].astype(np.uint32) << 8
                        packed |= pixels[:, :, 2]
                        counts = np.bincount(packed.ravel(), minlength=256**3)
                        if not np.all(counts == 1):
                            errors.append(f'{prefix}: allrgb image does not contain every RGB triplet once.')
                        allrgb_checks[case['a']] = prefix
                        del pixels, packed, counts
            images[record['image']] = {'pixel_sha256': record['image_sha256'], 'bytes': path.stat().st_size}
        except (OSError, KeyError, ValueError) as error:
            errors.append(f'{prefix}: cannot verify PNG: {error}')

    summary = json.loads((PROJECT / 'results/full_resolution_summary.json').read_text())
    expected = {row['case']['id']: row['case'] for row in summary['rows'] if row['observations']}
    researched = {r['case'].get('original_case_id'): r for r in records if r['case']['collection'] == '01_researched'}
    missing = []
    for name, original in expected.items():
        if name not in researched:
            missing.append(name)
        elif semantics(researched[name]['case']) != semantics(original):
            errors.append(f'{name}: rendered parameters differ from the completed research case.')
    historical = 'a2_a_q0_rgb_chroma_down_historical'
    if historical not in by_id:
        missing.append(historical)
    else:
        case = by_id[historical]['case']
        if (case['a'], case['q'], case['c'], case['order'].get('o')) != (2, 0, 'allrgb', '_`C~'):
            errors.append(f'{historical}: unexpected historical-case parameters.')

    state = json.loads((directory / '_run/status.json').read_text())
    worker_state = json.loads((directory / '_run/worker.json').read_text())
    live_processes = []
    handles = {state['supervisor_pid'], state.get('worker_pid'), worker_state.get('pid')} - {None}
    for pid in handles:
        try:
            process = psutil.Process(pid)
            command = process.cmdline()
            if (
                process.status() != psutil.STATUS_ZOMBIE
                and str(directory) in command
                and any(str(arg).endswith(('/run_gallery.py', '/render_gallery.py')) for arg in command)
            ):
                live_processes.append(pid)
        except psutil.NoSuchProcess:
            pass
        except psutil.AccessDenied:
            errors.append(f'Process inspection was denied for PID {pid}; renderer completion is unverified.')

    attempts_path = directory / '_run/attempts.jsonl'
    attempts = [json.loads(line) for line in attempts_path.read_text().splitlines()]
    creative = {
        'custom_palette_families': sorted({r['case']['c'] for r in records if r['case']['c'] != 'allrgb'}),
        'minimum_images': sum(r['case']['a'] == 1 and r['case']['nra'] == 'mn' for r in records),
        'maximum_images': sum(r['case']['a'] == 1 and r['case']['nra'] == 'mx' for r in records),
        'composed_layouts': sorted(
            {r['case']['layout'] for r in records if r['case'].get('layout', 'random') != 'random'}
        ),
    }
    creative_present = all(creative.values())
    return {
        'verified_at': datetime.now(UTC).isoformat(),
        'ready_for_final_review': not errors
        and not missing
        and not live_processes
        and not metadata_only
        and creative_present,
        'metadata_only': metadata_only,
        'completed_configurations': len(records),
        'unique_images': len(images),
        'decoded_pixel_hashes_checked': pixel_hashes_checked,
        'allrgb_checks_by_algorithm': allrgb_checks,
        'source_versions_checked': len(checked_sources),
        'png_bytes': sum(item['bytes'] for item in images.values()),
        'collections': dict(Counter(r['case']['collection'] for r in records)),
        'researched_required': len(expected) + 1,
        'missing_researched': missing,
        'creative_coverage': creative,
        'planned_configurations': len(manifest),
        'unrendered_planned': [case['id'] for case in manifest if case['id'] not in by_id],
        'attempt_statuses': dict(Counter(row['status'] for row in attempts)),
        'unsuccessful_attempts': [row for row in attempts if row['status'] != 'completed'],
        'live_processes': live_processes,
        'errors': errors,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--partial', action='store_true', help='Check existing outputs while rendering continues.')
    parser.add_argument('--metadata-only', action='store_true', help='Skip decoding and hashing PNG pixels.')
    args = parser.parse_args()
    result = audit(args.directory, metadata_only=args.metadata_only)
    target = args.directory / 'audit.json'
    temporary = target.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(result, indent=2) + '\n')
    temporary.replace(target)
    print(json.dumps({k: v for k, v in result.items() if k != 'unrendered_planned'}, indent=2))
    raise SystemExit(bool(result['errors']) if args.partial else not result['ready_for_final_review'])


if __name__ == '__main__':
    main()
