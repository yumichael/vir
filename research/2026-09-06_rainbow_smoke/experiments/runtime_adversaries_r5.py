"""Compare the frozen R4 and R5 choices using the same prepared adversarial inputs."""

from pathlib import Path

import compacting_grid_migration as compact
import lattice_runtime as lattice
import runtime_adversaries as base
import runtime_adversaries_policy_r5 as policy

study = base.study
CURRENT = {}


def selection(case, features):
    selected, reason = base.selection(case, features)
    proposed = policy.refine_candidate(case, selected, reason)
    CURRENT['selected'] = proposed[0]
    return proposed


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant == 'r5':
        variant = CURRENT['selected']
        study.previous.common.previous.emit(
            dict(
                event='resolved_selection',
                case_id=base.CURRENT['case']['id'],
                variant='r5',
                resolved_variant=variant,
            )
        )
    if variant.startswith('lattice_'):
        return lattice.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if variant.startswith('compactguard') or variant == 'guarded_compaction':
        return compact.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)


def hashes():
    paths = (Path(__file__), Path(policy.__file__))
    return (
        lattice.hashes()
        | compact.hashes()
        | {
            str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
            for path in paths
        }
    )


def configure():
    base.configure()
    study.refined_selection = selection
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
