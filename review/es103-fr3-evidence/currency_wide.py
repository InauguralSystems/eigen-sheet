import json,os,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
os.environ['TMPDIR']=tempfile.tempdir='/tmp/es103-fr3'
import format_code_calc as c
import diff_vs_format as d
codes=[chr(92)*2+'"e$', chr(92)*2+'"e$"', '[RED]'+chr(92)*2+'"x$', '0;'+chr(92)*2+'"e$']
cells=[('currency-wide',co,v) for co in codes for v in d.VALUES]
answers=c.calc_answers(cells)
actual=d.eigen_values([(v,co,'cell-format') for k,co,v in cells],str(root/'sheet.eigs'))
bad=0
for cell,a,e in zip(cells,actual,answers):
    if a!=e:
        bad+=1;print('DIFF',repr(cell),repr(a),repr(e))
Path('/tmp/es103-fr3/currency-wide.tsv').write_text(c.render(cells,answers))
print('currency-wide codes=%d values=%d examined=%d differ=%d'%(len(codes),len(d.VALUES),len(cells),bad))
raise SystemExit(bool(bad))
