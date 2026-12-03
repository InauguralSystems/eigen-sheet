import json,os,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
os.environ['TMPDIR']=tempfile.tempdir='/tmp/es103-fr3'
from format_code_verdict import verdict
import format_code_support_sample as s
codes=[]
for n in range(1,5):
    for suffix in ('x$','e$','x$0','x$"','e$"','$$'):
        code=chr(92)*n+'"'+suffix
        if verdict(code)=='SUPPORT':codes.append(code)
assert codes
core=list(codes)
codes=[]
for position in range(4):
    codes.extend(';'.join(['0','-0','0'][:position]+[co]) for co in core)
codes.extend(prefix+co for co in core[:4] for prefix in ('[RED]','[$-409]','  '))
codes.extend((chr(92)*2+'"$"', chr(92)*2+'"x'+chr(92)+'$', '"x$"', chr(92)+'$', '"x$'))
codes=list(dict.fromkeys(co for co in codes if verdict(co)=='SUPPORT'))
Path('/tmp/es103-fr3/currency-quote-codes.json').write_text(json.dumps(codes))
print('currency quote probe codes=%d'%len(codes),flush=True)
d=s.check(codes,str(root/'sheet.eigs'),'/tmp/es103-fr3/currency-quote.jsonl')
print('currency quote probe examined=%d differ=%d'%(len(codes),d),flush=True)
if not d:Path('/tmp/es103-fr3/currency-quote-probe.done').write_text('zero\n')
raise SystemExit(bool(d))
