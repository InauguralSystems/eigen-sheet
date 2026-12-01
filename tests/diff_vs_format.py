#!/usr/bin/env python3
"""Number-format differential oracle: eigen-sheet vs LibreOffice Calc, beyond
the frozen table.

tests/behaviour_table.py pins a handful of values per format code. A formatter
fitted to those rows passes it and fails elsewhere (#103's review probe found
`1.2345` with "0.000E+00" giving `1.23e+0` where Calc gives `1.235E+00`). This
oracle crosses a seeded population of values with every format code, in both
positions:

  text-format  =TEXT(<value>,"<code>") in a cell, as display() shows it;
  cell-format  <value> in a cell with set_format <code>, as display() shows it
               (the way behaviour_table's one_cell_format drives it).

The Calc side comes from ONE headless LibreOffice conversion of one .xlsx that
holds both positions, exported with the CSV filter's "save cell contents as
shown" token, so a TEXT() cell gives its text and a formatted cell gives the
text Calc displays. Both sides are compared byte for byte: no normalization.

Prints `examined=N` (N = values x codes x 2, asserted > 0 and equal to the
number of comparisons made), one `DIFF` line per difference, and `differ=K`.
Usage: tests/diff_vs_format.py [sheet.eigs]   (default: this tree's)

Exit 1 when K > 0 or the population is wrong; exit 2 when openpyxl or
LibreOffice is missing (CI treats that as a failure).
"""
import csv, glob, os, random, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True  # importing the table tool must not leave tests/__pycache__
from behaviour_table import FORMAT_CODES, lua_quote, run_capped  # noqa: E402

EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOFFICE = next((b for b in ("libreoffice", "soffice", "localc") if shutil.which(b)), None)
SEED = 103
SHOWN_FILTER = "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,true"

# The table's codes plus the ones the brief adds; a code already in the table
# is counted once.
EXTRA_CODES = ["0.000E+00", "0.0E+000", "##0.0E+0", "0%", "#,##0", "0.0",
               # round 2: three decimals, lowercase-e scientific, zero padding,
               # optional digits, and a colour other than [RED]
               "0.000", "0.00e+00", "0.000e+00", "##0.0e+0", "000.00", "00000",
               "#.##", "#.00", "0.##", "#", "0.00;[Blue]-0.00",
               # a zero-padded scientific mantissa
               "00.0E+00"]
CODES = []
for _c in [c for _s, c in FORMAT_CODES] + EXTRA_CODES:
    if _c not in CODES:
        CODES.append(_c)

# Values written out on purpose: the review probe's five, zero, integers,
# values that round to zero, values that carry, half-way cases, and the ends
# of the magnitude range.
FIXED = [
    "1.2345", "12345", "-0.004", "0.000000000000001", "9.999",
    "0", "1", "-1", "7", "-42", "100", "1000", "999999", "-1234567", "123456789012345",
    "0.004", "-0.0049", "0.0004", "-0.00004", "0.0000001", "-1E-300", "1E-300", "2.5E-300",
    "9.995", "-9.995", "99.95", "0.9999", "-0.9999", "9.9999", "999.95", "99999.5",
    "0.99999", "9.99999E+100", "-9.99999E-100", "999.999", "0.0095", "0.995",
    "0.5", "1.5", "2.5", "-2.5", "0.125", "0.375", "1.005", "2.675", "0.045", "1234.5",
    "1.25", "-1.25", "0.015", "1.0005", "12.345", "0.0125",
    "1E308", "-1E308", "9.99E+307", "1E+306", "-5E+305", "1.797E+306", "1.798E+306", "-1.798E+306",
    "1E+15", "1E+16", "1E+20", "123456789", "4.56E+200", "1E-15", "1E-10",
    # more than 15 significant digits: Calc shows at most 15
    "0.30000000000000004", "1.0000000000000002", "9.999999999999999", "123456789012345678",
    "0.1", "1234567.8901234567", "-0.12345678901234567", "99999999999999.99", "4.4999999999999996",
    "1234567890123445", "1234567890123455", "1.234567890123455E+20", "9.876543210987655E+25",
    # either side of the magnitude past which Calc refuses a percent format
    "1.69E+306", "1.7E+306", "-1.7E+306", "1.6999999999999999E+306",
]


