import json, statistics, tempfile
from pathlib import Path
import benchmark as b

# Also enable ty's opt-in strict inference semantics.
original_commands = b.commands
def strict_commands(destination, files):
    commands = original_commands(destination, files)
    commands['ty_all'][2:2] = ['-c', 'analysis.strict-equality-semantics=true', '-c', 'analysis.strict-generic-narrowing=true', '-c', 'analysis.respect-type-ignore-comments=false']
    return commands
b.commands = strict_commands

runs=[]
names=['basedpyright_gate','zuban_strict','ty_all','basedpyright_raw']
for repetition in range(7):
    order=names[repetition%4:]+names[:repetition%4]
    for name in order:
        with tempfile.TemporaryDirectory(prefix='fresh-',dir=b.OUT) as tmp:
            destination=Path(tmp)
            files,prep=b.prepare(destination)
            result=b.run_one(name,destination,files,f'timing-{repetition}-{name}')
            result.update(repetition=repetition,preparation_seconds=prep,total_seconds=prep+result['seconds'])
            runs.append(result)
            print(f'{repetition} {name}: {result["seconds"]:.3f}s checker; {result["total_seconds"]:.3f}s with snapshot; exit {result["exit"]}',flush=True)
    (b.OUT/'timings.json').write_text(json.dumps(runs,indent=2))
summary={name:{'checker_median':statistics.median(r['seconds'] for r in runs if r['name']==name),'total_median':statistics.median(r['total_seconds'] for r in runs if r['name']==name),'checker_min':min(r['seconds'] for r in runs if r['name']==name),'checker_max':max(r['seconds'] for r in runs if r['name']==name)} for name in names}
(b.OUT/'timing_summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
