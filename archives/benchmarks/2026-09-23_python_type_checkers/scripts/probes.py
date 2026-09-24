from __future__ import annotations
import json, re, subprocess
from pathlib import Path
import benchmark as b

# Each good/bad pair differs at a deliberately selected check site.
# EXPECT marks a direct diagnostic site; GUARD marks a typing boundary that
# might be rejected even when the checker misses the specific erroneous use.
CASES = {
'python_argument': ('ordinary Python', '''def double(value: int) -> int:
    return value * 2
RESULT = double({value})  # EXPECT
''', '1', '"oops"'),
'python_return': ('ordinary Python', '''def answer() -> int:
    return {value}  # EXPECT
''', '42', '"oops"'),
'python_optional': ('ordinary Python', '''def size(value: str | None) -> int:
    return {value}  # EXPECT
''', 'len(value) if value is not None else 0', 'len(value)'),
'python_inferred_return': ('inference', '''def make_label():  # GUARD
    return "label"
VALUE: {value} = make_label()  # EXPECT
''', 'str', 'int'),
'python_untyped_body': ('inference', '''def calculate():  # GUARD
    return 1 + {value}  # EXPECT
''', '2', '"oops"'),
'python_missing_annotation': ('typing discipline', '''def identity(value{value}) -> int:  # EXPECT
    return value
''', ': int', ''),
'python_explicit_any': ('typing discipline', '''from typing import Any

def identity(value: {value}) -> {value}:  # EXPECT
    return value
''', 'int', 'Any'),
'python_any_expression': ('typing discipline', '''import json

def use_payload(text: str) -> None:
    {value}  # EXPECT
''', '_ = text.upper()', '_ = json.loads(text).nonexistent_method()'),
'python_any_return': ('typing discipline', '''import json

def get_number(text: str) -> int:
    return {value}  # EXPECT
''', 'len(text)', 'json.loads(text)'),
'python_bare_generic': ('typing discipline', '''def size(values: {value}) -> int:  # EXPECT
    return len(values)
''', 'list[int]', 'list'),
'numpy_dtype_argument': ('NumPy', '''import numpy as np
from numpy.typing import NDArray

def total(values: NDArray[np.int64]) -> NDArray[np.int64]:
    return values
VALUES = np.array([1, 2], dtype={value})
TOTAL = total(VALUES)  # EXPECT
''', 'np.int64', 'np.float64'),
'numpy_dtype_return': ('NumPy', '''import numpy as np
from numpy.typing import NDArray

def values() -> NDArray[np.int64]:
    return np.zeros(3, dtype={value})  # EXPECT
''', 'np.int64', 'np.float64'),
'numpy_attribute': ('NumPy', '''import numpy as np
from numpy.typing import NDArray

def extent(values: NDArray[np.float64]) -> int:
    return values.{value}  # EXPECT
''', 'size', 'nonexistent_attribute'),
'numpy_scalar': ('NumPy', '''import numpy as np

def label() -> str:
    return {value}  # EXPECT
''', 'str(np.float64(1.0))', 'np.float64(1.0)'),
'numpy_shape': ('runtime limitation', '''import numpy as np
LEFT = np.zeros((2, 3), dtype=np.float64)
RIGHT = np.zeros({value}, dtype=np.float64)
RESULT = LEFT + RIGHT  # EXPECT
''', '(2, 3)', '(4, 5)'),
'numba_body': ('Numba', '''from numba import njit

@njit  # GUARD
def increment(value: int) -> int:
    return value + {value}  # EXPECT
''', '1', '"oops"'),
'numba_argument': ('Numba', '''from numba import njit

@njit  # GUARD
def increment(value: int) -> int:
    return value + 1
RESULT = increment({value})  # EXPECT
''', '1', '"oops"'),
'numba_factory_argument': ('Numba', '''from numba import njit

@njit(cache=True)  # GUARD
def increment(value: int) -> int:
    return value + 1
RESULT = increment({value})  # EXPECT
''', '1', '"oops"'),
'numba_numpy_argument': ('Numba', '''import numpy as np
from numpy.typing import NDArray
from numba import njit

@njit  # GUARD
def total(values: NDArray[np.int64]) -> NDArray[np.int64]:
    return values
VALUES = np.array([1, 2], dtype={value})
RESULT = total(VALUES)  # EXPECT
''', 'np.int64', 'np.float64'),
'numba_jitclass_argument': ('Numba', '''from numba import int64
from numba.experimental import jitclass

@jitclass([("count", int64)])  # GUARD
class Counter:
    count: int
    def __init__(self, count: int) -> None:
        self.count = count
RESULT = Counter({value})  # EXPECT
''', '1', '"oops"'),
'numba_return_assignment': ('Numba', '''from numba import njit

@njit  # GUARD
def increment(value: int) -> int:
    return value + 1
RESULT: {value} = increment(1)  # EXPECT
''', 'int', 'str'),
'python_invalid_cast': ('typing discipline', '''from typing import cast

def number(value: object) -> int:
    return cast(int, {value})  # EXPECT
''', 'value', '"oops"'),
'python_override': ('ordinary Python', '''class Parent:
    def size(self, value: int) -> int:
        return value

class Child(Parent):
    def size(self, value: {value}) -> int:  # EXPECT
        return 1
''', 'int', 'str'),
'python_uninitialized_attribute': ('typing discipline', '''class Counter:
    count: int
    def __init__(self) -> None:
        {value}  # EXPECT
    def current(self) -> int:
        return self.count
''', 'self.count = 0', 'pass'),
'repo_entry_span': ('repository API', '''from vir.systems.iris.arrays import EntrySpan
SPAN = EntrySpan({value}, 3)  # EXPECT
''', '1', '"oops"'),
'repo_numba_vector': ('repository API', '''from vir.core.vector.vector_2d import add_2d
RESULT = add_2d((1, 2), {value})  # EXPECT
''', '(3, 4)', '42'),
}


