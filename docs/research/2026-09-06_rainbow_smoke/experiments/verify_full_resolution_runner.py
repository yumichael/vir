"""Exercise real worker completion, resumption, and enforced time/memory limits on tiny inputs."""

import argparse
import gzip
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from compare_color_orders import PROJECT


def main():
    results = PROJECT / 'results'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', default='full_resolution_plan.json')
    parser.add_argument('--prefix', default='full_resolution_verification')
    args = parser.parse_args()
    plan = json.loads((results / args.plan).read_text())
    cases = json.loads((results / plan['cases_file']).read_text())
    case = dict(cases[0], shape=[16, 32])
    case_path = results / f'{args.prefix}_cases.json'
    case_path.write_text(json.dumps([case], indent=2) + '\n')
    jobs = [job for job in plan['jobs'] if job['case_id'] == case['id']][:3]
    output = []
    for name, options, expected in (
        ('complete', {}, 'completed'),
        ('time_limit', {'setup_limit_seconds': 0.01}, 'setup_timeout'),
        ('memory_limit', {'memory_limit_gib': 0.02}, 'memory_limit'),
    ):
        control = dict(plan, cases_file=case_path.name, core_case_ids=[], jobs=jobs if name == 'complete' else jobs[:1])
        control.update(options)
        manifest = results / f'{args.prefix}_{name}.json'
        manifest.write_text(json.dumps(control, indent=2) + '\n')
        directory = results / args.prefix / name
        deadline = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
        command = [
            sys.executable,
            str(Path(__file__).with_name('run_full_resolution.py')),
            str(manifest),
            str(directory),
            '--deadline',
            deadline,
            '--no-caffeinate',
        ]
        process = subprocess.run(command, capture_output=True, text=True, timeout=300)
        rows = [json.loads(line) for line in (directory / 'runs.jsonl').read_text().splitlines()]
        finished = [row for row in rows if row['event'] == 'job_finished']
        assert finished and all(row['status'] == expected for row in finished), process.stdout + process.stderr
        if name == 'complete':
            assert process.returncode == 0, process.stderr
            assert len(finished) == 3
            hashes = {(row['growth']['paint_sha256'], row['growth']['rng_sha256']) for row in finished}
            assert len(hashes) == 1
            for row in finished:
                events = [
                    json.loads(line) for line in gzip.decompress((PROJECT / row['raw']).read_bytes()).splitlines()
                ]
                assert any(event['event'] == 'environment' for event in events)
                assert any(event == row['growth'] for event in events)
            resumed = subprocess.run(command, capture_output=True, text=True, timeout=10)
            assert resumed.returncode == 0, resumed.stderr
            assert '"event": "job_started"' not in resumed.stdout
        output.append(dict(control=name, status=expected, jobs=len(finished), returncode=process.returncode))
    (results / f'{args.prefix}_summary.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output))


if __name__ == '__main__':
    main()
