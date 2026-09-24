from pathlib import Path
import json, statistics, subprocess, sys, tempfile, time
import benchmark as b

def one(name):
    with tempfile.TemporaryDirectory(prefix='e2e-',dir=b.OUT) as tmp:
        root=Path(tmp)
        files,_=b.prepare(root)
        commands=b.commands(root,files)
        commands['ty_all'][2:2]=['-c','analysis.strict-equality-semantics=true','-c','analysis.strict-generic-narrowing=true','-c','analysis.respect-type-ignore-comments=false']
        return subprocess.run(commands[name],cwd=root,env=b.ENV,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE).returncode

def main():
    if len(sys.argv)>1: sys.exit(one(sys.argv[1]))
    runs=[]
    for i in range(5):
        for name in ['basedpyright_gate','zuban_strict','ty_all'][i%3:]+['basedpyright_gate','zuban_strict','ty_all'][:i%3]:
            cmd=['uv','run','--no-sync','python',str(b.ROOT/'scripts/typecheck.py'),'--staged'] if name=='basedpyright_gate' else ['uv','run','--no-sync','python',__file__,name]
            start=time.perf_counter()
            result=subprocess.run(cmd,cwd=b.ROOT,env={**b.ENV,'UV_NO_CACHE':'1'},capture_output=True,text=True,timeout=90)
            run={'name':name,'seconds':time.perf_counter()-start,'exit':result.returncode,'stderr':result.stderr}
            runs.append(run)
            print(run,flush=True)
    (b.OUT/'end_to_end.json').write_text(json.dumps(runs,indent=2))
    print({n:statistics.median(r['seconds'] for r in runs if r['name']==n) for n in ['basedpyright_gate','zuban_strict','ty_all']})
if __name__=='__main__':main()
