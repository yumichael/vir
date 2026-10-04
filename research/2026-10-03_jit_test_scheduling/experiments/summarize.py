"""Compact outcomes, resource use, and coverage identity for completed runs."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('directory', type=Path)
ROOT = parser.parse_args().directory
for path in sorted(ROOT.glob('*/result.json')):
    result = json.loads(path.read_text())
    workers = sorted(path.parent.glob('gw*.json')) or [path.parent / 'controller.json']
    data = [json.loads(p.read_text()) for p in workers]
    reports = [report for worker in data for report in worker['reports']]
    outcomes = []
    file_seconds = Counter()
    for report in reports:
        # xdist appends scheduling metadata after the original test ID.
        nodeid = report['nodeid']
        if nodeid.rfind('@') > nodeid.rfind(']'):
            nodeid = nodeid.rsplit('@', 1)[0]
        if report['when'] == 'call' or report['outcome'] in ('failed', 'skipped'):
            outcomes.append((nodeid, report['when'], report['outcome']))
        file_seconds[nodeid.split('::')[0]] += report['duration']
    result.pop('sources')
    result['coverage_sha256'] = hashlib.sha256(json.dumps(sorted(outcomes)).encode()).hexdigest()
    result['outcomes'] = dict(Counter(value[-1] for value in outcomes))
    result['unique_tests'] = len({value[0] for value in outcomes})
    result['threads_observed'] = sorted({worker['numba_threads'] for worker in data})
    result['jit_disabled_observed'] = sorted({worker['jit_disabled'] for worker in data})
    result['worker_elapsed_seconds'] = [round(worker['elapsed'], 2) for worker in data]
    samples = []
    for worker in data:
        values = worker.get('memory_samples', [])
        for stamp, rss in values:
            samples.append((stamp, worker['worker'], rss))
        if values:
            samples.append((values[-1][0] + 1.0, worker['worker'], 0))
    memory = {}
    peak = 0
    for _stamp, worker, rss in sorted(samples):
        memory[worker] = rss
        peak = max(peak, sum(memory.values()))
    result['sampled_peak_worker_rss_bytes'] = peak or None
    result['largest_files_seconds'] = file_seconds.most_common(8)
    print(json.dumps(result))
