"""XLOOKUP is scalar here. Calc 24.2 has no XLOOKUP, so pin the examples
from #97 directly. For Excel's multi-cell result see example 2 at
https://support.microsoft.com/en-us/excel/functions/xlookup-function
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("XLOOKUP(1,A1:A3,B1:B2)", "#VALUE!"),
    ("XLOOKUP(2,A1:A3,B1:C3)", "#VALUE!"),
    ("XLOOKUP(3,A1:A3,B1:B2)", "#VALUE!"),
    ("XLOOKUP(1,A1:A2,B1:B3)", "#VALUE!"),
    ("XLOOKUP(9,A1:A3,B1:B2,99)", "#VALUE!"),
    ("XLOOKUP(2,A1:A3,A2:C2)", "#VALUE!"),
    ("XLOOKUP(10,A1:C1,A2:B2)", "#VALUE!"),
    ("XLOOKUP(10,A1:C1,A2:C3)", "#VALUE!"),
    ("XLOOKUP(2,A1:B2,B1:C2)", "#VALUE!"),
    ("XLOOKUP(1,A1:A3,42)", "#VALUE!"),
    ("XLOOKUP(1,1,B1:B3)", "#VALUE!"),
    ("XLOOKUP(2,A1:A3,B1:B3)", "20"),
    ("XLOOKUP(10,A1:C1,A2:C2)", "20"),
    ("XLOOKUP(1,A1,42)", "42"),
    ("XLOOKUP(1,1,B1)", "10"),
    ("XLOOKUP(9,A1:A3,B1:B3,99)", "99"),
    ("XLOOKUP(9,A1:A3,B1:B3)", "#N/A"),
    ("IFERROR(XLOOKUP(2,A1:A3,B1:C3),77)", "77"),
]


def main():
    lines = ["import sheet", "s is sheet.new_sheet of null"]
    for col, values in zip("ABC", ([1, 2, 3], [10, 20, 30], [40, 50, 60])):
        for row, value in enumerate(values, 1):
            lines.append(f'sheet.set_cell of [s, "{col}{row}", "{value}"]')
    for row, (formula, _) in enumerate(CASES, 1):
        lines.append(f'sheet.set_cell of [s, "D{row}", {json.dumps("=" + formula)}]')
    lines.append("sheet.recalc of s")
    for row in range(1, len(CASES) + 1):
        lines.append(f'print of (sheet.display of [s, "D{row}"])')

    with tempfile.TemporaryDirectory() as tmp:
        module = Path(tmp) / "eigs_modules" / "sheet"
        module.mkdir(parents=True)
        for name in ("sheet.eigs", "pdf.eigs", "eigs.json"):
            shutil.copyfile(ROOT / name, module / name)
        app = Path(tmp) / "lookup.eigs"
        app.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result = subprocess.run([os.environ.get("EIGENSCRIPT", "eigenscript"), str(app)],
                                cwd=tmp, stdout=subprocess.PIPE, text=True, check=True, timeout=20)
    actual = result.stdout.splitlines()
    if not CASES or len(actual) != len(CASES):
        raise SystemExit(f"Expected {len(CASES)} results, got {actual!r}")
    failures = [f"={formula} expected {expected}, got {got!r}"
                for (formula, expected), got in zip(CASES, actual) if got != expected]
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"PASS: {len(CASES)} XLOOKUP shape and result checks")


if __name__ == "__main__":
    main()
