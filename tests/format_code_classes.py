#!/usr/bin/env python3
"""The format-code syntax bar (docs/format-code-syntax.md) against its source.

Populations are read from the vendored LibreOffice files
(tests/vendor/libreoffice-d1b4743f, hashes in its SOURCE file), never from
the document:

  types     the NfSymbolType enum of nfsymbol.hxx
  keywords  the NfKeywordIndex enum of nfkeytab.hxx
  chars     every `case '<c>':` group of every switch in zforscan.cxx,
            with its `default:` arm, keyed by function, switch and ordinal
  brackets  the BracketFormatSymbolType enum of zformat.cxx
  operators the NUMBERFORMAT_OP_* values zformat.cxx's bracket parser
            assigns to eSymbolType
  sections  the bound of zformat.cxx's subformat loop

Each type and keyword must be named (in backticks) in exactly one class row;
the document's transcribed type list must equal the enum; each character
group must have exactly one line in the character table, and that table
no other line.  Every class row has one verdict (SUPPORT, REFUSE or OUT OF
SCOPE); a SUPPORT or REFUSE row may not contain the words in VAGUE; and
tests/format_code_calc.tsv must hold exactly the row's codes x values.

Prints one `examined=N derived=N` line per set and exits 1 on any failure.
"""
import ast, hashlib, html, os, re, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import format_code_calc as fcc  # noqa: E402
import format_code_sections as fcs  # noqa: E402

VENDOR = os.path.join(HERE, "vendor", "libreoffice-d1b4743f")
VAGUE = ("depends", "usually", "where applicable", "subject to", "according to")
failures = []


def fail(msg):
    failures.append(msg)
    print("FAIL: " + msg)


def read(name):
    return open(os.path.join(VENDOR, name), encoding="utf-8").read()


