import hashlib,json,subprocess
from pathlib import Path
root=Path('/home/jon/src/wt/es103')
def git(*args):
    return subprocess.check_output(['git','-C',str(root),*args])
def subseq(old,new):
    it=iter(new)
    return all(any(x==y for y in it) for x in old)
current=(root/'tests/format_code_calc.tsv').read_bytes().splitlines(keepends=True)
for ref in ('40bc0c20','5365f52f','e41868f','c25507ec','ca1ddb0','ba065b2','c840034','cf30120','034088f'):
    old=git('show',ref+':tests/format_code_calc.tsv').splitlines(keepends=True)
    assert subseq(old,current)
    plant=list(current)
    index=plant.index(old[1])
    plant[index]=plant[index].replace(b'\t',b'X',1)
    assert not subseq(old,plant)
    print('old rows %s: rows=%d in-order-byte-identical=True one-byte-plant=RED restored=PASS'%(ref,len(old)-1))
old=json.loads(git('show','ba065b2:tests/format_code_sections_calc.json'))
new=json.loads((root/'tests/format_code_sections_calc.json').read_text())
for key in ('normalized','body_answers'):
    assert all(k in new[key] and v==new[key][k] for k,v in old[key].items())
    print('old Calc '+key+': entries=%d changed=0'%len(old[key]))
files=git('ls-tree','-r','--name-only','1d21583','--','review/REPORT-103-formatter-critic-r2.md','review/es103-formatter-critic-r2-evidence').decode().splitlines()
assert len(files)==47
for file in files:
    assert (root/file).read_bytes()==git('show','1d21583:'+file),file
print('critic report/evidence files=47 changed=0')
print('current TSV rows=%d sha256=%s'%(len(current)-1,hashlib.sha256(b''.join(current)).hexdigest()))
