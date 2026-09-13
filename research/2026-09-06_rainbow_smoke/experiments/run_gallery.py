"""Render a serial, resumable gallery queue and publish a local image catalog."""

import argparse
import fcntl
import html
import json
import os
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import psutil

COLLECTIONS = {
    '01_researched': 'Researched configurations · 24 starts',
    '02_maximum_counterparts': 'Maximum representatives',
    '03_custom_palettes': 'Custom color worlds',
    '04_allrgb_explorations': 'Allrgb explorations',
    '05_composed_starts': 'Composed starting positions',
    '06_extended_orders': 'Further hue and corner orders',
}


def atomic_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def catalog(directory):
    records = [json.loads(p.read_text()) for p in sorted((directory / 'settings').glob('*.json'))]
    unique = {r['image']: r for r in reversed(records)}
    cards = []
    for record in unique.values():
        case = record['case']
        title = html.escape(case.get('title', case['id']))
        label = html.escape(
            f"a={case['a']} · nra={case.get('nra', 'a')} · q={case['q']} · {case['g']} neighbors · {case.get('layout', 'random')} starts"
        )
        palette = case['c'].replace('gallery:', '')
        search = html.escape(' '.join([case['id'], case['c'], case['order']['id'], label]).lower(), quote=True)
        cards.append(
            f'<article data-collection="{case["collection"]}" data-search="{search}"><a href="{html.escape(record["image"], quote=True)}"><img loading="lazy" src="{html.escape(record["thumbnail"], quote=True)}" alt="{title}" width="512" height="512"></a><h2>{title}</h2><p>{label}</p><p>{html.escape(palette)} · <a href="settings/{case["id"]}.json">settings</a> · <a href="{html.escape(record["image"], quote=True)}" download>full PNG</a></p></article>'
        )
    options = ''.join(f'<option value="{key}">{html.escape(value)}</option>' for key, value in COLLECTIONS.items())
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Rainbow Smoke Research</title><style>
    :root{color-scheme:dark;font-family:system-ui,sans-serif;background:#101114;color:#e7e5e1}body{margin:0;padding:32px}header{max-width:1100px;margin:0 auto 28px}h1{font-weight:500;font-size:32px;margin-bottom:10px}header p{color:#bcb9b1;line-height:1.6}input,select{padding:12px;margin:5px 10px 5px 0;border:1px solid #484a52;border-radius:8px;background:#202127;color:inherit;font:inherit}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:26px}article{min-width:0}img{width:100%;height:auto;display:block;background:#1b1d22;border-radius:4px}h2{font-size:15px;font-weight:500;overflow-wrap:anywhere;margin:12px 0 6px}article p{font-size:12px;line-height:1.5;color:#aaa8a2;margin:4px 0}a{color:#c8cedb}article[hidden]{display:none}footer{padding:30px 0;color:#aaa;font-size:13px}
    </style><header><h1>Rainbow Smoke Research</h1><p>4096 &times; 4096 PNG originals. Each configuration is rendered once with an exact research backend; pixel-identical aliases share one image. The researched configurations use 24 random starts. Custom palettes, maximum representatives, and selected starting arrangements extend the collection.</p>'''
    page += f'<p>{len(unique)} unique images · {len(records)} completed configurations · updated {datetime.now().astimezone().strftime("%b %d, %I:%M %p %Z")}. Refresh to see new images.</p><select id="collection"><option value="">All collections</option>{options}</select><input id="search" type="search" placeholder="Search palette, order, algorithm…"><span id="count"></span></header><main>{"".join(cards)}</main>'
    page += r'''<footer>Click an image to open its full resolution. Each PNG embeds its settings; JSON sidecars also record seeds, starts, hashes, source versions, and timing. See README.md for the run notes.</footer><script>
    const search=document.querySelector('#search'),collection=document.querySelector('#collection'),cards=[...document.querySelectorAll('article')];function filter(){const words=search.value.toLowerCase().split(/\s+/).filter(Boolean);let n=0;for(const card of cards){card.hidden=!(collection.value===''||card.dataset.collection===collection.value)||!words.every(word=>card.dataset.search.includes(word));if(!card.hidden)n++}document.querySelector('#count').textContent=n+' images'}search.addEventListener('input',filter);collection.addEventListener('change',filter);filter();
    </script></html>'''
    temporary = directory / 'index.html.tmp'
    temporary.write_text(page)
    temporary.replace(directory / 'index.html')
    atomic_json(
        directory / 'catalog.json', [{k: v for k, v in record.items() if k != 'source_sha256'} for record in records]
    )
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--deadline', required=True)
    parser.add_argument('--catalog-only', action='store_true')
    args = parser.parse_args()
    directory = args.directory.resolve()
    run = directory / '_run'
    run.mkdir(parents=True, exist_ok=True)
    (directory / 'settings').mkdir(exist_ok=True)
    if args.catalog_only:
        print(json.dumps({'completed': len(catalog(directory))}))
        return
    deadline = datetime.fromisoformat(args.deadline).timestamp()
    environment = os.environ | {
        'NUMBA_NUM_THREADS': '1',
        'OMP_NUM_THREADS': '1',
        'OPENBLAS_NUM_THREADS': '1',
        'VECLIB_MAXIMUM_THREADS': '1',
        'MKL_NUM_THREADS': '1',
        'BLIS_NUM_THREADS': '1',
        'NUMBA_DISABLE_JIT': '0',
        'VIR_GALLERY_DEADLINE': str(deadline),
    }
    ledger = run / 'attempts.jsonl'
    old = [json.loads(line) for line in ledger.read_text().splitlines()] if ledger.exists() else []
    attempted = {(r['case_id'], r['variant']) for r in old}
    manifest_copy = directory / 'cases.json'
    manifest_copy.write_bytes(args.manifest.read_bytes())
    with (run / 'render.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        awake = subprocess.Popen(['/usr/bin/caffeinate', '-dims', '-w', str(os.getpid())])
        try:
            while time.time() < deadline:
                cases = json.loads(args.manifest.read_text())
                available = []
                for case in cases:
                    if (directory / 'settings' / f'{case["id"]}.json').exists():
                        continue
                    variants = list(dict.fromkeys([case['variant'], *case.get('fallback_variants', [])]))
                    untried = [v for v in variants if (case['id'], v) not in attempted]
                    if untried:
                        available.append((case, untried[0]))
                if not available:
                    state = 'queue_complete'
                    break
                case, variant = available[0]
                manifest_copy.write_bytes(args.manifest.read_bytes())
                stdout = run / f'{case["id"]}__{variant}.log'
                command = [
                    sys.executable,
                    str(Path(__file__).with_name('render_gallery.py')),
                    str(args.manifest.resolve()),
                    case['id'],
                    str(directory),
                    '--variant',
                    variant,
                ]
                started = time.time()
                peak = 0
                with stdout.open('wb') as log:
                    process = subprocess.Popen(
                        command, stdout=log, stderr=subprocess.STDOUT, env=environment, pass_fds=(lock.fileno(),)
                    )
                    child = psutil.Process(process.pid)
                    next_status = 0
                    cutoff = None
                    try:
                        while process.poll() is None:
                            try:
                                rss = child.memory_info().rss
                            except psutil.NoSuchProcess:
                                rss = 0
                            peak = max(peak, rss)
                            if rss > 16 * 1024**3:
                                cutoff = 'memory_limit'
                            elif time.time() >= deadline:
                                cutoff = 'deadline'
                            if cutoff:
                                process.kill()
                                break
                            if time.time() >= next_status:
                                atomic_json(
                                    run / 'status.json',
                                    {
                                        'state': 'running',
                                        'supervisor_pid': os.getpid(),
                                        'worker_pid': process.pid,
                                        'case_id': case['id'],
                                        'variant': variant,
                                        'deadline': args.deadline,
                                        'completed': len(list((directory / 'settings').glob('*.json'))),
                                        'planned': len(cases),
                                        'rss_bytes': rss,
                                        'worker_elapsed': time.time() - started,
                                        'updated_at': datetime.now(UTC).isoformat(),
                                    },
                                )
                                next_status = time.time() + 20
                            time.sleep(0.5)
                        process.wait(timeout=10)
                    finally:
                        if process.poll() is None:
                            process.kill()
                            process.wait()
                successful = (directory / 'settings' / f'{case["id"]}.json').exists()
                outcome = {
                    'case_id': case['id'],
                    'variant': variant,
                    'status': 'completed'
                    if successful
                    else cutoff or ('phase_timeout' if process.returncode == -signal.SIGALRM else 'failed'),
                    'returncode': process.returncode,
                    'peak_rss': peak,
                    'wall_seconds': time.time() - started,
                    'finished_at': datetime.now(UTC).isoformat(),
                }
                with ledger.open('a') as stream:
                    stream.write(json.dumps(outcome) + '\n')
                attempted.add((case['id'], variant))
                catalog(directory)
                print(json.dumps(outcome), flush=True)
                if cutoff == 'deadline':
                    break
            else:
                state = 'deadline'
            records = catalog(directory)
            state = 'deadline' if time.time() >= deadline else locals().get('state', 'stopped')
            atomic_json(
                run / 'status.json',
                {
                    'state': state,
                    'supervisor_pid': os.getpid(),
                    'worker_pid': None,
                    'completed': len(records),
                    'unique_images': len({r['image'] for r in records}),
                    'deadline': args.deadline,
                    'updated_at': datetime.now(UTC).isoformat(),
                },
            )
        finally:
            awake.terminate()
            awake.wait()


if __name__ == '__main__':
    main()
