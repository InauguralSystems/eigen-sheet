#!/usr/bin/env python3
"""Frozen behaviour table: every formula template x every value kind x
{cell, range, literal}, as main computes it and as LibreOffice Calc does.

  tests/behaviour_table.py --freeze <main-sheet.eigs> <eigenscript>
      Evaluates every row with that sheet.eigs and runtime (main's sheet.eigs
      on the v0.48.0 release when the table is frozen) and with headless
      Calc's displayed text, and writes tests/behaviour_table.tsv.
  tests/behaviour_table.py --freeze-formats <main-sheet.eigs> <eigenscript>
      Freezes only the formatter matrix, preserving every prior row byte for
      byte (apart from the status-row IDs displaced by the inserted rows).
  tests/behaviour_table.py --refreeze-format-calc
      Rewrites only the `calc` column of the cell-format rows, from the text
      Calc displays (the CSV filter's "save cell contents as shown").
  tests/behaviour_table.py --refreeze-calc-shown
      Rewrites only `calc` for every non-status row from Calc's displayed text.
  tests/behaviour_table.py [--check]
      Evaluates every row with this tree's sheet.eigs on $EIGENSCRIPT and
      compares it with the table's `main` column. A row may differ from main
      only when tests/behaviour_changes.tsv lists it with the new value; that
      file says why (usually: the new value is Calc's). Exit 1 on any other
      difference, on a listed change that did not happen, or on a row count
      that is not the table's.

Why: three review-driven fix rounds on #103 each fixed their targets and
changed a result elsewhere. A frozen table makes a change in any cell show at
once, whether or not a review looked there.

Columns of behaviour_table.tsv: id, formula, kind, position, main, calc.
`main` is eigen-sheet's display text; `calc` is the text Calc displays for
every non-status row (the shown-text CSV filter). A row
where they differ is information, not a failure: the table freezes main.
The status-bar rows (position `status`) have no Calc column (`-`): Calc has
no status bar. Each runs in its own process, because a crash there must not
stop the other rows; a crash is recorded as `CRASH`.
"""
import csv, glob, os, re, shutil, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(REPO, "tests", "behaviour_table.tsv")
CHANGES = os.path.join(REPO, "tests", "behaviour_changes.tsv")
SOFFICE = next((b for b in ("libreoffice", "soffice", "localc") if shutil.which(b)), None)

# Exceptions to Calc equality must name one of these bounds as a whole token.
# Each bound declares the quantity being bounded. Dedicated branches below
# enforce witness-based exceptions; generic entries declare a value and answer.
BOUNDS = [
    {"name": "REPT_ALLOCATION_LIMIT", "quantity": "REPT result characters",
     "value": 1000000, "answer": "#VALUE!",
     "reason": "REPT refuses results above one million characters to bound allocation"},
    {"name": "MAIN_HANG_ANSWERS", "quantity": "frozen main result",
     "value": "HANG", "answer": "#VALUE!",
     "reason": "a formula which hung on main now returns an answer"},
    {"name": "MAIN_CRASH_ANSWERS", "quantity": "frozen main result",
     "value": "CRASH", "answer": "Sum: 1e+19   Average: 5000000000000000000   Count: 2",
     "reason": "a formula which crashed on main now returns an answer"},
    {"name": "STATUS_SUM_OVERFLOW", "quantity": "selection's exact sum",
     "value": 1.7976931348623157e308,
     "answer": "Sum: #NUM!   Average: #NUM!",
     "reason": "the selection's exact sum exceeds the largest finite double"},
    {"name": "TEXT_ARG_COERCION_DISPLAY", "quantity": "display of the same literal's VALUE witness",
     "reason": "display-only change while Calc refuses aggregate text coercion (#116)"},
]


def normalize_calc_number(value):
    """Spell Calc CSV numbers as eigen-sheet displays them.

    The stated cases are: lowercase the exponent marker, retain an explicit
    exponent sign, and remove leading zeroes from the exponent. Non-numbers
    (including formatted numbers containing currency, commas or percent) are
    unchanged.
    """
    match = re.fullmatch(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+))[Ee]([+-]?)(\d+)", value)
    if not match:
        return value
    mantissa, sign, exponent = match.groups()
    exponent = exponent.lstrip("0") or "0"
    return "%se%s%s" % (mantissa, sign, exponent)