def strip_comments(s):
    """C++ text with comments blanked (newlines kept), literals untouched."""
    out, i, n = [], 0, len(s)
    while i < n:
        if s.startswith("//", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("\n" * s.count("\n", i, j))
            i = j
        elif s[i] in "\"'":
            j = skip_literal(s, i)
            out.append(s[i:j])
            i = j
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def skip_literal(s, i):
    q, j = s[i], i + 1
    while j < len(s) and s[j] != q:
        j += 2 if s[j] == "\\" else 1
    return j + 1


def closing(s, i, o, c):
    d, j = 0, i
    while True:
        if s[j] in "\"'":
            j = skip_literal(s, j)
            continue
        d += (s[j] == o) - (s[j] == c)
        if d == 0:
            return j
        j += 1


def enum_members(text, name):
    code = strip_comments(text)
    m = re.search(r"\benum\s+%s\s*\{" % name, code)
    assert m, "enum %s not found" % name
    body = code[m.end():closing(code, m.end() - 1, "{", "}")]
    return [re.match(r"\s*(\w+)", item).group(1) for item in body.split(",") if item.strip()]


CASE = re.compile(r"case\s+('(?:\\.|[^'\\])')\s*:|case\s+[^:']+?\s*:|default\s*:")


def char_groups(text):
    """{(site, group)}: site is `Function(discriminant)#k`, group the
    space-joined labels of one fall-through run (SP for a space,
    `default` for the default arm)."""
    code = strip_comments(text)
    heads = [(m.start(), m.group(1)) for m in
             re.finditer(r"^[A-Za-z][^\n;]*?\b(\w+)\s*\([^\n;]*$", code, re.MULTILINE)]
    groups, seen, labels = set(), {}, 0
    for m in re.finditer(r"\bswitch\s*\(", code):
        pe = closing(code, m.end() - 1, "(", ")")
        disc = "".join(code[m.end():pe].split())
        bs = code.index("{", pe)
        body = code[bs + 1:closing(code, bs, "{", "}")]
        runs, cur, last, d, i = [], [], 0, 0, 0
        while i < len(body):
            ch = body[i]
            if ch in "\"'":
                i = skip_literal(body, i)
                continue
            if ch in "{(":
                d += 1
            elif ch in "})":
                d -= 1
            elif d == 0 and (i == 0 or not (body[i - 1].isalnum() or body[i - 1] == "_")):
                mm = CASE.match(body, i)
                if mm:
                    if body[last:i].strip() and cur:
                        runs.append(cur)
                        cur = []
                    lit = mm.group(1)
                    cur.append("default" if mm.group(0).startswith("default") else
                               (lit if lit else "<other>"))
                    last = i = mm.end()
                    continue
            i += 1
        if cur:
            runs.append(cur)
        flat = [l for r in runs for l in r]
        if not any(l.startswith("'") for l in flat):
            continue
        assert all(l.startswith("'") or l == "default" for l in flat), \
            "switch (%s) mixes character and other labels" % disc
        func = [h for p, h in heads if p < m.start()][-1]
        base = "%s(%s)" % (func, disc)
        seen[base] = seen.get(base, 0) + 1
        site = "%s#%d" % (base, seen[base])
        for r in runs:
            names = []
            for l in r:
                if l == "default":
                    names.append("default")
                    continue
                c = l[1:-1].encode().decode("unicode_escape")
                names.append("SP" if c == " " else c)
                labels += 1
            groups.add((site, " ".join(names)))
    # An independent count of the character labels the walk must have seen.
    expect = len(re.findall(r"\bcase\s+'(?:\\.|[^'\\])'\s*:", code))
    assert labels == expect > 0, "walked %d character labels, the file has %d" % (labels, expect)
    return groups


def sections(code):
    """Count source boundaries, including overflow beyond the caller's four.

    ImpNextSymbol toggles every quote, regardless of backslash; only a
    semicolon checks IsCombiningSymbol (zformat.cxx:1480-1497,1809-1833).
    """
    n, quote, depth, combining = 1, False, 0, False
    for c in code:
        if c == '"':
            quote = not quote
        elif not quote and c == "[":
            depth += 1
        elif not quote and c == "]":
            depth -= 1
        elif not quote and c == ";" and depth == 0 and not combining:
            n += 1
        combining = not combining if c in "\\_*" else False
    return n


def section_source_sites(text):
    """Derive every state and decision arm of ImpNextSymbol, from C++.

    Include false continuations as well as state-changing arms and self loops.
    The state switch's default is unreachable: initialization and every state
    assignment are in ScanState, and SsStop is excluded by the while guard.
    All character-switch defaults ARE included. No population comes from the
    port, its probes, or the document.
    """
    code = strip_comments(text)
    start = code.index("short SvNumberformat::ImpNextSymbol(")
    bs = code.index("{", start)
    end = closing(code, bs, "{", "}")
    body = code[bs + 1:end]
    sites = {"state:" + s for s in enum_members(text, "ScanState")}
    assert set(re.findall(r"eState\s*=\s*(Ss\w+)", body)) <= {s[6:] for s in sites}
    assert "eState != SsStop" in body
    sites.update("exit:" + s for s in enum_members(text, "ScanState"))
    for m in re.finditer(r"\bif\s*\(", body):
        line = code.count("\n", 0, bs + 1 + m.start()) + 1
        sites.update("if@%d:%s" % (line, arm) for arm in ("then", "else"))
    # Each contiguous run of case labels is one fall-through arm.
    labels = r"(?:case\s+(?:Ss\w+|'(?:\\.|[^'\\])')\s*:\s*)+|default\s*:"
    defaults = 0
    for m in re.finditer(labels, body):
        line = code.count("\n", 0, bs + 1 + m.start()) + 1
        if m[0].startswith("default") and not body[m.end():].lstrip().startswith("{"):
            # Of the three defaults, the two character defaults do work;
            # only the state-switch default has a bare break.
            if body[m.end():].lstrip().startswith("break;"):
                defaults += 1
                continue
        sites.add("case@%d" % line)
    assert defaults == 1, "unreachable state default changed"
    return sites


def section_port_sites():
    """Actual branch call sites in the port (not comments/claimed markers)."""
    tree = ast.parse(open(fcs.__file__, encoding="utf-8").read())
    func = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "next_symbol")
    sites = set()
    for n in ast.walk(func):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"Ss\w+", n.value):
            sites.add("state:" + n.value)
            sites.add("exit:" + n.value)
        if not isinstance(n, ast.Call) or not isinstance(n.func, ast.Attribute):
            continue
        if n.func.attr == "branch":
            sites.update("if@%d:%s" % (ast.literal_eval(n.args[0]), arm) for arm in ("then", "else"))
        elif n.func.attr in ("case", "char_case"):
            arg = n.args[0]
            nums = ast.literal_eval(arg.value).values() if isinstance(arg, ast.Subscript) else [ast.literal_eval(arg)]
            sites.update("case@%d" % number for number in nums)
    return sites


