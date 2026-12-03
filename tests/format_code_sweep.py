#!/usr/bin/env python3
"""Every format code finishes: a seeded sweep of short codes drawn from the
format-code alphabet (placeholders, separators, E/e with and without a sign,
quotes, backslash, brackets, sections, date letters and characters outside
the bar), each on numbers of every shape and on a text cell, through
set_format and display.  A code may be formatted or refused (#FMT); a
runtime error is a failure.  Prints `examined=N crashed=K` and exits 1 when
K > 0 or N is not codes x values.

Bought on #103: the tokenized formatter raised an index error for a code
whose exponent had no placeholder before it (`E+0`, `e0`).
Usage: tests/format_code_sweep.py [sheet.eigs]
"""
import os, random, shutil, subprocess, sys, tempfile

EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED, CODES = 7, 6000
ALPHABET = list(r'0#?.,%-E e+$()"\;[]/YMDy md@_*!x1') + [
    "[RED]", '"ab"', "\\e", "E+", "e-", "0.0", "#,##", "YYYY", "MM", "DD", "[COLOR5]", "[$EUR]"]
VALUES = ["1234.5", "-1234.5", "0", "-0", "45000.75", "1E308", "-1E-300", "0.5", "each"]


def quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    sheet_src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sheet.eigs")
    rng = random.Random(SEED)
    codes = set()
    while len(codes) < CODES:
        codes.add("".join(rng.choice(ALPHABET) for _ in range(rng.randrange(1, 9))))
    lines = ["import sheet", "s is sheet.new_sheet of null", "crashed is 0", "examined is 0",
             "codes is []", "vals is [%s]" % ", ".join(quote(v) for v in VALUES)]
    lines += ["append of [codes, %s]" % quote(c) for c in sorted(codes)]
    lines.append("""for c in codes:
    for v in vals:
        examined is examined + 1
        try:
            sheet.set_cell of [s, "A1", v]
            sheet.set_format of [s, "A1", c]
            sheet.recalc of s
            local shown is sheet.display of [s, "A1"]
        catch e:
            crashed is crashed + 1
            print of ("CRASH " + c + " | " + v + " | " + (str of e))
print of ("examined=" + (str of examined) + " crashed=" + (str of crashed))""")
    with tempfile.TemporaryDirectory(prefix="eigen-sheet-format-sweep-") as tmp:
        module = os.path.join(tmp, "eigs_modules", "sheet")
        os.makedirs(module)
        shutil.copy(sheet_src, os.path.join(module, "sheet.eigs"))
        for f in ("pdf.eigs", "eigs.json"):
            shutil.copy(os.path.join(ROOT, f), module)
        app = os.path.join(tmp, "sweep.eigs")
        open(app, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        r = subprocess.run([EIGS, app], cwd=tmp, capture_output=True, text=True, timeout=900)
    out = r.stdout.splitlines()
    for l in out:
        if l.startswith("CRASH"):
            print(l)
    want = "examined=%d crashed=0" % (len(codes) * len(VALUES))
    last = out[-1] if out else "<no output: rc=%s %s>" % (r.returncode, r.stderr[-300:])
    print("format_code_sweep: seed=%d codes=%d values=%d %s" % (SEED, len(codes), len(VALUES), last))
    sys.exit(0 if r.returncode == 0 and last == want else 1)


if __name__ == "__main__":
    main()
