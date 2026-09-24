"""Compare pinned native baselines and inline suppressions in disposable fixtures."""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tools', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    args = parser.parse_args()
    tools, out, repo = args.tools.resolve(), args.output.resolve(), args.repo.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = {k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','TY_CONFIG_FILE','PYREFLY_CONFIG','MYPYPATH')}
    env.update(NO_COLOR='1', PYTHONDONTWRITEBYTECODE='1')
    records = []
    def run(checker, case, cmd, root, baseline=None):
        before = baseline.read_bytes() if baseline and baseline.exists() else None
        p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=30)
        after = baseline.read_bytes() if baseline and baseline.exists() else None
        record = {'checker': checker, 'case': case, 'exit': p.returncode,
                  'command': cmd, 'stdout': p.stdout.replace(str(out), '<OUTPUT>'),
                  'stderr': p.stderr.replace(str(out), '<OUTPUT>'),
                  'baseline_unchanged': before == after if baseline else None}
        records.append(record)
        print(checker,case,'exit',p.returncode,'unchanged',record['baseline_unchanged'],flush=True)
        return p

    versions={'basedpyright':importlib.metadata.version('basedpyright')}
    for name in ['zuban','ty','pyrefly']:
        versions[name]=subprocess.check_output([str(tools/name),'--version'],text=True).strip()
    (out/'versions.json').write_text(json.dumps(versions,indent=2)+'\n')
    cases={
        'unchanged':'VALUE: int = "bad"\n',
        'shift_lines':'\n\nVALUE: int = "bad"\n',
        'new_different_column':'VALUE: int = "bad"\nLONGER_NAME: int = "new"\n',
        'new_same_column_different_message':'VALUE: int = "bad"\nOTHER: int = "new"\n',
        'new_duplicate':'VALUE: int = "bad"\nOTHER: int = "bad"\n',
        'fixed_old_error':'VALUE: int = 1\n',
        'replace_source_same_shape':'OTHER: int = "new"\n',
    }
    for checker in ['basedpyright','pyrefly-column','pyrefly-concise-description']:
        root=out/checker
        root.mkdir()
        baseline=root/'baseline.json'
        file=root/'example.py'
        file.write_text(cases['unchanged'])
        if checker=='basedpyright':
            (root/'config.json').write_text(json.dumps({'include':['example.py'],'typeCheckingMode':'all','pythonVersion':'3.12','baselineFile':'baseline.json'}))
            common=[sys.executable,'-m','basedpyright','--project','config.json']
            generate=common+['--writebaseline']
            check=common+['--baselinemode=lock']
        else:
            mode=checker.removeprefix('pyrefly-')
            (root/'pyrefly.toml').write_text(f'preset = "all"\npython-version = "3.12"\nbaseline-matching-mode = "{mode}"\n')
            common=[str(tools/'pyrefly'),'check','--config','pyrefly.toml','--baseline','baseline.json','--output-format','min-text','--progress-bar','no','example.py']
            generate=common+['--update-baseline']
            check=common+['--error-stale-baseline']
        run(checker,'generate',generate,root,baseline)
        original=baseline.read_bytes()
        for case,content in cases.items():
            file.write_text(content)
            run(checker,case,check,root,baseline)
        # Native tools will allow newly regenerated suppression debt; the repo guard is separate.
        file.write_text(cases['new_different_column'])
        run(checker,'regenerate_with_new_error',generate,root,baseline)
        run(checker,'accept_expanded_baseline',check,root,baseline)
        baseline.write_bytes(original)
        file.write_text(cases['fixed_old_error'])
        prune=common+(['--baselinemode=auto'] if checker=='basedpyright' else ['--prune-baseline'])
        run(checker,'prune_fixed_error',prune,root,baseline)
        run(checker,'check_after_prune',check,root,baseline)
        baseline.write_text('{broken')
        run(checker,'malformed_baseline_clean_source',check,root,baseline)

    for name,rule in [('zuban','assignment'),('ty','invalid-assignment')]:
        root=out/name
        root.mkdir()
        (root/'example.py').write_text(cases['unchanged'])
        if name=='zuban':
            (root/'config.ini').write_text('[mypy]\n')
            common=[str(tools/name),'check','--config-file','config.ini','--strict','--show-error-codes','example.py']
        else:
            (root/'ty.toml').write_text('[rules]\nall = "error"\n')
            common=[str(tools/name),'check','--config-file','ty.toml','--output-format','concise','example.py']
        help_output=subprocess.check_output([str(tools/name),'check','--help'],text=True)
        (root/'help.txt').write_text(help_output)
        run(name,'unsuppressed_error',common,root)
        run(name,'baseline_cli_flag',common+['--baseline','baseline.json'],root)
        ignore=f'# {name}: ignore[{rule}]'
        inline={
            'inline_existing_error':f'VALUE: int = "bad"  {ignore}\n',
            'inline_new_unsuppressed_error':f'VALUE: int = "bad"  {ignore}\nOTHER: int = "bad"\n',
            'inline_duplicate_with_ignore':f'VALUE: int = "bad"  {ignore}\nOTHER: int = "bad"  {ignore}\n',
            'inline_fixed_old_error':f'VALUE: int = 1  {ignore}\n',
        }
        for case,content in inline.items():
            (root/'example.py').write_text(content)
            run(name,case,common,root)

    spec=importlib.util.spec_from_file_location('gate',repo/'scripts/typecheck.py')
    gate=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    old={
        'files':{'./example.py':[{'code':'reportAssignmentType','range':{'startColumn':13,'endColumn':18,'lineCount':1}}]}}
    def baseline(entries): return json.dumps({'files':{'./example.py':entries}}).encode()
    first=old['files']['./example.py'][0]
    different={'code':'reportAssignmentType','range':{'startColumn':19,'endColumn':24,'lineCount':1}}
    original=baseline([first])
    guards=[]
    for name,content in [('unchanged',original),('remove',baseline([])),('add',baseline([first,different])),('duplicate',baseline([first,first])),('same_count_replace',baseline([different]))]:
        try:
            gate.require_baseline_subset(original,content,'audit-comparison')
            outcome='accepted'
        except ValueError as error:
            outcome='rejected: '+str(error)
        guards.append({'case':name,'result':outcome})
    (out/'results.json').write_text(json.dumps({'versions':versions,'native_and_inline':records,'repo_no_growth_guard':guards},indent=2)+'\n')
    print('guard',guards,flush=True)

if __name__=='__main__': main()
