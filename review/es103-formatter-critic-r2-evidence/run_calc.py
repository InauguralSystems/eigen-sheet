#!/usr/bin/env python3
"""Critic r2: run a JSON list of SUPPORT codes through the builder's live-Calc
check (cells num+text, plus 4b text-arg and number-arg TEXT formulas, literal
and cell). Usage: run_calc.py TREE CODES.json SAVE [--allow-tsv]"""
import hashlib, json, os, sys, tempfile, time
tree, path, save = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, os.path.join(tree, "tests"))
sys.dont_write_bytecode = True
os.environ["TMPDIR"] = tempfile.tempdir = "/tmp/es103-fc2/tmp"
import format_code_calc as calc
import format_code_support_sample as s
from format_code_verdict import verdict
codes = json.load(open(path, encoding="utf-8"))
assert codes and all(verdict(c) == "SUPPORT" for c in codes)
if "--allow-tsv" not in sys.argv:
    assert not set(codes) & s.tsv_codes(), "a code is already in the TSV"
print("own-codes=%d sha=%s" % (len(codes), hashlib.sha256(json.dumps(codes, ensure_ascii=False).encode()).hexdigest()[:16]), flush=True)
t = time.monotonic()
d = s.check(codes, os.path.join(tree, "sheet.eigs"), save)
print("examined=%d differ=%d seconds=%.1f" % (len(codes), d, time.monotonic() - t))
