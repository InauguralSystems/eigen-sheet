import json
from pathlib import Path
root=Path('/home/jon/src/wt/es103')
rows=[json.loads(l) for l in Path('/tmp/es103-fr3/structural.jsonl').read_text().splitlines()]
failed=list(dict.fromkeys(r['code'] for r in rows if r['calc']!=r['eigen']))
assert len(failed)==9, failed
p=root/'tests/format_code_sampled.json'
old=json.loads(p.read_text())
assert not set(failed)&set(old)
p.write_text(json.dumps(old+failed,ensure_ascii=False,indent=2)+'\n')
print('sampled-cases: old=%d appended=%d'%(len(old),len(failed)))
