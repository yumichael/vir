"""Record fresh-process pytest outcomes and worker resources for this study."""

import json
import os
import resource
import sys
import threading
import time
from pathlib import Path

import numba
import psutil

START = time.monotonic()
REPORTS = []
MEMORY = []
STOP = threading.Event()


def sample_memory():
    process = psutil.Process()
    while not STOP.is_set():
        MEMORY.append((time.monotonic(), process.memory_info().rss))
        STOP.wait(1.0)


threading.Thread(target=sample_memory, daemon=True).start()


def pytest_collection_finish(session):
    worker = os.environ.get("PYTEST_XDIST_WORKER", "controller")
    ids = [item.nodeid for item in session.items]
    groups = sorted({nodeid.rsplit('@', 1)[-1] for nodeid in ids if nodeid.rfind('@') > nodeid.rfind(']')})
    Path(os.environ['VIR_JIT_BENCH_DIR'], 'collection-' + worker + '.json').write_text(
        json.dumps({'items': len(ids), 'groups': groups})
    )


def pytest_runtest_logreport(report):
    REPORTS.append(
        {
            "nodeid": report.nodeid,
            "when": report.when,
            "outcome": report.outcome,
            "duration": report.duration,
            "finished": time.monotonic() - START,
        }
    )


def pytest_sessionfinish(session, exitstatus):
    STOP.set()
    usage = resource.getrusage(resource.RUSAGE_SELF)
    worker = os.environ.get("PYTEST_XDIST_WORKER", "controller")
    result = {
        "worker": worker,
        "pid": os.getpid(),
        "exitstatus": int(exitstatus),
        "numba_threads": numba.config.NUMBA_NUM_THREADS,
        "jit_disabled": numba.config.DISABLE_JIT,
        "elapsed": time.monotonic() - START,
        "cpu_seconds": usage.ru_utime + usage.ru_stime,
        "peak_rss_bytes": usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024),
        "reports": REPORTS,
        "memory_samples": MEMORY,
    }
    Path(os.environ["VIR_JIT_BENCH_DIR"], worker + ".json").write_text(json.dumps(result))
