import json, os, re, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
os.environ['TMPDIR']=tempfile.tempdir='/tmp/es103-fr3'
import format_code_calc as c
from format_code_text_args import population
rows=c.class_rows(Path(c.DOC).read_text())
want=c.population(rows)+population()
path=Path(c.TSV)
old=path.read_bytes().splitlines(keepends=True)[1:]
old_keys=[c.parse_record(line.decode().rstrip('\n'))[:3] for line in old]
it=iter(want)
assert all(any(x==y for y in it) for x in old_keys), 'old rows would move'
saved=dict(zip(old_keys,old))
missing=[cell for cell in want if cell not in saved]
if missing:
    answers=c.calc_answers(missing)
    saved.update(zip(missing,c.render(missing,answers).encode().splitlines(keepends=True)[1:]))
    path.write_bytes(b'key\tcode\tvalue\tcalc\n'+b''.join(saved[cell] for cell in want))
print('record-missing: old=%d appended=%d preserved-byte-identical=True'%(len(old),len(missing)))
p=Path(c.DOC)
lines=p.read_text().splitlines()
for i,line in enumerate(lines):
    for key,label,n in [('sections','generated',len(c.generated('sections'))),('section-edge','crossed',len(c._section_edges()))]:
        if line.startswith('| `'+key+'` |'):
            lines[i]=re.sub(label+r' \(\d+ codes\)',label+' (%d codes)'%n,line)
p.write_text('\n'.join(lines)+'\n')