def seeded_values(n):
    """`n` values from a fixed seed: both signs, magnitudes 1e-300..1e308,
    1 to 7 significant digits, plus small decimals and integers."""
    rng = random.Random(SEED)
    out = []
    while len(out) < n:
        sign = "-" if rng.random() < 0.5 else ""
        shape = rng.randrange(4)
        if shape == 0:      # anywhere in the double range
            digits = "".join(str(rng.randrange(10)) for _ in range(rng.randrange(0, 7)))
            mant = str(rng.randrange(1, 10)) + ("." + digits if digits else "")
            exp = rng.randrange(-300, 308)
            lit = "%s%sE%+d" % (sign, mant, exp)
        elif shape == 1:    # ordinary magnitudes with a few decimals
            places = rng.randrange(0, 6)
            whole = rng.randrange(0, 10 ** rng.randrange(1, 8))
            frac = rng.randrange(0, 10 ** places) if places else 0
            lit = "%s%d" % (sign, whole) + ((".%0*d" % (places, frac)) if places else "")
        elif shape == 2:    # near a rounding edge: x.xx5, x.x95, 0.00x
            base = rng.choice(["0.00", "0.0", "", "9.99", "99.9", "0.99"])
            tail = rng.choice(["5", "49", "51", "95", "995", "4999", "5001"])
            lit = sign + (base + tail if "." in base else (str(rng.randrange(0, 1000)) + "." + tail))
        else:               # integers
            lit = "%s%d" % (sign, rng.randrange(0, 10 ** rng.randrange(1, 16)))
        if lit not in out and lit not in FIXED:
            out.append(lit)
    return out


def wide_values():
    """Round 2 (the blind review's class): 15, 16 and 17 significant digits,
    values just under a power of ten at many exponents, values near 2^52 and
    2^53 with a fraction, and negative zero."""
    out = []
    for total in (15, 16, 17):
        for whole in (1, 2, 3, 5, 8, 10, 11, 12, 13, 14):
            if whole >= total:
                continue
            for last in ("9", "8", "5"):
                lit = "9" * whole + "." + "9" * (total - whole - 1) + last
                out.append(lit)
                if last == "9":
                    out.append("-" + lit)
    out += ["9999999999999.95", "9999999999999.96", "9999999999999.97", "9999999999999.98",
            "9999999999999.99", "-9999999999999.98", "999999999999.999", "99999999999.9999",
            "999999999999.99", "99999999999999.9", "99999999999999.99", "9999999999998.99",
            "1999999999999.99", "9.99999999999999E+12", "9.99999999999999E+10",
            "9.99999999999999E+20", "9.99999999999999E-05", "0.999999999999999",
            "0.9999999999999999", "99.9999999999999", "999999999999999", "9999999999999999",
            "1.23456789012345", "12345678.9012345", "1234567890.12345678", "0.123456789012345678",
            "4503599627370495.5", "4503599627370495.375", "4503599627370494.75",
            "-4503599627370495.5", "2251799813685247.5", "1125899906842623.25",
            "9007199254740991", "9007199254740992", "9007199254740993", "4503599627370496.5",
            "-0.0", "-0", "-0.0000001", "-0.00049", "-4E-16", "-0.5", "-0.05",
            "123.456", "10", "0.1234", "-123.456",
            # the two doubles either side of where the C library's log10
            # rounds up to the next exponent (Calc's GetPrecExp reads it)
            "9999999999.99998", "9999999999.999979", "99999999999.9998", "99999999999.99979",
            "999999999999.9979", "999999999999.9978", "9999999999999.98", "9999999999999.979",
            "99999999999999.81", "99999999999999.8"]
    # Random 15 to 17 significant digits from the same seed.
    rng = random.Random("%d-digits" % SEED)
    while len(out) < 160:
        n = rng.randrange(15, 18)
        digits = str(rng.randrange(1, 10)) + "".join(str(rng.randrange(10)) for _ in range(n - 1))
        point = rng.randrange(1, n)
        lit = ("-" if rng.random() < 0.3 else "") + digits[:point] + "." + digits[point:]
        out.append(lit)
    seen = set(FIXED)
    return [v for v in out if not (v in seen or seen.add(v))]


