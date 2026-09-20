"""Report coarse growth progress for long development diagnostics, retaining exact growth decisions."""

import inspect
from pathlib import Path

import runtime_adversaries_r5 as base
from numba import objmode

study = base.study


def progress(color_index, active):
    study.previous.common.previous.emit(
        dict(
            event='growth_progress',
            case_id=base.base.CURRENT['case']['id'],
            color_index=int(color_index),
            active=int(active),
        )
    )


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


def configure():
    base.configure()
    module = study.previous.common.MODULES[2]
    # Candidate factories copy the module namespace again after transforming make_grow.
    module.objmode = objmode
    module.report_progress = progress
    source = inspect.getsource(module.make_grow)
    source = study.previous.common.previous.replace(
        source,
        '        while frontier:',
        '''        while frontier:
            if color_index % 65536 == 0 or color_index == len(starts):
                progress_active = len(placed)
                with objmode():
                    report_progress(color_index, progress_active)''',
    )
    namespace = dict(vars(module))
    module.make_grow = study.previous.common.previous.compile_source(source, namespace, 'additive_progress')[
        'make_grow'
    ]
    study.hashes = hashes


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
