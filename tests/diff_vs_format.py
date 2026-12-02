#!/usr/bin/env python3
"""Number-format differential: eigen-sheet against Calc, its codes drawn from
the format-code syntax bar (docs/format-code-syntax.md, tests/format_code_calc.tsv).

The original three parts, each counted, plus criterion 4b:

  bar      Every code of the TSV, by its class's verdict in the document:
             SUPPORT       eigen-sheet's formatted cell must show the TSV's
                           Calc text, byte for byte, on each recorded value
                           (the four numbers, and the text `each` where the
                           row records it);
             REFUSE        eigen-sheet must show its refusal, REFUSAL below,
                           in a formatted cell and in TEXT(), whatever Calc
                           does with the code;
             OUT OF SCOPE  skipped, by name.
  cross    The seeded VALUES population (548 numbers) crossed with a sample
           of SUPPORT codes, in both positions (TEXT() and a formatted cell),
           against a live Calc.  The sample: every protected-context SUPPORT
           code (an `e`/`E` inside quotes or after `\\`, or a `[$...]`
           bracket), PER_CLASS codes of each SUPPORT class drawn with seed
           SEED, the 24 codes the earlier rounds named (LEGACY), the
           regression code of the third review (REGRESSION) and the
           built-in scientific codes in lower case (BUILTIN).
  live     For each sampled bar code, the live Calc's answers on the bar's
           values must equal the TSV's (else the live channel is not the
           bar's, and the run fails).
  text-arg Directly measured TSV TEXT formulas for every SUPPORT code and
           both original samples, with each/empty/12 in literal and cell
           positions. Numeric literal/reference formulas are also checked.

Calc's side comes from the bar's own route: LibreOffice 24.2.7.2 headless,
one fresh document per code (no two codes share a document, so a code never
takes an earlier code's case), the code added through the API with locale
en-US, the values set as doubles, TEXT() as formulas in the same document,
stored with the CSV filter's "as shown" options.

Prints a DIFF line per difference, `examined=N differ=K` per verdict and
part, and the totals `examined=N` and `differ=K`.  Exit 1 when K > 0 or a
population is wrong; exit 2 when LibreOffice or its Python bridge is missing.
Usage: tests/diff_vs_format.py [sheet.eigs]   (default: this tree's)
"""
import argparse, csv, json, os, random, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True  # importing the table tools must not leave tests/__pycache__
from behaviour_table import lua_quote, run_capped  # noqa: E402
import format_code_calc as bar  # noqa: E402

EIGS = os.environ.get("EIGENSCRIPT", "eigenscript")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOFFICE = next((b for b in ("soffice", "libreoffice") if shutil.which(b)), None)
SEED = 103
PER_CLASS = 6
# What eigen-sheet shows for a code it refuses, in a formatted cell and in
# TEXT(): the token Calc itself shows when it cannot format a value.
REFUSAL = "#FMT"
# The codes earlier rounds of #103 crossed with VALUES (the behaviour table's
# nine and the brief's additions), kept so the cross does not shrink.
LEGACY = ["0.00", "0.00%", "0.00E+00", "0.000E+00", "0.0E+000", "##0.0E+0", "#,##0.00",
          "$#,##0.00", "0.00;[RED]-0.00", "0%", "#,##0", "0.0", "0.000", "0.00e+00",
          "0.000e+00", "##0.0e+0", "000.00", "00000", "#.##", "#.00", "0.##", "#",
          "0.00;[Blue]-0.00", "00.0E+00"]
# The third review's regression: the first `e` anywhere was read as the
# exponent (Calc: 1234.50 each). Not a bar code; measured live.
REGRESSION = ['0.00 "each"']
# The en-US built-in scientific codes in another letter case, which Calc
# answers with the built-in (E), and a near code it does not (keeps e).
BUILTIN = ["0.00e+00", "0.00e+000", "##0.00e+00", "##0.0e+00"]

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


