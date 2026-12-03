"""Read-only approximate driver position, never a gate verdict."""
import bisect,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
scratch=Path('/tmp/es103-fr3')
state=json.loads((scratch/'acceptance-state.json').read_text())
if 'critic-one-sided' in state or 'sweep' not in state:
    print('not in a one-sided sweep');sys.exit()
seed=61290377 if 'one-sided' in state else 10320261202
cache=scratch/('progress-codes-%d.json'%seed)
if not cache.exists() or cache.stat().st_mtime < Path('/home/jon/src/wt/es103/tests/format_code_one_sided.py').stat().st_mtime:
    sys.path.insert(0,'/home/jon/src/wt/es103/tests')
    from format_code_one_sided import sample_codes
    cache.write_text(json.dumps(sample_codes(seed)))
codes=json.loads(cache.read_text())
apps=[p/'app.eigs' for p in scratch.glob('eigen-sheet-format-*') if (p/'app.eigs').exists()]
if not apps:
    print('no active Eigen batch');sys.exit()
app=max(apps,key=lambda p:p.stat().st_mtime)
text=app.read_text()
first=next(l for l in text.splitlines() if l.startswith('sheet.set_cell of [s, "A1", '))
first_value=json.loads(first.split(', ',2)[2][:-1],strict=False)
line=next(l for l in text.splitlines() if l.startswith('sheet.set_format of '))
code=json.loads(line.split(', ',2)[2][:-1],strict=False)
index=bisect.bisect_left(codes,code)
assert codes[index]==code
approx=200000+index*9 if first_value.startswith('=') else index*10
print('seed=%d current batch near observation %d/380000 (%.1f%%); not a verdict'%(seed,approx,100*approx/380000))
