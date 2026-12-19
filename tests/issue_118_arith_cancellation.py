#!/usr/bin/env python3
"""#118: binary +/- and SUM against live Calc DISPLAYED text.

The pinned main outputs are measurements from 96dd3d3, independent of git
history. For optional --baseline reruns, set BASELINE_EIGENSCRIPT to a
substr-capable runtime (phase2-consumers-3). Every committed fixed row must stay fixed. No row matching Calc on
main may differ on the candidate. Every remaining
mismatch is printed and recorded, with its owning issue/reason.
Formula inputs enter both readers as strings. Numeric fixtures without '='
are stored as CONSTANT numbers in Calc; formula fixtures retain their type.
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
from calc_formula_text import ROOT, EIGS

SEED = 1171092
CONSTANT_SEED = 11820261203


def r2_population():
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
    reviewer = (ROOT / "tests/issue_118_cancellation_reviewer.txt").read_text().splitlines()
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
            if formula.startswith("="):
                wb.active[addr] = formula
                assert wb.active[addr].data_type == "f"
            else:
                try:
                    wb.active[addr] = float(formula)
                    assert wb.active[addr].data_type == "n"
                except ValueError:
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
        assert len(rows) >= max(int(case["cell"][1:]) for case in cases)
        return version, [rows[int(case["cell"][1:]) - 1][ord(case["cell"][0]) - ord("A")] for case in cases]


def sheet_text(cells, cases, source, *, historical=False):
    runtime = os.environ.get("BASELINE_EIGENSCRIPT", EIGS) if historical else EIGS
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
        r = subprocess.run([runtime, str(app)], cwd=tmp, capture_output=True,
                           text=True, timeout=180)
        assert r.returncode == 0, r.stdout + r.stderr
        result = r.stdout.splitlines()
        assert len(result) == len(cases) > 0, r.stdout
        return result


def original_populations():
    cells, cases = r2_population()
    batches = [("r2-741", cells, cases)]
    p1 = json.loads((ROOT / "tests/issue_118_review_p1.json").read_text())
    assert len(p1["cases"]) == 71
    batches.append(("p1", p1["cells"], [
        dict(family="review-p1", formula=f, cell="H%d" % (i + 1))
        for i, f in enumerate(p1["cases"])]))
    # Amplify the + cancellation residue so the unchanged formatter cannot
    # hide a reverted approxAdd. The unamplified review rows are also in p1.
    formulas = ["=1/(-0.1-0.2+0.3)", "=1/(-(0.1+0.2)+0.3)",
                "=-1E15-0.3+1E15", "=-1E16-2+1E16"]
    batches.append(("plus-witnesses", {}, [
        dict(family="plus-cancellation", formula=f, cell="E%d" % (i + 10))
        for i, f in enumerate(formulas)]))
    assert sum(len(cases) for _, _, cases in batches) == 816
    return batches


def constant_populations():
    batches = []
    for name, count in (("p2", 56), ("p3", 150)):
        spec = json.loads((ROOT / ("tests/issue_118_review_%s.json" % name)).read_text())
        assert len(spec["formulas"]) == count
        batches.append((name, spec["cells"], [
            dict(family="review-" + name, formula=f, cell="H%d" % (i + 1))
            for i, f in enumerate(spec["formulas"])]))
    rng = random.Random(CONSTANT_SEED)
    cells, cases = {}, []

    def add(family, ref):
        for formula in ("=SUM(%s)", "=SUM(%s)=0", "=1/SUM(%s)"):
            cases.append(dict(family=family, formula=formula % ref,
                              cell="H%d" % (len(cases) + 1)))

    # Every length 1..20, zero/nonzero decimal totals, two samples, and
    # three storage shapes. Decimal constructs inputs, never the oracle.
    row = 1
    for n in range(1, 21):
        for zero in (True, False):
            for sample in range(2):
                cents = [rng.randrange(-20000, 20001) for _ in range(n - 1)]
                cents.append(-sum(cents) + (0 if zero else rng.randrange(1, 101)))
                other = [rng.randrange(-20000, 20001) for _ in range(n)]
                for shape in ("typed", "mixed", "two-column"):
                    for i, value in enumerate(cents):
                        raw = format(Decimal(value) / 100, ".2f")
                        cells["A%d" % (row + i)] = ("=" if shape == "mixed" and i == n // 2 else "") + raw
                        if shape == "two-column":
                            cells["B%d" % (row + i)] = format(Decimal(other[i]) / 100, ".2f")
                    ref = "A%d:%s%d" % (row, "B" if shape == "two-column" else "A", row + n - 1)
                    add("money-%s-%s" % (shape, "zero" if zero else "nonzero"), ref)
                    row += n + 2
    assert len(cases) == 720
    # Runs on both sides of a formula/text/blank boundary, plus slices of a
    # longer numeric storage block (threshold is the slice length).
    for separator in ("=0", '="text"', "text", ""):
        start = row
        values = ["0.1", "0.2", "-0.3"] + ["0"] * 5
        for i, raw in enumerate(values + [separator] + values):
            if raw:
                cells["A%d" % (start + i)] = raw
        add("block-boundary", "A%d:A%d" % (start, start + 16))
        row += 20
    start = row
    for i, raw in enumerate(["0.1", "0.2", "-0.3"] + ["0"] * 17):
        cells["A%d" % (start + i)] = raw
    for n in (7, 8, 9, 15, 16, 17, 20):
        add("clipped-block", "A%d:A%d" % (start, start + n - 1))
    row += 22
    # A split 4+4 run cancels at get(); concatenating it into one SSE2
    # run leaves a residue. This exposes boundaries through reciprocals.
    for separator in ("=0", '="text"', "text", ""):
        values = ["1.93", "-1.08", "-1.90", "-1.04", separator,
                  "-1.05", "-.24", "-1.29", "4.67"]
        for i, raw in enumerate(values):
            if raw:
                cells["A%d" % (row + i)] = raw
        add("split-block-witness", "A%d:A%d" % (row, row + 8))
        row += 12
    assert len(cases) == 765
    batches.append(("constants-seeded", cells, cases))
    batches.append(("order-witnesses", {
        "A1": "=1", "A2": "=-1", "B1": "=1E-15", "B2": "=0",
        "A4": "=1E16", "A5": "=1", "B4": "=-1E16", "B5": "=1"}, [
        dict(family="argument-order", formula="=1/SUM(1,-1,1E-15)", cell="H1"),
        dict(family="merge-order-control", formula="=1/SUM(A1:B2)", cell="H2"),
        dict(family="merge-order", formula="=SUM(A4:B5)", cell="H3"),
        dict(family="merge-order", formula="=1/SUM(A4:B5)", cell="H4")]))
    assert sum(len(cases) for _, _, cases in batches) == 975
    return batches


def populations():
    return original_populations() + constant_populations()


def input_hash(batches):
    return hashlib.sha256(json.dumps(batches, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def difference_reason(row, required=False):
    if required:
        return "#118: required binary +/- or SUM arithmetic fix is absent or reverted"
    formula = row["formula"]
    if formula in ("=1/1E-15", "=1/SUM(A4:B5)", "=1/SUM(A1:B2)"):
        return "existing General four-place scale/unscale rounding at 1E15 (#109)"
    if formula == "=1/AVERAGE(0.1,0.2,-0.3)":
        return "#119: AVERAGE uses ordinary accumulation rather than Calc's KahanSum; reciprocal exposes the residue"
    if formula == "=NPV(0.1,1,-1.1)":
        return "existing automatic currency format: Calc displays $0.00; eigen-sheet retains General 0 (not an arithmetic mismatch)"
    if any(name in formula for name in ("AVERAGE(", "SUMIF(", "SUMIFS(", "AVERAGEIF(", "SUMPRODUCT(", "VAR(", "STDEV(", "VARP(")):
        return "#119: accumulation or function arithmetic remains unported; main and candidate both differ from Calc"
    if formula == "=SUM(0.1,0.2)=0.3":
        return "existing exact comparison of SUM's unsnapped nonzero result; Calc's approximate comparison is outside #118"
    if formula == "=TRUE+0.1-1.1":
        return "existing Boolean-literal expression parsing stops before arithmetic"
    if formula == "=10%+20%-30%":
        return "existing percent-expression parsing/automatic format difference"
    if formula in ("=2E-308-1E-308", "=5E-324+5E-324"):
        return "Calc refuses subnormal formula literals (Err:502); eigen-sheet retains IEEE input (#109)"
    return "#109: unchanged General display (tiny-value zeroing, four-place rounding, or 15-digit/scientific rendering)"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "sheet.eigs")
    parser.add_argument("--baseline", type=Path,
                        help="optionally rerun and verify the pinned main source")
    parser.add_argument("--record", type=Path)
    args = parser.parse_args()
    batches = populations()
    frozen = json.loads((ROOT / "tests/issue_118_main.json").read_text())
    assert frozen["main_commit"] == "96dd3d3abeccb6d3244d57eda3d9830d9b824a2b", frozen["main_commit"]
    assert frozen["inputs_sha256"] == input_hash(original_populations()), "original population differs from measured main"
    constants = json.loads((ROOT / "tests/issue_118_constants_main.json").read_text())
    assert constants["inputs_sha256"] == input_hash(constant_populations()), "constant population differs from measured main"
    assert constants["main_source_sha256"] == frozen["main_source_sha256"]
    frozen["batches"].update(constants["batches"])
    if args.baseline:
        baseline = args.baseline.read_text()
        assert hashlib.sha256(baseline.encode()).hexdigest() == frozen["main_source_sha256"], "wrong main source"
    required = list(csv.DictReader((ROOT / "tests/issue_118_fixed_rows.tsv").open(), delimiter="\t"))
    assert len(required) == 225
    required_keys = {(r["population"], r["formula"]): r["calc_display"] for r in required}
    assert len(required_keys) == len(required), "duplicate required fixed row"
    candidate = args.source.read_text()
    records, versions = [], set()
    for name, cells, cases in batches:
        version, want = calc_text(cells, cases)
        versions.add(version)
        main_values = frozen["batches"][name]
        assert len(main_values) == len(cases) == len(want)
        if args.baseline:
            assert sheet_text(cells, cases, baseline, historical=True) == main_values, "main baseline measurement changed"
        got = sheet_text(cells, cases, candidate)
        records.extend(dict(case, population=name, calc=c, main=m, candidate=h)
                       for case, c, m, h in zip(cases, want, main_values, got))
    assert len(records) == 1791 and len(versions) == 1
    new_bad, changed_unmatched, missing_fixed, fixed, head_bad = [], [], [], [], []
    for row in records:
        key = (row["population"], row["formula"])
        if row["candidate"] != row["calc"]:
            row["reason"] = difference_reason(row, key in required_keys)
            head_bad.append(row)
            if row["main"] == row["calc"]:
                new_bad.append(row)
        if row["candidate"] != row["main"]:
            if row["candidate"] != row["calc"]:
                changed_unmatched.append(row)
            else:
                fixed.append(row)
        if key in required_keys:
            if row["calc"] != required_keys[key] or row["candidate"] != row["calc"]:
                missing_fixed.append(row)
            required_keys.pop(key)
    for key in required_keys:
        missing_fixed.append(dict(population=key[0], formula=key[1], reason="required row not examined"))
    for family in sorted({(r["population"], r["family"]) for r in records}):
        rows = [r for r in records if (r["population"], r["family"]) == family]
        print("%s/%s: examined=%d main-differ=%d head-differ=%d" % (
            *family, len(rows), sum(r["main"] != r["calc"] for r in rows),
            sum(r["candidate"] != r["calc"] for r in rows)))
    for row in fixed:
        print("FIXED " + json.dumps(row, sort_keys=True))
    for row in head_bad:
        print("DIFF " + json.dumps(row, sort_keys=True))
    for row in changed_unmatched:
        print("CHANGED-UNMATCHED " + json.dumps(row, sort_keys=True))
    for row in new_bad + missing_fixed:
        print("FAIL " + json.dumps(row, sort_keys=True))
    failed = bool(new_bad or missing_fixed)
    receipt = dict(calc_version=versions.pop(), seed=SEED, constant_seed=CONSTANT_SEED,
                   baseline_commit=frozen["main_commit"],
                   baseline_sha256=frozen["main_source_sha256"],
                   candidate_sha256=hashlib.sha256(candidate.encode()).hexdigest(),
                   inputs_sha256=input_hash(batches),
                   inputs={name: cells for name, cells, _ in batches}, rows=records,
                   examined=len(records), main_differ=sum(r["main"] != r["calc"] for r in records),
                   head_differ=len(head_bad), new_differences=len(new_bad),
                   changed_unmatched=changed_unmatched, fixed_rows=fixed,
                   required_fixed=len(required), missing_fixed=missing_fixed, failed=failed)
    if args.record:
        args.record.write_text(json.dumps(receipt, indent=2) + "\n")
    print("issue_118_arith_cancellation: examined=%d money-seeded=400 review-seeded=302 p1=71 "
          "review-constants=206 constants-seeded=765 order-controls=4 "
          "main-differ=%d head-differ=%d new-vs-main=%d changed-unmatched=%d fixed=%d required-fixed=%d failed=%d" % (
              len(records), receipt["main_differ"], len(head_bad), len(new_bad), len(changed_unmatched),
              len(fixed), len(required), failed))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