def tsv_rows(include_formulas=False):
    """[(key, code, value, calc)] from the bar's TSV; calc is the text, or None
    for REJECTED."""
    lines = open(bar.TSV, encoding="utf-8").read().split("\n")
    assert lines[0] == "key\tcode\tvalue\tcalc", "TSV header changed"
    out = []
    for l in lines[1:]:
        if not l:
            continue
        k, c, v, a = bar.parse_record(l)
        if bar.formula_value(v) and not include_formulas:
            continue
        out.append((k, c, v, None if a == "REJECTED" else json.loads(a)))
    return out


def protected(code):
    """An `e`/`E` inside quotes or after a backslash, or a `[$` bracket."""
    if "[$" in code:
        return True
    i, quoted = 0, False
    while i < len(code):
        ch = code[i]
        if ch == '"':
            quoted = not quoted
        elif quoted and ch in "eE":
            return True
        elif not quoted and ch == "\\" and i + 1 < len(code):
            if code[i + 1] in "eE":
                return True
            i += 1
        i += 1
    return False


def cross_codes(classes, verdict):
    """The cross population's codes, each with the set that brought it in."""
    support = [r["key"] for r in classes if r["verdict"] == "SUPPORT"]
    rng = random.Random("%d-codes" % SEED)
    named = {}
    effective = bar.code_verdicts(classes)
    for key in support:
        codes = [c for c in bar.generated(key) if effective[c] == "SUPPORT"]
        for c in codes:
            if protected(c):
                named.setdefault(c, "protected:" + key)
        rest = [c for c in codes if c not in named]
        for c in rng.sample(rest, min(PER_CLASS, len(rest))):
            named.setdefault(c, "sample:" + key)
    for c in LEGACY:
        named.setdefault(c, "legacy")
    for c in REGRESSION:
        named.setdefault(c, "regression")
    for c in BUILTIN:
        named.setdefault(c, "builtin")
    return named


# ---- eigen-sheet's side ------------------------------------------------------

def eigen_program(batch, with_status=False):
    lines = ["import sheet", "s is sheet.new_sheet of null"]
    for i, (v, c, p) in enumerate(batch, 1):
        if p in ("text-format", "text-reference"):
            argument = v
            if p == "text-reference":
                raw = "=" + v if v.startswith('"') else v
                lines.append('sheet.set_cell of [s, "B%d", "%s"]' % (i, lua_quote(raw)))
                argument = "B%d" % i
            f = '=TEXT(%s,"%s")' % (argument, c.replace('"', '""'))
            lines.append('sheet.set_cell of [s, "A%d", "%s"]' % (i, lua_quote(f)))
        else:
            cell = json.loads(v) if v.startswith('"') else v   # a text cell holds the text
            if p == "text-cell-format":
                cell = "=" + v  # preserve text type for empty/numeric text
            lines.append('sheet.set_cell of [s, "A%d", "%s"]' % (i, lua_quote(cell)))
            lines.append('sheet.set_format of [s, "A%d", "%s"]' % (i, lua_quote(c)))
    lines.append("sheet.recalc of s")
    for i, (_v, code, _p) in enumerate(batch, 1):
        if with_status:
            lines.append('print of (json_encode of {"status": sheet.format_status of "%s", "display": sheet.display of [s, "A%d"]})' % (lua_quote(code), i))
        else:
            lines.append('print of (json_encode of (sheet.display of [s, "A%d"]))' % i)
    return "\n".join(lines) + "\n"


