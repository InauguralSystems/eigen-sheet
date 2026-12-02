#!/usr/bin/env python3
"""The en-US section scan BEFORE zforscan's ScanFormat, independent of the app.

Port of tests/vendor/libreoffice-d1b4743f/zformat.cxx:1658-1937 and
809-1142. Source line numbers on branch()/case() calls are executable coverage
identifiers, not a second hand-kept list of transitions. The classes check
derives that list from C++. JSON output includes the consumed prefixes,
original offsets of deleted characters, token calls and each ScanFormat input.

This is a lexical handoff instrument, not a number renderer or a replacement
for Calc's validation of the handoff. Locale services/conversion and extended
LCID calendar insertion are reported as dependencies, never silently modeled.
Run with a code argument for JSON, or --self-test for source/TSV witnesses.
"""
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def lo_space(c):
    # Same source pin, include/o3tl/string_view.hxx:416-430. In particular
    # NBSP is NOT whitespace here, while U+200B IS. Python \s differs.
    n = ord(c)
    return 0 < n <= 32 or 0x2000 <= n <= 0x200b or 0x2028 <= n <= 0x2029


def lo_trim(text):
    start, end = 0, len(text)
    while start < end and lo_space(text[start]):
        start += 1
    while end > start and lo_space(text[end - 1]):
        end -= 1
    return text[start:end]


def lo_int32(text):
    # o3tl::toInt32, string_view.hxx:459-465; sal/rtl/strtmpl.hxx:664-710.
    # Scan rather than int(huge_string), which has Python-specific limits.
    digits = lo_trim(text)
    negative = digits.startswith("-")
    if digits.startswith(("+", "-")):
        digits = digits[1:]
    n = 0
    for digit in digits:
        if not "0" <= digit <= "9":
            break
        n = n * 10 + ord(digit) - ord("0")
        if n > 2**31 - (not negative):
            return 0
    return -n if negative else n


