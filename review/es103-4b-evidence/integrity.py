from pathlib import Path
import json
import subprocess
import sys

root = Path('/home/jon/src/wt/es103')
def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args])

new = (root/'tests/format_code_calc.tsv').read_bytes().splitlines(keepends=True)
for rev, count in [('40bc0c20',2180), ('5365f52f',2940), ('e41868f',4004), ('4087485',4419), ('d7adcbc',4459)]:
    old = git('show', rev+':tests/format_code_calc.tsv').splitlines(keepends=True)
    assert len(old)-1 == count, (rev, len(old)-1)
    it = iter(new)
    assert all(any(line == candidate for candidate in it) for line in old), rev
    print('old Calc rows: %s rows=%d byte-identical-subsequence PASS' % (rev,count))
assert git('show','d7adcbc:tests/format_code_calc.tsv') == b''.join(new[:4460])
assert (root/'docs/format-known-differences.json').read_bytes() == git('show','d7adcbc:docs/format-known-differences.json')
assert (root/'docs/format-known-differences.md').read_bytes() == git('show','d7adcbc:docs/format-known-differences.md')
print('known differences: codes=%d unchanged PASS' % len(json.loads((root/'docs/format-known-differences.json').read_text())))
sys.dont_write_bytecode = True
sys.path.insert(0,str(root/'tests'))
import format_code_support_sample as sample
from format_code_text_args import recorded
data=json.loads((root/'tests/format_code_text_samples.json').read_text())
for entry in data:
    assert entry['codes'] == sample.sample_codes(entry['seed'],750,False,entry['generator'])
print('samples: both original seeds reproduce exact 750-code lists PASS')
rows=recorded()
print('4b population: codes=%d text-arg=%d number-arg=%d PASS' %
      (len({r[1] for r in rows}),sum(r[2].startswith('text-arg:') for r in rows),sum(r[2].startswith('number-arg:') for r in rows)))
print('criterion 2 / 4b integrity: PASS')
