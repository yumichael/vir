"""Wait for the gallery supervisor to finish, then verify its saved deliverables."""

import argparse
import fcntl
import json
import os
import subprocess
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import psutil
from curate_gallery import publish
from run_gallery import atomic_json, catalog


class CatalogLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.articles = 0
        self.images = 0
        self.scripts = []
        self.in_script = False

    def handle_starttag(self, tag, attrs):
        self.articles += tag == 'article'
        self.images += tag == 'img'
        self.in_script = self.in_script or tag == 'script'
        self.links.extend(value for key, value in attrs if key in ('href', 'src'))

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_script = False

    def handle_data(self, data):
        if self.in_script:
            self.scripts.append(data)


def check_catalog(directory, filename, node):
    parsed = CatalogLinks()
    parsed.feed((directory / filename).read_text())
    missing = [
        value
        for value in parsed.links
        if not urlsplit(value).scheme and not (directory / unquote(urlsplit(value).path)).is_file()
    ]
    if missing:
        raise ValueError(f'{filename}: missing local links: {missing}')
    if parsed.scripts:
        source = directory / '_run' / f'{Path(filename).stem}_inline.js'
        source.write_text('\n'.join(parsed.scripts))
        subprocess.run([str(node), '--check', str(source)], check=True, capture_output=True, text=True, timeout=30)
    return {
        'file': filename,
        'cards': parsed.articles,
        'images': parsed.images,
        'links_checked': len(parsed.links),
        'missing': missing,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--supervisor-pid', type=int, required=True)
    parser.add_argument('--node', type=Path, required=True)
    args = parser.parse_args()
    directory = args.directory.resolve()
    run = directory / '_run'
    status_path = run / 'finalization.json'
    status = {'pid': os.getpid(), 'supervisor_pid': args.supervisor_pid, 'started_at': datetime.now(UTC).isoformat()}

    def report(state, **values):
        status.update(state=state, updated_at=datetime.now(UTC).isoformat(), **values)
        atomic_json(status_path, status)
        print(json.dumps(status), flush=True)

    with (run / 'finalize.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        awake = None
        try:
            supervisor = psutil.Process(args.supervisor_pid)
            command = supervisor.cmdline()
            if str(directory) not in command or not any(str(arg).endswith('/run_gallery.py') for arg in command):
                raise ValueError('The supplied process is not this gallery supervisor.')
            awake = subprocess.Popen(['/usr/bin/caffeinate', '-dims', '-w', str(os.getpid())])
            report('waiting_for_renderer')
            while True:
                try:
                    if not supervisor.is_running() or supervisor.status() == psutil.STATUS_ZOMBIE:
                        break
                except psutil.NoSuchProcess:
                    break
                time.sleep(5)
            renderer = json.loads((run / 'status.json').read_text())
            if renderer['state'] not in ('queue_complete', 'deadline'):
                raise RuntimeError(f'Unexpected supervisor exit: {renderer["state"]}')
            report('verifying', renderer_state=renderer['state'])

            # Import the decoder only after growth has stopped.
            from audit_gallery import audit

            result = audit(directory)
            atomic_json(directory / 'audit.json', result)
            if not result['ready_for_final_review']:
                raise RuntimeError('The final image audit did not establish readiness; inspect audit.json.')
            catalog(directory)
            selected = publish(directory)
            links = [check_catalog(directory, name, args.node) for name in ('index.html', 'highlights.html')]
            for checked, expected in zip(links, (result['unique_images'], selected), strict=True):
                if checked['cards'] != expected or checked['images'] != expected:
                    raise RuntimeError(f'{checked["file"]}: catalog and image counts disagree.')
            report(
                'verified_for_review',
                unique_images=result['unique_images'],
                completed_configurations=result['completed_configurations'],
                selected_images=selected,
                catalog_checks=links,
                audit='audit.json',
                finished_at=datetime.now(UTC).isoformat(),
            )
        except Exception as error:
            report('failed', error=f'{type(error).__name__}: {error}')
            raise
        finally:
            if awake is not None:
                awake.terminate()
                awake.wait()


if __name__ == '__main__':
    main()
