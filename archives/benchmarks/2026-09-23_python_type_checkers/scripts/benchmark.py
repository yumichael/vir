from __future__ import annotations
import collections
import hashlib
import importlib.util
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import sysconfig
import tempfile
import time
import tomllib

ROOT = Path(os.environ.get('VIR_BENCHMARK_REPO', Path(__file__).resolve().parents[4]))
OUT = Path(os.environ['VIR_BENCHMARK_OUTPUT']).resolve()
if OUT.is_relative_to(Path(__file__).resolve().parents[1]):
    raise ValueError('Keep rerun output outside the archived benchmark')
OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('gate', ROOT / 'scripts/typecheck.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
ENV = {k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','VIRTUAL_ENV','MYPYPATH','TY_CONFIG_FILE')}
ENV.update(NO_COLOR='1', PYTHONDONTWRITEBYTECODE='1')
TOOLS = Path(os.environ['VIR_BENCHMARK_TOOLS']).resolve()


def prepare(destination):
    start = time.perf_counter()
    files = gate.indexed_files(ROOT)
    gate.check_baseline(ROOT, files.get(gate.BASELINE_PATH), 'HEAD')
    gate.write_snapshot(destination, files)
    gate.isolated_environment(destination, Path(sysconfig.get_path('purelib')))
    env = destination / '.typecheck-env'
    (env/'bin').mkdir()
    (env/'bin/python').symlink_to(Path(sys.executable).resolve())
    (env/'pyvenv.cfg').write_text((Path(sys.prefix)/'pyvenv.cfg').read_text())
    selected = sorted(n for n in files if Path(n).suffix in ('.py','.pyi') and Path(n).parts[0] in ('src','scripts','tests') and not {'_vendor','throwaway'} & set(Path(n).parts))
    config = tomllib.loads(files['pyproject.toml'].decode())['tool']['basedpyright']
    config.update(include=selected,venvPath=str(destination),venv='.typecheck-env')
    (destination/'based.json').write_text(json.dumps(config))
    config['baselineFile'] = '.basedpyright/nonexistent-benchmark-baseline.json'
    (destination/'based_raw.json').write_text(json.dumps(config))
    (destination/'zuban.ini').write_text('[mypy]\n')
    return selected, time.perf_counter()-start


def commands(destination, files):
    base = [sys.executable,'-m','basedpyright','--warnings','--baselinemode=lock','--project']
    zuban = [str(TOOLS/'zuban'),'check','--config-file','zuban.ini','--mode','default','--strict','--disallow-any-explicit','--disallow-any-decorated','--disallow-any-expr','--disallow-any-unimported','--disallow-untyped-globals','--warn-unreachable','--warn-no-return','--strict-bytes','--python-version','3.12','--python-executable',str(destination/'.typecheck-env/bin/python'),'--extra-search-path','src','--show-error-end','--no-pretty']
    ty = [str(TOOLS/'ty'),'check','--python',str(destination/'.typecheck-env'),'--python-version','3.12','--python-platform','all','--extra-search-path','src','--error','all','--output-format','concise','--no-progress','--color','never']
    return {'basedpyright_gate':base+['based.json'], 'basedpyright_raw':base+['based_raw.json'], 'zuban_strict':zuban+files, 'ty_all':ty+files}


def run_one(name, destination, files, logname):
    cmd = commands(destination,files)[name]
    start=time.perf_counter()
    result=subprocess.run(cmd,cwd=destination,env=ENV,capture_output=True,text=True,timeout=90)
    elapsed=time.perf_counter()-start
    (OUT/f'{logname}.stdout').write_text(result.stdout)
    (OUT/f'{logname}.stderr').write_text(result.stderr)
    return {'name':name,'seconds':elapsed,'exit':result.returncode,'stdout_bytes':len(result.stdout),'stderr':result.stderr,'command':cmd}


def main():
    snapshot=OUT/'snapshot'
    snapshot.mkdir()
    files,prep=prepare(snapshot)
    (OUT/'files.json').write_text(json.dumps(files,indent=2))
    metadata={'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'platform':platform.platform(),'python':sys.version,'dependencies':{n:importlib.metadata.version(n) for n in ('numpy','numba','basedpyright')},'sources':len(files),'input_sha256':hashlib.sha256(b''.join(n.encode()+b'\0'+(snapshot/n).read_bytes() for n in files)).hexdigest(),'preparation_seconds':prep}
    (OUT/'metadata.json').write_text(json.dumps(metadata,indent=2))
    print(metadata,flush=True)
    runs=[]
    for name in commands(snapshot,files):
        result=run_one(name,snapshot,files,f'smoke-{name}')
        runs.append(result)
        print({k:v for k,v in result.items() if k!='command'},flush=True)
    (OUT/'smoke.json').write_text(json.dumps(runs,indent=2))

if __name__=='__main__': main()
