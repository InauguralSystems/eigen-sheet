#!/usr/bin/env python3
"""Calc's answers for every example code of docs/format-code-syntax.md.

The document's class table (between `<!-- classes-begin -->` and
`<!-- classes-end -->`) names, per row, a key, a verdict, its codes and the
values they are applied to.  SUPPORT rows take their codes from GENERATED
below (the document lists a few of them and the count); REFUSE and OUT OF
SCOPE rows list their codes in the document.  Every code is crossed with
the row's values:

  num   1234.5, -1234.5, 0, 45000.75 (the serial of 2023-03-15 18:00)
  +text the text cell "each" as well

One headless LibreOffice session (a fresh profile under /tmp/es103-fr3 or
$TMPDIR) builds a fresh document per code: each cell holds the value and, as its number
format, the code added with locale en-US through the API (the code reaches
Calc's own format-code scanner unchanged; no xlsx import mapping).  A code
the scanner refuses (MalformedNumberFormatException) is recorded as
REJECTED.  The sheet is stored with the CSV filter
`Text - txt - csv (StarCalc)` and options `44,34,76,1,,0,false,true,true`
("save cell contents as shown"), and each CSV text must equal the cell's
displayed string read through the API, or the run fails.

Writes tests/format_code_calc.tsv: key, code, value, calc.  `value` is a
number literal or a JSON string for text; `calc` is a JSON string or the
bare token REJECTED. Appended text-arg/number-arg value tags measure direct
TEXT formulas, both literal and reference inputs, independently of cell
display. The two original seeded samples are pinned before the append.

Usage: format_code_calc.py            write the table
       format_code_calc.py --check    regenerate and fail if it differs
"""
import csv, itertools, json, os, re, shutil, subprocess, sys, tempfile, time

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "format-code-syntax.md")
TSV = os.path.join(ROOT, "tests", "format_code_calc.tsv")
VERDICTS = ("SUPPORT", "REFUSE", "OUT OF SCOPE")
VALUE_SETS = {
    "num": ["1234.5", "-1234.5", "0", "45000.75"],
    "num+text": ["1234.5", "-1234.5", "0", "45000.75", '"each"'],
}
LIBREOFFICE = "LibreOffice 24.2.7.2"   # the version the table was recorded with
SHOWN_FILTER = "Text - txt - csv (StarCalc)"
SHOWN_OPTIONS = "44,34,76,1,,0,false,true,true"
TEXT_VALUES = ('"each"', '""', '"12"')
FORMULA_VALUES = tuple("text-arg:" + p + ":" + v for p in ("literal", "cell") for v in TEXT_VALUES)
# Numeric cell references also substantiate the referee's README sentence.
FORMULA_VALUES += tuple("number-arg:" + p + ":" + v for p in ("literal", "cell") for v in VALUE_SETS["num"])


def formula_value(value):
    return value.startswith(("text-arg:", "number-arg:"))


def formula_parts(value):
    tag, position, raw = value.split(":", 2)
    assert value in FORMULA_VALUES, value
    return position, raw


def _digits():
    # Each placeholder kind alone: 1..4 integer places x 0..4 decimals,
    # then the boundaries: long integer runs and long decimal runs.
    out = []
    for k in "0#?":
        for n in range(1, 5):
            for m in range(0, 5):
                out.append(k * n + ("." + k * m if m else ""))
    for n in (10, 15, 16, 20):
        out.append("0" * n)
    for m in (9, 14, 15, 16, 20):
        out.append("0." + "0" * m)
    # Mixed kinds in one run.
    out += ["#0", "#00", "##0.0#", "?0.0?", "#?0.00", "0.0#?", "#,##0.0?"]
    return out


def _decsep():
    return ["0.", "#.", "?.", ".0", ".00", ".#", "0.0", "#.#"]


def _thsep():
    return ["#,##0", "#,###", "0,000", "#,##0.00", "##,##0", "#,#,#0",
            "0,", "0,,", "0,,,", "0.0,", "0.00,,", "#,##0,", "#,##0.0,,"]


def _percent():
    return ["0%", "0.0%", "0.00%", "#,##0%", "%0", "0 %", "#%", "0.00 %"]