def make_probes():
    dest=b.OUT/'snapshot'
    root=dest/'probes'
    root.mkdir(exist_ok=True)
    manifest={}
    for name,(category,template,good,bad) in CASES.items():
        for variant,expression in [('good',good),('bad',bad)]:
            content=template.replace('{value}',expression)
            path=root/f'{name}_{variant}.py'
            path.write_text(content)
            manifest[str(path.relative_to(dest))]={'case':name,'category':category,'variant':variant,'targets':[i for i,line in enumerate(content.splitlines(),1) if '# EXPECT' in line],'guards':[i for i,line in enumerate(content.splitlines(),1) if '# GUARD' in line]}
    # Deliberate import failure checks that environment errors are not hidden.
    content='import definitely_missing_benchmark_dependency\nVALUE = definitely_missing_benchmark_dependency.value\n'
    (root/'missing_import.py').write_text(content)
    manifest['probes/missing_import.py']={'case':'missing_import','category':'environment','variant':'bad','targets':[1],'guards':[]}
    (b.OUT/'probe_manifest.json').write_text(json.dumps(manifest,indent=2))
    config=json.loads((dest/'based_raw.json').read_text())
    config['include']=list(manifest)
    (dest/'based_probes.json').write_text(json.dumps(config))
    return dest,manifest


def run():
    dest,manifest=make_probes()
    commands=b.commands(dest,list(manifest))
    commands.pop('basedpyright_gate')
    commands['basedpyright_raw'][-1]='based_probes.json'
    commands['basedpyright_raw'].append('--outputjson')
    commands['ty_all'][2:2]=['-c','analysis.strict-equality-semantics=true','-c','analysis.strict-generic-narrowing=true','-c','analysis.respect-type-ignore-comments=false']
    results={}
    for name,cmd in commands.items():
        result=subprocess.run(cmd,cwd=dest,env=b.ENV,capture_output=True,text=True,timeout=90)
        (b.OUT/f'probes-{name}.stdout').write_text(result.stdout)
        (b.OUT/f'probes-{name}.stderr').write_text(result.stderr)
        print(name,result.returncode,len(result.stdout),result.stderr,flush=True)
        diags=[]
        if name=='basedpyright_raw':
            for d in json.loads(result.stdout)['generalDiagnostics']:
                diags.append({'file':str(Path(d['file']).relative_to(dest)),'line':d['range']['start']['line']+1,'rule':d.get('rule',d['severity']),'message':d['message'],'severity':d['severity']})
        elif name=='zuban_strict':
            for line in result.stdout.splitlines():
                m=re.match(r'(.+?\.py):(\d+):\d+(?::\d+:\d+)?: (error|note): (.*?)(?:  \[([^]]+)\])?$',line)
                if m:
                    file,lineno,severity,message,rule=m.groups()
                    diags.append({'file':file,'line':int(lineno),'rule':rule,'message':message,'severity':severity})
        else:
            for line in result.stdout.splitlines():
                m=re.match(r'(.+?\.py):(\d+):\d+: (error|warning)\[([^]]+)\] (.*)',line)
                if m:
                    file,lineno,severity,rule,message=m.groups()
                    diags.append({'file':file,'line':int(lineno),'rule':rule,'message':message,'severity':severity})
        results[name]={'exit':result.returncode,'command':cmd,'diagnostics':diags}
    (b.OUT/'probe_results.json').write_text(json.dumps(results,indent=2))
    for path,meta in manifest.items():
        if meta['variant']!='bad': continue
        print(meta['case'],end=': ')
        for checker,result in results.items():
            ds=[d for d in result['diagnostics'] if d['file']==path and d['severity']!='note']
            targets=[d for d in ds if d['line'] in meta['targets']]
            print(checker,{'target':[d['rule'] for d in targets],'elsewhere':len(ds)-len(targets)},end='; ')
        print()

if __name__=='__main__': run()