def source_decisions(text, caller=False):
    """Conditions themselves, not their labels; caller includes both guards.

    The census covers the ENTIRE C++ caller, including decisions depending
    on ScanFormat/conversion/locale services. Those have explicit dependency
    rows, never disappear from the denominator.
    """
    code = strip_comments(text)
    if caller:
        start = re.search(r"for\s*\(\s*nIndex\s*=\s*0\s*;", code).start()
    else:
        start = code.index("short SvNumberformat::ImpNextSymbol(")
    bs = code.index("{", start)
    end = closing(code, bs, "{", "}")
    body = code[start:end]
    decisions = {}
    for match in re.finditer(r"\b(if|while|for)\s*\(", body):
        if not caller and match[1] != "if":
            continue
        stop = closing(body, match.end() - 1, "(", ")")
        condition = body[match.end():stop]
        if match[1] == "for":
            condition = condition.split(";")[1]
        line = code.count("\n", 0, start + match.start()) + 1
        decisions[line] = condition.strip()
    if not caller:
        for match in re.finditer(r"(?:case\s+'(?:\\.|[^'\\])'\s*:\s*)+", body):
            line = code.count("\n", 0, start + match.start()) + 1
            decisions[line] = match[0].strip()
        # ImpGetNumber is a separate callee, not part of ImpNextSymbol.
        begin = code.index("sal_Int32 SvNumberformat::ImpGetNumber(")
        opening = code.index("{", begin)
        number = code[opening:closing(code, opening, "{", "}")]
        for match in re.finditer(r"\b(?:if|while)\s*\(", number):
            stop = closing(number, match.end()-1, "(", ")")
            line = code.count("\n", 0, opening + match.start()) + 1
            decisions[line] = number[match.end():stop].strip()
    return decisions


def caller_source_sites(text):
    decisions = source_decisions(text, caller=True)
    sites = {"caller@%d:%s" % (line, arm) for line in decisions for arm in ("then", "else")}
    code = strip_comments(text)
    start = re.search(r"for\s*\(\s*nIndex\s*=\s*0\s*;", code).start()
    bs = code.index("{", start)
    end = closing(code, bs, "{", "}")
    for m in re.finditer(r"(?:case\s+BRACKET_SYMBOLTYPE_\w+\s*:\s*)+", code[start:end]):
        sites.add("caller-case@%d" % (code.count("\n", 0, start + m.start()) + 1))
    return sites


def port_decisions(caller=False):
    tree = ast.parse(open(fcs.__file__, encoding="utf-8").read())
    method = "caller_branch" if caller else "branch"
    result = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ((method,) if caller else (method, "char_case")):
            line = ast.literal_eval(node.args[0])
            if line in result:
                fail("port repeats decision %s@%d" % (method, line))
            result[line] = node.args[1]
    return result