def _eigen_outputs(all_cells, sheet_src, batch=256, with_status=False):
    """display() for each (value, code, position); "HANG"/"CRASH" for a cell
    that cannot finish on its own."""
    base = os.environ.get("TMPDIR", "/tmp/es103-fr3")
    os.makedirs(base, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="eigen-sheet-format-", dir=base)
    try:
        md = os.path.join(tmp, "eigs_modules", "sheet"); os.makedirs(md)
        shutil.copy(sheet_src, os.path.join(md, "sheet.eigs"))
        for f in ("pdf.eigs", "eigs.json"):
            shutil.copy(os.path.join(REPO, f), md)
        app = os.path.join(tmp, "app.eigs")

        def run(part, secs):
            open(app, "w", encoding="utf-8").write(eigen_program(part, with_status))
            rc, out = run_capped(EIGS, app, tmp, secs)
            lines = out.split("\n")[:len(part)] if rc == 0 else []
            try:
                decoded = [json.loads(l) for l in lines]
            except (ValueError, TypeError):
                return "bad", []
            if with_status:
                if any(not isinstance(l, dict) or set(l) != {"status", "display"}
                       or l["status"] not in ("accepted", "refused")
                       or not isinstance(l["display"], str) for l in decoded):
                    return "bad", []
            elif any(not isinstance(l, str) for l in decoded):
                return "bad", []
            return rc, decoded

        got = []
        for b0 in range(0, len(all_cells), batch):
            part = all_cells[b0:b0 + batch]
            rc, lines = run(part, 300)
            if rc != 0 or len(lines) != len(part):
                lines = []
                for one in part:
                    orc, ol = run([one], 30)
                    lines.append("HANG" if orc == "timeout" else (ol[0] if orc == 0 and ol else "CRASH"))
            got += lines
        return got
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def eigen_values(all_cells, sheet_src, batch=256):
    return _eigen_outputs(all_cells, sheet_src, batch)


def eigen_observations(all_cells, sheet_src, batch=256):
    """Public status plus real cell/TEXT display, transported losslessly."""
    return [(item["status"], item["display"]) if isinstance(item, dict) else (item, item)
            for item in _eigen_outputs(all_cells, sheet_src, batch, with_status=True)]


def check_bar(sheet_src):
    """The real recorded-bar check, shared by the full gate and plants."""
    classes = bar.class_rows(open(bar.DOC, encoding="utf-8").read())
    verdicts = bar.code_verdicts(classes)
    rows = tsv_rows()
    assert [(k, c, v) for k, c, v, _a in rows] == bar.population(classes)
    cells, expected = [], []
    for key, code, value, answer in rows:
        vd = verdicts[code]
        positions = ("cell-format", "text-format") if vd != "SUPPORT" else ("cell-format",)
        for position in positions:
            cells.append((value, code, position))
            expected.append((vd, answer if vd == "SUPPORT" else REFUSAL, key))
    observations = eigen_observations(cells, sheet_src)
    assert len(observations) == len(cells) > 0
    differ = status_violations = 0
    counts = {"SUPPORT": [0, 0], "REFUSE": [0, 0]}
    for (value, code, position), (vd, answer, key), (status, shown) in zip(cells, expected, observations):
        want_status = "accepted" if vd == "SUPPORT" else "refused"
        bad_status = status != want_status
        bad_display = shown != answer
        status_violations += bad_status
        differ += bad_display
        counts[vd][0] += 1
        counts[vd][1] += bool(bad_status or bad_display)
        if bad_status or bad_display:
            print("DIFF bar:%s | %s | %s | %s | status=%s expected-status=%s eigen=%s calc=%s" %
                  (key, show(code), value, position, status, want_status, show(shown), show(answer)))
    for vd, (n, d) in counts.items():
        print("bar-only %s examined=%d differ=%d" % (vd, n, d))
    print("bar-only: examined=%d status-violations=%d differ=%d" % (len(cells), status_violations, differ))
    return status_violations + differ


# ---- Calc's side: the bar's route, one fresh document per code --------------