class SectionScan:
    def __init__(self, code):
        self.code = code
        # Original offsets survive deletion. Offsets count Unicode code points.
        self.buf = list(code)
        self.origins = list(range(len(code)))
        self.pos = 0
        self.drops = []
        self.rewrites = []
        self.trace = set()
        self.calls = []

    def branch(self, line, result):
        self.trace.add("if@%d:%s" % (line, "then" if result else "else"))
        return result

    def case(self, line):
        self.trace.add("case@%d" % line)

    def drop(self, state):
        self.drops.append(dict(offset=self.origins[self.pos],
                               char=self.buf[self.pos], state=state))
        del self.buf[self.pos]
        del self.origins[self.pos]

    def combining(self, pos):
        # IsCombiningSymbol, zformat.cxx:1480-1497: parity of a contiguous
        # run of ANY of *, backslash, _. It is not just backslash escaping.
        result = False
        while pos >= 0 and self.buf[pos] in "*\\_":
            result = not result
            pos -= 1
        return result

    def replace(self, start, end, text, reason):
        """Caller buffer edits; inserted characters have no original offset."""
        self.rewrites.append(dict(start=start, before="".join(self.buf[start:end]),
                                  after=text, reason=reason))
        self.buf[start:end] = list(text)
        self.origins[start:end] = [None] * len(text)
        self.pos = start + len(text)

    def keyword_number(self, word):
        # lcl_matchKeywordAndGetNumber:1643-1655; toInt32 reads a numeric
        # prefix (no digits => 0), while the scanner advances keyword+ONE
        # char even for NatNum12..19 (the remaining digit is read as prefix).
        tail = "".join(self.buf[self.pos - 1:])
        if len(tail) <= len(word) or tail[:len(word)].upper() != word:
            return None
        return lo_int32(tail[len(word):])

    def next_symbol(self):
        kind, letter, state, symbol = "FORMAT", " ", "SsStart", ""
        start = self.pos
        # Initialization/loop/end: zformat.cxx:1662-1674,1934-1936.
        self.trace.add("state:SsStart")
        while self.pos < len(self.buf) and state != "SsStop":
            self.trace.add("state:" + state)
            c = self.buf[self.pos]
            self.pos += 1
            if state == "SsStart":                    # :1676
                self.case(1676)
                if self.branch(1677, c == '"'):         # :1677-1681 -> quoted
                    state, symbol = "SsGetQuoted", symbol + c
                elif self.branch(1682, c == "["):       # :1682-1686 -> bracket
                    state, symbol = "SsGetBracketed", symbol + c
                elif self.branch(1687, c == ";"):       # :1687-1692 -> string/re-read
                    state, kind = "SsGetString", "FORMAT"
                    self.pos -= 1
                elif self.branch(1693, c == "]"):       # :1693-1697 -> error/stop
                    state, kind = "SsStop", "ERROR"
                elif self.branch(1698, c == " "):       # :1698-1703 -> start/delete
                    self.pos -= 1
                    self.drop(state)
                else:                                  # :1704-1709 -> string
                    symbol += c
                    state, kind = "SsGetString", "FORMAT"
            elif state == "SsGetBracketed":             # :1711
                self.case(1711)
                if c in "<>=":                         # :1714-1733 -> condition
                    self.case(1714)
                    symbol = symbol.lstrip("[") + c
                    letter, state = c, "SsGetCon"
                    self.case({"<": 1723, ">": 1726, "=": 1729}[c])
                    kind = {"<": "LT", ">": "GT", "=": "EQ"}[c]
                elif c == " ":                         # :1734-1738 -> bracket/delete
                    self.case(1734)
                    self.pos -= 1
                    self.drop(state)
                elif c == "$":                         # :1739-1753 -> locale or string
                    self.case(1739)
                    if self.branch(1740, self.pos < len(self.buf) and self.buf[self.pos] == "-"):
                        symbol = symbol.lstrip("[")
                        kind, state = "LOCALE", "SsGetPrefix"
                    else:
                        kind, state = "FORMAT", "SsGetString"
                    symbol += c
                elif c == "~":                         # :1754-1759 -> string/calendar
                    self.case(1754)
                    kind, state, symbol = "FORMAT", "SsGetString", symbol + c
                else:                                  # :1760-1806
                    self.case(1760)
                    nat, db = self.keyword_number("NATNUM"), self.keyword_number("DBNUM")
                    if self.branch(1767, nat is not None and 0 <= nat <= 19):
                        symbol = symbol.lstrip("[") + "".join(self.buf[self.pos - 1:self.pos + 6])
                        self.pos += 6
                        kind, state = "NATNUM%d" % nat, "SsGetPrefix"  # :1770-1775
                    elif self.branch(1777, db is not None and 1 <= db <= 9):
                        symbol = symbol.lstrip("[") + "".join(self.buf[self.pos - 1:self.pos + 5])
                        self.pos += 5
                        kind, state = "DBNUM%d" % db, "SsGetPrefix"   # :1780-1785
                    elif self.branch(1790, c.upper()[0] in ("H", "M", "S")):
                        symbol, state, letter = symbol + c, "SsGetTime", c  # :1794-1796
                    else:
                        symbol = symbol.lstrip("[") + c
                        kind, state = "COLOR", "SsGetPrefix"         # :1800-1803
            elif state == "SsGetString":                # :1809
                self.case(1809)
                if self.branch(1810, c == '"'):          # :1810-1814 -> quoted
                    state, symbol = "SsGetQuoted", symbol + c
                elif self.branch(1815, c == ";" and (self.pos < 2 or not self.combining(self.pos - 2))):
                    state = "SsStop"                    # :1815-1818 -> stop, separator omitted
                else:
                    symbol += c                         # :1819-1822 -> string, including blanks
            elif state == "SsGetQuoted":                # :1824
                self.case(1824)
                if self.branch(1825, c == '"'):          # :1825-1829 -> string
                    state = "SsGetString"
                symbol += c                             # :1828,1830-1833 -> quoted otherwise
            elif state == "SsGetTime":                  # :1835
                self.case(1835)
                if self.branch(1836, c == "]"):          # :1836-1841 -> string
                    symbol, state, kind = symbol + c, "SsGetString", "FORMAT"
                elif self.branch(1845, c.upper()[0] in ("H", "M", "S")):
                    if self.branch(1849, letter == c):   # :1849-1853 -> time, ONE repeat
                        symbol, letter = symbol + c, " "
                    else:                               # :1854-1859 -> prefix, kind unchanged!
                        symbol, state = symbol.lstrip("[") + c, "SsGetPrefix"
                else:                                   # :1861-1867 -> colour prefix
                    symbol = symbol.lstrip("[") + c
                    kind, state = "COLOR", "SsGetPrefix"
            elif state == "SsGetCon":                   # :1870
                self.case(1870)
                if c == "<":                            # :1873-1876 -> error/stop
                    self.case(1873)
                    state, kind = "SsStop", "ERROR"
                elif c == ">":                          # :1877-1890
                    self.case(1877)
                    if self.branch(1878, letter == "<"):
                        symbol, letter, state, kind = symbol + c, " ", "SsStop", "NE"
                    else:
                        state, kind = "SsStop", "ERROR"
                elif c == "=":                          # :1891-1909
                    self.case(1891)
                    if self.branch(1892, letter == "<"):
                        symbol, letter, kind = symbol + c, " ", "LE"
                    elif self.branch(1898, letter == ">"):
                        symbol, letter, kind = symbol + c, " ", "GE"
                    else:
                        state, kind = "SsStop", "ERROR"
                elif c == " ":                          # :1910-1914 -> condition/delete
                    self.case(1910)
                    self.pos -= 1
                    self.drop(state)
                else:                                   # :1915-1918 -> stop/re-read number
                    self.case(1915)
                    state = "SsStop"
                    self.pos -= 1
            elif state == "SsGetPrefix":                # :1921
                self.case(1921)
                if self.branch(1922, c == "]"):          # :1922-1925 -> stop, ] omitted
                    state = "SsStop"
                else:
                    symbol += c                         # :1926-1929 -> prefix
            else:
                raise AssertionError("unreachable switch default: " + state)  # :1931-1932
        self.trace.add("state:" + state)
        # :1670 loop exits at EOF in any state, or on SsStop. Preserve the
        # unfinished state instead of inventing a missing quote/bracket.
        self.trace.add("exit:" + state)
        token = dict(kind=kind, symbol=symbol, state=state, start=start, end=self.pos,
                     consumed="".join(self.buf[start:self.pos]))
        self.calls.append(token)
        return token

    def sections(self):
        sections, error, dependencies = [], None, []
        condition = False
        # zformat.cxx:803-809: up to four sections; don't split on raw ';'.
        for index in range(4):
            section = dict(index=index, prefixes=[], leftover=None, scanned=True, type=None)
            sections.append(section)
            color = numeral = locale = False
            while True:                                # :819-822,1116 prefix do/while
                start = self.pos
                token = self.next_symbol()
                kind, symbol = token["kind"], token["symbol"]
                canonical = symbol
                if kind in ("LT", "GT", "EQ", "NE", "LE", "GE"):
                    # :823-895 condition ownership, number and closing bracket.
                    if index == 0 and not condition:
                        condition = True
                    elif not (index == 1 and condition):
                        error = "condition position"
                        break
                    number = ""
                    number_start = self.pos
                    # ImpGetNumber :1434-1461 deletes blanks up to ']'.
                    while self.pos < len(self.buf) and self.buf[self.pos] != "]":
                        if self.buf[self.pos] == " ":
                            self.drop("ImpGetNumber")
                        else:
                            number += self.buf[self.pos]
                            self.pos += 1
                    # :843-876 invalid/missing number is replaced by 0.
                    # Simple en-US numbers need no locale service. For other
                    # spellings, report the dependency instead of pretending
                    # Python float() is Calc's IsNumberFormat (:847-855).
                    value = None
                    if not number:
                        value = 0.0
                        self.replace(self.pos, self.pos, "0", "missing condition number :875")
                    elif re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", number):
                        value = float(number)
                        if not math.isfinite(value):
                            value = 0.0
                            self.replace(number_start, self.pos, "0", "condition overflow :851-855")
                    else:
                        dependencies.append("condition numeric validation/normalization: " + number)
                    token["number"] = number
                    token["limit"] = value
                    if self.pos == len(self.buf):
                        error = "condition missing ]"
                        break
                    self.pos += 1                      # :885-888 closing bracket
                elif kind.startswith(("NATNUM", "DBNUM")):
                    # :919-995 duplicate numeral and NatNum12 parameters.
                    params = lo_trim(symbol.partition(" ")[2])
                    if numeral or (kind.startswith("NATNUM") and kind != "NATNUM12" and params):
                        error = "numeral prefix"
                        break
                    numeral = True
                    if kind.startswith("NATNUM"):
                        num = int(kind[6:])
                        canonical = "NatNum%d" % num
                        if num == 12:                  # :960-971 default parameters
                            if "CURRENCY" in params:
                                # rLoc().getCurrBankSymbol() for fixed en-US.
                                params = params.replace("CURRENCY", "USD")
                            canonical += " " + (params or "cardinal")
                    else:
                        canonical = "DBNum%d" % int(kind[5:])  # :992-994
                elif kind == "COLOR":                   # :902-918; GetColor zforscan:541-657
                    name = symbol.upper()
                    indexed = re.fullmatch(r"COLOR *([0-9]+) *", name)
                    valid = name in ("BLACK", "BLUE", "GREEN", "CYAN", "RED", "MAGENTA",
                                     "BROWN", "GREY", "YELLOW", "WHITE")
                    valid |= bool(indexed and 1 <= lo_int32(indexed[1]) <= 64)
                    if color or not valid:
                        error = "color prefix"
                        break
                    color = True
                    canonical = "COLOR" + symbol[5:].strip(" ") if indexed else name
                elif kind == "LOCALE":                  # :997-1091
                    if locale or not (self.pos and self.buf[self.pos - 1] == "]"):
                        error = "locale prefix"
                        break
                    locale = True
                    # ImpGetLocaleType :1607-1640 accepts zero to eight
                    # hex digits, including an empty payload (raw value 0).
                    if not re.fullmatch(r"\$-[0-9a-fA-F]{0,8}", symbol):
                        error = "locale identifier"
                        break
                    # Pure locale is consumed. Installed locale tables, and
                    # ImpObtainCalendarAndNumerals :423-715, are dependencies.
                    raw = int(symbol[2:] or "0", 16)
                    # LocaleType :1584 and caller :1011-1015. Same source pin,
                    # include/i18nlangtag/lang.h:101: LANGUAGE_DONTKNOW=0x03ff.
                    if raw & 0xffff == 0x03ff:
                        error = "locale identifier"
                        break
                    if raw > 0xffff:
                        dependencies.append("extended LCID calendar/numerals: " + symbol)
                    elif index == 0 and raw in (0, 0x409):
                        canonical = ""                 # :1026-1065 plain installed locale
                    elif index > 0:
                        canonical = "$-%X" % raw        # :1075; generateCode :1538-1565
                    else:
                        dependencies.append("locale keyword/character services: " + symbol)
                elif kind == "FORMAT":                 # :1118-1142: handoff, even if empty
                    section["leftover"] = symbol
                    section["type"] = "EMPTY" if not symbol else ("TEXT" if index == 3 else "SCAN")
                    break
                else:                                  # :1227-1235
                    error = "scanner error"
                    break
                token["consumed"] = "".join(self.buf[start:self.pos])
                token["prefix_end"] = self.pos
                section["prefixes"].append(dict(token))
                # :1093-1112 normalize a prefix only when the spelling changed.
                # A condition sets nPosOld directly at :895, not this branch.
                if kind not in ("LT", "GT", "EQ", "NE", "LE", "GE") and canonical != symbol:
                    self.replace(start, self.pos, "[" + canonical + "]" if canonical else "",
                                 "canonical prefix :1101-1110")
            if error:
                break
            if self.pos < len(self.buf) and self.buf[self.pos - 1] != ";":
                # SsGetTime can fall into SsGetPrefix without changing FORMAT
                # (:1854-1859). ScanFormat must adjudicate this malformed
                # handoff before the loop can continue (:1142-1146,1220-1224).
                dependencies.append("further sections require ScanFormat to accept " + repr(symbol))
                # On success :1176-1182 replaces the consumed string and
                # inserts/advances over ';'. At this boundary that is exactly
                # another next_symbol call at the current unconsumed tail.
            if self.pos == len(self.buf):                # :1250-1277 trailing empty section
                if index < 3 and self.code.endswith(";"):
                    sections.append(dict(index=index + 1, prefixes=[], leftover="",
                                         scanned=False, type="EMPTY"))
                    # :1267-1268: the current buffer, not the original code.
                    if self.buf and self.buf[self.pos - 1] != ";":
                        self.replace(self.pos, self.pos, ";", "trailing empty section :1268")
                if index == 2 and kind == "FORMAT" and self.pos and self.buf[self.pos - 1] == ";":
                    # :1270-1275 (#83510): even a semicolon exposed by deleting
                    # a blank-only THIRD section makes the fourth type TEXT.
                    fourth = next((s for s in sections if s["index"] == 3), None)
                    if fourth is None:
                        fourth = dict(index=3, prefixes=[], leftover="", scanned=False)
                        sections.append(fourth)
                    fourth["type"] = "TEXT"
                break
        # Report any remaining input without inventing a fifth loop iteration.
        fourth = next((s for s in sections if s["index"] == 3), None)
        text_mode = ("hidden" if not fourth["leftover"] else "format") if fourth and fourth["type"] == "TEXT" else "passthrough"
        return dict(code=self.code, sections=sections, text_mode=text_mode, drops=self.drops,
                    rewrites=self.rewrites,
                    calls=self.calls, mutated="".join(self.buf),
                    unscanned="".join(self.buf[self.pos:]), error=error,
                    dependencies=dependencies, trace=sorted(self.trace))