def is_error(value):
    return value.startswith("#") or value.startswith("Err:")


def reason_names_bound(reason, name):
    return re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(name), reason) is not None


def rept_result_length(row):
    """Return REPT's requested result length for behaviour-table formulas."""
    formula = row.get("formula", "")
    match = re.search(r'REPT\("((?:[^"]|"")*)",([^\)]+)\)', formula)
    if not match:
        return None
    text, count_arg = match.groups()
    text = text.replace('""', '"')
    count_arg = count_arg.strip()
    if count_arg.startswith('"') and count_arg.endswith('"'):
        count_arg = count_arg[1:-1]
    cell = re.fullmatch(r"(K\d+)(?::\1)?", count_arg)
    if cell:
        raw_by_cell = {kind[1]: kind[2] for kind in KINDS}
        count_arg = raw_by_cell.get(cell.group(1))
        if count_arg is None:
            return 0
        if count_arg.startswith("="):
            count_arg = count_arg[2:-1] if count_arg.startswith('="') else count_arg[1:]
    try:
        # This mirrors floor(_to_num(...)) and the subsequent multiplication
        # by the character length in sheet.eigs.
        import math
        return len(text) * math.floor(float(count_arg))
    except (TypeError, ValueError, OverflowError):
        return None


def ledger_accepts(change, row, table_by_formula):
    new, calc = change["new"], row["calc"]
    for bound in BOUNDS:
        if reason_names_bound(change["reason"], bound["name"]):
            if bound["name"] == "TEXT_ARG_COERCION_DISPLAY":
                # This exception never uses a generic answer, normalization,
                # or another ledger entry: the frozen VALUE row is its witness.
                match = re.fullmatch(r'=(SUM|AVERAGE|MIN|MAX|MEDIAN)\(("(?:[^"]|"")*")\)',
                                     row.get("formula", ""))
                if (not re.search(r"#\d+", change["reason"])
                        or row.get("position") != "literal" or not match):
                    return False
                witness = table_by_formula.get(('=VALUE(%s)' % match.group(2), "literal"))
                return (witness is not None and not is_error(witness["calc"])
                        and is_error(calc) and not is_error(row["main"])
                        and row["main"] == witness["main"]
                        and new == witness["calc"])
            if bound["name"] == "STATUS_SUM_OVERFLOW":
                match = re.fullmatch(r"status\(K(\d+):K(\d+)\)", row.get("formula", ""))
                if not match or not new.startswith(bound["answer"] + "   Count: "):
                    return False
                frozen_count = re.search(r"   Count: (\d+)$", row.get("main", ""))
                if not frozen_count or not new.endswith("   Count: " + frozen_count.group(1)):
                    return False
                lo, hi = sorted(map(int, match.groups()))
                raw = {int(kind[1][1:]): kind[2] for kind in KINDS if kind[2] is not None}
                try:
                    from decimal import Decimal
                    exact = Decimal(0)
                    for i in range(lo, hi + 1):
                        if i in raw and not raw[i].startswith("="):
                            try:
                                exact += Decimal(raw[i])
                            except Exception:
                                pass
                except Exception:
                    return False
                return exact > Decimal(str(bound["value"]))
            if new != bound["answer"]:
                return False
            if bound["name"] == "REPT_ALLOCATION_LIMIT":
                length = rept_result_length(row)
                return length is not None and length > bound["value"]
            return row["main"] == bound["value"]
    # A formatter row's calc is the text Calc displays for that format code:
    # exponent case and digit count are part of the answer, so match it byte
    # for byte. Other formula rows retain the existing lowercase tolerance.
    if row.get("position") in ("text-format", "cell-format"):
        return new == calc
    if new == calc:
        return True
    if new == normalize_calc_number(calc):
        return True
    if is_error(new) and is_error(calc):
        return True
    return False