def calc_values(codes, values, bar_values):
    """{code: (cell texts, TEXT() texts, bar-value cell texts)} from one
    LibreOffice session; a code Calc rejects gives None for every text."""
    import uno
    from com.sun.star.beans import PropertyValue
    from com.sun.star.lang import Locale

    def prop(n, v):
        p = PropertyValue(); p.Name = n; p.Value = v
        return p

    base = os.environ.get("TMPDIR", "/tmp/es103-fr3")
    os.makedirs(base, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="diff-vs-format-calc-", dir=base)
    pipe = "dvf%d" % os.getpid()
    env = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8")
    proc = subprocess.Popen([SOFFICE, "--headless", "--invisible", "--norestore", "--nolockcheck",
                             "-env:UserInstallation=file://" + os.path.join(tmp, "profile"),
                             "--accept=pipe,name=%s;urp;" % pipe],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env=env, start_new_session=True)
    out = {}
    try:
        lctx = uno.getComponentContext()
        res = lctx.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", lctx)
        ctx = None
        for _ in range(240):
            try:
                ctx = res.resolve("uno:pipe,name=%s;urp;StarOffice.ComponentContext" % pipe)
                break
            except Exception:
                time.sleep(0.5)
        assert ctx is not None, "LibreOffice did not answer on its pipe"
        desk = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        loc = Locale("en", "US", "")
        n = len(values)
        for g, code in enumerate(codes):
            bv = bar_values.get(code, [])
            doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, (prop("Hidden", True),))
            nf = doc.NumberFormats
            sh = doc.Sheets.getByIndex(0)
            try:
                k = nf.queryKey(code, loc, False)
                key = k if k != -1 else nf.addNew(code, loc)
            except Exception as e:
                if "MalformedNumberFormat" not in type(e).__name__ + repr(e):
                    raise
                key = None
            if key is None:
                doc.close(True)
                out[code] = ([None] * n, [None] * n, [None] * len(bv))
                continue
            col_a = sh.getCellRangeByPosition(0, 0, 0, n - 1)
            col_a.setDataArray(tuple((float(v),) for v in values))
            col_a.NumberFormat = key
            q = code.replace('"', '""')
            sh.getCellRangeByPosition(1, 0, 1, n - 1).setFormulaArray(
                tuple(('=TEXT(%s;"%s")' % (v, q),) for v in values))
            for r, v in enumerate(bv):
                cell = sh.getCellByPosition(2, r)
                if v.startswith('"'):
                    cell.setString(json.loads(v))
                else:
                    cell.setValue(float(v))
                cell.NumberFormat = key
            doc.calculateAll()
            path = os.path.join(tmp, "shown%d.csv" % g)
            doc.storeToURL("file://" + path, (prop("FilterName", bar.SHOWN_FILTER),
                                               prop("FilterOptions", bar.SHOWN_OPTIONS)))
            doc.close(True)
            grid = list(csv.reader(open(path, newline="", encoding="utf-8")))
            os.unlink(path)
            at = lambda r, c: grid[r][c] if r < len(grid) and c < len(grid[r]) else None
            out[code] = ([at(r, 0) for r in range(n)], [at(r, 1) for r in range(n)],
                         [at(r, 2) for r in range(len(bv))])
        try:
            desk.terminate()
        except Exception:
            pass
    finally:
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            proc.wait()
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def show(s):
    return "<none>" if s is None else json.dumps(s, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", nargs="?", default=os.path.join(REPO, "sheet.eigs"))
    parser.add_argument("--bar-only", action="store_true")
    args = parser.parse_args()
    sheet_src = args.sheet
    bar_differ = check_bar(sheet_src)
    from format_code_text_args import check_recorded
    bar_differ += check_recorded(sheet_src)
    if args.bar_only:
        raise SystemExit(bool(bar_differ))
    try:
        import uno  # noqa: F401
    except ImportError:
        print("diff_vs_format: SKIP (no LibreOffice Python bridge)"); sys.exit(2)
    if SOFFICE is None:
        print("diff_vs_format: SKIP (no LibreOffice)"); sys.exit(2)

    # The bar: each TSV row's verdict comes from its class row; the TSV and
    # the document's derived population must hold the same rows, in order.
    classes = bar.class_rows(open(bar.DOC, encoding="utf-8").read())
    verdict = {r["key"]: r["verdict"] for r in classes}
    code_verdict = bar.code_verdicts(classes)
    rows = tsv_rows()
    derived = bar.population(classes)
    if [(k, c, v) for k, c, v, _a in rows] != derived or not rows:
        print("diff_vs_format: TSV rows (%d) are not the document's population (%d)" %
              (len(rows), len(derived)))
        sys.exit(1)
    if ({k for k, _c, _v in derived} != {k for k, _c, _v, _a in rows}
            or set(verdict.values()) != set(bar.VERDICTS)):
        print("diff_vs_format: class keys or verdicts of the document and the TSV differ")
        sys.exit(1)

    cells, expect, where = [], [], []
    skipped = {k: set() for k, vd in verdict.items() if vd == "OUT OF SCOPE"}
    for k, c, v, a in rows:
        vd = code_verdict[c]
        if vd == "OUT OF SCOPE":
            skipped.setdefault(k, set()).add(c)
            continue
        positions = ["cell-format"]
        if vd == "REFUSE":
            positions.append("text-format")
        for p in positions:
            cells.append((v, c, p))
            expect.append(a if vd == "SUPPORT" else REFUSAL)
            where.append(("bar", vd, k))

    named = cross_codes(classes, verdict)
    codes = list(named)
    sets = {}
    for c in codes:
        sets[named[c].split(":")[0]] = sets.get(named[c].split(":")[0], 0) + 1
    bar_values = {}
    for k, c, v, _a in rows:
        if c in named and verdict[k] == "SUPPORT":
            bar_values.setdefault(c, []).append(v)
    print("diff_vs_format: seed=%d values=%d cross-codes=%d (%s) per-class=%d refusal=%s sheet=%s" %
          (SEED, len(VALUES), len(codes), " ".join("%s=%d" % kv for kv in sorted(sets.items())),
           PER_CLASS, REFUSAL, os.path.relpath(sheet_src, REPO)))
    for k in sorted(skipped):
        print("skip OUT OF SCOPE %s codes=%d: %s" % (k, len(skipped[k]), " ".join(sorted(skipped[k]))))
    n_bar = len(cells)
    for c in codes:
        for v in VALUES:
            for p in ("text-format", "cell-format"):
                cells.append((v, c, p))
                where.append(("cross", named[c], c))

    calc = calc_values(codes, VALUES, bar_values)
    if set(calc) != set(codes):
        print("diff_vs_format: Calc answered %d of %d codes" % (len(calc), len(codes)))
        sys.exit(1)
    # The live channel must be the bar's: a sampled bar code's live answers
    # on the bar's values equal the TSV's.
    live_examined = live_differ = 0
    tsv_answer = {(c, v): a for k, c, v, a in rows}
    for c, vs in bar_values.items():
        for v, got in zip(vs, calc[c][2]):
            live_examined += 1
            if got != tsv_answer[(c, v)]:
                live_differ += 1
                print("LIVE-DIFF %s | %s | live=%s | tsv=%s" % (show(c), v, show(got),
                                                                show(tsv_answer[(c, v)])))
    for c in codes:
        texts, cellf, _b = calc[c]
        for v_i in range(len(VALUES)):
            expect.append(texts[v_i]); expect.append(cellf[v_i])
    eigen = eigen_values(cells, sheet_src)

    tally = {}
    examined = differ = 0
    for (v, c, p), e, k, w in zip(cells, eigen, expect, where):
        examined += 1
        group = ("bar " + w[1]) if w[0] == "bar" else ("cross " + w[1].split(":")[0])
        t = tally.setdefault(group, [0, 0])
        t[0] += 1
        cls = tally.setdefault("class " + w[2] if w[0] == "bar" else "class " + w[1], [0, 0])
        cls[0] += 1
        if e != k:
            differ += 1; t[1] += 1; cls[1] += 1
            print("DIFF %s | %s | %s | %s | eigen=%s | calc=%s" %
                  (w[0] + ":" + (w[2] if w[0] == "bar" else w[1]), show(c), v, p, show(e),
                   REFUSAL + " (refused)" if (w[0] == "bar" and w[1] == "REFUSE") else show(k)))
    for g in sorted(tally):
        print("%-28s examined=%d differ=%d" % (g, tally[g][0], tally[g][1]))
    print("live (bar codes on the live channel) examined=%d differ=%d" % (live_examined, live_differ))
    want = n_bar + len(codes) * len(VALUES) * 2
    ok = (examined == want == len(eigen) == len(expect) > 0 and live_examined > 0
          and all(tally.get("bar " + vd, [0])[0] > 0 for vd in ("SUPPORT", "REFUSE")))
    print("examined=%d" % examined)
    if not ok:
        print("diff_vs_format: examined %d, expected %d (eigen %d, calc %d), live %d" %
              (examined, want, len(eigen), len(expect), live_examined))
        sys.exit(1)
    print("differ=%d" % (differ + live_differ + bar_differ))
    sys.exit(1 if differ or live_differ or bar_differ else 0)


if __name__ == "__main__":
    main()