def scan(code):
    return SectionScan(code).sections()


def self_test():
    # Source witnesses, before any rendering: these protect the exact handoff,
    # including the surprising time-to-prefix arm that leaves kind=FORMAT.
    witnesses = {
        " 0": ["0"], "0;[RED] -0": ["0", "-0"],
        "0.00;  (0.00)": ["0.00", "(0.00)"],
        "[>0] 0;0": ["0", "0"], "[$EUR] 0": ["[$EUR] 0"],
        "[$-409] 0": ["0"], "0 0 ": ["0 0 "],
        "[$-] 0": ["0"], "[$-00000409] 0": ["0"],
        '" "0': ['" "0'], "\\ 0": ["\\ 0"],
        "0\\;0;0": ["0\\;0", "0"], "0_;0": ["0_;0"],
        "[HHH]0": ["HHH", "0"], "0;;;": ["0", "", "", ""],
    }
    failures = 0
    for code, expected in witnesses.items():
        got = [s["leftover"] for s in scan(code)["sections"]]
        if got != expected:
            print("FAIL handoff %r: %r expected %r" % (code, got, expected))
            failures += 1
    # This is deterministic prefix syntax, before installed-locale services.
    for code in ("[$-000000409]0", "[$-3ff]0", "0;[$-3FF]0", "[$-103ff]0"):
        if scan(code)["error"] != "locale identifier":
            print("FAIL locale prefix %r: must cancel before handoff" % code)
            failures += 1
    for code in ("[DBNum\u00a01]0", "[NatNum1 \u00a0]0"):
        if not scan(code)["error"]:
            print("FAIL source whitespace: %r must cancel" % code)
            failures += 1
    if scan("[COLOR" + "1" * 5000 + "]0")["error"] != "color prefix":
        print("FAIL source integer overflow: oversized COLOR must cancel")
        failures += 1
    caller_cases = {
        "[<] 0": ("[<0]0", 4),
        "[$-409] 0": ("0", 0),
        "[red] 0": ("[RED]0", 5),
        "[NatNum12] 0": ("[NatNum12 cardinal]0", 19),
    }
    for code, (buffer, start) in caller_cases.items():
        result = scan(code)
        if result["mutated"] != buffer or result["calls"][-1]["start"] != start:
            print("FAIL caller %r: buffer=%r start=%r expected %r/%r" %
                  (code, result["mutated"], result["calls"][-1]["start"], buffer, start))
            failures += 1
    print("format_code_sections: caller buffers=%d" % len(caller_cases))
    print("format_code_sections: handoffs=%d failed=%d" % (len(witnesses), failures))
    # Match each port handoff to an independently spelled control, then
    # require the actual TSV display strings of BOTH to agree on all cells.
    # Only syntax in the handoff is canonicalized; Calc text stays byte exact.
    import format_code_calc as fcc
    answers = {}
    for line in open(fcc.TSV, encoding="utf-8").read().splitlines()[1:]:
        _key, code, value, shown = line.split("\t")
        k = (code, value)
        assert k not in answers or answers[k] == shown, "inconsistent Calc ledger"
        answers[k] = shown

    def leftovers(code):
        result = scan(code)
        assert not result["error"], (code, result["error"])
        return [re.sub(r'"( +)"', r'\1', s["leftover"]) for s in result["sections"]]

    cells = tsv_failures = 0
    for _key, code, control in fcc.section_blank_pairs():
        same_handoff = leftovers(code) == leftovers(control)
        for value in fcc.VALUE_SETS["num+text"]:
            a, b = answers.get((code, value)), answers.get((control, value))
            cells += 1
            if not same_handoff or a is None or b is None or a != b or a == "REJECTED":
                print("FAIL TSV section %r vs %r | %s | handoff=%r/%r | calc=%s/%s" %
                      (code, control, value, leftovers(code), leftovers(control), a, b))
                tsv_failures += 1
    failures += tsv_failures
    print("format_code_sections: TSV pairs=%d cells=%d failed=%d" %
          (len(fcc.section_blank_pairs()), cells, tsv_failures))
    blank_failures = 0
    for code in fcc.blank_only_codes():
        result = scan(code)
        # All generated nonblank sections are simple numeric bodies. Calc
        # displays text unchanged unless the caller gives the fourth type TEXT.
        expected = '""' if result["text_mode"] == "hidden" else '"each"'
        shown = answers.get((code, '"each"'))
        if result["error"] or shown != expected:
            print("FAIL blank-only %r: mode=%s calc=%s expected=%s" %
                  (code, result["text_mode"], shown, expected))
            blank_failures += 1
        # Removing the blanks leaves the same numeric sections. The special
        # caller branch affects text selection only, so compare all four
        # numeric displays to those separately measured empty-section codes.
        control = code.replace("[RED]", "").replace(" ", "")
        for value in fcc.VALUE_SETS["num"]:
            expected = answers.get((control, value)) if control else '""'
            shown = answers.get((code, value))
            if expected is None or shown != expected:
                print("FAIL blank-only numeric %r vs %r | %s: calc=%s/%s" %
                      (code, control, value, shown, expected))
                blank_failures += 1
    failures += blank_failures
    print("format_code_sections: blank-only codes=%d failed=%d" %
          (len(fcc.blank_only_codes()), blank_failures))
    return failures


if __name__ == "__main__":
    if sys.argv[1:] in ([], ["--self-test"]):
        sys.exit(bool(self_test()))
    if len(sys.argv) != 2:
        sys.exit("usage: format_code_sections.py CODE | --self-test")
    print(json.dumps(scan(sys.argv[1]), ensure_ascii=False, indent=2))
