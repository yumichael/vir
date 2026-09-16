"""Prospective R3 dispatch measurements using the already-checked candidate implementations."""

from pathlib import Path

import dispatch_refinement_policy_r3 as policy
import dispatch_safeguards as guards

study = guards.study


def hashes():
    return guards.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(policy.__file__))
    }


if __name__ == '__main__':
    study.features = guards.features
    study.refined_selection = policy.select_index
    study.hashes = hashes
    study.previous.compiled_grow = guards.compiled_grow
    study.previous.storage = guards.storage
    study.main(worker_script=Path(__file__))