def _exponent():
    out = []
    for mant in ("0", "0.0", "0.00", "##0.0", "#.##", "00.0"):
        for e in ("E+", "E-", "e+", "e-"):
            for n in (1, 2, 3):
                out.append(mant + e + "0" * n)
    out += ["0E0", "0e00", "0.0E#", "0.0E+#0"]
    return out


def _literal():
    out = []
    for affix in ('"items"', '"each"', '"e"', '"E"', '"Each"', '"EACH"', '" e"',
                  "\\E", "\\e", "\\x", "\\0", "$", "+", "-", "(", ")", "\\-", "\\ "):
        out.append(affix + "0")
        out.append("0" + affix)
    out += ['(0)', '"$"0.00', '0" each e"', '"a;b"0']
    out += ['"#FMT"', '"#FMT"""', '"#F""MT"', '"#FMT";"#FMT";"#FMT";"#FMT"']
    return out


def _sections():
    # Text sections with `@` are the `text` row's (REFUSE).
    out = ["0;-0", "0;(0)", "0;-0;\"zero\"", "0;-0;\"zero\";\"t\"", "0;-0;0;\"t\"",
            "0;", "0;;", "0;;;", ";;", ";;;", "0;;\"z\"", ";-0", "0.0;-0.00;\"z\"",
            "0;\"neg\"", "\"p\";\"n\";\"z\";\"t\"", "0\\;0", "0\\\\;0"]
    return list(dict.fromkeys(out + _blank_codes("sections") + blank_only_codes() + leading_whitespace_codes()
                              + raw_terminal_codes() + raw_combining_codes("sections")
                              + quote_escape_codes("SUPPORT")
                              + ['"p"', '"p";"n"', '"p";"n";"z"', '"p";', '"p";"n";']))


def quote_escape_codes(verdict):
    with open(os.path.join(ROOT, "tests", "format_code_quote_cases.json"), encoding="utf-8") as stream:
        return json.load(stream)[verdict]


def raw_terminal_codes():
    """1252 reads the original final character, in each of 809's four slots.

    One odd combining run per 1485's three labels, and quoted controls whose
    last raw character is NOT a semicolon. _/* remain their own class's
    comparison measurements, even when measured under the sections key.
    """
    out = []
    for position in range(4):
        before = ["0", "-0", "0"][:position]
        for suffix in ("\\;", "_;", "*;", '";"', '" "'):
            out.append(";".join(before + ["0" + suffix]))
    out.append("0;\\;")
    return out


def raw_combining_codes(key):
    # IsCombiningSymbol:1485 has precisely three labels. All length 1..3
    # words cover each label, mixed adjacency, both parities and the boundary
    # at the non-combining '0'. Longer runs repeat that same parity transition.
    out = []
    for length in (1, 2, 3):
        for chars in itertools.product("\\_*", repeat=length):
            run = "".join(chars)
            owner = "fill" if "*" in run else "blank" if "_" in run else "sections"
            if owner == key:
                out.append("0" + run + ";0")
    return out


def _colour():
    out = ["[%s]0" % c for c in ("BLACK", "BLUE", "GREEN", "CYAN", "RED", "MAGENTA",
                                  "BROWN", "GREY", "YELLOW", "WHITE")]
    out += ["[red]0", "[Red]0.0", "[COLOR1]0", "[COLOR5]0.0E+0", "[COLOR56]0",
            "[COLOR57]0", "[COLOR64]0", "[RED]0;[BLUE]-0", "0;[RED]0"]
    return list(dict.fromkeys(out + ["[" + " " * n + "RED]0" for n in (1, 2)]
                              + ["[COLOR%d]0" % n for n in range(1, 65)]))


def _date_numeric():
    out = []
    for order in ("YMD", "DMY", "MDY"):
        for sep in ("-", "/", "."):
            for y in ("YY", "YYYY"):
                for m in ("M", "MM"):
                    for d in ("D", "DD"):
                        part = {"Y": y, "M": m, "D": d}
                        out.append(sep.join(part[c] for c in order))
    return out


