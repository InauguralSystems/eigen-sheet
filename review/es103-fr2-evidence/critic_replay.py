import hashlib, json, pathlib, sys
sys.path.insert(0, '/home/jon/src/wt/es103/tests')
import format_code_support_sample as fs
import format_code_one_sided as sweep
from format_code_verdict import verdict
root = pathlib.Path('/home/jon/src/wt/es103')
codes = json.loads((root / 'review/es103-formatter-critic-evidence/own800.json').read_text())
digest = hashlib.sha256(json.dumps(codes, ensure_ascii=False).encode()).hexdigest()
assert len(codes) == len(set(codes)) == 782
assert digest.startswith('0a20bbc9d1876886'), digest
assert not set(codes) & fs.tsv_codes()
support = [c for c in codes if verdict(c) == 'SUPPORT']
refused = [c for c in codes if verdict(c) != 'SUPPORT']
print('critic seeds=777001,777002 exact-codes=%d sha=%s SUPPORT=%d REFUSE=%d' % (len(codes),digest,len(support),len(refused)), flush=True)
print('refused=' + json.dumps(refused,ensure_ascii=False),flush=True)
status = sweep.check(codes, str(root / 'sheet.eigs'))
display = fs.check(support, str(root / 'sheet.eigs'), '/tmp/es103-fr2/critic-replay.jsonl')
print('critic exact replay: examined=%d support=%d refused=%d violations=%d differ=%d' % (len(codes),len(support),len(refused),status,display))
raise SystemExit(bool(status or display))
