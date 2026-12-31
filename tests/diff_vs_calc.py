#!/usr/bin/env python3
"""Differential oracle: eigen-sheet vs a real spreadsheet (LibreOffice Calc).

For the numeric operations every spreadsheet agrees on — arithmetic with
precedence, cell references, SUM over a range — "what right looks like" is not
ours to assert. It's what a real, used spreadsheet computes. So we write the
SAME cells and formulas into an .xlsx (fullCalcOnLoad, so no stale cached
values), convert it to CSV with headless LibreOffice Calc, and float-diff its
computed values against eigen-sheet's recalc. LibreOffice's numbers are the
reference.

Error semantics (#CYCLE, div-by-zero) and cursor/selection behavior differ
across engines, so they are NOT checked here — they live in the model oracle.
This oracle owns the numeric consensus only.

Duplicate case keys are a setup error (exit 2 with both source lines).
Skips (exit 2) when openpyxl or a working LibreOffice *Calc* is unavailable —
e.g. a box with libreoffice-core but not libreoffice-calc. CI installs both
and treats a skip as failure, so the check is never silently dropped there.
"""
import ast
import csv, glob, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path


def check_case_keys():
    """Check the source before Python collapses repeated dictionary keys."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"), filename=__file__)
    seen = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            target = stmt.targets[0]
        elif isinstance(stmt, ast.AnnAssign):
            target = stmt.target
        else:
            continue
        if not isinstance(target, ast.Name):
            continue
        name, table = target.id, stmt.value
        if isinstance(table, ast.Dict):
            keys = table.keys
        elif isinstance(table, ast.List) and all(
                isinstance(row, ast.Tuple) and len(row.elts) == 2 for row in table.elts):
            keys = [row.elts[0] for row in table.elts]
        else:
            continue
        # All *_CELLS additions populate one grid. Tolerances and formula
        # overrides intentionally reuse grid addresses in separate tables.
        group = "CELLS" if name.endswith("_CELLS") else name
        for node in keys:
            key = ast.literal_eval(node)
            if (group, key) in seen:
                first = seen[group, key]
                print(f"{name}: duplicate key {key!r} on lines {first} and {node.lineno}",
                      file=sys.stderr)
                sys.exit(2)
            seen[group, key] = node.lineno


check_case_keys()

EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOFFICE = next((b for b in ("libreoffice", "soffice", "localc") if shutil.which(b)), None)

# Test grid: address -> raw cell content (numbers and formulas). Numeric only.
CELLS = {
    "A1": "5",    "A2": "3",    "A3": "8",     "A4": "-2",
    "B1": "=A1+A2",         # 8
    "B2": "=A1*A2-A4",      # 17
    "B3": "=(A1+A2)*A3",    # 64
    "B4": "=A1/A2",         # 1.666...
    "C1": "=SUM(A1:A4)",    # 14
    "C2": "=SUM(A1:A3)/2",  # 8
    "C3": "=B1+C1",         # 22   (formula referencing formulas)
    "C4": "=-A1+A3*2",      # 11   (unary minus + precedence)
    "D1": "=SUM(A1:C1)",    # 27   (A1+B1+C1 = 5+8+14)
    "E1": "=AVERAGE(A1:A4)",             # 3.5  (5+3+8-2)/4
    "E2": "=MIN(A1:A4)",                 # -2
    "E3": "=MAX(A1:A4)",                 # 8
    "E4": "=IF(A1>A2,100,200)",          # 100  (5 > 3)
    "F1": "=IF(A1<A2,10,20)",            # 20   (5 < 3 false)
    "F2": "=IF(SUM(A1:A4)>10,MAX(A1:A4),MIN(A1:A4))",  # 8 (14>10 -> MAX)
    "F3": "=IF(A2=3,A3*2,0)",            # 16   (equality)
    # ranges with GAPS and TEXT — aggregates must skip them, like Calc.
    "G1": "10", "G3": "20",              # G2 deliberately empty
    "H1": "=AVERAGE(G1:G3)",             # 15  ((10+20)/2, empty G2 skipped)
    "H2": "=MIN(G1:G3)",                 # 10  (not 0)
    "H3": "=MAX(G1:G3)",                 # 20
    "H4": "=SUM(G1:G3)",                 # 30
    "I1": "note", "I2": "7",             # I1 is text
    "J1": "=AVERAGE(I1:I2)",             # 7   (text I1 skipped)
    "J2": "=MIN(I1:I2)",                 # 7
    # ---- math & rounding library (#1) ----
    "K1": "=ABS(A4)",                    # 2    (A4 = -2)
    "K2": "=SIGN(A4)",                   # -1
    "K3": "=SIGN(A1)",                   # 1
    "K4": "=INT(B4)",                    # 1    (B4 = 1.666..)
    "L1": "=ROUND(B4,2)",                # 1.67
    "L2": "=ROUNDUP(B4,1)",              # 1.7
    "L3": "=ROUNDDOWN(B4,2)",            # 1.66
    "L4": "=TRUNC(B4)",                  # 1
    "O1": "=ROUND(1234.5678,-2)",        # 1200 (negative digits)
    "M1": "=MOD(A3,A2)",                 # 2    (8 mod 3)
    "M2": "=MOD(A4,A2)",                 # 1    (-2 mod 3 -> sign of divisor)
    "M3": "=POWER(A2,A1)",               # 243  (3^5)
    "M4": "=A2^A1",                      # 243  (^ operator)
    "N1": "=SQRT(A3)",                   # 2.828..
    "N2": "=CEILING(A3,A2)",             # 9    (8 up to a multiple of 3)
    "N3": "=FLOOR(A3,A2)",               # 6
    "N4": "=PRODUCT(A1:A3)",             # 120  (5*3*8)
    "O2": "=-A1^2",                      # 25   (unary minus binds tighter: (-5)^2)
    "O3": "=2^3^2",                      # 64   (^ is left-associative in Calc)
    "O4": "=TRUNC(-A1/A2)",              # -1   (toward zero)
    # ---- statistical library (#2) ----
    "P1": "4", "P2": "4", "P3": "7", "P4": "4",
    "Q1": "=COUNT(A1:A4)",               # 4
    "Q2": "=COUNT(G1:G3)",               # 2    (empty G2 skipped)
    "Q3": "=COUNTA(G1:G3)",              # 2
    "Q4": "=COUNTA(I1:I2)",              # 2    (text counts)
    "R1": "=COUNTBLANK(G1:G3)",          # 1    (G2)
    "R2": "=MEDIAN(A1:A4)",              # 4    ([-2,3,5,8] -> (3+5)/2)
    "R3": "=MEDIAN(A1:A3)",              # 5    ([3,5,8])
    "R4": "=MODE(P1:P4)",                # 4    (most frequent)
    "T1": "=MEDIAN(P1:P4)",              # 4    ([4,4,4,7] -> (4+4)/2)
    "S1": "=VAR(A1:A4)",                 # 17.6667  (sample, n-1)
    "S2": "=VARP(A1:A4)",                # 13.25    (population, n)
    "S3": "=STDEV(A1:A4)",               # 4.20317  (sqrt sample var)
    "S4": "=STDEVP(A1:A4)",              # 3.64005  (sqrt pop var)
    # ---- absolute / mixed references (#9): evaluate identically to relative ----
    "U1": "=$A$1+$A2+A$3",               # 16   (5+3+8, anchors are eval no-ops)
    "U2": "=SUM($A$1:$A$3)",             # 16
    # ---- logical functions + IF short-circuit (#3) ----
    # booleans wrapped so results stay numeric (Calc exports bare TRUE/FALSE as text)
    "V1": "=IF(A1>A2,100,A1/0)",         # 100  (untaken 1/0 NOT evaluated)
    "V2": "=IF(A1<A2,A1/0,200)",         # 200  (untaken 1/0 NOT evaluated)
    "V3": "=IF(AND(A1>0,A2>0),1,0)",     # 1
    "V4": "=IF(AND(A1>0,A4>0),1,0)",     # 0    (A4 = -2)
    "W1": "=IF(OR(A4>0,A1>0),1,0)",      # 1
    "W2": "=IF(OR(A4>0,A4>10),1,0)",     # 0
    "W3": "=IF(NOT(A1>A2),1,0)",         # 0    (A1>A2 true -> NOT false)
    "W4": "=IF(XOR(A1>0,A4>0),1,0)",     # 1    (exactly one true)
    "X6": "=IF(XOR(A1>0,A2>0),1,0)",     # 0    (both true -> even)
    "X7": "=AND(A1>0,A2>0)*10",          # 10   (bare AND coerces 1)
    "X8": "=TRUE()+FALSE()",             # 1
    "X9": "=IFS(A1>10,1,A1>3,2,A1>0,3)", # 2    (first true branch: 5>3)
    "Y4": "=IFS(A4>0,1,A4<0,2,A4=0,3)",  # 2    (A4<0)
    "Y5": "=SWITCH(A2,1,10,3,30,99)",    # 30   (A2=3 matches)
    "Y6": "=SWITCH(A1,1,10,2,20,99)",    # 99   (no match -> default)
    # ---- lookup & reference (#4) ----
    # a sorted numeric table: keys Z1:Z4, values AA1:AA4
    "Z1": "10", "Z2": "20", "Z3": "30", "Z4": "40",
    "AA1": "100", "AA2": "200", "AA3": "300", "AA4": "400",
    # a horizontal table: keys AB1:AD1, values AB2:AD2
    "AB1": "1", "AC1": "2", "AD1": "3",
    "AB2": "11", "AC2": "22", "AD2": "33",
    "AE1": "=VLOOKUP(30,Z1:AA4,2,0)",    # 300  (exact)
    "AE2": "=VLOOKUP(25,Z1:AA4,2,1)",    # 200  (approx: largest key <=25 is 20)
    "AE3": "=VLOOKUP(25,Z1:AA4,2)",      # 200  (approx is the default)
    "AE4": "=HLOOKUP(2,AB1:AD2,2,0)",    # 22   (exact, horizontal)
    "AF1": "=MATCH(30,Z1:Z4,0)",         # 3    (exact position)
    "AF2": "=MATCH(25,Z1:Z4,1)",         # 2    (approx position)
    "AF3": "=INDEX(AA1:AA4,3)",          # 300  (1-D column vector)
    "AF4": "=INDEX(Z1:AA4,2,2)",         # 200  (2-D row,col)
    "AG1": "=ROWS(Z1:AA4)",              # 4
    "AG2": "=COLUMNS(Z1:AA4)",           # 2
    "AG3": "=ROW(Z3)",                   # 3
    "AG4": "=COLUMN(AA1)",               # 27   (AA)
    "AH3": "=LOOKUP(25,Z1:Z4,AA1:AA4)",  # 200  (vector form, approx)
    "AH4": "=MATCH(40,Z1:Z4,0)",         # 4
    # ---- error model: IFERROR / IFNA that RESOLVE to a number (#12) ----
    "AI1": "=IFERROR(A1/0,42)",          # 42   (#DIV/0! caught)
    "AI2": "=IFERROR(A1+A2,-1)",         # 8    (clean -> value)
    "AI3": "=IFNA(VLOOKUP(999,Z1:AA4,2,0),-5)",  # -5 (#N/A caught)
    "AI4": "=IFERROR(NA(),7)",           # 7    (#N/A is an error for IFERROR)
    "AJ1": "=IFERROR(SQRT(-1),0)",       # 0    (#NUM! caught)
    "AJ2": "=IFNA(A1+A2,-9)",            # 8    (no error -> value)
    # ---- date & time (#6): validated via numeric-returning expressions ----
    "AK1": "=YEAR(DATE(2020,3,15))",     # 2020
    "AK2": "=MONTH(DATE(2020,3,15))",    # 3
    "AK3": "=DAY(DATE(2020,3,15))",      # 15
    "AK4": "=WEEKDAY(DATE(2020,1,1))",   # 4   (Wed; pins the epoch mod 7)
    "AL1": "=DATE(2020,1,1)-DATE(2019,1,1)",        # 365
    "AL2": '=DATEDIF(DATE(2020,1,1),DATE(2020,3,1),"d")',  # 60
    "AL3": "=MONTH(EDATE(DATE(2020,1,31),1))",      # 2  (Jan31 +1mo)
    "AL4": "=DAY(EDATE(DATE(2020,1,31),1))",        # 29 (clamped, leap year)
    "AM1": "=DAY(EOMONTH(DATE(2020,2,10),0))",      # 29 (Feb 2020 last day)
    "AM2": '=YEAR(DATEVALUE("2021-07-04"))',        # 2021
    "AM3": "=HOUR(TIME(13,30,45))",      # 13
    "AM4": "=MINUTE(TIME(13,30,45))",    # 30
    "AN1": '=DATEDIF(DATE(2018,6,15),DATE(2020,3,1),"y")',  # 1
    "AN2": '=DATEDIF(DATE(2020,1,1),DATE(2020,7,15),"m")',  # 6
    "AN3": "=WEEKDAY(DATE(2020,1,1),2)", # 3   (Mon=1 convention)
    "AN4": "=DATE(2021,13,1)-DATE(2022,1,1)",       # 0  (month overflow)
    # ---- named ranges / expressions (#11) ----
    "AO1": "=SUM(revenue)",              # 14  (revenue = A1:A4 = 5,3,8,-2)
    "AO2": "=AVERAGE(revenue)",          # 3.5
    "AO3": "=taxrate*100",               # 20  (taxrate = 0.2)
    "AO4": "=MAX(revenue)+taxrate",      # 8.2
    "AP1": "=SUM(revenue)*taxrate",      # 2.8
    "AP2": "=VLOOKUP(8,revenue,1,0)",    # 8   (a name used as a range arg)
    # ---- criterion & mixed-arg functions (#32) ----
    # A gap-free data block (AQ numbers, AR category text, AS amounts parallel to
    # AR) so the empty-cell/0 ambiguity never arises. LibreOffice is the oracle;
    # comments are sanity checks only.
    "AQ1": "5", "AQ2": "12", "AQ3": "8", "AQ4": "3", "AQ5": "12", "AQ6": "20",
    "AR1": "apple", "AR2": "banana", "AR3": "apple",
    "AR4": "cherry", "AR5": "apple", "AR6": "banana",
    "AS1": "10", "AS2": "20", "AS3": "30", "AS4": "40", "AS5": "50", "AS6": "60",
    "AT1": '=COUNTIF(AQ1:AQ6,">8")',                        # 3   (12,12,20)
    "AT2": '=COUNTIF(AR1:AR6,"apple")',                     # 3
    "AT3": '=SUMIF(AQ1:AQ6,">8")',                          # 44
    "AT4": '=SUMIF(AR1:AR6,"apple",AS1:AS6)',               # 90  (10+30+50)
    "AT5": '=AVERAGEIF(AQ1:AQ6,">=12")',                    # 14.6667
    "AT6": '=COUNTIFS(AR1:AR6,"apple",AQ1:AQ6,">4")',       # 3
    "AT7": '=SUMIFS(AS1:AS6,AR1:AR6,"apple",AQ1:AQ6,">4")', # 90
    "AT8": '=AVERAGEIFS(AS1:AS6,AR1:AR6,"banana")',         # 40  ((20+60)/2)
    "AT9": "=SUMPRODUCT(AQ1:AQ3,AS1:AS3)",                  # 530 (5*10+12*20+8*30)
    "AT10": "=RANK(12,AQ1:AQ6)",                            # 2   (descending)
    "AT11": "=RANK(12,AQ1:AQ6,1)",                          # 4   (ascending)
    "AT12": "=PERCENTILE(AQ1:AQ6,0.5)",                     # 10  (median)
    "AT13": '=COUNTIF(AR1:AR6,"a*")',                       # 3   (wildcard)
    "AT14": '=SUMIF(AQ1:AQ6,"<>12")',                       # 36
    "AU1": "=SUMPRODUCT(AQ1:AQ6,AS1:AS6)",                  # 2450 (all six)
    "AU2": '=SUMIFS(AS1:AS6,AQ1:AQ6,">=12")',              # 130  (single-crit IFS)
    "AU3": "=PERCENTILE(AQ1:AQ6,0.25)",                     # 5.75 (lower quartile)
    "AU4": '=AVERAGEIF(AR1:AR6,"cherry",AS1:AS6)',          # 40   (single match)
    # ---- issue #78: engine-neutral error-path sentinels ----
    # Calc may spell errors differently; IFERROR proves both engines took the error branch.
    "BA1": "=IFERROR(VLOOKUP(2,AB1:AC2,3,0),7801)",       # return column out of range
    "BA2": "=IFERROR(HLOOKUP(2,AB1:AD2,3,0),7802)",       # return row out of range
    "BA3": '=IFERROR(AVERAGEIF(AQ1:AQ6,">99"),7803)',      # no matching values
    "BA4": '=IFERROR(AVERAGEIFS(AS1:AS6,AQ1:AQ6,">99"),7804)',
    # Error-producing representatives for the blind spots reported in #70/#71/#76.
    "BA5": "=IFERROR(VLOOKUP(0,Z1:AA4,2,1),7805)",        # approximate lookup below range (#70)
    "BA6": "=IFERROR(RATE(10,100,800),7806)",             # iterative no-root failure (#71)
    "BA7": "=IFERROR(1/0,7807)",                          # malformed/out-of-domain class (#76)
    # ---- information / type predicates (#8), NUMERIC results ----
    # (boolean-returning predicates — IS*/ISEVEN/ISODD — display TRUE/FALSE and
    # so live in the string oracle diff_vs_calc_str.py. A1=5, A2=3, A3=8, A4=-2
    # numbers; I1="note" text.)
    "AW1": "=N(A1)",                     # 5
    "AW2": "=N(I1)",                     # 0   (text -> 0)
    "AW3": "=N(A1>0)",                   # 1   (TRUE -> 1)
    "AW4": "=TYPE(A1)",                  # 1   (number)
    "AW5": "=TYPE(I1)",                  # 2   (text)
    # TYPE of a logical is pinned in the model oracle: eigen returns 4 (Excel), but
    # LibreOffice reports a comparison result as a number, so it can't oracle it.
    "AW7": "=TYPE(1/0)",                 # 16  (error)
    "AW8": "=CELL(\"row\",A3)",          # 3
    "AW9": "=CELL(\"col\",I1)",          # 9   (col I)
    "AW10": "=CELL(\"contents\",A1)",    # 5
    # ---- financial library (#7) ----
    # closed-form (exact vs LibreOffice); a 25000 loan at 5%/yr over 60 months.
    "AX1": "=PMT(0.05/12,60,25000)",         # -471.78
    "AX2": "=FV(0.05/12,60,-471.78,25000)",  # ~0 (loan retired)
    "AX3": "=PV(0.05/12,60,-471.78)",        # ~25000
    "AX4": "=NPER(0.05/12,-471.78,25000)",   # ~60
    "AX5": "=NPV(0.1,200,300,400)",          # 730.28
    "AX6": "=IPMT(0.05/12,1,60,25000)",      # -104.17 (month-1 interest)
    "AX7": "=PPMT(0.05/12,1,60,25000)",      # -367.61 (month-1 principal)
    "AX8": "=PMT(0.05/12,60,25000,0,1)",     # -469.82 (payments at period start)
    "AX9": "=FV(0.06/12,120,-200)",          # 32775.87 ($200/mo, 10y, 6%)
    "AX10": "=IPMT(0.05/12,12,60,25000)",    # a later-period interest split
    "AX11": "=PPMT(0.05/12,12,60,25000)",
    "AX12": "=PV(0.08,10,-1000)",            # annuity PV
    "AX13": "=NPER(0.08,-1000,8000)",        # periods to amortize 8000
    "AZ1": "-1000", "AZ2": "300", "AZ3": "400", "AZ4": "500", "AZ5": "600",
    "AX14": "=NPV(0.1,AZ2:AZ5)",             # NPV over a RANGE
    # iterative (Newton) — pinned with a looser tolerance (see TOL).
    "AY1": "=RATE(60,-471.78,25000)",        # ~0.004167 (monthly)
    "AY2": "=IRR(AZ1:AZ5)",                  # internal rate of return

    # ---- issue #74: comma-separated aggregate arguments ----
    # Every Calc aggregate that supports lists gets both a range-plus-scalar
    # and a two-range case (Calc itself restricts COUNTBLANK to one argument).
    "CE1": "=SUM(A1:A2,8)",       "CE2": "=SUM(A1:A2,A3:A4)",
    "BB1": "=AVERAGE(A1:A2,8)",   "BB2": "=AVERAGE(A1:A2,A3:A4)",
    "BC1": "=MIN(A1:A2,8)",       "BC2": "=MIN(A1:A2,A3:A4)",
    "BD1": "=MAX(A1:A2,8)",       "BD2": "=MAX(A1:A2,A3:A4)",
    "BE1": "=PRODUCT(A1:A2,8)",   "BE2": "=PRODUCT(A1:A2,A3:A4)",
    "BF1": "=COUNT(A1:A2,8)",     "BF2": "=COUNT(A1:A2,A3:A4)",
    "BG1": "=COUNTA(A1:A2,8)",    "BG2": "=COUNTA(A1:A2,A3:A4)",
    "BH1": "=MEDIAN(A1:A2,8)",    "BH2": "=MEDIAN(A1:A2,A3:A4)",
    "BI1": "=STDEV(A1:A2,8)",     "BI2": "=STDEV(A1:A2,A3:A4)",
    "BJ1": "=VAR(A1:A2,8)",       "BJ2": "=VAR(A1:A2,A3:A4)",
    "BK1": "=STDEVP(A1:A2,8)",    "BK2": "=STDEVP(A1:A2,A3:A4)",
    "BL1": "=VARP(A1:A2,8)",      "BL2": "=VARP(A1:A2,A3:A4)",
    "BM1": "=MODE(P1:P2,4)",      "BM2": "=MODE(P1:P2,P3:P4)",
    # Direct aggregate scalars are coerced, unlike text/booleans in ranges.
    "BN1": "=SUM(1>0,2)",
    "BN2": '=SUM("5",15,TRUE())',
    "BN3": "=AVERAGE(1>0,3)",
    # Round scaling and REPT lengths beyond Excel's 32767-character cap.
    "BN4": "=ROUND(1E308,2)",
    "BN5": "=ROUND(1E305,5)",
    "BN6": '=LEN(REPT("ab",16384))',
    # ---- issue #70: approximate lookups ignore blank range positions ----
    "BQ1": "1", "BQ2": "3", "BQ3": "5",  # BQ4 deliberately blank
    "BR1": "=VLOOKUP(6,BQ1:BQ4,1)",
    "BR2": "=MATCH(6,BQ1:BQ4,1)",
    "BR3": "=LOOKUP(6,BQ1:BQ4)",
    "BQ6": "1", "BR6": "3", "BS6": "5",  # BT6 deliberately blank
    "BR4": "=HLOOKUP(6,BQ6:BT6,1)",
    "BQ8": "5", "BQ9": "3", "BQ10": "1",  # BQ11 deliberately blank
    "BR5": "=MATCH(-1,BQ8:BQ11,-1)",
    # Issue #71: both engines must reject same-sign cashflows. IFERROR makes
    # Calc's Err:523 and eigen-sheet's #NUM! comparable as a numeric sentinel.
    "BO1": "100", "BO2": "200", "BO3": "300",
    "BP1": "=IFERROR(IRR(BO1:BO3),7101)",
    # Safeguarded IRR cases: a large rate must not stop on scaled residual,
    # and an out-of-domain Newton proposal must be damped back into r > -1.
    "CA1": "-100", "CA2": "1000000", "CB1": "=IRR(CA1:CA2)",
    "CC1": "-800", "CC2": "-400", "CC3": "400",
    "CD1": "=IRR(CC1:CC3)",
    "BU1": "-100", "BU2": "60", "BU3": "60",
    "BV1": "=IRR(BU1:BU3)",
}

# Issue #89: typed scientific-notation literals must remain numeric.  Keep the
# separately keyed addition collision-proof rather than silently overwriting a
# case in the large literal above.
EXPONENT_CELLS = {
    "ZZ1": "1E5", "ZZ2": "2.5E-3", "ZZ3": "-1E5", "ZZ4": "1e+20",
    "ZY1": "=ZZ1*2", "ZY2": "=ZZ2*2", "ZY3": "=ZZ3*2", "ZY4": "=SUM(ZZ4,5)",
}
CELLS.update(EXPONENT_CELLS)

# Issue #90: exact lookups across blank cells.
ISSUE_90_CELLS = [
    ("CZ4", "0"), ("DA1", "11"), ("DA2", "22"), ("DA3", "33"), ("DA4", "44"),
    ("DE1", "0"), ("DB2", "11"), ("DC2", "22"), ("DD2", "33"), ("DE2", "44"),
    ("DF1", "=IFERROR(MATCH(0,CZ1:CZ3,0),9001)"),
    ("DF2", "=IFERROR(VLOOKUP(0,CZ1:DA3,2,0),9002)"),
    ("DF3", "=IFERROR(HLOOKUP(0,DB1:DD2,2,0),9003)"),
    ("DF4", "=IFERROR(XLOOKUP(0,CZ1:CZ3,DA1:DA3),9004)"),
    ("DG1", "=MATCH(0,CZ1:CZ4,0)"),
    ("DG2", "=VLOOKUP(0,CZ1:DA4,2,0)"),
    ("DG3", "=HLOOKUP(0,DB1:DE2,2,0)"),
    ("DG4", "=XLOOKUP(0,CZ1:CZ4,DA1:DA4)"),
]
CELLS.update(ISSUE_90_CELLS)

# Per-cell comparison tolerance (default 1e-9). The iterative financial
# functions (RATE/IRR) converge to their own epsilon in each engine, so pin a
# looser — but still tight — bound rather than demanding bit-equality.
TOL = {
    "AY1": 1e-6,
    "AY2": 1e-6,
    "CB1": 1e-6,
    "CD1": 1e-6,
    "BV1": 1e-6,
}

# Issue #76 includes errors, for which Calc's displayed spelling can differ
# from eigen-sheet. This table states the shared semantic class; direct error
# results (rather than IFERROR sentinels) ensure both engines actually reject
# every malformed/out-of-domain formula.
ISSUE_76 = [
    ("=SUM(A1:)", "error"), ('="abc', "error"), ("=$$A1", "error"),
    ("=A0", "error"), ("=A1048577", "error"), ("=XFE1", "error"),
    ("=ZZZZZ1", "error"), ("=2^1024", "num"),
    ("=10^308*10", "num"), ("=10^308", "huge"),
    # 1e308..double-limit and =1e309 cases wait for an IEEE-double pin (#84).
    ("=1+", "error"), ("=A1++A2", "three"),
]


def issue_76_differential():
    """Compare every issue-table formula, including direct error results."""
    import openpyxl
    tmp = tempfile.mkdtemp(prefix="eigen-sheet-calc-issue-76-")
    try:
        wb = openpyxl.Workbook(); ws = wb.active
        ws["A1"], ws["A2"] = 1, 2
        for i, (formula, _) in enumerate(ISSUE_76, 1):
            ws.cell(i, 3).value = formula
        wb.calculation.fullCalcOnLoad = True
        xlsx = os.path.join(tmp, "issue76.xlsx"); wb.save(xlsx)
        profile = "file://" + os.path.join(tmp, "profile")
        subprocess.run([SOFFICE, "--headless", "--norestore", "--nolockcheck",
                        "-env:UserInstallation=" + profile, "--convert-to", "csv",
                        "--outdir", tmp, xlsx], capture_output=True, timeout=180)
        csvs = glob.glob(os.path.join(tmp, "*.csv"))
        if not csvs:
            raise RuntimeError("LibreOffice produced no issue #76 CSV")
        rows = list(csv.reader(open(csvs[0], newline="")))
        calc = [rows[i][2] for i in range(len(ISSUE_76))]

        md = os.path.join(tmp, "run", "eigs_modules", "sheet"); os.makedirs(md)
        shutil.copy(os.path.join(REPO, "sheet.eigs"), md)
        shutil.copy(os.path.join(REPO, "pdf.eigs"), md)
        shutil.copy(os.path.join(REPO, "eigs.json"), md)
        lines = ["import sheet", "s is sheet.new_sheet of null",
                 'sheet.set_cell of [s, "A1", "1"]', 'sheet.set_cell of [s, "A2", "2"]']
        esc = lambda value: value.replace("\\", "\\\\").replace('"', '\\"')
        for i, (formula, _) in enumerate(ISSUE_76, 1):
            lines.append('sheet.set_cell of [s, "C%d", "%s"]' % (i, esc(formula)))
        lines.append("sheet.recalc of s")
        for i in range(1, len(ISSUE_76) + 1):
            lines.append('print of (sheet.display of [s, "C%d"])' % i)
        app = os.path.join(tmp, "run", "app.eigs")
        open(app, "w").write("\n".join(lines) + "\n")
        run = subprocess.run([EIGS, app], cwd=os.path.dirname(app), capture_output=True,
                             text=True, timeout=15, check=True)
        mine = run.stdout.splitlines()

        failures = 0
        for (formula, kind), eigen, lo in zip(ISSUE_76, mine, calc):
            eigen_error = eigen.startswith("#")
            calc_error = lo.startswith("#") or lo.startswith("Err:")
            ok = ((kind == "error" and eigen_error and calc_error) or
                  (kind == "num" and eigen == "#NUM!" and calc_error) or
                  (kind == "huge" and float(eigen) == float(lo) == 1e308) or
                  (kind == "finite_huge" and float(eigen) == float(lo)) or
                  (kind == "three" and eigen == "3" and lo == "3"))
            if ok:
                print("PASS issue76 %-13s eigen-sheet=%s libreoffice=%s" % (formula, eigen, lo))
            else:
                failures += 1
                print("FAIL issue76 %-13s eigen-sheet=%s libreoffice=%s" % (formula, eigen, lo))
        return failures
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

# Named ranges/expressions: name -> definition (a range, cell, or constant).
# The eigs side calls define_name; the xlsx side registers a workbook DefinedName
# so LibreOffice resolves the same names.
NAMES = {
    "revenue": "A1:A4",
    "taxrate": "0.2",
}


def _defname_attr(defn):
    m = re.match(r"^([A-Za-z]+)(\d+)(?::([A-Za-z]+)(\d+))?$", defn)
    if not m:
        return defn   # a constant like "0.2"
    if m.group(3):
        return "Sheet1!${}${}:${}${}".format(*m.groups())
    return "Sheet1!${}${}".format(m.group(1), m.group(2))


def col_to_num(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n


def addr_parts(a):
    m = re.match(r"([A-Z]+)([0-9]+)", a)
    return m.group(1), int(m.group(2))


def eigs_values():
    """eigen-sheet's computed value for every formula cell: {addr: float}."""
    esc = lambda t: t.replace("\\", "\\\\").replace('"', '\\"')
    body = "\n".join('sheet.set_cell of [s, "%s", "%s"]' % (a, esc(raw))
                     for a, raw in CELLS.items())
    body += "\n" + "\n".join('sheet.define_name of [s, "%s", "%s"]' % (nm, dfn)
                             for nm, dfn in NAMES.items())
    prints = "\n".join(
        'print of ("%s\\t" + (str of (sheet.get of [s, "%s"])))' % (a, a)
        for a, raw in CELLS.items() if raw.startswith("="))
    prog = ("import sheet\ns is sheet.new_sheet of null\n%s\nsheet.recalc of s\n%s\n"
            % (body, prints))
    tmp = tempfile.mkdtemp()
    try:
        md = os.path.join(tmp, "eigs_modules", "sheet"); os.makedirs(md)
        shutil.copy(os.path.join(REPO, "sheet.eigs"), os.path.join(md, "sheet.eigs"))
        shutil.copy(os.path.join(REPO, "pdf.eigs"), os.path.join(md, "pdf.eigs"))
        shutil.copy(os.path.join(REPO, "eigs.json"), os.path.join(md, "eigs.json"))
        app = os.path.join(tmp, "app.eigs"); open(app, "w").write(prog)
        r = subprocess.run([EIGS, app], cwd=tmp, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            raise RuntimeError(r.stdout + r.stderr)
        out = {}
        for line in r.stdout.splitlines():
            if "\t" in line:
                a, v = line.split("\t")
                out[a] = float(v)
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# "Future functions" added after the original OOXML spec are stored in .xlsx
# with an _xlfn. prefix; openpyxl writes the bare name, which LibreOffice (and
# Excel) then reject as #NAME?. eigen-sheet always gets the PLAIN formula — only
# the .xlsx handed to LibreOffice carries the prefix, so both compute the same fn.
_XLFN = ("XOR", "IFS", "SWITCH", "IFNA")

# Calc applies native direct-argument coercion to BN2, but its OOXML importer
# evaluates that particular string/boolean literal combination as #VALUE!.
# Feed Calc an equivalent numeric expression so it still independently owns
# the expected result while eigen-sheet receives the exact regression formula.
CALC_FORMULA_OVERRIDES = {
    "BN2": "=5+15+1",
    # This Calc OOXML importer does not expose XLOOKUP. INDEX/MATCH gives it
    # the same exact-lookup question while eigen-sheet receives XLOOKUP.
    "DF4": "=IFERROR(INDEX(DA1:DA3,MATCH(0,CZ1:CZ3,0)),9004)",
    "DG4": "=INDEX(DA1:DA4,MATCH(0,CZ1:CZ4,0))",
}


def _ooxml(formula):
    import re
    for name in _XLFN:
        formula = re.sub(r"\b" + name + r"\(", "_xlfn." + name + "(", formula)
    return formula


def write_xlsx(path):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    for a, raw in CELLS.items():
        if raw.startswith("="):
            ws[a] = _ooxml(CALC_FORMULA_OVERRIDES.get(a, raw))
        else:
            try:
                ws[a] = float(raw)
            except ValueError:
                ws[a] = raw   # text literal
    from openpyxl.workbook.defined_name import DefinedName
    for nm, dfn in NAMES.items():
        wb.defined_names.add(DefinedName(nm, attr_text=_defname_attr(dfn)))
    wb.calculation.fullCalcOnLoad = True   # force Calc to recompute on load
    wb.save(path)


def calc_values():
    """LibreOffice's computed value for every formula cell: {addr: float}, or None to skip."""
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        print("SKIP: openpyxl not installed")
        return None
    tmp = tempfile.mkdtemp()
    try:
        xlsx = os.path.join(tmp, "grid.xlsx"); write_xlsx(xlsx)
        profile = "file://" + os.path.join(tmp, "profile")
        subprocess.run([SOFFICE, "--headless", "--norestore", "--nolockcheck",
                        "-env:UserInstallation=" + profile,
                        "--convert-to", "csv", "--outdir", tmp, xlsx],
                       capture_output=True, timeout=180)
        csvs = glob.glob(os.path.join(tmp, "*.csv"))
        if not csvs:
            print("SKIP: LibreOffice produced no CSV (is libreoffice-calc installed?)")
            return None
        grid = list(csv.reader(open(csvs[0], newline="")))
        out = {}
        for a, raw in CELLS.items():
            if not raw.startswith("="):
                continue
            col, row = addr_parts(a)
            cell = grid[row - 1][col_to_num(col) - 1]
            # LibreOffice auto-formats some results (e.g. RATE) as a percentage
            # string in CSV ("0.4166%"); normalize back to the plain fraction.
            if cell.endswith("%"):
                out[a] = float(cell[:-1]) / 100.0
            else:
                try:
                    out[a] = float(cell)
                except ValueError:
                    raise ValueError("Calc returned %r for %s (%s)" % (cell, a, raw))
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    if not SOFFICE:
        print("SKIP: no libreoffice/soffice found — external oracle needs one")
        sys.exit(2)
    print("reference engine: %s" % SOFFICE)
    ref = calc_values()
    if ref is None:
        sys.exit(2)
    mine = eigs_values()
    failures = 0
    for a in sorted(CELLS):
        if not CELLS[a].startswith("="):
            continue
        m, r = mine.get(a), ref.get(a)
        if m is None or r is None or abs(m - r) > TOL.get(a, 1e-9):
            failures += 1
            print("FAIL %-4s eigen-sheet=%r  libreoffice=%r  (%s)" % (a, m, r, CELLS[a]))
        else:
            print("PASS %-4s %-14s = %g" % (a, CELLS[a], r))
    if failures:
        print("\n%d divergence(s) from LibreOffice" % failures)
        sys.exit(1)
    failures += issue_76_differential()
    if failures:
        print("\n%d issue #76 divergence(s) from LibreOffice" % failures)
        sys.exit(1)
    print("\neigen-sheet matches LibreOffice on every numeric formula")


if __name__ == "__main__":
    main()