def _bracket_e():
    # `e` and `E` inside a [$...] bracket, crossed the way _literal crosses
    # quoted text and backslash: a symbol in both cases, before a plain,
    # grouped and scientific (E and e) body, and with a hex language ID.
    out = []
    for sym in ("eur", "EUR", "Fe", "FE", "e", "E"):
        for body in ("0.00", "#,##0.00", "0.00E+0", "0.00e+0"):
            out.append("[$%s]%s" % (sym, body))
    out += ["[$eur-41e]0.00", "[$EUR-41E]0.00", "[$e-409]0", "[$E-409]0"]
    return list(dict.fromkeys(out + _blank_codes("currency") + ["[$ EUR]0"]))


def section_blank_pairs():
    """Fixed positional cross; controls are independently written syntax.

    The generator never asks the port what to delete. Both arms are recorded
    by Calc, without trimming text. Quoting the retained blanks is the control
    after currency/in the body/at its end; deleting them is the start control.
    """
    out = []
    for n in (1, 2):
        sp = " " * n
        for before, after in (("", "0"), ("0;", "-0"), ("0;-0;", "0"),
                              ("0;-0;0;", '"t"'), ("[RED]", "0"),
                              ("0;[RED]", "-0"), ("0;-0;[RED]", "0"),
                              ("", "[RED]0"), ("[RED]", "0.00E+00"),
                              ("0.00;", "(0.00)"), ("[$-409]", "0"),
                              ("0;[$-409]", "-0"), ("", '" "0'), ("", "\\ 0")):
            out.append(("sections", before + sp + after, before + after))
        for before, after in (("[>0]", "0;0"), ("[>0]0;[<0]", "-0;0"),
                              ("[<", "0]0;0")):
            out.append(("condition", before + sp + after, before + after))
        for before, after in (("[$EUR]", "0"), ("0;[$EUR]", "-0"),
                              ("0;-0;[$EUR]", "0")):
            out.append(("currency", before + sp + after, before + '"' + sp + '"' + after))
        for before, after in (("0", "0"), ("0", "")):
            out.append(("sections", before + sp + after, before + '"' + sp + '"' + after))
    return out


def _blank_codes(key):
    return list(dict.fromkeys(c for k, code, control in section_blank_pairs()
                              if k == key for c in (code, control)))


def blank_only_codes():
    """Each section position x one/two blanks, with empty-section controls.

    Short forms end at the replaced section; full forms also exercise a
    following separator. Include an all-blank code and a colour-only body.
    """
    out = []
    for n in (0, 1, 2):
        for position in range(4):
            for length in dict.fromkeys((position + 1, 4)):
                parts = ["0", "-0", "0", ""][:length]
                parts[position] = " " * n
                code = ";".join(parts)
                if code:  # Empty code is REJECTED, owned by section-edge.
                    out.append(code)
        if n:
            out += [" " * n, "0;-0;[RED]" + " " * n]
    return list(dict.fromkeys(out))


def leading_whitespace_codes():
    """Non-U+0020 characters at the start of each section and after colour."""
    out = []
    for char in ("\t", "\u00a0", "\u200b"):
        for position in range(4):
            parts = ["0", "-0", "0", '"t"']
            parts[position] = char + parts[position]
            out.append(";".join(parts))
        out += [char + "0", "[RED]" + char + "0"]
    return out


def bracket_whitespace_codes():
    """The four deletion sites: 1698, case1734, case1910, if1449.

    U+0020 and each nonblank representative cross the same insertion sites.
    At 1910 a character can change the operator OR start the number; at 1449
    it can join two digit runs. Prefix/suffix probes distinguish trim from
    interior input parsing. Original characters reach Calc unchanged.
    """
    templates = ("[{w}RED]0", "[RED{w}]0", "[{w}>0]0;0", "[$-409{w}]0",
                 '[<{w}>5]"a";"b"', '[<{w}=5]"a";"b"',
                 '[>{w}5]"a";"b"', '[>5{w}000]"a";"b"',
                 '[>5000{w}]"a";"b"')
    return [t.format(w=w) for w in (" ", "\t", "\u00a0", "\u200b") for t in templates]


