"""Independent selection and raw evidence for the critic's 4/4b rerun."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path('/tmp/es103-4b/critic-tree-final')
OUT = Path('/tmp/es103-4b')
sys.path.insert(0, str(ROOT / 'tests'))
import format_code_calc as calc
import format_code_support_sample as sample
from format_code_text_args import compare
from format_code_verdict import verdict
from diff_vs_format import eigen_values

SEED = 2718281828
started = time.monotonic()
rows = [calc.parse_record(line) for line in Path(calc.TSV).read_text().splitlines()[1:]]
excluded = {row[1] for row in rows}
# Future samples must exclude *all* existing TSV observations, including
# text-function rows. Recall witnesses are measured separately and named.
proposals = sample.sample_codes(SEED, 750, hide=True, generator='candidate')
fresh = [code for code in proposals if code not in excluded][:500]
assert len(fresh) == 500 and len(set(fresh)) == 500
assert not set(fresh) & excluded
recall = sorted(code for code in sample.held_out_codes() if verdict(code) == 'SUPPORT')
codes = fresh + [code for code in recall if code not in fresh]
assert len(codes) <= 1000
assert all(verdict(code) == 'SUPPORT' for code in codes)
digest = hashlib.sha256(json.dumps(codes, ensure_ascii=False).encode()).hexdigest()
(OUT / 'critic-final-support-codes.json').write_text(json.dumps(codes, ensure_ascii=False, indent=2) + '\n')
print('critic SUPPORT seed=%d fresh-codes=%d held-out-codes=%d total-codes=%d sha256=%s' %
      (SEED, len(fresh), len(recall), len(codes), digest), flush=True)
assert calc.version().startswith(calc.LIBREOFFICE + ' ')
cells = [('critic-support', c, v) for c in codes for v in sample.VALUES]
formulas = [('critic-support', c, v) for c in codes for v in calc.FORMULA_VALUES]
all_cells = cells + formulas
answers = calc.calc_answers(all_cells)
assert len(answers) == len(all_cells)
(OUT / 'critic-calc.tsv').write_text(calc.render(all_cells, answers))
with (OUT / 'critic-calc-raw.jsonl').open('w') as stream:
    for (key, code, value), answer in zip(all_cells, answers):
        stream.write(json.dumps(dict(key=key, code=code, value=value, calc=answer), ensure_ascii=False) + '\n')
sheet = str(ROOT / 'sheet.eigs')
actual = eigen_values([(v, c, 'cell-format') for _key, c, v in cells], sheet)
assert len(actual) == len(cells)
differ = 0
for (_key, code, value), expected, got in zip(cells, answers, actual):
    if expected is None or expected.encode('utf-8') != got.encode('utf-8'):
        differ += 1
        print('DIFF critic SUPPORT code=%s value=%s eigen=%s calc=%s' %
              (json.dumps(code, ensure_ascii=False), value, json.dumps(got, ensure_ascii=False),
               json.dumps(expected, ensure_ascii=False)), flush=True)
print('format_code_support_sample: codes=%d cells=%d differ=%d' % (len(codes), len(cells), differ), flush=True)
differ += compare(formulas, answers[len(cells):], sheet)
seconds = time.monotonic() - started
print('critic support examined=%d fresh=%d held-out=%d differ=%d seconds=%.3f' %
      (len(codes), len(fresh), len(recall), differ, seconds), flush=True)
raise SystemExit(bool(differ))