def ledger_plants():
    """Deliberately bad ledger rows, each paired with a clean control."""
    _header, table = load(TABLE)
    by_id = {row["id"]: row for row in table}
    table_by_formula = {(row["formula"], row["position"]): row for row in table}
    coercion_reason = ("TEXT_ARG_COERCION_DISPLAY: shows what Calc shows for =VALUE of the same literal; "
                       "Calc refuses the text, #116")
    controls_and_plants = [
        ({"new": "1e+308", "reason": "Calc value"},
         {"new": "1e+309", "reason": "one character off"},
         {"id": "plant-number", "main": "old", "calc": "1E+308"}),
        ({"new": "42", "reason": "Calc value"},
         {"new": "#VALUE!", "reason": "error against number"},
         {"id": "plant-error", "main": "old", "calc": "42"}),
        ({"new": "Sum: 1e+19   Average: 5000000000000000000   Count: 2",
          "reason": "MAIN_CRASH_ANSWERS"},
         {"new": "answer", "reason": "UNKNOWN_BOUND"},
         {"id": "plant-bound", "main": "CRASH", "calc": "-"}),
        ({"new": "x", "reason": "Calc value"},
         {"new": "#VALUE!", "reason": "REPT_ALLOCATION_LIMIT"},
         {"id": "plant-rept-in-bound", "formula": '=REPT("x",1)',
          "main": "x", "calc": "x"}),
        ({"new": "#VALUE!", "reason": "REPT_ALLOCATION_LIMIT"},
         {"new": "definitely-wrong", "reason": "REPT_ALLOCATION_LIMIT"},
         {"id": "plant-rept-wrong-answer", "formula": '=REPT("xy",500001)',
          "main": "HANG", "calc": "Err:502"}),
        ({"new": "#VALUE!", "reason": "REPT_ALLOCATION_LIMIT"},
         {"new": "definitely-wrong", "reason": "NOT_REPT_ALLOCATION_LIMIT"},
         {"id": "plant-rept-bound-name", "formula": '=REPT("xy",500001)',
          "main": "HANG", "calc": "Err:502"}),
        ({"new": "Sum: #NUM!   Average: #NUM!   Count: 2",
          "reason": "STATUS_SUM_OVERFLOW"},
         {"new": "Sum: 1e+308   Average: #NUM!   Count: 2",
          "reason": "STATUS_SUM_OVERFLOW"},
         {"id": "plant-status-overflow", "formula": "status(K11:K12)",
          "main": "Sum: 1e+308   Average: 5e+307   Count: 2", "calc": "-"}),
        ({"new": "1.2E+003", "reason": "Calc value"},
         {"new": "1.2e+3", "reason": "lowercase e, exponent digits dropped"},
         {"id": "plant-format-exponent", "formula": '=TEXT(1234.5,"0.0E+000")',
          "position": "text-format", "main": "old", "calc": "1.2E+003"}),
        ({"new": "#FMT", "reason": "Calc value"},
         {"new": "#VALUE!", "reason": "another error where Calc displays #FMT"},
         {"id": "plant-format-error", "formula": 'format(1E308,"0.00%")',
          "position": "cell-format", "main": "old", "calc": "#FMT"}),
    ]
    for name, cid, clean, wrong, reason in [
        ("plant-shown-value-spelling", "325", "1E-15", "1E-015", "Calc displays 1E-15"),
        ("plant-shown-fixed", "427", "3.16227766016838E-08", "0.0000000316227766016838",
         "Calc displays 3.16227766016838E-08"),
        ("plant-coercion-wrong-display", "837", "1E-15", "1E-14", coercion_reason),
        ("plant-coercion-two-args", "871", by_id["871"]["calc"], "1", coercion_reason),
        ("plant-coercion-calc-not-error", "973", by_id["973"]["calc"], "2", coercion_reason),
        ("plant-coercion-no-issue", "837", "1E-15", "1E-15",
         coercion_reason.replace(", #116", "")),
    ]:
        row = dict(by_id[cid], id=name)
        controls_and_plants.append((
            {"new": clean, "reason": coercion_reason if cid == "837" else "Calc displays " + clean},
            {"new": wrong, "reason": reason}, row))
    for control, plant, row in controls_and_plants:
        if not ledger_accepts(control, row, table_by_formula):
            raise AssertionError("ledger plant clean control failed: " + row["id"])
        if ledger_accepts(plant, row, table_by_formula):
            raise AssertionError("ledger plant was not red: " + row["id"])
        print("PLANT-RED LEDGER-WRONG id=%s new=%s calc=%s" %
              (row["id"], plant["new"], row["calc"]))