def condition_selection_codes():
    # All operator pairs with unequal limits. First limits have witnesses
    # below/equal/above; second limits are endpoint/equality probes. Canonical
    # metadata also observes the assigned limits. Distinct literal bodies
    # expose selection without numeric rendering or sign handling.
    return ['[%s%s]"p";[%s%s]"n";"z"' % (op1, n1, op2, n2)
            for op1 in ("<", ">", "=", "<>", "<=", ">=")
            for op2 in ("<", ">", "=", "<>", "<=", ">=")
            for n1, n2 in (("1234.5", "-1234.5"), ("0", "45000.75"))]


def condition_default_codes():
    # Post-loop raw-final-character predicates 1306/1322/1342: missing first,
    # second or third body, each crossed with explicitly empty via raw ';'.
    return [code + suffix for code in ("[>0]", "[>0]0", "[>0]0;[<0]0") for suffix in ("", ";")]


def _section_edges():
    # Every EOF state, plus error arms and time-to-prefix fallback. Calc's
    # acceptance is measured, never inferred from these lexical states.
    out = ["", '"', "[", "[RED", "[<", "[H", "]0"]
    out += ['0;-0;0;#,,,#', '0;-0;0;0,,0', '0;-0;0;0,,""0',
            '0;-0;0;0, 0', '0;-0;0;0, ""0']
    out += ["[" + op + "0]0" for op in ("==", "<=", ">=", "<>")]
    out += ["[" + time + "]0" for time in ("HM", "Hh", "HHH")]
    out += ["[RED][BLUE]0", "0;[>0]0", "[>0][<0]0", "0;0;[>0]0",
            "[NatNum1][NatNum2]0", "[DBNum1][DBNum2]0", "[NatNum1 p]0",
            "[NatNum12 CURRENCY]0", "[NatNum12 ordinal]0",
            "[$-409][$-409]0", "[$-", "[$-3ff]0", "[$-000000409]0",
            "[$-00000409]0", "[>0", "0;-0;0;[RED]0", "[RED ]0"]
    # 1646/1648: match length, ASCII case and integer-prefix partitions;
    # 1771/1781 consume keyword+ONE character even for signed/multi-digit
    # numbers. Include int32 boundaries on both signs and the whitespace
    # classes of the source's toInt32, rather than Python's int/strip.
    for word in ("NatNum", "DBNum"):
        for suffix in ("", "]0", "-1]0", "+1]0", " 1]0", "\t1]0", "\u00a01]0", "\u200b1]0",
                       "2147483647]0", "2147483648]0", "-2147483648]0", "-2147483649]0",
                       "x]0", "1x]0", "01]0", "١]0"):
            out.append("[" + word + suffix)
    out += ["[nAtNuM1]0", "[dBnUm1]0", "[DBNum0]0",
            "[$-F800]YYYY-MM-DD", "[$-F400]HH:MM:SS"]
    return list(dict.fromkeys(out + bracket_whitespace_codes() + quote_escape_codes("REFUSE")))


# REFUSE rows whose codes are crossed by a generator as well as listed.
CROSSED = {"currency": _bracket_e, "condition": lambda: _blank_codes("condition") + condition_selection_codes() + condition_default_codes(),
           "blank": lambda: [c for c in raw_terminal_codes() if c.endswith("_;")] + raw_combining_codes("blank"),
           "fill": lambda: [c for c in raw_terminal_codes() if c.endswith("*;")] + raw_combining_codes("fill"),
           "section-edge": _section_edges}

GENERATED = {
    "literal": _literal,
    "digits": _digits,
    "decsep": _decsep,
    "thsep": _thsep,
    "percent": _percent,
    "exponent": _exponent,
    "sections": _sections,
    "colour": _colour,
    "date-numeric": _date_numeric,
}


def generated(key):
    codes = GENERATED[key]()
    if key == "sections":
        with open(os.path.join(ROOT, "tests", "format_code_sampled.json"), encoding="utf-8") as stream:
            codes += json.load(stream)
    assert len(codes) == len(set(codes)) > 0, "generator %s repeats a code" % key
    return codes


