#!/usr/bin/env python3
"""#103 review finding (Codex): a literal past the double range (1E309) in a
cell carrying a numeric format hung the application. _cell_number gives an
infinity, display passes it to the formatter, and the scaling helpers
(_prec_exp, _lo_log10) halve it forever. The formatter now shows such a value
as the unformatted cell does: #NUM!.

Each case runs in its own process under a timeout, so a hang fails the case
instead of the whole test. The 1E308 rows are finite controls that must still
format.
"""
import os, shutil, subprocess, sys, tempfile

EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODES = ["0.00", "0.00E+00", "#,##0", "0%", "yyyy-mm-dd"]
CASES = [(v, c, "#NUM!") for v in ("1E309", "-1E309") for c in CODES]
CASES += [("1E308", "0.00E+00", "1.00E+308"), ("-1E308", "0.00E+00", "-1.00E+308")]


def quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    sheet_src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sheet.eigs")
    failures = 0
    with tempfile.TemporaryDirectory(prefix="eigen-sheet-nonfinite-") as tmp:
        module = os.path.join(tmp, "eigs_modules", "sheet")
        os.makedirs(module)
        shutil.copy(sheet_src, os.path.join(module, "sheet.eigs"))
        for f in ("pdf.eigs", "eigs.json"):
            shutil.copy(os.path.join(ROOT, f), module)
        for i, (raw, code, want) in enumerate(CASES):
            app = os.path.join(tmp, "case%d.eigs" % i)
            open(app, "w", encoding="utf-8").write("\n".join([
                "import sheet", "s is sheet.new_sheet of null",
                "sheet.set_cell of [s, \"A1\", %s]" % quote(raw),
                "sheet.set_format of [s, \"A1\", %s]" % quote(code),
                "sheet.recalc of s",
                'print of ("<" + (sheet.display of [s, "A1"]) + ">")']) + "\n")
            try:
                r = subprocess.run([EIGS, app], cwd=tmp, capture_output=True, text=True, timeout=20)
                out = r.stdout.strip().splitlines()
                shown = out[-1][1:-1] if r.returncode == 0 and out else "<rc=%s>" % r.returncode
            except subprocess.TimeoutExpired:
                shown = "<hung>"
            ok = shown == want
            failures += not ok
            print("%s: %s with %s -> %s (want %s)" % ("PASS" if ok else "FAIL", raw, code, shown, want))
    print("issue_103_nonfinite_format: examined=%d failed=%d" % (len(CASES), failures))
    sys.exit(1 if failures or not CASES else 0)


if __name__ == "__main__":
    main()
