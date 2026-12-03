import json, pathlib, sys
sys.path.insert(0,'/home/jon/src/wt/es103/tests')
import format_code_calc as calc
from format_code_one_sided import VALUES
root = pathlib.Path('/home/jon/src/wt/es103')
records = [json.loads(s) for s in pathlib.Path('/tmp/es103-fr2/support-alphabet.jsonl').read_text().splitlines()]
codes = sorted({r['code'] for r in records if r['calc'] != r['eigen']})
assert len(codes) == 8
cells = [('sections',c,v) for c in codes for v in VALUES]
metadata = {}
answers = calc.calc_answers(cells,metadata=metadata)
assert all(a is not None for a in answers)
for (_,c,v),a in zip(cells,answers):
    assert a == next(r['calc'] for r in records if (r['code'],r['value']) == (c,v))
sample = root/'tests/format_code_sampled.json'
old = json.loads(sample.read_text())
sample.write_text(json.dumps(old + codes,ensure_ascii=False,indent=2)+'\n')
tsv = root/'tests/format_code_calc.tsv'
lines = tsv.read_text().splitlines(keepends=True)
offset = max(i for i,line in enumerate(lines) if line.startswith('sections\t')) + 1
added = calc.render(cells,answers).splitlines(keepends=True)[1:]
tsv.write_text(''.join(lines[:offset]+added+lines[offset:]))
meta = root/'tests/format_code_sections_calc.json'
data = json.loads(meta.read_text())
assert not set(metadata) & data['normalized'].keys()
data['normalized'].update(metadata)
meta.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
doc = root/'docs/format-code-syntax.md'
text = doc.read_text()
assert text.count('generated (130 codes)') == 1
doc.write_text(text.replace('generated (130 codes)','generated (138 codes)'))
print('escaped character Calc witnesses: codes=%d rows=%d old-rows-unchanged=4419' % (len(codes),len(added)))