def table(text, name):
    """The rows of the markdown table between `<!-- name-begin -->` and
    `<!-- name-end -->`, as lists of cells (header and rule removed)."""
    m = re.search(r"<!-- %s-begin -->\n(.*?)\n<!-- %s-end -->" % (name, name), text, re.DOTALL)
    assert m, "table %s is missing" % name
    lines = [l for l in m.group(1).splitlines() if l.startswith("|")]
    assert len(lines) > 2, "table %s has no rows" % name
    rows = []
    for l in lines[2:]:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        rows.append(cells)
    return rows


def spans(cell):
    return re.findall(r"`([^`]*)`", cell)


def class_rows(text):
    """Each class row: key, name, tokens, meaning, codes cell, values, verdict, answer."""
    out = []
    for cells in table(text, "classes"):
        assert len(cells) == 8, "class row has %d cells: %r" % (len(cells), cells[:2])
        key, name, tokens, meaning, codes, values, verdict, answer = cells
        key = spans(key)[0]
        verdict = verdict.strip("*")
        out.append(dict(key=key, name=name, tokens=tokens, meaning=meaning, codes=codes,
                        values=spans(values)[0], verdict=verdict, answer=answer,
                        examples=spans(codes)))
    return out


def population(rows):
    """[(key, code, value)] the TSV must hold, in a fixed order."""
    out = []
    for r in rows:
        if r["verdict"] == "SUPPORT":
            codes = generated(r["key"])
        else:
            codes = r["examples"] + (CROSSED[r["key"]]() if r["key"] in CROSSED else [])
        for c in dict.fromkeys(codes):   # a control code may be listed more than once
            for v in VALUE_SETS[r["values"]]:
                out.append((r["key"], c, v))
    # Explicit referee-boundary and finite-maximum measurements. These are
    # additional values within the existing classes, not new productions.
    keys = {r['key'] for r in rows}
    out += [cell for cell in section_length_cells() if cell[0] in keys]
    return out


def section_length_cells():
    return [('digits', '0.' + '0' * 62, '0.3333333333333333'),
            ('digits', '0.' + '0' * 62, '1E-300'),
            ('thsep', '#,' + '#' * 62, '1234.5'),
            ('exponent', '0.00E+00', '1.7976931348623157E308'),
            ('exponent', '0.00E+00', '-1.7976931348623157E308')]


def population_claims(rows):
    """One verdict per code, independent of the ledger's measurement key.

    `control CODE` and the right side of `CODE vs CONTROL` are comparison
    measurements. They use the code's own row when it has one; otherwise
    the comparison row supplies the verdict. No conflicting claims win.
    """
    claims, controls = {}, {}
    for row in rows:
        comparison = set(re.findall(r"(?:control|vs) `([^`]*)`", row["codes"]))
        if row["key"] == "sections":
            comparison.update(c for c in raw_terminal_codes() if c.endswith(("_;", "*;")))
        if row["key"] == "section-edge":
            comparison.update(set(bracket_whitespace_codes()) & set(_colour()))
            # The old EOF probe is now a literal SUPPORT production; keep
            # its original measurement key and byte position as a control.
            comparison.add('"')
        codes = {c for _k, c, _v in population([row])}
        for code in codes:
            target = controls if code in comparison else claims
            target.setdefault(code, set()).add(row["verdict"])
    for code, verdicts in controls.items():
        claims.setdefault(code, verdicts)
    conflicts = {c: sorted(v) for c, v in claims.items() if len(v) != 1}
    if conflicts:
        raise ValueError("codes with conflicting verdicts: %r" % conflicts)
    return {c: next(iter(v)) for c, v in claims.items()}


def code_verdicts(rows):
    """Grade every measured code with the independent total recognizer.

    Measurement classes retain their provenance, including width/locale probes.
    The positive grammar alone decides formatter support for every spelling.
    """
    from format_code_verdict import verdict
    return {code: verdict(code) for _key, code, _value in population(rows)}


