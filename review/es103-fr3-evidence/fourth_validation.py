import json,os,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
os.environ['TMPDIR']=tempfile.tempdir='/tmp/es103-fr3'
import format_code_calc as c
from diff_vs_format import eigen_observations
from format_code_verdict import verdict
bodies=['#,,,#','0,,0','0,0','#,""#','#$,$#',',0','0,','0.,0','0..0','0%%','0"",0','0,""0','0,,""0', '0,\\00',
        '0.0,0','0..0,0','#-,#','# ,#','0, 0','0,\\ 0','0, ""0','0%,0','0%%,0','#$,,#']
codes=['0;-0;0;'+body for body in bodies]
cells=[('fourth-validation',co,v) for co in codes for v in c.VALUE_SETS['num+text']+list(c.FORMULA_VALUES)]
answers=c.calc_answers(cells)
actual=eigen_observations([('1234.5',co,'cell-format') for co in codes],str(root/'sheet.eigs'))
for co,got in zip(codes,actual):
    a=answers[cells.index(('fourth-validation',co,'1234.5'))]
    print(repr(co),verdict(co),got,'calc=',repr(a))
    assert (verdict(co)=='SUPPORT')==(got[0]=='accepted')
    assert (a is not None)==(verdict(co)=='SUPPORT')
supported=[co for co in codes if verdict(co)=='SUPPORT']
import format_code_support_sample as s
assert s.check(supported,str(root/'sheet.eigs'),'/tmp/es103-fr3/fourth-validation.jsonl')==0
print('fourth-validation codes=%d support=%d violations=0 differ=0'%(len(codes),len(supported)))