# Input cells, one per value kind. `literal` is the same value written inside
# a formula; None means the kind has no literal form.
KINDS = [
    # kind,          cell, raw cell content,      xlsx value,            literal
    ("int",          "K1", "5",                   5,                     "5"),
    ("large_int",    "K2", "5000000000",          5000000000,            "5000000000"),
    ("float",        "K3", "1.5",                 1.5,                   "1.5"),
    ("neg_float",    "K4", "-2.5",                -2.5,                  "-2.5"),
    # Text that looks like a number: a formula giving text, in both engines
    # (a cell holding 12 is a number in both).
    ("num_text",     "K5", '="12"',               '="12"',               '"12"'),
    ("long_num_text", "K6", '="1234567890123456"', '="1234567890123456"', '"1234567890123456"'),
    ("tiny_num_text", "K7", '="0.000000000000001"', '="0.000000000000001"', '"0.000000000000001"'),
    ("text",         "K8", "abc",                 "abc",                 '"abc"'),
    ("error",        "K9", "=1/0",                "=1/0",                "1/0"),
    ("empty",        "K10", None,                 None,                  None),
    ("huge",         "K11", "1E308",              1e308,                 "1E308"),
    # a second huge cell, so a selection of two overflows its sum (#103's stop, defect 1)
    ("huge2",        "K12", "1E308",              1e308,                 None),
]

# Status-only literals: their sum exceeds int64 but is finite as a float.
STATUS_CELLS = [("K13", "5000000000000000000"), ("K14", "5000000000000000000")]

SPECIAL_ROWS = [('=TEXT(-1E308,"0.00")', "neg_huge", "literal")]

# The formatter matrix deliberately crosses each supported number-format shape
# with values on both sides of the overflow boundary that prompted review #3.
# `cell-format` rows exercise display() rather than reaching the shared helper
# only through TEXT().
FORMAT_VALUES = [
    ("huge", "1E308", 1e308),
    ("neg_huge", "-1E308", -1e308),
    ("tiny", "0.000000000000001", 1e-15),
    ("ordinary", "1234.5", 1234.5),
    ("very_small", "0.000000000000001", 1e-15),
    ("carry", "9.999", 9.999),
    ("negative_zero", "-0.004", -0.004),
]
FORMAT_CODES = [
    ("fixed", "0.00"),
    ("percent", "0.00%"),
    ("scientific", "0.00E+00"),
    ("scientific_3dp", "0.000E+00"),
    ("scientific_3exp", "0.0E+000"),
    ("scientific_hash", "##0.0E+0"),
    ("thousands", "#,##0.00"),
    ("currency", "$#,##0.00"),
    ("negative_section", "0.00;[RED]-0.00"),
]


def format_rows():
    out = []
    for kind, literal, _value in FORMAT_VALUES:
        for _shape, code in FORMAT_CODES:
            out.append(('=TEXT(%s,"%s")' % (literal, code), kind, "text-format"))
            out.append(('format(%s,"%s")' % (literal, code), kind, "cell-format"))
    return out

# Formula templates; {} is the argument under test.
TEMPLATES = [
    "{}", "{}+1", "{}*2", "-{}", "{}/2", "{}^2", '{}&"x"', "{}=12", "{}>1",
    "ABS({})", "INT({})", "SIGN({})", "SQRT({})", "TRUNC({})", "ROUND({},2)", "ROUND(2.567,{})",
    "ROUNDUP({},1)", "ROUNDDOWN({},1)", "CEILING({},1)", "FLOOR({},1)", "MOD({},3)", "MOD(7,{})",
    "POWER({},2)", "POWER(2,{})",
    "SUM({})", "SUM({},1)", "PRODUCT({})", "PRODUCT({},2)", "COUNT({})", "COUNT({},1)",
    "COUNTA({})", "COUNTBLANK({})", "AVERAGE({})", "AVERAGE({},1)", "MIN({})", "MAX({})",
    "MEDIAN({})", "STDEV({},1)", "VAR({},1)", "SUMPRODUCT({})",
    'COUNTIF({},">1")', 'SUMIF({},">1")', 'AVERAGEIF({},">1")',
    "LEN({})", "UPPER({})", "LOWER({})", "TRIM({})", "LEFT({},2)", 'LEFT("hello",{})',
    'RIGHT("hello",{})', 'MID("hello",{},2)', 'REPT("ab",{})', "LEN(REPT(\"ab\",{}))", "VALUE({})",
    'TEXT({},"0.00")', 'CONCATENATE({},"y")', "EXACT({},12)", "CHAR({})", "CODE({})",
    "IF({},1,2)", "IFERROR({},7)", "IFNA({},7)", "NOT({})", "AND({},1)", "OR({},0)",
    "ISNUMBER({})", "ISTEXT({})", "ISERROR({})", "ISBLANK({})", "ISEVEN({})", "TYPE({})",
    "DATE({},1,1)", "YEAR({})", "MATCH({},K1:K12,0)", "INDEX(K1:K12,{})",
]


