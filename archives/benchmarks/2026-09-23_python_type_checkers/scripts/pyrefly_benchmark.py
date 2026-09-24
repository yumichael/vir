from __future__ import annotations
import json, statistics, subprocess, sys, tempfile, time
from pathlib import Path
import benchmark as b


def command(root,files,output='min-text',baseline=False):
    config='''preset = "all"
python-version = "3.12"
python-platform = "all"
search-path = ["src"]
strict-partial-subtyping = true
treat-all-caps-as-final = true
enabled-ignores = ["pyrefly"]
'''
    (root/'pyrefly.toml').write_text(config)
    cmd=[str(b.TOOLS/'pyrefly'),'check','--config','pyrefly.toml','--python-interpreter-path',str(root/'.typecheck-env/bin/python'),'--output-format',output,'--color','never','--progress-bar','no','--summary','--min-severity','warn']
    if baseline:
        cmd+=['--baseline',str(b.OUT/'pyrefly-baseline.json'),'--error-stale-baseline']
    return cmd+files


def call(root,files,label,output='min-text',baseline=False):
    cmd=command(root,files,output,baseline)
    start=time.perf_counter()
    result=subprocess.run(cmd,cwd=root,env=b.ENV,capture_output=True,text=True,timeout=90)
    elapsed=time.perf_counter()-start
    (b.OUT/f'{label}.stdout').write_text(result.stdout)
    (b.OUT/f'{label}.stderr').write_text(result.stderr)
    record={'seconds':elapsed,'exit':result.returncode,'stdout_bytes':len(result.stdout),'stderr':result.stderr,'command':cmd}
    print(label,{k:v for k,v in record.items() if k!='command'},flush=True)
    return record


def main():
    if len(sys.argv)>1 and sys.argv[1]=='one':
        with tempfile.TemporaryDirectory(prefix='pyrefly-e2e-',dir=b.OUT) as tmp:
            root=Path(tmp)
            files,_=b.prepare(root)
            sys.exit(subprocess.run(command(root,files,baseline='baseline' in sys.argv),cwd=root,env=b.ENV,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode)
    root=b.OUT/'snapshot'
    files=json.loads((b.OUT/'files.json').read_text())
    call(root,files,'pyrefly-smoke')
    manifest=json.loads((b.OUT/'probe_manifest.json').read_text())
    call(root,list(manifest),'probes-pyrefly','json')
    runs=[]
    for i in range(7):
        with tempfile.TemporaryDirectory(prefix='pyrefly-fresh-',dir=b.OUT) as tmp:
            dest=Path(tmp)
            files,prep=b.prepare(dest)
            record=call(dest,files,f'pyrefly-timing-{i}')
            record.update(preparation_seconds=prep,total_seconds=prep+record['seconds'])
            runs.append(record)
    (b.OUT/'pyrefly-timings.json').write_text(json.dumps(runs,indent=2))
    e2e=[]
    for i in range(5):
        start=time.perf_counter()
        result=subprocess.run(['uv','run','--no-sync','python',__file__,'one'],cwd=b.ROOT,env={**b.ENV,'UV_NO_CACHE':'1'},capture_output=True,text=True,timeout=90)
        record={'seconds':time.perf_counter()-start,'exit':result.returncode,'stderr':result.stderr}
        e2e.append(record)
        print('e2e',record,flush=True)
    (b.OUT/'pyrefly-e2e.json').write_text(json.dumps(e2e,indent=2))
    print('medians',statistics.median(r['seconds'] for r in runs),statistics.median(r['seconds'] for r in e2e))

if __name__=='__main__': main()
