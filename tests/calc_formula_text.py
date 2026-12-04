"""Shared live Calc displayed-text oracle and formula-as-text sheet driver."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")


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
