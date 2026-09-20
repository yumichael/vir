"""Keep partial operation counts from capped algorithm-1 development profiles."""

import inspect
import sys
from pathlib import Path

import runtime_adversaries_r6 as base
from numba import objmode

study = base.study
FOREST_STATS = ('queries', 'boxes', 'leaves', 'inserts', 'removes', 'rotations', 'resizes', 'peak_active')


def progress(color_index, active, counters, forest_counters):
    common = study.previous.common
    common.previous.emit(
        dict(
            event='growth_progress',
            case_id=base.base.base.CURRENT['case']['id'],
            color_index=int(color_index),
            active=int(active),
            counters=dict(zip(common.GRID_STATS, map(int, counters), strict=True)),
            forest_counters=dict(zip(FOREST_STATS, map(int, forest_counters), strict=True))
            if any(arg.startswith('adaptive') for arg in sys.argv)
            else None,
        )
    )


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


def configure():
    base.configure()
    module = study.previous.common.MODULES[1]
    module.objmode = objmode
    module.report_shell_progress = progress
    forest = 'frontier.forest.stats' if any(arg.startswith('adaptive') for arg in sys.argv) else 'frontier.stats'
    source = study.previous.common.previous.replace(
        inspect.getsource(module.make_grow),
        '        while frontier:',
        f'''        while frontier:
            if color_index % 65536 == 0 or color_index == len(starts):
                progress_active = len(frontier)
                progress_counters = frontier.stats
                progress_forest = {forest}
                with objmode():
                    report_shell_progress(color_index, progress_active, progress_counters, progress_forest)''',
    )
    module.make_grow = study.previous.common.previous.compile_source(
        source, dict(vars(module)), 'representative_counter_progress'
    )['make_grow']
    study.hashes = hashes


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
