"""Publish a small selection of inspected artwork from the completed gallery images."""

import argparse
import html
import json
from pathlib import Path


def publish(directory):
    curation = json.loads((directory / '_run/curation.json').read_text())
    candidates = {item['case_id']: item for item in curation['candidates']}
    selected = curation.get('selected_ids', list(candidates))
    cards, seen = [], set()
    for case_id in selected:
        item = candidates[case_id]
        record = json.loads((directory / 'settings' / f'{case_id}.json').read_text())
        if record['image'] in seen:
            continue
        for key in ('image', 'thumbnail'):
            if not (directory / record[key]).is_file():
                raise FileNotFoundError(record[key])
        seen.add(record['image'])
        case = record['case']
        if case['a'] == 1:
            representative = {'a': 'mean', 'mn': 'minimum', 'mx': 'maximum'}[case['nra']]
            algorithm = f'Classic 1 · {representative} representatives'
        else:
            algorithm = {0: 'Classic 0', 2: 'Sand circles'}[case['a']]
        palette = case['c'].removeprefix('gallery:').replace('_', ' ')
        space = {0: 'RGB', 1: 'Oklab'}[case['q']]
        layout = case.get('layout', 'random').replace('_', ' ')
        title, reason = html.escape(item['title']), html.escape(item['reason'])
        image = html.escape(record['image'], quote=True)
        thumbnail = html.escape(record['thumbnail'], quote=True)
        settings = html.escape(f'settings/{case_id}.json', quote=True)
        details = html.escape(f'{algorithm} · {palette} · {space} · 24 {layout} starts')
        cards.append(
            f'<article><a class="artwork" href="{image}"><img src="{thumbnail}" alt="{title}" loading="lazy" width="512" height="512"></a><h2>{title}</h2><p>{reason}</p><details><summary>How it was made</summary><p>{details}</p><p>Order: <code>{html.escape(case["order"]["id"])}</code></p><a href="{settings}">Complete settings</a></details><a class="original" href="{image}">Open 4096 &times; 4096 original ↗</a></article>'
        )
    page = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Rainbow Smoke · Selected Studies</title>
<style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#121416;color:#ede9e3}*{box-sizing:border-box}body{margin:0;padding:clamp(20px,4vw,64px)}header,main,footer{max-width:1560px;margin:auto}header{padding:15px 0 45px;max-width:1560px}header .eyebrow{text-transform:uppercase;letter-spacing:.18em;font-size:12px;color:#b5c7c2}h1{font-weight:450;letter-spacing:-.04em;font-size:clamp(36px,6vw,72px);margin:12px 0 18px}header p{max-width:690px;line-height:1.7;color:#c2beb7}a{color:#d5e2dc;text-underline-offset:4px}nav{margin-top:24px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,350px),1fr));gap:55px 32px}article{min-width:0}img{display:block;width:100%;height:auto;background:#1c2021}h2{font-size:21px;font-weight:500;margin:18px 0 8px}article p{color:#bbb8b2;font-size:14px;line-height:1.65;margin:8px 0 12px}details{font-size:12px;color:#aeb4b0;margin:16px 0}summary{cursor:pointer}code{overflow-wrap:anywhere}a.original{font-size:13px}footer{padding:65px 0 10px;color:#999;font-size:13px;line-height:1.7}a:focus-visible,summary:focus-visible{outline:2px solid #e9ce90;outline-offset:5px}
</style></head><body><header><p class="eyebrow">Rainbow Smoke</p><h1>Selected studies</h1><p>A first look through the overnight collection: color fields, branching textures, folded bands, and deliberate constellations of starting points. Each image grows from 24 pixels.</p>'''
    page += f'<nav>{len(cards)} selected images · <a href="index.html">Browse the complete gallery</a></nav></header><main>{"".join(cards)}</main>'
    page += '<footer>Click any image for its full-resolution PNG. The complete gallery includes searchable thumbnails and settings for every completed configuration. <a href="index.html">Open the complete gallery ↗</a></footer></body></html>\n'
    temporary = directory / 'highlights.html.tmp'
    temporary.write_text(page)
    temporary.replace(directory / 'highlights.html')
    return len(cards)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    print(json.dumps({'selected_images': publish(args.directory.resolve())}))


if __name__ == '__main__':
    main()
