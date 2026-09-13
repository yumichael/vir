"""Render one full-resolution gallery entry with an existing exact research backend."""

import argparse
import gc
import hashlib
import json
import os
import resource
import signal
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from compare_color_orders import ROOT, compiled_grow, hashes
from gallery_inputs import capture
from PIL import Image
from PIL.PngImagePlugin import PngInfo


def digest(value):
    return hashlib.sha256(memoryview(np.ascontiguousarray(value))).hexdigest()


def atomic_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('case_id')
    parser.add_argument('directory', type=Path)
    parser.add_argument('--size', type=int, default=4096)
    parser.add_argument('--variant')
    args = parser.parse_args()
    case = next(c for c in json.loads(args.manifest.read_text()) if c['id'] == args.case_id)
    case = case | {'shape': [args.size, args.size], 'starts_count': 24}
    variant = args.variant or case['variant']
    deadline = float(os.environ.get('VIR_GALLERY_DEADLINE', time.time() + 3600))
    signal.signal(signal.SIGALRM, signal.SIG_DFL)

    def phase(name, limit=600):
        signal.setitimer(signal.ITIMER_REAL, max(0.01, min(limit, deadline - time.time())))
        atomic_json(
            args.directory / '_run' / 'worker.json',
            {'id': case['id'], 'pid': os.getpid(), 'phase': name, 'at': datetime.now(UTC).isoformat()},
        )
        print(json.dumps({'phase': name, 'id': case['id']}), flush=True)

    args.directory.mkdir(parents=True, exist_ok=True)
    (args.directory / '_run').mkdir(exist_ok=True)
    metadata_dir = args.directory / 'settings'
    metadata_dir.mkdir(exist_ok=True)
    source_hashes = hashes()
    for name in ('gallery_inputs.py', 'render_gallery.py'):
        path = Path(__file__).with_name(name)
        source_hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    versions = args.directory / 'sources' / 'by_hash'
    versions.mkdir(parents=True, exist_ok=True)
    for name, source_hash in source_hashes.items():
        destination = versions / f'{source_hash}.py'
        if not destination.exists():
            path = Path(name) if Path(name).is_absolute() else ROOT / name
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() != source_hash:
                raise RuntimeError('Source changed during the provenance snapshot.')
            destination.write_bytes(content)
    phase('prepare')
    started = time.perf_counter()
    captured = capture(case)
    parameters = tuple(sorted(captured['factory'].items()))
    settings = {'palette_side': round((args.size**2) ** (1 / 3)), 'jitter': case['cj']} if variant == 'lattice' else {}
    fingerprint = hashlib.sha256(
        json.dumps(
            {
                'colors': digest(captured['inputs']['colors']),
                'rgb': digest(captured['ordered_rgb']),
                'starts': digest(captured['inputs']['starts']),
                'rng': captured['rng_state'],
                'algorithm': case['a'],
                'nra': case.get('nra') if case['a'] == 1 else None,
                'fcp': case.get('fcp') if case['a'] == 0 else None,
                'g': case['g'],
                'q': case['q'],
                'pd': case.get('pd') if case['a'] == 2 else None,
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()
    records = [json.loads(p.read_text()) for p in metadata_dir.glob('*.json')]
    for record in records:
        if record.get('input_sha256') == fingerprint and (args.directory / record['image']).is_file():
            atomic_json(metadata_dir / f'{case["id"]}.json', record | {'case': case, 'alias_of': record['case']['id']})
            print(json.dumps({'completed': case['id'], 'alias_of': record['case']['id']}), flush=True)
            return
    phase('compile')
    grow = compiled_grow(case['a'], parameters, variant, json.dumps(settings, sort_keys=True), False)
    warm = capture(case, warm=True)
    warm_paint, warm_index = grow(**warm['inputs'])
    if not np.array_equal(np.sort(warm_paint), np.arange(len(warm_paint))):
        raise AssertionError('Incomplete warmup.')
    del warm, warm_paint, warm_index
    gc.collect()
    phase('grow', case.get('growth_limit', 900))
    growth_started = time.perf_counter()
    paint, index = grow(**captured['inputs'])
    growth_seconds = time.perf_counter() - growth_started
    phase('save')
    if not np.array_equal(np.sort(paint), np.arange(len(paint))):
        raise AssertionError('Paint is not a complete palette-row permutation.')
    paint_hash = digest(paint)
    del index
    gc.collect()
    rgb = captured['ordered_rgb'][paint].reshape(args.size, args.size, 3)
    image_hash = digest(rgb)
    image_path = f'{case["collection"]}/{case["id"]}.png'
    alias = None
    for record in records:
        if record.get('image_sha256') == image_hash and (args.directory / record['image']).is_file():
            image_path, alias = record['image'], record['case']['id']
            break
    image = Image.fromarray(rgb)
    destination = args.directory / image_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    if alias is None:
        information = PngInfo()
        information.add_text('Rainbow Smoke settings', json.dumps(case | {'variant_used': variant}, sort_keys=True))
        temporary = destination.with_suffix('.png.tmp')
        image.save(temporary, format='PNG', pnginfo=information, compress_level=4)
        with Image.open(temporary) as check:
            check.verify()
        temporary.replace(destination)
    thumbnail = f'thumbnails/{case["id"]}.jpg'
    (args.directory / 'thumbnails').mkdir(exist_ok=True)
    image.thumbnail((512, 512), Image.Resampling.LANCZOS)
    image.save(args.directory / thumbnail, quality=90)
    record = {
        'case': case,
        'variant_used': variant,
        'image': image_path,
        'thumbnail': thumbnail,
        'input_sha256': fingerprint,
        'paint_sha256': paint_hash,
        'image_sha256': image_hash,
        'starts': captured['inputs']['starts'].tolist(),
        'growth_seconds': growth_seconds,
        'preparation_seconds': captured['prep_seconds'],
        'wall_seconds': time.perf_counter() - started,
        'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'completed_at': datetime.now(UTC).isoformat(),
        'source_sha256': source_hashes,
    }
    if alias is not None:
        record['alias_of'] = alias
    atomic_json(metadata_dir / f'{case["id"]}.json', record)
    phase('completed', 30)
    print(json.dumps({'completed': case['id'], 'image': image_path, 'growth_seconds': growth_seconds}), flush=True)


if __name__ == '__main__':
    main()