def lua_quote(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def rows():
    out = []
    for t in TEMPLATES:
        for kind, cell, _raw, _x, lit in KINDS:
            out.append((t.format(cell), kind, "cell"))
            out.append((t.format(cell + ":" + cell), kind, "range"))
            if lit is not None:
                out.append((t.format(lit), kind, "literal"))
    seen = set(); uniq = []
    for f, k, p in out:
        if (f, k, p) not in seen:
            seen.add((f, k, p)); uniq.append(("=" + f, k, p))
    return uniq + SPECIAL_ROWS + format_rows()


# Status bar: the renderer's own expression (sheet.eigs run loop) over a
# selection of each kind and of two kinds together.
STATUS_SELECTIONS = [(k[1], k[1], k[0]) for k in KINDS] + [
    ("K1", "K2", "int+large_int"), ("K11", "K12", "huge+huge2"), ("K1", "K12", "all"),
    ("K3", "K4", "float+neg_float"), ("K13", "K14", "two_5e18")]
# load_file, not import: the renderer's _fmt is not exported.
STATUS_APP = r'''load_file of "eigs_modules/sheet/sheet.eigs"
s is new_sheet of null
%s
recalc of s
local stats is range_stats of [s, %d, %d, %d, %d]
if stats.count > 0:
    local avg is stats.sum / stats.count
    print of ("Sum: " + (_fmt of stats.sum) + "   Average: " + (_fmt of avg) + "   Count: " + (str of stats.count))
else:
    print of "empty"
'''


def input_lines(include_status=False):
    out = []
    for _k, cell, raw, _x, _l in KINDS:
        if raw is not None:
            out.append('sheet.set_cell of [s, "%s", "%s"]' % (cell, lua_quote(raw)))
    if include_status:
        for cell, raw in STATUS_CELLS:
            out.append('sheet.set_cell of [s, "%s", "%s"]' % (cell, raw))
    return out


def col_row(a):
    i = 0
    while a[i].isalpha(): i += 1
    c = 0
    for ch in a[:i]: c = c * 26 + (ord(ch) - 64)
    return c - 1, int(a[i:]) - 1


def run_dir(sheet_src, tmp):
    md = os.path.join(tmp, "run", "eigs_modules", "sheet"); os.makedirs(md, exist_ok=True)
    shutil.copy(sheet_src, os.path.join(md, "sheet.eigs"))
    for extra in ("pdf.eigs", "eigs.json"):
        shutil.copy(os.path.join(REPO, extra), md)
    return os.path.join(tmp, "run")


MEM_CAP = 1536 * 1024 * 1024  # address-space cap per run: a 4 GB box must not swap on REPT("ab",5E9)


def _cap():
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (MEM_CAP, MEM_CAP))


def run_capped(eigs, app, cwd, secs):
    try:
        r = subprocess.run([eigs, app], cwd=cwd, capture_output=True, text=True, timeout=secs,
                           preexec_fn=_cap)
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return "timeout", ""


def one_row(eigs, rd, formula):
    lines = ["import sheet", "s is sheet.new_sheet of null"] + input_lines()
    lines += ['sheet.set_cell of [s, "M1", "%s"]' % lua_quote(formula), "sheet.recalc of s",
              'print of (sheet.display of [s, "M1"])']
    app = os.path.join(rd, "one.eigs"); open(app, "w").write("\n".join(lines) + "\n")
    rc, out = run_capped(eigs, app, rd, 30)
    if rc == "timeout":
        return "HANG"
    first = out.split("\n")[0] if out else ""
    return first if rc == 0 else "CRASH"


