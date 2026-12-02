#!/usr/bin/env python3
"""Criterion 2: each older TSV is an in-order, byte-identical subsequence of the head TSV."""
import subprocess, sys
repo, head = sys.argv[1], sys.argv[2]
def lines(rev):
    return subprocess.run(["git", "-C", repo, "show", rev + ":tests/format_code_calc.tsv"],
                          capture_output=True, check=True).stdout.split(b"\n")
H = lines(head)
def subseq(old, new):
    it = iter(new)
    return all(any(x == y for y in it) for x in old)
for rev in sys.argv[3:]:
    O = lines(rev)
    print("%s rows=%d prefix=%s subsequence=%s" % (rev, len([l for l in O[1:] if l]), H[:len(O)-1] == O[:-1], subseq(O, H)))
