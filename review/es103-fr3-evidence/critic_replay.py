import hashlib,json,os,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
os.environ['TMPDIR']=tempfile.tempdir='/tmp/es103-fr3'
import format_code_support_sample as s
from format_code_verdict import verdict
from format_code_one_sided import check
path=root/'review/es103-formatter-critic-r2-evidence/alpha600.json'
codes=json.loads(path.read_text())
assert len(codes)==len(set(codes))==600
assert all(verdict(c)=='SUPPORT' for c in codes)
print('critic exact seed=73310977 codes=600 source=alpha600.json sha256='+hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
d=check(codes,str(root/'sheet.eigs'))
d+=s.check(codes,str(root/'sheet.eigs'),'/tmp/es103-fr3/critic-73310977.jsonl')
print('critic exact replay examined=600 differ=%d'%d,flush=True)
raise SystemExit(bool(d))
