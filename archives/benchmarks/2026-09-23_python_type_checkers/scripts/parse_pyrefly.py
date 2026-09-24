import json
import benchmark as b
out=b.OUT
manifest=json.loads((out/'probe_manifest.json').read_text())
raw=json.loads((out/'probes-pyrefly.stdout').read_text())
diags=[{'file':d['path'],'line':d['line'],'rule':d['name'],'message':d['description'],'severity':d['severity']} for d in raw['errors']]
results=json.loads((out/'probe_results.json').read_text())
results['pyrefly_all']={'exit':1,'diagnostics':diags}
(out/'probe_results.json').write_text(json.dumps(results,indent=2))
for path,meta in manifest.items():
    if meta['variant']!='bad':continue
    bad=[d for d in diags if d['file']==path]
    goodpath=path.replace('_bad.py','_good.py')
    good=[d for d in diags if d['file']==goodpath] if goodpath!=path else []
    print(meta['case'],'BAD',[(d['line'],d['rule'],d['message'][:140]) for d in bad],'GOOD',[(d['line'],d['rule']) for d in good])
