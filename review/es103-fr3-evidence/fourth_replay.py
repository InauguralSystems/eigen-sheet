import json, os, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
os.environ['TMPDIR']=tempfile.tempdir='/tmp/es103-fr3'
import format_code_calc as c
from format_code_text_args import compare
from diff_vs_format import eigen_values
lines=Path('/tmp/es103-fr3/structural.jsonl.tsv').read_text().splitlines()[1:]
rows=[c.parse_record(l) for l in lines]
cells=[r[:3] for r in rows if not c.formula_value(r[2])]
expected=[json.loads(r[3]) for r in rows if not c.formula_value(r[2])]
actual=eigen_values([(v,co,'cell-format') for k,co,v in cells],str(root/'sheet.eigs'))
bad=[(cell,a,e) for cell,a,e in zip(cells,actual,expected) if a!=e]
print('fourth replay cells=%d differ=%d'%(len(cells),len(bad)))
for row in bad: print(row)
formulas=[r for r in rows if c.formula_value(r[2])]
d=compare([r[:3] for r in formulas],[json.loads(r[3]) for r in formulas],str(root/'sheet.eigs'))
assert not bad and not d
