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


class SectionScan:
    def __init__(self, code):
        self.code = code
        # Original offsets survive deletion. Offsets count Unicode code points.
        self.buf = list(code)
        self.origins = list(range(len(code)))
        self.pos = 0
        self.drops = []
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

    def keyword_number(self, word):
        # lcl_matchKeywordAndGetNumber:1643-1655; toInt32 reads a numeric
        # prefix (no digits => 0), while the scanner advances keyword+ONE
        # char even for NatNum12..19 (the remaining digit is read as prefix).
        tail = "".join(self.buf[self.pos - 1:])
        if len(tail) <= len(word) or tail[:len(word)].upper() != word:
            return None
        m = re.match(r"\s*([+-]?[0-9]+)", tail[len(word):])
        n = int(m[1]) if m else 0
        return n if -(2**31) <= n < 2**31 else 0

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
                    elif self.branch(1790, c.upper() in ("H", "M", "S")):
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
                elif self.branch(1845, c.upper() in ("H", "M", "S")):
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
            section = dict(index=index, prefixes=[], leftover=None)
            sections.append(section)
            color = numeral = locale = False
            while True:                                # :819-822,1116 prefix do/while
                start = self.pos
                token = self.next_symbol()
                kind, symbol = token["kind"], token["symbol"]
                if kind in ("LT", "GT", "EQ", "NE", "LE", "GE"):
                    # :823-895 condition ownership, number and closing bracket.
                    if index == 0 and not condition:
                        condition = True
                    elif not (index == 1 and condition):
                        error = "condition position"
                        break
                    number = ""
                    # ImpGetNumber :1434-1461 deletes blanks up to ']'.
                    while self.pos < len(self.buf) and self.buf[self.pos] != "]":
                        if self.buf[self.pos] == " ":
                            self.drop("ImpGetNumber")
                        else:
                            number += self.buf[self.pos]
                            self.pos += 1
                    if self.pos == len(self.buf):
                        error = "condition missing ]"
                        break
                    self.pos += 1
                    # :843-876 invalid/missing number is replaced by 0.
                    # Simple en-US numbers need no locale service. For other
                    # spellings, report the dependency instead of pretending
                    # Python float() is Calc's IsNumberFormat (:847-855).
                    value = None
                    if not number:
                        value = 0.0
                    elif re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", number):
                        value = float(number)
                        if not math.isfinite(value):
                            value = 0.0
                    else:
                        dependencies.append("condition numeric validation/normalization: " + number)
                    token["number"] = number
                    token["limit"] = value
                elif kind.startswith(("NATNUM", "DBNUM")):
                    # :919-995 duplicate numeral and NatNum12 parameters.
                    params = symbol.partition(" ")[2].strip()
                    if numeral or (kind.startswith("NATNUM") and kind != "NATNUM12" and params):
                        error = "numeral prefix"
                        break
                    numeral = True
                elif kind == "COLOR":                   # :902-918; GetColor zforscan:541-657
                    name = symbol.upper()
                    indexed = re.fullmatch(r"COLOR *([0-9]+) *", name)
                    valid = name in ("BLACK", "BLUE", "GREEN", "CYAN", "RED", "MAGENTA",
                                     "BROWN", "GREY", "YELLOW", "WHITE")
                    valid |= bool(indexed and 1 <= int(indexed[1]) <= 64)
                    if color or not valid:
                        error = "color prefix"
                        break
                    color = True
                elif kind == "LOCALE":                  # :997-1091
                    if locale or not (self.pos and self.buf[self.pos - 1] == "]"):
                        error = "locale prefix"
                        break
                    locale = True
                    if not re.fullmatch(r"\$-[0-9a-fA-F]+", symbol):
                        error = "locale identifier"
                        break
                    # Pure locale is consumed. Installed locale tables, and
                    # ImpObtainCalendarAndNumerals :423-715, are dependencies.
                    if len(symbol[2:]) > 4:
                        dependencies.append("extended LCID calendar/numerals: " + symbol)
                    elif int(symbol[2:], 16) != 0x409:
                        dependencies.append("locale keyword/character services: " + symbol)
                elif kind == "FORMAT":                 # :1118-1142: handoff, even if empty
                    section["leftover"] = symbol
                    break
                else:                                  # :1227-1235
                    error = "scanner error"
                    break
                token["consumed"] = "".join(self.buf[start:self.pos])
                section["prefixes"].append(dict(token))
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
                    sections.append(dict(index=index + 1, prefixes=[], leftover=""))
                break
        # Extra sections are a downstream ScanFormat error in Calc, not
        # another ImpNextSymbol call. Report them without inventing a fifth.
        return dict(code=self.code, sections=sections, drops=self.drops,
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
    return failures


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(bool(self_test()))
    if len(sys.argv) != 2:
        sys.exit("usage: format_code_sections.py CODE | --self-test")
    print(json.dumps(scan(sys.argv[1]), ensure_ascii=False, indent=2))
