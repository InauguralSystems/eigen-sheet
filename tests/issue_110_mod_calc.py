#!/usr/bin/env python3
"""#110: MOD approximation and nonzero controls, every answer from local Calc.

Usage: issue_110_mod_calc.py [sheet.eigs] [--record receipts.json]
The issue and brief's mandatory rows also compare displayed text byte for
byte. All numeric comparisons are exact, without the usual tolerance.
The extra boundary probes record ordinary General display separately.
"""
import json
import math
import sys

sys.dont_write_bytecode = True
from calc_formula_text import arguments, calc_text, sheet_text

REQUIRED = ["=MOD(%s)" % args for args in (
    "1E17,0.3", "-1E17,0.3", "1E17,-0.3", "1E16,0.7",
    "123456789012345678,0.1", "10,3", "-7,3", "5.5,2", "7,-3", "-7,-3",
    "0.3,0.1", "1,0.1", "2^53,3", "1E15,7", "-1E-300,1")]
FORMULAS = REQUIRED + ["=MOD(%s)" % args for args in (
    # Near-integer quotients of either sign exercise approxFloor separately
    # from approxSub. Adjacent representable integers below 2^53 must differ.
    "0.999999999999999,1", "-1.000000000000001,1", "10.00000000000001,1",
    "4503599627370495,2", "-4503599627370495,2", "0,3", "-0,-3",
    "1E-300,1", "1E-300,3E-300",
    "1E-300,-1", "2^40+0.015625,1")]

# Calc-displayed answers recorded for the #120 blind-review probes.
# The fractional control uses the exact numeric check below: General still
# rounds it to four decimals in eigen-sheet.
RECORDED = {"=MOD(1E-300,-1)": "#VALUE!",
            "=MOD(2^40+0.015625,1)": "0.015625"}


def main():
    args = arguments()
    want = calc_text(FORMULAS)
    for formula, expected in RECORDED.items():
        assert want[FORMULAS.index(formula)] == expected, (formula, want)
    got = sheet_text(FORMULAS, args.source, numeric=True)
    shown = sheet_text(FORMULAS, args.source)
    records, failed = [], 0
    for formula, calc, sheet, display in zip(FORMULAS, want, got, shown):
        try:
            ok = math.isfinite(float(sheet)) and float(sheet) == float(calc)
        except ValueError:
            ok = sheet == calc
        if formula in REQUIRED:
            ok = ok and display == calc
        failed += not ok
        records.append(dict(formula=formula, calc=calc, sheet=sheet, display=display, ok=ok))
        print("%s: %s -> %s (numeric: %s; Calc shown: %s)" % (
            "PASS" if ok else "FAIL", formula, display, sheet, calc))
    if args.record:
        args.record.write_text(json.dumps(records, indent=2) + "\n")
    print("issue_110_mod_calc: examined=%d failed=%d" % (len(FORMULAS), failed))
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
