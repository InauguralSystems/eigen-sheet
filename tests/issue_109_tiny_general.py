#!/usr/bin/env python3
"""#109: tiny General values, measured live by xlsx -> Calc 24.2.7.2 -> CSV.

Usage: issue_109_tiny_general.py [sheet.eigs] [--record receipts.json]
The record contains every input, Calc answer and sheet answer. No expected
display is authored here. Subnormal formula literals are documented differences.
"""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")
FIXED = ["1E-300", "1.5E-20", "-2E-100", "1E-15", "1.23456789E-50",
         "2.2250738585072014E-308", "1E-5", "1E-9", "1E-10",
         "1.234567890123456E-5", "-9.999999999999999E-100"]
SUBNORMAL = ["1E-308", "4.9E-324"]
SEED = 109110


def quote(s):
    return json.dumps(s)


def calc_text(formulas):
    """The existing numeric oracle's route, with explicit 'as shown' CSV."""
    import openpyxl
    office = shutil.which("soffice") or shutil.which("libreoffice")
    assert office, "Calc is required"
    version = subprocess.check_output([office, "--version"], text=True).strip()
    assert version.startswith("LibreOffice 24.2.7.2 "), version
    with tempfile.TemporaryDirectory(prefix="sheet-calc-109-110-") as tmp:
        base = Path(tmp)
        wb = openpyxl.Workbook()
        for row, formula in enumerate(formulas, 1):
            wb.active.cell(row, 1, formula)
        wb.calculation.fullCalcOnLoad = True
        wb.save(base / "cases.xlsx")
        r = subprocess.run([office, "--headless", "--norestore", "--nolockcheck",
                            "-env:UserInstallation=" + (base / "profile").as_uri(),
                            "--convert-to", "csv:Text - txt - csv (StarCalc):"
                            "44,34,76,1,,0,false,true,true", "--outdir", tmp,
                            str(base / "cases.xlsx")], capture_output=True, text=True,
                           timeout=180, env=dict(os.environ, LC_ALL="C.UTF-8"))
        assert r.returncode == 0, r.stdout + r.stderr
        with (base / "cases.csv").open(newline="") as stream:
            rows = list(csv.reader(stream))
        assert len(rows) == len(formulas) > 0, (len(rows), len(formulas))
        return [row[0] for row in rows]


def sheet_text(formulas, source, numeric=False):
    with tempfile.TemporaryDirectory(prefix="sheet-109-110-") as tmp:
        base = Path(tmp)
        module = base / "eigs_modules" / "sheet"
        module.mkdir(parents=True)
        shutil.copy(source, module / "sheet.eigs")
        for name in ("pdf.eigs", "eigs.json"):
            shutil.copy(ROOT / name, module / name)
        lines = ["import sheet", "s is sheet.new_sheet of null"]
        for i, formula in enumerate(formulas, 1):
            lines.append('sheet.set_cell of [s, "A%d", %s]' % (i, quote(formula)))
        lines.append("sheet.recalc of s")
        for i in range(1, len(formulas) + 1):
            shown = 'sheet.display of [s, "A%d"]' % i
            if numeric:
                # Keep error tokens and compare numeric results without display
                # rounding (the tiny General bug must not mask a MOD failure).
                lines += ['if (has_key of [s.err, "A%d"]):' % i,
                          '    print of (%s)' % shown, "else:",
                          '    print of (str of (sheet.get of [s, "A%d"]))' % i]
            else:
                lines.append('print of (%s)' % shown)
        app = base / "app.eigs"
        app.write_text("\n".join(lines) + "\n")
        r = subprocess.run([EIGS, str(app)], cwd=tmp, capture_output=True,
                           text=True, timeout=120)
        assert r.returncode == 0, r.stdout + r.stderr
        result = r.stdout.splitlines()
        assert len(result) == len(formulas) > 0, r.stdout
        return result


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default=str(ROOT / "sheet.eigs"))
    parser.add_argument("--record", type=Path)
    return parser.parse_args()


def seeded():
    rng = random.Random(SEED)
    values = []
    # Every exponent in the requested interval, both signs and 1..15 digits.
    for exponent in range(-308, -4):
        digits = str(rng.randrange(3 if exponent == -308 else 1, 10))
        digits += "".join(str(rng.randrange(10)) for _ in range(rng.randrange(15)))
        value = ("-" if rng.randrange(2) else "") + digits[0]
        if len(digits) > 1:
            value += "." + digits[1:]
        value += "E%d" % exponent
        assert math.isfinite(float(value)) and abs(float(value)) >= sys.float_info.min
        values.append(value)
    assert len(values) == 304
    return values


def main():
    args = arguments()
    values = FIXED + seeded() + SUBNORMAL
    formulas = ["=" + v for v in values]
    want, got = calc_text(formulas), sheet_text(formulas, args.source)
    records, failed = [], 0
    for raw, calc, sheet in zip(values, want, got):
        documented = raw in SUBNORMAL
        if documented:
            # Pin both the oracle refusal and the documented sheet policy.
            ok = calc == "Err:502" and float(sheet) == float(raw)
        else:
            ok = sheet == calc
        failed += not ok
        records.append(dict(formula="=" + raw, calc=calc, sheet=sheet,
                            documented= documented, ok=ok))
        print("%s: =%s -> %s (Calc: %s)%s" % (
            "PASS" if ok else "FAIL", raw, sheet, calc,
            " [documented subnormal difference]" if documented else ""))
    if args.record:
        args.record.write_text(json.dumps(records, indent=2) + "\n")
    print("issue_109_tiny_general: examined=%d seeded=304 documented=2 failed=%d" %
          (len(values), failed))
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