def cpp_tokens(expression):
    # Whitespace INSIDE literals is significant; strip only token separators.
    return re.findall(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\w+|[^\s]''', expression)


def raw_source_reads(text):
    """All raw buffer reads in the constructor and its scanner helpers.

    Keep length/slice/copy reads, not just character comparisons. Exclude
    write-only remove/insert statements. Symbol consumers are a distinct
    boundary: IsNumberFormat, GetColor, ScanFormat and locale services.
    """
    code = strip_comments(text)
    starts = [code.index("SvNumberformat::SvNumberformat(OUString& rString,")]
    starts += [code.index(name + "(") for name in
               ("sal_Int32 SvNumberformat::ImpGetNumber", "bool IsCombiningSymbol",
                "SvNumberformat::LocaleType SvNumberformat::ImpGetLocaleType",
                "static bool lcl_matchKeywordAndGetNumber", "short SvNumberformat::ImpNextSymbol")]
    reads = {}
    for start in starts:
        bs = code.index("{", start)
        end = closing(code, bs, "{", "}")
        for i, line in enumerate(code[bs+1:end].splitlines(), code.count("\n", 0, bs)+1):
            if re.search(r"\b(?:sBuff|rString|rStringBuffer|aBufStr)\b", line) and not re.search(r"\b(?:sBuff|rString)\.(?:remove|insert|append)\(", line):
                reads[i] = line.strip()
    return reads


def check_condition_contracts(text, zformat, caller=False):
    name = "caller-scan" if caller else "section-scan"
    source = source_decisions(zformat, caller)
    port = port_decisions(caller)
    prefix = "caller@" if caller else "if@"
    checked = set()
    for cells in fcc.table(text, name) + ([] if caller else fcc.table(text, "number-scan")):
        site = fcc.spans(cells[0])[0]
        if not site.startswith((prefix, "case@", "number@") if not caller else (prefix,)):
            continue
        line = int(site.split("@")[1].split(":")[0])
        if site.startswith("case@") and line not in source:
            continue  # state-switch/default labels have no character predicate
        if line not in source:
            fail("%s condition has no source: %s" % (name, site))
            continue
        recorded = html.unescape(fcc.spans(cells[3])[0])
        if cpp_tokens(recorded) != cpp_tokens(source[line]):
            fail("%s C++ condition differs at %s" % (name, site))
        expected = fcc.spans(cells[4])
        if expected:
            actual = port.get(line)
            wanted = ast.parse(html.unescape(expected[0]), mode="eval").body
            if actual is None or ast.dump(actual) != ast.dump(wanted):
                fail("%s port condition differs at %s: %s expected %s" %
                     (name, site, ast.unparse(actual) if actual else "MISSING", expected[0]))
        elif not caller or not cells[5].startswith("DEPENDENCY:"):
            fail("%s unaccounted condition %s" % (name, site))
        checked.add(line)
    if checked != set(source):
        fail("%s condition population missing=%s extra=%s" % (name, sorted(set(source)-checked), sorted(checked-set(source))))
    expected_port = {int(fcc.spans(c[0])[0].split("@")[1].split(":")[0])
                     for c in fcc.table(text, name) + ([] if caller else fcc.table(text, "number-scan")) if fcc.spans(c[4]) and fcc.spans(c[0])[0].startswith((prefix, "case@", "number@") if not caller else (prefix,))}
    if set(port) != expected_port:
        fail("%s executable condition population differs" % name)
    report(name + " conditions matched", len(checked & set(source)), len(source))


def report(name, examined, derived):
    ok = examined == derived > 0
    print("%s: examined=%d derived=%d%s" % (name, examined, derived, "" if ok else "  <-- MISMATCH"))
    if not ok:
        fail("%s: examined %d of %d" % (name, examined, derived))


def check_vendor():
    # Derive the population from files as well as SOURCE, so adding an excerpt
    # without its hash or dropping its manifest entry cannot narrow the check.
    actual = set(os.listdir(VENDOR)) - {'SOURCE'}
    pinned = []
    for line in open(os.path.join(VENDOR, "SOURCE"), encoding="utf-8"):
        m = re.match(r"([0-9a-f]{64})  (\S+)  ", line)
        if m:
            got = hashlib.sha256(open(os.path.join(VENDOR, m.group(2)), "rb").read()).hexdigest()
            if got != m.group(1):
                fail("%s sha256 %s, SOURCE says %s" % (m.group(2), got, m.group(1)))
            pinned.append(m.group(2))
    if set(pinned) != actual:
        fail("vendor inventory differs from SOURCE: unpinned=%s absent=%s" %
             (sorted(actual-set(pinned)), sorted(set(pinned)-actual)))
    if len(pinned) != len(set(pinned)):
        fail("SOURCE repeats a vendored filename")
    report("vendored files", len(pinned), len(actual))


def main():
    check_vendor()

    text = open(fcc.DOC, encoding="utf-8").read()
    rows = fcc.class_rows(text)
    keys = [r["key"] for r in rows]
    for k in set(keys):
        if keys.count(k) != 1:
            fail("row key %s occurs %d times" % (k, keys.count(k)))

    verdicts = {}
    try:
        verdicts = fcc.code_verdicts(rows)
        claims = fcc.population_claims(rows)
        missing = {c for c, v in claims.items() if v == "SUPPORT" and verdicts[c] != "SUPPORT"}
        if missing:
            fail("positive grammar omits SUPPORT rows: %r" % sorted(missing))
        from format_code_verdict import verdict
        if any(v != verdict(c) for c, v in verdicts.items()):
            fail("code_verdicts differs from total verdict")
        report("codes with exactly one verdict", len(verdicts),
               len({c for _k, c, _v in fcc.population(rows)}))
    except ValueError as error:
        fail(str(error))

    # types and keywords: exactly one owning row each
    types = enum_members(read("nfsymbol.hxx"), "NfSymbolType")
    keywords = enum_members(read("nfkeytab.hxx"), "NfKeywordIndex")
    m = re.search(r"<!-- scanner-types-begin -->\s*```text\n(.*?)\n```\s*<!-- scanner-types-end -->",
                  text, re.DOTALL)
    listed = m.group(1).split() if m else []
    if sorted(listed) != sorted(types):
        fail("the document's type list differs from nfsymbol.hxx: missing %s, extra %s"
             % (sorted(set(types) - set(listed)), sorted(set(listed) - set(types))))
    zformat = read("zformat.cxx")
    raw_reads = raw_source_reads(zformat)
    raw_table = {int(fcc.spans(c[0])[0]): c for c in fcc.table(text, "raw-code")}
    if set(raw_reads) != set(raw_table):
        fail("raw-code read population differs")
    codes = {c for _k, c, _v in fcc.population(rows)}
    for line, expression in raw_reads.items():
        cells = raw_table.get(line, [])
        if len(cells) != 4 or cpp_tokens(html.unescape(fcc.spans(cells[1])[0])) != cpp_tokens(expression):
            fail("raw-code read differs at %d" % line)
        elif not fcc.spans(cells[3]) or set(fcc.spans(cells[3])) - codes:
            fail("raw-code read has no Calc witnesses at %d" % line)
    report("raw-code reads with Calc witnesses", len(raw_reads.keys() & raw_table.keys()), len(raw_reads))
    brackets = enum_members(zformat, "BracketFormatSymbolType")
    operators = sorted(set(re.findall(r"\beSymbolType\s*=\s*(NUMBERFORMAT_OP_\w+)\s*;",
                                      strip_comments(zformat))))
    for name, members in (("NfSymbolType", types), ("NfKeywordIndex", keywords),
                          ("BracketFormatSymbolType", brackets),
                          ("zformat.cxx condition operators", operators)):
        examined = 0
        for tok in members:
            owners = [r["key"] for r in rows if tok in fcc.spans(r["tokens"])]
            if len(owners) == 1:
                examined += 1
            else:
                fail("%s %s has %d class rows %s (expected one)" % (name, tok, len(owners), owners))
        report(name, examined, len(members))

    # sections: the subformat loop's bound is the SUPPORT row's, and a code
    # with one more section sits in a REFUSE row
    loops = re.findall(r"for\s*\(\s*nIndex\s*=\s*0\s*;\s*nIndex\s*<\s*(\d+)\s*&&\s*!bCancel",
                       strip_comments(zformat))
    examined = 0
    if len(loops) != 1:
        fail("zformat.cxx has %d subformat loops (expected one)" % len(loops))
    else:
        n = int(loops[0])
        sec = [r for r in rows if r["key"] == "sections"]
        support_max = max(sections(c) for r in rows if r["verdict"] == "SUPPORT"
                          for c in fcc.generated(r["key"]))
        refused_over = [c for r in rows if r["verdict"] == "REFUSE" for c in r["examples"]
                        if sections(c) > n]
        if not sec or not re.search(r"\bUp to %d sections\b" % n, sec[0]["meaning"]):
            fail("the sections row does not say 'Up to %d sections'" % n)
        elif support_max != n:
            fail("SUPPORT codes reach %d sections; zformat.cxx allows %d" % (support_max, n))
        elif not refused_over:
            fail("no REFUSE code has more than %d sections" % n)
        else:
            examined = 1
    report("zformat.cxx section bound", examined, 1)

    # character groups: the table equals the derived set, both ways
    derived = char_groups(read("zforscan.cxx"))
    documented = {}
    for cells in fcc.table(text, "chars"):
        site, group, owner = (fcc.spans(c) for c in cells[:3])
        k = (site[0], group[0])
        if k in documented:
            fail("character group %s %r listed twice" % k)
        documented[k] = owner
    for k in sorted(set(documented) - derived):
        fail("character table line %s %r is not a group of zforscan.cxx" % k)
    examined = 0
    for k in sorted(derived):
        if k not in documented:
            fail("zforscan.cxx group %s %r has no line in the character table" % k)
        elif not documented[k] or set(documented[k]) - set(keys):
            fail("character group %s %r names unknown rows %s" % (k[0], k[1], documented[k]))
        else:
            examined += 1
    report("zforscan.cxx character groups", examined, len(derived))

    # The earlier scanner has its own independently derived population. Both
    # the document and the executable port must equal it in BOTH directions.
    sites = section_source_sites(zformat)
    documented = {}
    for cells in fcc.table(text, "section-scan"):
        site = fcc.spans(cells[0])[0]
        if site in documented:
            fail("section scan site %s listed twice" % site)
        documented[site] = fcc.spans(cells[2])
    for label, examined_sites in (("table", set(documented)), ("port", section_port_sites())):
        for site in sorted(sites - examined_sites):
            fail("ImpNextSymbol %s missing %s" % (label, site))
        for site in sorted(examined_sites - sites):
            fail("ImpNextSymbol %s has non-source site %s" % (label, site))
        report("ImpNextSymbol " + label, len(sites & examined_sites), len(sites))
    for site, owners in documented.items():
        if not owners or set(owners) - set(keys):
            fail("section scan %s names unknown rows %s" % (site, owners))
    visited = set()
    for code in {code for _key, code, _value in fcc.population(rows)}:
        visited.update(fcs.scan(code)["trace"])
    for site in sorted(sites - visited):
        fail("ImpNextSymbol no BAR code reaches %s" % site)
    report("ImpNextSymbol reached by BAR codes", len(sites & visited), len(sites))
    check_condition_contracts(text, zformat)

    # The calling loop has its OWN source-derived population, including
    # explicit dependencies. Count every source arm once, then require every
    # independently executable lexical arm to have a BAR witness.
    caller_sites = caller_source_sites(zformat)
    caller_table = {fcc.spans(c[0])[0]: c for c in fcc.table(text, "caller-scan")}
    if set(caller_table) != caller_sites:
        fail("caller table population missing=%s extra=%s" %
             (sorted(caller_sites-set(caller_table)), sorted(set(caller_table)-caller_sites)))
    report("caller loop table", len(caller_sites & set(caller_table)), len(caller_sites))
    tree = ast.parse(open(fcs.__file__, encoding="utf-8").read())
    port_sites = {"caller@%d:%s" % (line, arm) for line in port_decisions(True)
                  for arm in ("then", "else")}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "caller_case":
            port_sites.add("caller-case@%d" % ast.literal_eval(node.args[0]))
    required_port = {site for site, cells in caller_table.items() if fcc.spans(cells[4]) or "case" in site}
    if port_sites != required_port:
        fail("caller port population missing=%s extra=%s" % (sorted(required_port-port_sites), sorted(port_sites-required_port)))
    report("caller loop executable arms", len(port_sites & required_port), len(required_port))
    reached = {site for site, cells in caller_table.items() if cells[5] == "PORT"}
    deferred = {site for site, cells in caller_table.items() if cells[5].startswith("DEPENDENCY:")}
    impossible = {site for site, cells in caller_table.items() if cells[5].startswith("UNREACHABLE:")}
    if reached | deferred | impossible != caller_sites:
        fail("caller loop has unclassified source arms")
    for site in sorted(reached - visited):
        fail("caller loop no BAR code reaches " + site)
    report("caller loop reached by BAR codes", len(reached & visited), len(reached))
    report("caller loop accounted arms", len((reached & visited) | deferred | impossible), len(caller_sites))
    print("caller loop scope: port=%d dependencies=%d unreachable=%d" %
          (len(reached), len(deferred), len(impossible)))
    for site, cells in caller_table.items():
        owners = fcc.spans(cells[2])
        if not owners or set(owners)-set(keys):
            fail("caller scan %s names unknown rows %s" % (site, owners))
    check_condition_contracts(text, zformat, caller=True)
    if fcs.self_test():
        fail("section port self-test against Calc TSV")

    # locale-only: each code's answers equal its control's
    answers = {}
    for l in open(fcc.TSV, encoding="utf-8").read().split("\n")[1:] if os.path.exists(fcc.TSV) else []:
        f = list(fcc.parse_record(l)) if l else []
        if len(f) == 4:
            answers.setdefault((f[0], f[1]), []).append((f[2], f[3]))
    examined = total = 0
    for r in rows:
        if r["key"] != "locale-only":
            continue
        pairs = re.findall(r"`([^`]*)` vs `([^`]*)`", r["codes"])
        total = len(pairs)
        if not pairs or 2 * len(pairs) != len(r["examples"]):
            fail("locale-only codes are not all `code` vs `control` pairs")
            continue
        for code, control in pairs:
            a, b = answers.get((r["key"], code)), answers.get((r["key"], control))
            if not a or a != b:
                fail("locale-only %r answers %s, its control %r answers %s" % (code, a, control, b))
            else:
                examined += 1
    report("locale-only codes equal to their control", examined, total)

    # crossed REFUSE rows: the stated count and examples are the generator's
    for r in rows:
        if r["key"] in fcc.CROSSED:
            gen = fcc.CROSSED[r["key"]]()
            if len(gen) != len(set(gen)):
                fail("crossed row %s repeats a code" % r["key"])
            n = re.search(r"crossed \((\d+) codes\)", r["codes"])
            if not n or int(n.group(1)) != len(gen):
                fail("row %s states %s crossed codes; the generator makes %d"
                     % (r["key"], n.group(1) if n else "no count of", len(gen)))

    # protected contexts: the population holds a lowercase and an uppercase
    # e inside each of quoted text, a backslash escape and a [$...] bracket
    codes = {c for _k, c, _v in fcc.population(rows)}
    contexts = {
        "quoted text": lambda c: "".join(re.findall(r'"([^"]*)"', c)),
        "backslash": lambda c: "".join(re.findall(r"\\(.)", c)),
        "[$...] bracket": lambda c: "".join(re.findall(r"\[\$([^\]]*)\]", c)),
    }
    examined = 0
    for name, inside in contexts.items():
        cases = {ch for c in codes for ch in inside(c) if ch in "eE"}
        if cases == {"e", "E"}:
            examined += 1
        else:
            fail("no code puts %s inside %s" % (" and ".join(sorted({"e", "E"} - cases)), name))
    report("protected contexts with e and E", examined, len(contexts))

    # verdicts and vague words
    examined = 0
    for r in rows:
        if r["verdict"] not in fcc.VERDICTS:
            fail("row %s has verdict %r" % (r["key"], r["verdict"]))
            continue
        if r["verdict"] == "OUT OF SCOPE" and len(r["answer"]) < 20:
            fail("OUT OF SCOPE row %s gives no reason" % r["key"])
            continue
        if r["verdict"] != "OUT OF SCOPE":
            row = " ".join(r[f] for f in ("name", "tokens", "meaning", "codes", "answer")).lower()
            bad = [w for w in VAGUE if re.search(r"\b%s\b" % w, row)]
            if bad:
                fail("%s row %s says %s" % (r["verdict"], r["key"], bad))
                continue
        examined += 1
    report("class rows with one verdict", examined, len(rows))

    # SUPPORT rows: the stated count and the examples are the generator's
    examined = 0
    support = [r for r in rows if r["verdict"] == "SUPPORT"]
    for r in support:
        if r["key"] not in fcc.GENERATED:
            fail("SUPPORT row %s has no generator" % r["key"])
            continue
        gen = fcc.generated(r["key"])
        n = re.search(r"generated \((\d+) codes\)", r["codes"])
        if not n or int(n.group(1)) != len(gen):
            fail("SUPPORT row %s states %s codes; the generator makes %d"
                 % (r["key"], n.group(1) if n else "no count of", len(gen)))
        elif len(r["examples"]) < 3 or set(r["examples"]) - set(gen):
            fail("SUPPORT row %s examples not generated: %s"
                 % (r["key"], sorted(set(r["examples"]) - set(gen))))
        else:
            examined += 1
    report("SUPPORT rows generated", examined, len(support))
    for k in sorted(set(fcc.GENERATED) - {r["key"] for r in support}):
        fail("generator %s has no SUPPORT row" % k)

    # Calc's table holds exactly the population, every row answered
    from format_code_text_args import population as text_population
    want = fcc.population(rows) + text_population()
    lines = open(fcc.TSV, encoding="utf-8").read().split("\n") if os.path.exists(fcc.TSV) else []
    if not lines or lines[0] != "key\tcode\tvalue\tcalc":
        fail("tests/format_code_calc.tsv is missing or has no header")
    have = []
    for l in lines[1:]:
        if not l:
            continue
        try:
            f = list(fcc.parse_record(l))
        except (ValueError, AssertionError):
            fail("malformed TSV line %r" % l)
            continue
        if len(f) != 4 or not (f[3] == "REJECTED" or f[3].startswith('"')):
            fail("malformed TSV line %r" % l)
            continue
        have.append(tuple(f[:3]))
        if f[3] == "REJECTED" and verdicts.get(f[1]) == "SUPPORT":
            fail("Calc rejects the SUPPORT code %r of row %s" % (f[1], f[0]))
    for c in sorted(set(want) - set(have)):
        fail("format_code_calc.tsv has no answer for %r" % (c,))
    for c in sorted(set(have) - set(want)):
        fail("format_code_calc.tsv answers %r, which no row asks" % (c,))
    if len(have) != len(set(have)):
        fail("format_code_calc.tsv repeats a line")
    report("Calc answers (codes x values)", len(set(want) & set(have)), len(want))
    for r in rows:
        if r["verdict"] != "OUT OF SCOPE" and "format_code_calc.tsv" not in r["answer"]:
            fail("row %s does not cite tests/format_code_calc.tsv" % r["key"])

    print("format_code_classes: %s" % ("FAIL (%d)" % len(failures) if failures else "all sets examined"))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
