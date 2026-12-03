import os
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/jon/src/wt/es103/tests')
import format_code_calc as calc
import format_code_support_sample as sample
import format_code_one_sided as sweep
from format_code_verdict import verdict
sheet='/home/jon/src/wt/es103/sheet.eigs'
hidden=sweep.held_out_codes()
lines=Path(calc.TSV).read_text().splitlines(keepends=True)
path=Path('/tmp/es103-4b/heldout-hidden.tsv')
path.write_text(lines[0]+''.join(l for l in lines[1:] if calc.parse_record(l.rstrip('\n'))[1] not in hidden))
calc.TSV=str(path)
assert not hidden & sample.tsv_codes()
accepted=sorted(c for c in hidden if verdict(c)=='SUPPORT')
codes=sample.sample_codes(sample.SEED,len(accepted),True,'candidate')
assert codes==accepted
bad=sweep.check(sorted(hidden),sheet)
bad+=sample.check(codes,sheet,'/tmp/es103-4b/heldout.jsonl')
print('heldout examined=%d support=%d hidden-TSV=True differ=%d' % (len(hidden),len(accepted),bad))
raise SystemExit(bool(bad))