def calc_answers(cells, group=lambda code: code, metadata=None):
    """Calc's displayed text for each (key, code, value).

    Cells are recorded in one fresh document per `group(code)`; the default
    gives every distinct code a document of its own.  In one document Calc
    can answer a code with the format of an earlier code that differs only
    in letter case (`[$EUR]0.00E+0` then `[$eur]0.00E+0` both show `EUR...`),
    so codes that compare equal case-insensitively must never share one."""
    import uno
    from com.sun.star.beans import PropertyValue
    from com.sun.star.lang import Locale

    def prop(n, v):
        p = PropertyValue(); p.Name = n; p.Value = v
        return p

    base = os.environ.get("TMPDIR", "/tmp/es103-fr3")
    os.makedirs(base, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="format-code-calc-", dir=base)
    pipe = "fcc%d" % os.getpid()
    env = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8")
    soffice = next(b for b in ("soffice", "libreoffice") if shutil.which(b))
    proc = subprocess.Popen([soffice, "--headless", "--invisible", "--norestore", "--nolockcheck",
                             "-env:UserInstallation=file://" + os.path.join(tmp, "profile"),
                             "--accept=pipe,name=%s;urp;" % pipe],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env=env, start_new_session=True)
    groups = {}
    for i, (_k, code, _v) in enumerate(cells):
        groups.setdefault(group(code), []).append(i)
    answers = [None] * len(cells)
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
        for g, idx in enumerate(groups.values()):
            if g and g % 100 == 0:
                print("format_code_calc: documents=%d/%d" % (g, len(groups)), flush=True)
            doc = desk.loadComponentFromURL("private:factory/scalc", "_blank", 0, (prop("Hidden", True),))
            nf = doc.NumberFormats
            sh = doc.Sheets.getByIndex(0)
            keys = {}
            for code in dict.fromkeys(cells[i][1] for i in idx):
                try:
                    k = nf.queryKey(code, loc, False)
                    keys[code] = k if k != -1 else nf.addNew(code, loc)
                    if metadata is not None:
                        metadata[code] = nf.getByKey(keys[code]).getPropertyValue("FormatString")
                except Exception as e:
                    if "MalformedNumberFormat" not in type(e).__name__ + repr(e):
                        raise
                    keys[code] = None
                    if metadata is not None:
                        metadata[code] = None
            shown = []
            for r, i in enumerate(idx):
                _k, code, value = cells[i]
                cell = sh.getCellByPosition(0, r)
                if keys[code] is None:
                    shown.append(None)
                    continue
                if formula_value(value):
                    position, raw = formula_parts(value)
                    argument = raw
                    if position == "cell":
                        source = sh.getCellByPosition(1, r)
                        # ="" is an empty TEXT value, rather than a blank
                        # cell (whose reference would supply numeric zero).
                        if raw.startswith('"'):
                            source.setFormula("=" + raw)
                        else:
                            source.setValue(float(raw))
                        argument = "B%d" % (r + 1)
                    cell.setFormula('=TEXT(%s;"%s")' % (argument, code.replace('"', '""')))
                elif value.startswith('"'):
                    cell.setString(json.loads(value))
                else:
                    cell.setValue(float(value))
                if not formula_value(value):
                    cell.NumberFormat = keys[code]
                shown.append(cell.getString())
            out = os.path.join(tmp, "shown%d.csv" % g)
            doc.storeToURL("file://" + out, (prop("FilterName", SHOWN_FILTER),
                                              prop("FilterOptions", SHOWN_OPTIONS)))
            doc.close(True)
            grid = list(csv.reader(open(out, newline="", encoding="utf-8")))
            for r, (i, s) in enumerate(zip(idx, shown)):
                if s is None:
                    continue
                got = grid[r][0] if r < len(grid) and grid[r] else ""
                assert got == s, "%r: CSV %r but the cell shows %r" % (cells[i][1], got, s)
                answers[i] = got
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
    return answers


# Case-twin pairs re-recorded by --check, each code in its own document,
# and compared with the table: in one shared document the second of each
# pair took the first one's answer.
TWINS = [("currency", "[$eur]0.00E+0"), ("currency", "[$EUR]0.00E+0"),
         ("exponent", "0.00e+00"), ("exponent", "0.00E+00"),
         ("currency", "[$eur]0.00"), ("currency", "[$EUR]0.00"),
         ("exponent", "0.0e+0"), ("exponent", "0.0E+0")]


