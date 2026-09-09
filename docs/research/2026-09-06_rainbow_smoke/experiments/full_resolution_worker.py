"""Add process accounting and hard phase deadlines to the unchanged order harness."""

import os
import resource
import signal
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import compare_color_orders as harness


def main():
    growth_limit = float(os.environ.get('VIR_BENCH_GROWTH_LIMIT', '900'))
    setup_limit = float(os.environ.get('VIR_BENCH_SETUP_LIMIT', '900'))
    deadline = float(os.environ['VIR_BENCH_DEADLINE'])
    original_emit, original_hashes = harness.previous.emit, harness.hashes

    def hashes():
        return original_hashes() | {
            str(Path(__file__).resolve().relative_to(harness.ROOT)): harness.digest(Path(__file__).read_bytes())
        }

    def arm(seconds):
        signal.setitimer(signal.ITIMER_REAL, max(0.001, min(seconds, deadline - time.time())))

    def emit(event):
        if event['event'] == 'growth_started':
            arm(growth_limit)
        elif event['event'] in ('prepared', 'compiled', 'growth', 'case_completed'):
            arm(setup_limit)
        usage = resource.getrusage(resource.RUSAGE_SELF)
        original_emit(
            event
            | dict(
                wall_time=datetime.now(UTC).isoformat(),
                process_peak_rss_bytes=int(usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024)),
                process_cpu_seconds=usage.ru_utime + usage.ru_stime,
            )
        )

    # The kernel enforces this even while a long Numba call cannot handle Python signals.
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    arm(setup_limit)
    harness.hashes, harness.previous.emit = hashes, emit
    harness.main()
    signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == '__main__':
    main()