def one_cell_format(eigs, rd, literal, code):
    lines = ["import sheet", "s is sheet.new_sheet of null",
             'sheet.set_cell of [s, "M1", "%s"]' % literal,
             'sheet.set_format of [s, "M1", "%s"]' % lua_quote(code),
             "sheet.recalc of s", 'print of (sheet.display of [s, "M1"])']
    app = os.path.join(rd, "one-format.eigs")
    open(app, "w").write("\n".join(lines) + "\n")
    rc, out = run_capped(eigs, app, rd, 30)
    if rc == "timeout":
        return "HANG"
    first = out.split("\n")[0] if out else ""
    return first if rc == 0 else "CRASH"


BATCH = 100  # rows per eigen-sheet process: one sheet's recalc grows faster than linearly


def eigen_values(sheet_src, eigs, table_rows):
    tmp = tempfile.mkdtemp(prefix="eigen-sheet-table-")
    try:
        rd = run_dir(sheet_src, tmp)
        got = []
        special_count = len(SPECIAL_ROWS) + len(format_rows())
        regular_rows = table_rows[:-special_count] if special_count else table_rows
        for b0 in range(0, len(regular_rows), BATCH):
            part = regular_rows[b0:b0 + BATCH]
            lines = ["import sheet", "s is sheet.new_sheet of null"] + input_lines()
            for i, (f, _k, _p) in enumerate(part, 1):
                lines.append('sheet.set_cell of [s, "M%d", "%s"]' % (i, lua_quote(f)))
            lines.append("sheet.recalc of s")
            for i in range(1, len(part) + 1):
                lines.append('print of (sheet.display of [s, "M%d"])' % i)
            app = os.path.join(rd, "app.eigs"); open(app, "w").write("\n".join(lines) + "\n")
            rc, out = run_capped(eigs, app, rd, 120)
            out = out.split("\n")[:len(part)]
            if rc != 0 or len(out) != len(part):
                # One row stops the batch (a hang, or a refusal that ends the
                # program): run the batch's rows one by one; the row that
                # cannot finish records HANG or CRASH as its value.
                out = [one_row(eigs, rd, f) for f, _k, _p in part]
            got += out
        got += [one_row(eigs, rd, f) for f, _k, _p in SPECIAL_ROWS]
        for kind, literal, _value in FORMAT_VALUES:
            for _shape, code in FORMAT_CODES:
                got.append(one_row(eigs, rd, '=TEXT(%s,"%s")' % (literal, code)))
                got.append(one_cell_format(eigs, rd, literal, code))
        status = []
        for a, b, kind in STATUS_SELECTIONS:
            c0, r0 = col_row(a); c1, r1 = col_row(b)
            sapp = os.path.join(rd, "status.eigs")
            status_input = input_lines(kind == "two_5e18")
            open(sapp, "w").write(STATUS_APP % ("\n".join(l.replace("sheet.set_cell", "set_cell") for l in status_input), c0, r0, c1, r1))
            src, sout = run_capped(eigs, sapp, rd, 60)
            v = "HANG" if src == "timeout" else (sout.strip() if src == 0 else "CRASH")
            status.append(("status(%s:%s)" % (a, b), kind, "status", v))
        return got, status
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def calc_values(table_rows):
    import openpyxl
    tmp = tempfile.mkdtemp(prefix="eigen-sheet-table-calc-")
    try:
        wb = openpyxl.Workbook(); ws = wb.active
        for _k, cell, _raw, x, _l in KINDS:
            if x is not None: ws[cell] = x
        format_lookup = {(kind, code): (literal, value)
                         for kind, literal, value in FORMAT_VALUES
                         for _shape, code in FORMAT_CODES}
        for i, (f, kind, position) in enumerate(table_rows, 1):
            cell = ws.cell(i, 13)
            if position == "cell-format":
                code = f[len('format(' + next(v[1] for v in FORMAT_VALUES if v[0] == kind) + ',"'):-2]
                cell.value = format_lookup[(kind, code)][1]
                cell.number_format = code
            else:
                cell.value = f
        wb.calculation.fullCalcOnLoad = True
        xlsx = os.path.join(tmp, "table.xlsx"); wb.save(xlsx)
        profile = "file://" + os.path.join(tmp, "profile")

        def export(name, filt):
            out = os.path.join(tmp, name); os.mkdir(out)
            subprocess.run([SOFFICE, "--headless", "--norestore", "--nolockcheck",
                            "-env:UserInstallation=" + profile, "--convert-to", filt,
                            "--outdir", out, xlsx], capture_output=True, timeout=600)
            csvs = glob.glob(os.path.join(out, "*.csv"))
            if not csvs: sys.exit("behaviour_table: LibreOffice produced no CSV")
            grid = list(csv.reader(open(csvs[0], newline="")))
            return [(grid[i][12] if i < len(grid) and len(grid[i]) > 12 else "")
                    for i in range(len(table_rows))]

        # Every row's oracle is the text Calc displays. Token 9 of the CSV
        # filter ("save cell contents as shown") preserves General notation,
        # exponent spelling, dates and explicit formats rather than values.
        return export("shown", "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,true")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def format_eigen_values(sheet_src, eigs):
    tmp = tempfile.mkdtemp(prefix="eigen-sheet-formats-")
    try:
        rd = run_dir(sheet_src, tmp)
        got = []
        for kind, literal, _value in FORMAT_VALUES:
            for _shape, code in FORMAT_CODES:
                got.append(one_row(eigs, rd, '=TEXT(%s,"%s")' % (literal, code)))
                got.append(one_cell_format(eigs, rd, literal, code))
        return got
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def esc(v): return v.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