VALUES = FIXED + seeded_values(300)
VALUES += [v for v in wide_values() if v not in VALUES]


# Calc behaviour eigen-sheet does not match, each with Calc's text and the
# reason. They are measured in a separate, fresh document that holds only
# these cells (one conversion), and the run fails if Calc no longer gives
# the declared text or eigen-sheet starts to agree (a stale declaration).
TEXT_LOWER_E = ("Measured: Calc's TEXT() with a lowercase-e code writes E in a document "
                "that also uses the code's uppercase twin, and in a fresh document for "
                "0.00e+00, 0.00e+000, ##0.00e+00 and ##0.0e+0 (the first three are Calc's "
                "en-US built-ins; the reason for the fourth was not established); for other "
                "lowercase codes in a fresh document it keeps e. eigen-sheet always writes E "
                "in TEXT() (its choice), which is Calc's answer on every row of the main "
                "population, where each lowercase code has its uppercase twin.")
DECLARED = [
    ("1234.5", "0.000e+00", "text-format", "1.235e+03", TEXT_LOWER_E),
    ("1234.5", "0.0e-0", "text-format", "1.2e3", TEXT_LOWER_E),
    ("1234.5", "0.00e-00", "text-format", "1.23e03", TEXT_LOWER_E),
]


def check_declared(sheet_src):
    """Return the number of declarations that no longer hold."""
    cells_ = [(v, c, p) for v, c, p, _k, _r in DECLARED]
    eigen = eigen_values(cells_, sheet_src)
    calc = calc_values(cells_)
    stale = 0
    for (v, c, p, want, reason), e, k in zip(DECLARED, eigen, calc):
        if k != want or e == k:
            stale += 1
            print("DECLARED-STALE %s | %s | %s | eigen=%s | calc=%s | declared calc=%s" %
                  (v, c, p, e, k, want))
        else:
            print("DECLARED %s | %s | %s | eigen=%s | calc=%s | %s" % (v, c, p, e, k, reason))
    print("declared=%d stale=%d" % (len(DECLARED), stale))
    return stale


def cells():
    """One (value, code, position) per comparison, in a fixed order."""
    return [(v, c, p) for v in VALUES for c in CODES for p in ("text-format", "cell-format")]


def eigen_program(batch):
    lines = ["import sheet", "s is sheet.new_sheet of null"]
    for i, (v, c, p) in enumerate(batch, 1):
        if p == "text-format":
            lines.append('sheet.set_cell of [s, "A%d", "%s"]' % (i, lua_quote('=TEXT(%s,"%s")' % (v, c))))
        else:
            lines.append('sheet.set_cell of [s, "A%d", "%s"]' % (i, lua_quote(v)))
            lines.append('sheet.set_format of [s, "A%d", "%s"]' % (i, lua_quote(c)))
    lines.append("sheet.recalc of s")
    for i in range(1, len(batch) + 1):
        lines.append('print of (sheet.display of [s, "A%d"])' % i)
    return "\n".join(lines) + "\n"


