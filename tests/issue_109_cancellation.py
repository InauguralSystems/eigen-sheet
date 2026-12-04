#!/usr/bin/env python3
"""#109 round 2: Calc DISPLAYED text for cancellation and nearby nonzero sums.

All operands enter both readers as formula strings, including fixture cells.
--baseline optionally compares main's sheet.eigs; --source selects the candidate.
No expected numeric answer is calculated here: Decimal only constructs inputs.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from issue_109_tiny_general import ROOT, EIGS

SEED = 1171092


def population():
    cells = {"A1": "=0.1", "A2": "=0.2", "A3": "=0.3"}
    cases = []

    def add(family, formula):
        cases.append(dict(family=family, formula=formula,
                          cell="E%d" % (len(cases) + 10)))

    for formula in ["=0.1+0.2-0.3", "=1-0.9-0.1", "=1.15*100-115",
                    "=SUM(0.1,0.2,-0.3)", "=A1+A2-A3", "=SUM(A1:A2)-A3",
                    "=A3-A1-A2", "=1/(((1/3)*7)-(7/3))",
                    "=1/((0.1+0.2)-0.3)"]:
        add("review-example", formula)
    # Preserve the independent blind review's entire population, not just
    # the failing rows. Its exact formulas are a checked-in input fixture.
    reviewer = (ROOT / "tests/issue_109_cancellation_reviewer.txt").read_text().splitlines()
    assert len(reviewer) == 302 and len(set(reviewer)) == 302
    for formula in reviewer:
        add("review-seed", formula)

    rng = random.Random(SEED)
    for _ in range(40):
        a, b = [Decimal(rng.randrange(-20000, 20001)) / 100 for _ in range(2)]
        m = Decimal(rng.randrange(-10, 11))
        for kind in ("add", "subtract", "multiply", "sum", "sum-subtract",
                     "cell-add", "cell-subtract", "cell-multiply",
                     "range-subtract", "range-sum"):
            c = a - b if kind in ("subtract", "cell-subtract") else a + b
            if "multiply" in kind:
                c = a * m
            row = len(cases) + 10
            aa, bb, cc, mm = [format(v, ".2f") for v in (a, b, c, m)]
            for col, value in zip("ABCD", (aa, bb, cc, mm)):
                cells[col + str(row)] = "=" + value
            formula = {
                "add": "=%s+(%s)-(%s)" % (aa, bb, cc),
                "subtract": "=%s-(%s)-(%s)" % (aa, bb, cc),
                "multiply": "=%s*(%s)-(%s)" % (aa, mm, cc),
                "sum": "=SUM(%s,%s,-(%s))" % (aa, bb, cc),
                "sum-subtract": "=SUM(%s,%s)-(%s)" % (aa, bb, cc),
                "cell-add": "=A{r}+B{r}-C{r}",
                "cell-subtract": "=A{r}-B{r}-C{r}",
                "cell-multiply": "=A{r}*D{r}-C{r}",
                "range-subtract": "=SUM(A{r}:B{r})-C{r}",
                "range-sum": "=SUM(A{r}:B{r},-C{r})",
            }[kind].format(r=row)
            add("money-" + kind, formula)

    # Opposite signs need not imply cancellation. These also witness deferred
    # Neumaier compensation, argument order, zeros and the integer exception.
    for formula in ["=1E-15+0", "=1E-15-0", "=-1E-15", "=1E-15*1", "=1E-15/1",
                    "=1-0.99999999999999", "=1+(-0.99999999999999)",
                    "=9007199254740991-9007199254740990",
                    "=SUM(1E-15,0)", "=SUM(0,1E-15,0)",
                    "=SUM(1,-1,1E-15)", "=SUM(1E-15,-1,1)",
                    "=SUM(1E16,1,-1E16)", "=SUM(-1E16,1,1E16)",
                    "=SUM(0.1,0.2,-0.3,0)", "=-SUM(0.1,0.2,-0.3)",
                    "=SUM(0.1,-0.3,0.2)", "=SUM(-0.3,0.1,0.2)"]:
        add("nonzero-and-order-control", formula)
    # Independent critic's rectangular-range witnesses. These distinguish
    # column accumulation and compensated merges from row-major flattening.
    cells.update({"A4": "=1", "B4": "=1E-15", "A5": "=-1", "B5": "=0",
                  "A6": "=1", "B6": "=-1", "A7": "=1E-15", "B7": "=0",
                  "A8": "=0.1", "B8": "=-0.1", "A9": "=1E-15", "B9": "=0"})
    for formula in ["=SUM(A4:B5)", "=1/SUM(A4:B5)", "=SUM(A6:B7)",
                    "=1/SUM(A6:B7)", "=SUM(A8:B9)", "=SUM(A6:A7,B6:B7)",
                    "=SUM(A6:B6,A7:B7)", "=SUM(A8:A9,B8:B9)"]:
        add("rectangular-range-control", formula)
    for formula in ["=1/1E-15", "=SUM(A4:B5)=1E-15",
                    '=TEXT(1/SUM(A4:B5),"0")', '=TEXT(1/1E-15,"0")']:
        add("large-general-control", formula)
    counts = Counter(c["family"] for c in cases)
    assert sum(v for k, v in counts.items() if k.startswith("money-")) == 400
    assert len(cases) == 741
    return cells, cases


def calc_text(cells, cases):
    import openpyxl
    office = shutil.which("soffice") or shutil.which("libreoffice")
    assert office, "Calc is required"
    version = subprocess.check_output([office, "--version"], text=True).strip()
    assert version.startswith("LibreOffice 24.2.7.2 "), version
    with tempfile.TemporaryDirectory(prefix="sheet-cancel-calc-") as tmp:
        base = Path(tmp)
        wb = openpyxl.Workbook()
        for addr, formula in cells.items():
            wb.active[addr] = formula
        for case in cases:
            wb.active[case["cell"]] = case["formula"]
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
        assert len(rows) == len(cases) + 9 and all(len(row) == 5 for row in rows)
        return version, [rows[int(case["cell"][1:]) - 1][4] for case in cases]


def sheet_text(cells, cases, source):
    with tempfile.TemporaryDirectory(prefix="sheet-cancel-eigs-") as tmp:
        base = Path(tmp)
        module = base / "eigs_modules/sheet"
        module.mkdir(parents=True)
        (module / "sheet.eigs").write_text(source)
        for name in ("pdf.eigs", "eigs.json"):
            shutil.copy(ROOT / name, module / name)
        lines = ["import sheet", "s is sheet.new_sheet of null"]
        for addr, formula in list(cells.items()) + [(c["cell"], c["formula"]) for c in cases]:
            lines.append("sheet.set_cell of [s, %s, %s]" % (json.dumps(addr), json.dumps(formula)))
        lines.append("sheet.recalc of s")
        for case in cases:
            lines.append("print of (sheet.display of [s, %s])" % json.dumps(case["cell"]))
        app = base / "app.eigs"
        app.write_text("\n".join(lines) + "\n")
        r = subprocess.run([EIGS, str(app)], cwd=tmp, capture_output=True,
                           text=True, timeout=180)
        assert r.returncode == 0, r.stdout + r.stderr
        result = r.stdout.splitlines()
        assert len(result) == len(cases) > 0, r.stdout
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "sheet.eigs")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    cells, cases = population()
    candidate = args.source.read_text()
    baseline = args.baseline.read_text() if args.baseline else None
    version, want = calc_text(cells, cases)
    main_values = sheet_text(cells, cases, baseline) if baseline is not None else [None] * len(cases)
    got = sheet_text(cells, cases, candidate)
    records = [dict(case, calc=c, main=m, candidate=h)
               for case, c, m, h in zip(cases, want, main_values, got)]
    assert len(records) == len(cases) > 0
    head_bad = [r for r in records if r["candidate"] != r["calc"]]
    main_bad = [r for r in records if r["main"] is not None and r["main"] != r["calc"]]
    # The requested bar permits named residuals. General's pre-existing
    # four-place scale/unscale path misdisplays the reciprocal of 1E-15.
    # Pin its exact two witnesses; live TEXT and numeric-equality controls
    # above must still agree with Calc. No arithmetic residue is exempted.
    residual_formulas = {"=1/1E-15", "=1/SUM(A4:B5)"}
    for row in head_bad:
        if (row["formula"] in residual_formulas
                and row["calc"] == "1000000000000000"
                and row["candidate"] == "999999999999999.8"):
            row["cause"] = "existing General four-decimal scale/unscale rounding at 1E15"
    for family in sorted(set(r["family"] for r in records)):
        rows = [r for r in records if r["family"] == family]
        print("%s: examined=%d main-differ=%s head-differ=%d" % (
            family, len(rows), sum(r["main"] != r["calc"] for r in rows) if baseline is not None else "not-measured",
            sum(r["candidate"] != r["calc"] for r in rows)))
    for row in head_bad:
        print("DIFF " + json.dumps(row, sort_keys=True))
    failed = any("cause" not in row for row in head_bad)
    # This residual is pinned in both directions; disappearing or changing
    # it requires remeasurement, not a silently stale exception.
    failed |= {r["formula"] for r in head_bad} != residual_formulas
    if baseline is not None:
        failed |= len(head_bad) > len(main_bad)
    receipt = dict(calc_version=version, seed=SEED,
                   baseline_sha256=hashlib.sha256(baseline.encode()).hexdigest() if baseline is not None else None,
                   candidate_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
                   inputs=cells, rows=records, examined=len(records),
                   main_differ=len(main_bad) if baseline is not None else None,
                   head_differ=len(head_bad), failed=failed)
    if args.record:
        args.record.write_text(json.dumps(receipt, indent=2) + "\n")
    print("issue_109_cancellation: examined=%d money-seeded=400 review-seeded=302 "
          "main-differ=%s head-differ=%d failed=%d" % (
              len(records), len(main_bad) if baseline is not None else "not-measured", len(head_bad), failed))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