def check_twins(table):
    """Re-record TWINS in isolation; return the number of cells that differ
    from `table` ({(key, code, value): calc text})."""
    sample = [k for k in table if (k[0], k[1]) in TWINS]
    assert len({(k, c) for k, c, _v in sample}) == len(TWINS), "a twin is missing from the table"
    got = calc_answers(sample)
    differ = 0
    for cell, a in zip(sample, got):
        text = "REJECTED" if a is None else json.dumps(a, ensure_ascii=False)
        if text != table[cell]:
            differ += 1
            print("TWIN-DIFF %s | %s | %s | table=%s | isolated=%s" % (cell + (table[cell], text)))
    print("format_code_calc: twins=%d cells=%d differ=%d" % (len(TWINS), len(sample), differ))
    return differ


def code_field(code):
    """Keep old ledger bytes; use a tagged JSON string for delimiter codes."""
    if any(c in code for c in "\t\r\n") or code.startswith("json:"):
        return "json:" + json.dumps(code, ensure_ascii=False)
    return code


def parse_record(line):
    key, code, value, shown = line.split("\t")
    if code.startswith("json:"):
        code = json.loads(code[5:])
        assert isinstance(code, str), "TSV code must be a string"
    return key, code, value, shown


def render(cells, answers):
    lines = ["key\tcode\tvalue\tcalc"]
    for (k, c, v), a in zip(cells, answers):
        lines.append("\t".join([k, code_field(c), v, "REJECTED" if a is None else json.dumps(a, ensure_ascii=False)]))
    return "\n".join(lines) + "\n"


def version():
    soffice = next(b for b in ("soffice", "libreoffice") if shutil.which(b))
    base = os.environ.get("TMPDIR", "/tmp/es103-fr3")
    os.makedirs(base, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="format-code-version-", dir=base) as tmp:
        out = subprocess.run([soffice, "--headless", "-env:UserInstallation=file://" + tmp,
                              "--version"], capture_output=True, text=True, timeout=120,
                             check=True).stdout
    return out.strip()


def main():
    v = version()
    print("format_code_calc: %s" % v)
    if not v.startswith(LIBREOFFICE + " "):
        print("format_code_calc: the table was recorded with %s; refusing to compare or rewrite" % LIBREOFFICE)
        sys.exit(1)
    rows = class_rows(open(DOC, encoding="utf-8").read())
    from format_code_text_args import population as text_population
    cells = population(rows) + text_population()
    assert cells, "empty population"
    metadata = {}
    answers = calc_answers(cells, metadata=metadata)
    assert len(answers) == len(cells)
    out = render(cells, answers)
    rejected = sum(a is None for a in answers)
    if "--check" in sys.argv[1:]:
        recorded = open(TSV, encoding="utf-8").read()
        table = {parse_record(l)[:3]: parse_record(l)[3] for l in recorded.split("\n")[1:] if l}
        twins_differ = check_twins(table)
        metadata_differ = 0
        metadata_path = os.path.join(ROOT, "tests", "format_code_sections_calc.json")
        if os.path.exists(metadata_path):
            pinned = json.load(open(metadata_path, encoding="utf-8"))["normalized"]
            original_codes = {c for _k, c, _v in population(rows)}
            metadata_differ = sum(code not in pinned or pinned[code] != fmt for code, fmt in metadata.items() if code in original_codes)
            print("format_code_calc: metadata codes=%d differ=%d" % (len(metadata), metadata_differ))
        same = recorded == out and twins_differ == 0 and metadata_differ == 0
        print("format_code_calc: rows=%d rejected=%d %s" % (len(cells), rejected,
              "SAME" if same else "DIFFERS from tests/format_code_calc.tsv"))
        sys.exit(0 if same else 1)
    open(TSV, "w", encoding="utf-8").write(out)
    print("format_code_calc: rows=%d rejected=%d wrote tests/format_code_calc.tsv" % (len(cells), rejected))


if __name__ == "__main__":
    main()
