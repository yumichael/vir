from pathlib import Path
import hashlib,json,statistics,subprocess,time
import benchmark as b
import pyrefly_benchmark as p
root=b.OUT/'snapshot'
files=json.loads((b.OUT/'files.json').read_text())
cmd=p.command(root,files)
cmd[2:2]=['--baseline',str(b.OUT/'pyrefly-baseline.json'),'--update-baseline']
r=subprocess.run(cmd,cwd=root,env=b.ENV,capture_output=True,text=True,timeout=90)
print('generate',r.returncode,r.stderr,flush=True)
(b.OUT/'pyrefly-baseline-generate.stdout').write_text(r.stdout)
(b.OUT/'pyrefly-baseline-generate.stderr').write_text(r.stderr)
records=[]
for i in range(5):
    start=time.perf_counter()
    r=subprocess.run(['uv','run','--no-sync','python',str(Path(__file__).with_name('pyrefly_benchmark.py')),'one','baseline'],cwd=b.ROOT,env={**b.ENV,'UV_NO_CACHE':'1'},capture_output=True,text=True,timeout=90)
    record={'seconds':time.perf_counter()-start,'exit':r.returncode,'stderr':r.stderr}
    records.append(record)
    print(record,flush=True)
(b.OUT/'pyrefly-baseline-e2e.json').write_text(json.dumps(records,indent=2))
# Test baseline behavior independently on a one-file fixture.
work=b.OUT/'baseline-probe'
work.mkdir(exist_ok=True)
(work/'pyrefly.toml').write_text('preset = "all"\npython-version = "3.12"\n')
source=work/'example.py'
source.write_text('VALUE: int = "bad"\n')
base=[str(b.TOOLS/'pyrefly'),'check','--config','pyrefly.toml','--baseline','baseline.json','--output-format','min-text','--progress-bar','no','example.py']
steps=[]
def run(label,args):
    r=subprocess.run(args,cwd=work,env=b.ENV,capture_output=True,text=True,timeout=90)
    steps.append({'label':label,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
run('generate',base+['--update-baseline'])
before=(work/'baseline.json').read_bytes()
run('unchanged',base+['--error-stale-baseline'])
source.write_text('VALUE: int = "bad"\nOTHER: int = "new"\n')
run('new error',base+['--error-stale-baseline'])
source.write_text('VALUE: int = 1\n')
run('stale baseline',base+['--error-stale-baseline'])
print('baseline unchanged',before==(work/'baseline.json').read_bytes())
print(steps)
(b.OUT/'pyrefly-baseline-probes.json').write_text(json.dumps({'baseline_unchanged':before==(work/'baseline.json').read_bytes(),'steps':steps},indent=2))