def freeze(main_src, eigs):
    if SOFFICE is None: sys.exit("behaviour_table: no LibreOffice")
    tr = rows()
    main, status = eigen_values(main_src, eigs, tr)
    calc = calc_values(tr)
    with open(TABLE, "w") as fh:
        fh.write("id\tformula\tkind\tposition\tmain\tcalc\n")
        n = 0
        for (f, k, p), m, c in zip(tr, main, calc):
            n += 1; fh.write("%d\t%s\t%s\t%s\t%s\t%s\n" % (n, esc(f), k, p, esc(m), esc(c)))
        for f, k, p, m in status:
            n += 1; fh.write("%d\t%s\t%s\t%s\t%s\t-\n" % (n, esc(f), k, p, esc(m)))
    print("froze %d rows (%d formula, %d status) into %s" % (n, len(tr), len(status), TABLE))


def freeze_formats(main_src, eigs):
    if SOFFICE is None: sys.exit("behaviour_table: no LibreOffice")
    head, prior = load(TABLE)
    fr_all = format_rows()
    existing = {(r["formula"], r["kind"], r["position"]) for r in prior
                if r["position"] in ("text-format", "cell-format")}
    indices = [i for i, row in enumerate(fr_all) if row not in existing]
    if not indices:
        sys.exit("behaviour_table: no new formatter rows to freeze")
    main_all = format_eigen_values(main_src, eigs)
    calc_all = calc_values(fr_all)
    fr = [fr_all[i] for i in indices]
    main = [main_all[i] for i in indices]
    calc = [calc_all[i] for i in indices]
    formulas = [r for r in prior if r["position"] != "status"]
    status = [r for r in prior if r["position"] == "status"]
    with open(TABLE, "w") as fh:
        fh.write("\t".join(head) + "\n")
        n = 0
        for r in formulas:
            n += 1
            fh.write("%d\t%s\t%s\t%s\t%s\t%s\n" %
                     (n, r["formula"], r["kind"], r["position"], r["main"], r["calc"]))
        for (f, k, p), m, c in zip(fr, main, calc):
            n += 1
            fh.write("%d\t%s\t%s\t%s\t%s\t%s\n" % (n, esc(f), k, p, esc(m), esc(c)))
        for r in status:
            n += 1
            fh.write("%d\t%s\t%s\t%s\t%s\t%s\n" %
                     (n, r["formula"], r["kind"], r["position"], r["main"], r["calc"]))
    print("froze %d formatter rows with main + Calc; preserved %d prior rows" %
          (len(fr), len(prior)))


def refreeze_format_calc():
    """Rewrite only the `calc` column of the cell-format rows, from Calc's
    displayed text. Every other byte of the table stays as it was."""
    if SOFFICE is None: sys.exit("behaviour_table: no LibreOffice")
    head, prior = load(TABLE)
    cf = [r for r in prior if r["position"] == "cell-format"]
    if not cf: sys.exit("behaviour_table: no cell-format rows")
    shown = calc_values([(r["formula"], r["kind"], "cell-format") for r in cf])
    by_id = {r["id"]: esc(v) for r, v in zip(cf, shown)}
    changed = 0
    with open(TABLE, "w") as fh:
        fh.write("\t".join(head) + "\n")
        for r in prior:
            c = by_id.get(r["id"], r["calc"])
            changed += c != r["calc"]
            fh.write("\t".join([r["id"], r["formula"], r["kind"], r["position"], r["main"], c]) + "\n")
    print("re-froze the calc column of %d cell-format rows (%d changed)" % (len(cf), changed))


