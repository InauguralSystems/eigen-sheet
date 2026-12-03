import pathlib, subprocess
root = pathlib.Path('/home/jon/src/wt/es103')
head = (root / 'tests/format_code_calc.tsv').read_bytes().splitlines(keepends=True)
def subsequence(old, new):
    it = iter(new)
    return all(any(row == candidate for candidate in it) for row in old)
for rev, count in [('40bc0c20',2180),('5365f52f',2940),('e41868f',4004),('c25507ec',4419)]:
    old = subprocess.check_output(['git','-C',str(root),'show',rev + ':tests/format_code_calc.tsv']).splitlines(keepends=True)
    assert len(old) - 1 == count
    assert subsequence(old,head), rev
    mutant = head[:]
    index = mutant.index(old[1])
    mutant[index] = mutant[index][:-2] + b'X\n'
    assert not subsequence(old,mutant), rev
    print('old rows %s: rows=%d changed=0 in-order-byte-identical=True one-byte-plant=RED restored=PASS' % (rev,count))
print('original Calc rows: changed=0')