def eigen_values(all_cells, sheet_src, batch=96):
    tmp = tempfile.mkdtemp(prefix="eigen-sheet-format-")
    try:
        md = os.path.join(tmp, "eigs_modules", "sheet"); os.makedirs(md)
        shutil.copy(sheet_src, os.path.join(md, "sheet.eigs"))
        for f in ("pdf.eigs", "eigs.json"):
            shutil.copy(os.path.join(REPO, f), md)
        app = os.path.join(tmp, "app.eigs")

        def run(part, secs):
            open(app, "w").write(eigen_program(part))
            rc, out = run_capped(EIGS, app, tmp, secs)
            lines = out.split("\n")[:len(part)] if rc == 0 else []
            return rc, lines

        got = []
        for b0 in range(0, len(all_cells), batch):
            part = all_cells[b0:b0 + batch]
            rc, lines = run(part, 120)
            if rc != 0 or len(lines) != len(part):
                # One cell stopped the batch: run its cells one by one, so the
                # cell that cannot finish records HANG or CRASH as its value.
                lines = []
                for one in part:
                    orc, ol = run([one], 30)
                    lines.append("HANG" if orc == "timeout" else (ol[0] if orc == 0 and ol else "CRASH"))
            got += lines
        return got
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def calc_values(all_cells):
    """Calc's displayed text for every cell, from one headless conversion.
    A cell Calc did not write is None (a counted difference, never "")."""
    import openpyxl
    import openpyxl.cell._writer as xlsx_writer
    # openpyxl writes a float as "%.16g", so a 17-digit value reached Calc's
    # cell as a different double from the one eigen-sheet's cell holds
    # (4503599627370495.5 arrived as 4503599627370496). Write the shortest
    # spelling that round-trips instead.
    plain = xlsx_writer.safe_string
    xlsx_writer.safe_string = lambda v: repr(v) if isinstance(v, float) else plain(v)
    tmp = tempfile.mkdtemp(prefix="eigen-sheet-format-calc-")
    try:
        wb = openpyxl.Workbook(); ws = wb.active
        where = []
        width = len(CODES) * 2
        for k, (v, c, p) in enumerate(all_cells):
            r, col = k // width + 1, k % width + 1
            cell = ws.cell(r, col)
            if p == "text-format":
                cell.value = '=TEXT(%s,"%s")' % (v, c)
            else:
                cell.value = float(v)
                cell.number_format = c
            where.append((r - 1, col - 1))
        wb.calculation.fullCalcOnLoad = True
        xlsx = os.path.join(tmp, "formats.xlsx"); wb.save(xlsx)
        out = os.path.join(tmp, "out"); os.mkdir(out)
        subprocess.run([SOFFICE, "--headless", "--norestore", "--nolockcheck",
                        "-env:UserInstallation=file://" + os.path.join(tmp, "profile"),
                        "--convert-to", SHOWN_FILTER, "--outdir", out, xlsx],
                       capture_output=True, timeout=900)
        csvs = glob.glob(os.path.join(out, "*.csv"))
        if not csvs:
            print("diff_vs_format: LibreOffice produced no CSV")
            sys.exit(1)
        grid = list(csv.reader(open(csvs[0], newline="", encoding="utf-8")))
        return [grid[r][c] if r < len(grid) and c < len(grid[r]) else None for r, c in where]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    # Optional argument: another sheet.eigs to run (a calibration or a plant);
    # the default is this tree's.
    sheet_src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "sheet.eigs")
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        print("diff_vs_format: SKIP (no openpyxl)"); sys.exit(2)
    if SOFFICE is None:
        print("diff_vs_format: SKIP (no LibreOffice)"); sys.exit(2)
    expected = len(VALUES) * len(CODES) * 2
    print("diff_vs_format: seed=%d values=%d codes=%d positions=2 sheet=%s" %
          (SEED, len(VALUES), len(CODES), os.path.relpath(sheet_src, REPO)))
    all_cells = cells()
    eigen = eigen_values(all_cells, sheet_src)
    calc = calc_values(all_cells)
    examined = differ = 0
    per_code = {c: [0, 0] for c in CODES}
    for (v, c, p), e, k in zip(all_cells, eigen, calc):
        examined += 1
        per_code[c][0] += 1
        if e != k:
            differ += 1
            per_code[c][1] += 1
            print("DIFF %s | %s | %s | eigen=%s | calc=%s" %
                  (v, c, p, e, "<missing>" if k is None else k))
    for c in CODES:
        print("code %-18s examined=%d differ=%d" % (c, per_code[c][0], per_code[c][1]))
    print("examined=%d" % examined)
    if not (examined == expected == len(eigen) == len(calc) and examined > 0):
        print("diff_vs_format: examined %d, expected %d (eigen %d, calc %d)" %
              (examined, expected, len(eigen), len(calc)))
        sys.exit(1)
    stale = check_declared(sheet_src)
    print("differ=%d" % differ)
    sys.exit(1 if differ or stale else 0)


if __name__ == "__main__":
    main()
