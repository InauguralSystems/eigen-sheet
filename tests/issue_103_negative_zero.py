#!/usr/bin/env python3
"""#103 review finding: a zero that MIN, MAX or MOD returns carries the sign
Calc gives it.

Calc's answers below were measured with LibreOffice 24.2.7.2 headless in a
fresh document (formulas set through the API, the cells A1 -0, A2 0, B1 0,
B2 -0 typed), each formula cell carrying the code 0.0E+0. Among equal values
MIN and MAX answer with the last argument's, and within a range with its
first cell's: MIN(-0,0) is 0, MIN(0,-0) is -0, MIN(A1:A2) is -0. MOD gave no
negative zero. The plain rows are controls that must keep their sign.
Calc showed the cell-reference formulas in 0.00E+00 rather than 0.0E+0 (it
gave those cells a scientific format of its own when it computed them); the
sign is what those rows pin.
"""
import os, shutil, subprocess, sys, tempfile

EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = "0.0E+0"
SETUP = [("A1", "-0"), ("A2", "0"), ("B1", "0"), ("B2", "-0")]
CASES = [
    ("=MIN(-0,0)", "0.0E+0"), ("=MIN(0,-0)", "-0.0E+0"), ("=MAX(-0,0)", "0.0E+0"),
    ("=MAX(0,-0)", "-0.0E+0"), ("=MOD(-0,3)", "0.0E+0"), ("=MOD(-0,-3)", "0.0E+0"),
    ("=MOD(0,-3)", "0.0E+0"),
    ("=MIN(A1,A2)", "0.0E+0"), ("=MIN(A2,A1)", "-0.0E+0"), ("=MAX(A1,A2)", "0.0E+0"),
    ("=MAX(A2,A1)", "-0.0E+0"), ("=MIN(A1:A2)", "-0.0E+0"), ("=MAX(A1:A2)", "-0.0E+0"),
    ("=MIN(B1:B2)", "0.0E+0"), ("=MAX(B1:B2)", "0.0E+0"), ("=MIN(A1:B2)", "-0.0E+0"),
    ("=MAX(A1:B2)", "-0.0E+0"),
    ("=-0", "-0.0E+0"), ("-0", "-0.0E+0"), ("=0*-1", "-0.0E+0"), ("=-0+0", "0.0E+0"),
    ("=A1", "-0.0E+0"), ("=B2", "-0.0E+0"),
]


def quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    sheet_src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sheet.eigs")
    with tempfile.TemporaryDirectory(prefix="eigen-sheet-issue-103-") as tmp:
        module = os.path.join(tmp, "eigs_modules", "sheet")
        os.makedirs(module)
        shutil.copy(sheet_src, os.path.join(module, "sheet.eigs"))
        for f in ("pdf.eigs", "eigs.json"):
            shutil.copy(os.path.join(ROOT, f), module)
        lines = ["import sheet", "s is sheet.new_sheet of null"]
        for addr, raw in SETUP:
            lines.append("sheet.set_cell of [s, %s, %s]" % (quote(addr), quote(raw)))
        for row, (cell, _want) in enumerate(CASES, 1):
            lines.append("sheet.set_cell of [s, %s, %s]" % (quote("D%d" % row), quote(cell)))
            lines.append("sheet.set_format of [s, %s, %s]" % (quote("D%d" % row), quote(CODE)))
        lines.append("sheet.recalc of s")
        for row in range(1, len(CASES) + 1):
            lines.append('print of ("<" + (sheet.display of [s, %s]) + ">")' % quote("D%d" % row))
        app = os.path.join(tmp, "issue_103.eigs")
        open(app, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        r = subprocess.run([EIGS, app], cwd=tmp, capture_output=True, text=True, timeout=60)
    got = r.stdout.splitlines()
    failures = 0
    for i, (cell, want) in enumerate(CASES):
        shown = got[i][1:-1] if r.returncode == 0 and i < len(got) else "<no output: rc=%s>" % r.returncode
        ok = shown == want
        failures += not ok
        print("%s: %s with %s -> %s (Calc: %s)" % ("PASS" if ok else "FAIL", cell, CODE, shown, want))
    print("issue_103_negative_zero: examined=%d failed=%d" % (len(CASES), failures))
    sys.exit(1 if failures or len(CASES) == 0 else 0)


if __name__ == "__main__":
    main()
