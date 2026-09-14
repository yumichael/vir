"""Run the separately frozen R2 selection proposal through the same measured worker."""

from pathlib import Path

import dispatch_refinement as study
import dispatch_refinement_policy_r2 as policy

ORIGINAL_HASHES = study.hashes


def hashes():
    paths = (Path(__file__), Path(policy.__file__))
    return ORIGINAL_HASHES() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    study.refined_selection = policy.select_index
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
