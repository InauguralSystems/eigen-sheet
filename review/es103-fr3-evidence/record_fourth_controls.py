import json,sys
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
import format_code_calc as c
from format_code_verdict import verdict
rows=[json.loads(l) for l in Path('/tmp/es103-fr3/fourth-validation.jsonl').read_text().splitlines()]
codes=list(dict.fromkeys(r['code'] for r in rows))
measured={c.parse_record(l)[1] for l in Path(c.TSV).read_text().splitlines()[1:]}
p=root/'tests/format_code_sampled.json'
old=json.loads(p.read_text())
added=[co for co in codes if co not in measured and co not in old]
assert all(verdict(co)=='SUPPORT' for co in added)
p.write_text(json.dumps(old+added,ensure_ascii=False,indent=2)+'\n')
print('fourth controls appended=%d old=%d'%(len(added),len(old)))
