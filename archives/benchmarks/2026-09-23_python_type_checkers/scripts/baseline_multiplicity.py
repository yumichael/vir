from pathlib import Path
import json,subprocess
import benchmark as b
work=b.OUT/'baseline-multiplicity'
work.mkdir(exist_ok=True)
source=work/'example.py'
records=[]
for mode in ['column','concise-description']:
    (work/'pyrefly.toml').write_text(f'preset = "all"\npython-version = "3.12"\nbaseline-matching-mode = "{mode}"\n')
    base=[str(b.TOOLS/'pyrefly'),'check','--config','pyrefly.toml','--baseline',f'{mode}.json','--output-format','min-text','--progress-bar','no','example.py']
    source.write_text('VALUE: int = "bad"\n')
    r=subprocess.run(base+['--update-baseline'],cwd=work,env=b.ENV,capture_output=True,text=True)
    for label,content in [('unchanged','VALUE: int = "bad"\n'),('same_column_different_message','VALUE: int = "bad"\nOTHER: int = "new"\n'),('same_column_same_message','VALUE: int = "bad"\nOTHER: int = "bad"\n'),('different_column','VALUE: int = "bad"\nLONGER_NAME: int = "new"\n')]:
        source.write_text(content)
        r=subprocess.run(base+['--error-stale-baseline'],cwd=work,env=b.ENV,capture_output=True,text=True)
        records.append({'checker':'pyrefly','mode':mode,'case':label,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
source.write_text('VALUE: int = "bad"\n')
(work/'based.json').write_text(json.dumps({'include':['example.py'],'typeCheckingMode':'all','baselineFile':'based-baseline.json','pythonVersion':'3.12'}))
base=[b.sys.executable,'-m','basedpyright','--project','based.json']
r=subprocess.run(base+['--writebaseline'],cwd=work,env=b.ENV,capture_output=True,text=True)
print('based gen',r.returncode,r.stdout,r.stderr)
for label,content in [('unchanged','VALUE: int = "bad"\n'),('same_column_different_message','VALUE: int = "bad"\nOTHER: int = "new"\n'),('same_column_same_message','VALUE: int = "bad"\nOTHER: int = "bad"\n')]:
    source.write_text(content)
    r=subprocess.run(base+['--baselinemode=lock'],cwd=work,env=b.ENV,capture_output=True,text=True)
    records.append({'checker':'basedpyright','case':label,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
(b.OUT/'baseline-multiplicity-results.json').write_text(json.dumps(records,indent=2))
for record in records:print(record)
