import json, os, re, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
os.environ['TMPDIR']=tempfile.tempdir='/tmp/es103-fr3'
import format_code_calc as c
import format_code_support_sample as s
from format_code_text_args import population
from format_code_verdict import verdict
rows=c.class_rows(Path(c.DOC).read_text())
want=c.population(rows)+population()
old_lines=Path(c.TSV).read_bytes().splitlines(keepends=True)[1:]
old={c.parse_record(line.decode().rstrip('\n'))[:3]:line for line in old_lines}
it=iter(want)
assert all(any(c.parse_record(x.decode().rstrip('\n'))[:3]==y for y in it) for x in old_lines), 'old row order changed'
missing=[cell for cell in want if cell not in old]
answers=c.calc_answers(missing)
new=dict(zip(missing,c.render(missing,answers).encode().splitlines(keepends=True)[1:]))
Path(c.TSV).write_bytes(b'key\tcode\tvalue\tcalc\n'+b''.join(old[cell] if cell in old else new[cell] for cell in want))
print('Calc new rows=%d old=%d preserved-byte-identical=True'%(len(missing),len(old_lines)),flush=True)
doc=Path(c.DOC)
lines=doc.read_text().splitlines()
for i,line in enumerate(lines):
    for key, label, n in [('sections','generated',len(c.generated('sections'))),('section-edge','crossed',len(c._section_edges()))]:
        if line.startswith('| `'+key+'` |'):
            lines[i]=re.sub(label+r' \(\d+ codes\)',label+' (%d codes)'%n,line)
doc.write_text('\n'.join(lines)+'\n')
codes=c.quote_escape_codes('SUPPORT')
assert s.check(codes,str(root/'sheet.eigs'),'/tmp/es103-fr3/quote-family.jsonl')==0
print('quote-family codes=%d differ=0'%len(codes))
