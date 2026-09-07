"""Check octree updates, occupancy masks, and nearest labels against exhaustive distances."""

import hashlib
import json
from pathlib import Path

import numba
import numpy as np
from bucket_octree import STAT_NAMES, get_octree_class


def check_structure(tree, active, side):
    expected_masks = np.zeros_like(tree.masks)
    seen = set()
    leaf_start = len(tree.masks)
    for cell in np.unique(tree.cells[list(active)]) if active else []:
        label, before = int(tree.heads[cell]), -1
        while label != -1:
            assert label in active and label not in seen
            assert tree.cells[label] == cell and tree.previous[label] == before
            seen.add(label)
            before, label = label, int(tree.next[label])
        node = leaf_start + int(cell)
        while node:
            parent, child = divmod(node - 1, 8)
            expected_masks[parent] |= 1 << child
            node = parent
    assert seen == set(active)
    assert np.array_equal(tree.masks, expected_masks)
    assert len(tree) == len(active)
    assert len(tree.heads) == side**3


def main():
    assert not numba.config.DISABLE_JIT and numba.config.BOUNDSCHECK == 1
    rng = np.random.default_rng(74631)
    total = 0
    for side in (16, 64, 256):
        for heap in (False, True):
            cls = get_octree_class(side, heap, True)
            tree = cls(np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]), 512)
            active = {}

            def query(point, active=active, tree=tree, side=side, heap=heap):
                nonlocal total
                labels = np.array(sorted(active))
                points = np.array([active[label] for label in labels])
                distances = np.sum((points - point) ** 2, axis=1)
                expected = labels[np.argmin(distances)]
                label, found = tree.nearest(point)
                assert label == expected, (side, heap, point, label, expected)
                assert np.array_equal(found, active[label])
                total += 1

            for step in range(900):
                label = int(rng.integers(0, 512))
                if label in active and rng.random() < 0.3:
                    tree.remove(label)
                    del active[label]
                else:
                    point = rng.random(3)
                    if step % 7 == 0:
                        point = rng.integers(0, 3, 3) / 2
                    if step % 11 == 0:
                        point = np.full(3, 0.5)
                    tree[label] = point
                    active[label] = point.copy()
                if active:
                    query(rng.uniform(-0.2, 1.2, 3))
                    query(np.full(3, 0.5))
                    query(np.nextafter(rng.integers(0, side + 1, 3) / side, np.inf))
                if step % 45 == 0:
                    check_structure(tree, active, side)
            check_structure(tree, active, side)
            for label in list(active):
                tree.remove(label)
            active.clear()
            assert np.all(tree.heads == -1)
            check_structure(tree, active, side)
            try:
                tree.nearest(np.zeros(3))
            except ValueError:
                pass
            else:
                raise AssertionError('An empty index must reject a query.')
            # Equal-distance ties and deleting/replacing the smallest-label winner.
            for label, point in [(40, [0.0, 0.5, 0.5]), (3, [1.0, 0.5, 0.5]), (9, [1.0, 0.5, 0.5])]:
                tree[label] = np.array(point)
                active[label] = np.array(point)
            query(np.full(3, 0.5))
            tree.remove(3)
            del active[3]
            query(np.full(3, 0.5))
            print(
                json.dumps(
                    dict(
                        event='verified',
                        side=side,
                        best_first=heap,
                        stats=dict(zip(STAT_NAMES, map(int, tree.stats), strict=True)),
                    )
                ),
                flush=True,
            )
    print(
        json.dumps(
            dict(
                event='verification_completed',
                queries=total,
                boundscheck=numba.config.BOUNDSCHECK,
                source_sha256=hashlib.sha256(Path(__file__).with_name('bucket_octree.py').read_bytes()).hexdigest(),
            )
        )
    )


if __name__ == '__main__':
    main()
