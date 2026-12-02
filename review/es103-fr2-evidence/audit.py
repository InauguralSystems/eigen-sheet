import json, pathlib, re, subprocess
import sys
sys.dont_write_bytecode = True
sys.path.insert(0,'/home/jon/src/wt/es103/tests')
from format_code_verdict import verdict
root = pathlib.Path('/home/jon/src/wt/es103')
def git(*args):
    return subprocess.check_output(['git','-C',str(root),*args])
paths = ['review/REPORT-103-formatter-critic.md'] + [str(p.relative_to(root)) for p in sorted((root/'review/es103-formatter-critic-evidence').iterdir())]
assert len(paths) == 12
for path in paths:
    assert (root/path).read_bytes() == git('show','de7d454:'+path), path
print('critic report/evidence: files=12 unchanged=True')
data = json.loads((root/'docs/format-known-differences.json').read_text())
old = json.loads(git('show','c25507ec:docs/format-known-differences.json'))
assert data[:len(old)] == old and len(data) == 422
assert len({r['code'] for r in data}) == 422
assert all(verdict(r['code']) != 'SUPPORT' for r in data)
print('known differences: old=390 appended-critic-dollar=32 total=422')
meta = json.loads((root/'tests/format_code_sections_calc.json').read_text())
oldmeta = json.loads(git('show','c25507ec:tests/format_code_sections_calc.json'))
for k,v in oldmeta['normalized'].items():
    assert meta['normalized'][k] == v
for k,values in oldmeta['body_answers'].items():
    for value,display in values.items():
        assert meta['body_answers'][k][value] == display
print('older Calc metadata and body answers: changed=0')
text = '\n'.join((root/p).read_text() for p in ('README.md','changes/fixed/103-format-code-tokens.md','docs/format-103-change.md'))
for forbidden in ('closed','complete','reads codes the way Calc reads them','refuses what Calc refuses','currency'):
    assert not re.search(r'\b'+re.escape(forbidden)+r'\b',text,re.I), forbidden
assert '10320261203' in text and '10320261204' in text
sheet = (root/'sheet.eigs').read_text()
assert sheet.count('_fc_parse of ') == 1
assert sheet.count('_fc_lex of ') == 1
print('claims: both seeds present forbidden-claims=0 shared-parse-call-sites=1 PASS')
print('criterion 8 audit: PASS')
