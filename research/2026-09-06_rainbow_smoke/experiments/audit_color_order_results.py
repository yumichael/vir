"""Audit source provenance and cross-run paint/RNG equality across the archived study."""

import gzip
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]


def sha(value):
    return hashlib.sha256(value).hexdigest()


def main():
    outputs = defaultdict(set)
    starts = defaultdict(set)
    counts = Counter()
    logs = []
    whitespace_changes = set()
    paths = sorted((PROJECT / 'results').rglob('*.jsonl')) + sorted((PROJECT / 'results').rglob('*.jsonl.gz'))
    for path in paths:
        content = gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes()
        cases, prepared, source_ok, total = {}, {}, False, 0
        for line in content.splitlines():
            event = json.loads(line)
            kind = event['event']
            if kind == 'verification_completed':
                assert event['boundscheck'] == 1
                assert event['source_sha256'] == sha(Path(__file__).with_name('bucket_octree.py').read_bytes())
                counts['brute_force_queries'] += event['queries']
            elif kind == 'order_semantics_verified':
                counts['hand_constructed_order_cases'] += event['hand_constructed_cases']
            elif kind == 'environment':
                for name, expected in event['source_sha256'].items():
                    assert sha((ROOT / name).read_bytes()) == expected, (path, name)
                manifest = Path(event['manifest'])
                if sha(manifest.read_bytes()) != event['manifest_sha256']:
                    # The initial small verification preceded JSON formatting.
                    original_style = (json.dumps(json.loads(manifest.read_text()), indent=2) + '\n').encode()
                    assert sha(original_style) == event['manifest_sha256'], (path, manifest)
                    whitespace_changes.add(str(manifest.relative_to(PROJECT)))
                source_ok = True
            elif kind == 'case_started':
                case = event['case']
                cases[case['id']] = case
            elif kind == 'prepared':
                prepared[event['case_id']] = event
                case = cases[event['case_id']]
                starts[(tuple(case['shape']), case['g'], case['x'])].add(event['starts_sha256'])
            elif kind == 'growth':
                assert source_ok
                assert all(event[key] for key in ('same_paint', 'same_rng', 'complete_unique'))
                case, inputs = cases[event['case_id']], prepared[event['case_id']]
                key = (
                    case['a'],
                    case['nra'],
                    case['q'],
                    tuple(case['shape']),
                    case['g'],
                    case['fcp'],
                    case['pd'],
                    inputs['colors_sha256'],
                    inputs['starts_sha256'],
                    inputs['initial_rng_sha256'],
                )
                outputs[key].add((event['paint_sha256'], event['rng_sha256']))
                counts['successful_growth_records'] += 1
                counts['growth_records_with_counters' if 'stats' in event else 'growth_records_without_counters'] += 1
                total += 1
        if total:
            logs.append(dict(path=str(path.relative_to(PROJECT)), growths=total, source_hashes_match=True))
    assert all(len(values) == 1 for values in outputs.values()), 'Different output for identical growth inputs.'
    assert all(len(values) == 1 for values in starts.values()), 'Starts changed with order or algorithm.'
    result = dict(
        counts=dict(counts),
        unique_growth_inputs=len(outputs),
        start_configurations=len(starts),
        same_paint_and_rng_for_identical_inputs=True,
        starts_independent_of_order=True,
        manifest_whitespace_only_changes=sorted(whitespace_changes),
        logs=logs,
    )
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
