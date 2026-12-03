import json, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, '/home/jon/src/wt/es103/tests')
os.environ['TMPDIR'] = tempfile.tempdir = '/tmp/es103-fr3'
import format_code_calc as c
import format_code_support_sample as s
from format_code_verdict import verdict
from diff_vs_format import eigen_observations
root = '/home/jon/src/wt/es103'
codes = list(dict.fromkeys(json.load(open(root + '/review/es103-formatter-critic-r2-evidence/family-escquote.json')) + json.load(open(root + '/review/es103-formatter-critic-r2-evidence/family-quoted.json')) + ['"', '"abc', '\\', '0\\', '0"abc', '"\\', '"\\"', '"a\\"0', '\\"\\";0', '\\\\";0', '\\\\;0']))
cells = [('probe', code, v) for code in codes for v in c.VALUE_SETS['num+text'] + list(c.FORMULA_VALUES)]
meta = {}
answers = c.calc_answers(cells, metadata=meta)
open('/tmp/es103-fr3/probe.tsv','w').write(c.render(cells, answers))
obs = eigen_observations([('1234.5', code, 'cell-format') for code in codes], root + '/sheet.eigs')
for code, got in zip(codes, obs):
    print(repr(code), verdict(code), got, 'calc=', repr(answers[cells.index(('probe', code, '1234.5'))]), 'normalized=', repr(meta[code]))
print('probe codes=',len(codes))
