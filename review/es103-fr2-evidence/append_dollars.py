import json, pathlib, sys
sys.dont_write_bytecode = True
root = pathlib.Path('/home/jon/src/wt/es103')
sys.path.insert(0, str(root / 'tests'))
from format_code_verdict import _split, _tokens
records = [json.loads(s) for s in (root / 'review/es103-formatter-critic-evidence/own-support-records.jsonl').read_text().splitlines()]
def family(code):
    for body in _split(code):
        body = body.lstrip(' ')
        if body.startswith('['):
            body = body[body.index(']') + 1:].lstrip(' ')
        tokens = _tokens(body)
        if tokens and any(k == 'dollar' for k, _ in tokens) and not any(k == 'digit' for k, _ in tokens):
            return True
    return False
codes = sorted({r['code'] for r in records if family(r['code'])})
assert len(codes) == 32, len(codes)
path = root / 'docs/format-known-differences.json'
data = json.loads(path.read_text())
assert len(data) == 390
for code in codes:
    assert code not in {x['code'] for x in data}
    data.append(dict(code=code, keys=['critic-dollar'], calc={r['value']: r['calc'] for r in records if r['code'] == code}))
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
print('appended dollar codes=32 total=422')
