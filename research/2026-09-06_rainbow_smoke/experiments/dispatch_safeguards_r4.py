"""Prospective R4 measurements through the existing frozen-subject study driver."""

from pathlib import Path

import dispatch_refinement_policy_r4 as policy
import dispatch_safeguards_validation as previous

study = previous.study


def hashes():
    return previous.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(policy.__file__))
    }


if __name__ == '__main__':
    study.features = previous.guards.features
    study.refined_selection = policy.select_index
    study.hashes = hashes
    study.previous.compiled_grow = previous.guards.compiled_grow
    study.previous.storage = previous.guards.storage
    study.main(worker_script=Path(__file__))