def load(path):
    with open(path) as fh:
        lines = fh.read().split("\n")
    head, body = lines[0].split("\t"), [l for l in lines[1:] if l]
    return head, [dict(zip(head, l.split("\t"))) for l in body]


def refreeze_calc_shown():
    """Rewrite only `calc` for non-status rows; preserve the other columns."""
    if SOFFICE is None: sys.exit("behaviour_table: no LibreOffice")
    head, prior = load(TABLE)
    formulas = [r for r in prior if r["position"] != "status"]
    if not formulas: sys.exit("behaviour_table: no formula rows")
    shown = calc_values([(r["formula"], r["kind"], r["position"]) for r in formulas])
    by_id = {r["id"]: esc(v) for r, v in zip(formulas, shown)}
    changed = 0
    with open(TABLE, "w") as fh:
        fh.write("\t".join(head) + "\n")
        for r in prior:
            c = by_id.get(r["id"], r["calc"])
            changed += c != r["calc"]
            fh.write("\t".join([r["id"], r["formula"], r["kind"], r["position"], r["main"], c]) + "\n")
    print("re-froze the calc column of %d non-status rows (%d changed)" % (len(formulas), changed))


def check():
    ledger_plants()
    eigs = os.environ.get("EIGENSCRIPT", "eigenscript")
    _h, table = load(TABLE)
    changes = {}
    if os.path.exists(CHANGES):
        _h2, ch = load(CHANGES)
        changes = {c["id"]: c for c in ch}
    table_by_id = {t["id"]: t for t in table}
    table_by_formula = {(t["formula"], t["position"]): t for t in table}
    ledger_bad = 0
    for cid, change in changes.items():
        row = table_by_id.get(cid)
        if row is not None and not ledger_accepts(change, row, table_by_formula):
            ledger_bad += 1
            print("LEDGER-WRONG id=%s new=%s calc=%s" %
                  (cid, change["new"], row["calc"]))
    tr = rows()
    nform = sum(1 for t in table if t["position"] != "status")
    if nform != len(tr) or len(table) != len(tr) + len(STATUS_SELECTIONS) or not tr:
        sys.exit("behaviour_table: table has %d rows (%d formula); the generator makes %d formula + %d status"
                 % (len(table), nform, len(tr), len(STATUS_SELECTIONS)))
    for (f, k, p), t in zip(tr, table):
        if esc(f) != t["formula"] or k != t["kind"] or p != t["position"]:
            sys.exit("behaviour_table: row %s is %s, the generator makes %s" % (t["id"], t["formula"], f))
    got, status = eigen_values(os.path.join(REPO, "sheet.eigs"), eigs, tr)
    now = [esc(g) for g in got] + [esc(s[3]) for s in status]
    bad, changed_ok = ledger_bad, 0
    for t, v in zip(table, now):
        c = changes.get(t["id"])
        want = c["new"] if c else t["main"]
        if v == want:
            changed_ok += 1 if c else 0
            continue
        bad += 1
        print("DIFF id=%s %s [%s/%s] main=%s calc=%s now=%s%s" % (
            t["id"], t["formula"], t["kind"], t["position"], t["main"], t["calc"], v,
            (" listed-change=" + c["new"]) if c else ""))
    for cid in changes:
        if not any(t["id"] == cid for t in table):
            bad += 1; print("DIFF listed change id=%s is not a table row" % cid)
    print("behaviour_table: rows=%d same-as-main=%d listed-changes=%d differ=%d"
          % (len(table), len(table) - bad - changed_ok, changed_ok, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--freeze"] and len(a) == 3:
        freeze(a[1], a[2])
    elif a[:1] == ["--freeze-formats"] and len(a) == 3:
        freeze_formats(a[1], a[2])
    elif a == ["--refreeze-format-calc"]:
        refreeze_format_calc()
    elif a == ["--refreeze-calc-shown"]:
        refreeze_calc_shown()
    elif a in ([], ["--check"]):
        sys.exit(check())
    else:
        sys.exit(__doc__)
