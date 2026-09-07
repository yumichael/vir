"""Run expensive cases serially, recording censored growths instead of waiting indefinitely."""

import argparse
import gzip
import json
import os
import select
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path


def emit(value):
    print(json.dumps(value), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output_dir', type=Path)
    parser.add_argument('--limit', type=float, default=60)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    cases = json.loads(args.manifest.read_text())
    emit(
        dict(
            event='bounded_environment',
            timestamp=datetime.now(UTC).isoformat(),
            limit=args.limit,
            manifest=str(args.manifest.resolve()),
            cases=len(cases),
        )
    )
    completed = censored = 0
    for case in cases:
        command = [
            sys.executable,
            str(Path(__file__).with_name('compare_color_orders.py')),
            str(args.manifest.resolve()),
            '--only',
            case['id'],
        ]
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        content, buffered = bytearray(), b''
        active, started, cutoff = None, None, None
        finished = False
        while True:
            ready, _, _ = select.select([process.stdout], [], [], 0.2)
            if ready:
                chunk = os.read(process.stdout.fileno(), 65536)
                if not chunk:
                    break
                content.extend(chunk)
                buffered += chunk
                while b'\n' in buffered:
                    line, buffered = buffered.split(b'\n', 1)
                    try:
                        event = json.loads(line)
                    except (ValueError, UnicodeDecodeError):
                        continue
                    if event['event'] == 'growth_started':
                        active, started = event['variant'], time.monotonic()
                        emit(dict(event='bounded_growth_started', case_id=case['id'], variant=active))
                    elif event['event'] == 'growth':
                        emit(
                            dict(
                                event='bounded_growth',
                                case_id=case['id'],
                                variant=event['variant'],
                                seconds=event['seconds'],
                            )
                        )
                        active, started = None, None
                    elif event['event'] == 'study_completed':
                        finished = True
            if started is not None and time.monotonic() - started > args.limit:
                cutoff = dict(
                    event='growth_phase_censored',
                    case_id=case['id'],
                    variant=active,
                    wall_seconds_since_growth_started=time.monotonic() - started,
                    limit_seconds=args.limit,
                )
                process.kill()
                break
        status = process.wait()
        if process.stdout is not None:
            content.extend(process.stdout.read())
            process.stdout.close()
        output = args.output_dir / f'{case["id"]}.jsonl.gz'
        output.write_bytes(gzip.compress(bytes(content), mtime=0))
        if cutoff:
            cutoff['raw'] = str(output)
            emit(cutoff)
            censored += 1
        elif status == 0 and finished:
            emit(dict(event='bounded_case_completed', case_id=case['id'], raw=str(output)))
            completed += 1
        else:
            raise RuntimeError(f'Case failed (exit {status}); inspect {output}.')
    emit(dict(event='bounded_study_completed', completed=completed, censored=censored))


if __name__ == '__main__':
    main()
