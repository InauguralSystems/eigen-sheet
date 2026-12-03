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

    def char_case(self, line, result):
        if result:
            self.case(line)
        return result

    def caller_branch(self, line, result):
        self.trace.add("caller@%d:%s" % (line, "then" if result else "else"))
        return result

    def caller_case(self, line):
        self.trace.add("caller-case@%d" % line)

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
                if self.char_case(1714, c in "<>="):    # :1714-1733 -> condition
                    symbol = symbol.lstrip("[") + c
                    letter, state = c, "SsGetCon"
                    if self.char_case(1723, c == "<"):
                        kind = "LT"
                    elif self.char_case(1726, c == ">"):
                        kind = "GT"
                    elif self.char_case(1729, c == "="):
                        kind = "EQ"
                elif self.char_case(1734, c == " "):     # :1734-1738 -> bracket/delete
                    self.pos -= 1
                    self.drop(state)
                elif self.char_case(1739, c == "$"):     # :1739-1753 -> locale or string
                    if self.branch(1740, self.pos < len(self.buf) and self.buf[self.pos] == "-"):
                        symbol = symbol.lstrip("[")
                        kind, state = "LOCALE", "SsGetPrefix"
                    else:
                        kind, state = "FORMAT", "SsGetString"
                    symbol += c
                elif self.char_case(1754, c == "~"):     # :1754-1759 -> string/calendar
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
                if self.char_case(1873, c == "<"):        # :1873-1876 -> error/stop
                    state, kind = "SsStop", "ERROR"
                elif self.char_case(1877, c == ">"):      # :1877-1890
                    if self.branch(1878, letter == "<"):
                        symbol, letter, state, kind = symbol + c, " ", "SsStop", "NE"
                    else:
                        state, kind = "SsStop", "ERROR"
                elif self.char_case(1891, c == "="):      # :1891-1909
                    if self.branch(1892, letter == "<"):
                        symbol, letter, kind = symbol + c, " ", "LE"
                    elif self.branch(1898, letter == ">"):
                        symbol, letter, kind = symbol + c, " ", "GE"
                    else:
                        state, kind = "SsStop", "ERROR"
                elif self.char_case(1910, c == " "):      # :1910-1914 -> condition/delete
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
        condition = cancel = False
        op1 = op2 = None
        limit1 = limit2 = 0.0
        index = 0
        conditions = ("LT", "GT", "EQ", "NE", "LE", "GE")
        def prefix(kind):
            # lcl_SvNumberformat_IsBracketedPrefix :377-424
            return kind in conditions or kind in ("COLOR", "LOCALE") or kind.startswith(("NATNUM", "DBNUM"))
        # :809,1116: both guards are part of the source-derived population.
        while self.caller_branch(809, index < 4 and not cancel):
            section = dict(index=index, prefixes=[], leftover=None, scanned=True, type=None)
            sections.append(section)
            color = numeral = locale = False
            while True:
                start = self.pos
                token = self.next_symbol()
                kind, symbol = token["kind"], token["symbol"]
                canonical = symbol
                if self.caller_branch(823, kind in conditions):
                    if self.caller_branch(825, index == 0 and not condition):
                        condition, op1 = True, kind
                    elif self.caller_branch(830, index == 1 and condition):
                        op2 = kind
                    else:
                        error, cancel = "condition position", True
                    if self.caller_branch(839, not cancel):
                        number = ""
                        number_start = self.pos
                        # ImpGetNumber :1434-1461 deletes only U+0020.
                        while self.branch(1444, self.pos < len(self.buf)):
                            if self.branch(1447, self.buf[self.pos] == "]"):
                                break
                            if self.branch(1449, self.buf[self.pos] == " "):
                                self.drop("ImpGetNumber")
                            else:
                                number += self.buf[self.pos]
                                self.pos += 1
                        value = None
                        if self.caller_branch(843, bool(number)):
                            # :847-869: IsNumberFormat and conversion services.
                            if re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", number):
                                value = float(number)
                                if not math.isfinite(value):
                                    value = 0.0
                                    self.replace(number_start, self.pos, "0", "condition overflow :851-855")
                            else:
                                dependencies.append("condition numeric validation/normalization: " + number)
                        else:
                            value = 0.0
                            self.replace(self.pos, self.pos, "0", "missing condition number :875")
                        token["number"], token["limit"] = number, value
                        if self.caller_branch(877, index == 0):
                            limit1 = value
                        else:
                            limit2 = value
                        if self.caller_branch(885, self.pos < len(self.buf) and self.buf[self.pos] == "]"):
                            self.pos += 1
                        else:
                            error, cancel = "condition missing ]", True
                elif self.caller_branch(897, prefix(kind)):
                    if kind == "COLOR":
                        self.caller_case(902)
                        if self.caller_branch(903, color):
                            error, cancel = "color prefix", True
                        else:
                            name = symbol.upper()
                            indexed = re.fullmatch(r"COLOR *([0-9]+) *", name)
                            valid = name in ("BLACK", "BLUE", "GREEN", "CYAN", "RED", "MAGENTA", "BROWN", "GREY", "YELLOW", "WHITE")
                            valid |= bool(indexed and 1 <= lo_int32(indexed[1]) <= 64)
                            if self.caller_branch(912, not valid):
                                error, cancel = "color prefix", True
                            else:
                                color = True
                                canonical = "COLOR" + symbol[5:].strip(" ") if indexed else name
                    elif kind.startswith("NATNUM"):
                        self.caller_case(919)
                        if self.caller_branch(939, numeral):
                            error, cancel = "numeral prefix", True
                        else:
                            params = ""
                            if self.caller_branch(948, " " in symbol):
                                params = lo_trim(symbol.partition(" ")[2])
                            num = int(kind[6:])
                            if self.caller_branch(954, bool(params) and num != 12):
                                error, cancel = "numeral prefix", True
                            else:
                                numeral = True
                                canonical = "NatNum%d" % num
                                if self.caller_branch(963, num == 12):
                                    if self.caller_branch(965, not params):
                                        params = "cardinal"
                                    elif self.caller_branch(967, "CURRENCY" in params):
                                        params = params.replace("CURRENCY", "USD")
                                    canonical += " " + params
                    elif kind.startswith("DBNUM"):
                        self.caller_case(975)
                        if self.caller_branch(984, numeral):
                            error, cancel = "numeral prefix", True
                        else:
                            numeral = True
                            canonical = "DBNum%d" % int(kind[5:])
                    elif kind == "LOCALE":
                        self.caller_case(997)
                        if self.caller_branch(998, locale or not (self.pos and self.buf[self.pos - 1] == "]")):
                            error, cancel = "locale prefix", True
                        else:
                            raw = int(symbol[2:] or "0", 16) if re.fullmatch(r"\$-[0-9a-fA-F]{0,8}", symbol) else None
                            if self.caller_branch(1011, raw is None or raw & 0xffff == 0x03ff):
                                error, cancel = "locale identifier", True
                            else:
                                locale = True
                                # :1026-1075: installed-locale services. Only
                                # the en-US/system plain locale is decided here.
                                if index == 0 and raw in (0, 0x409):
                                    canonical = ""
                                elif index > 0:
                                    canonical = "$-%X" % raw
                                else:
                                    dependencies.append("locale keyword/character services: " + symbol)
                                if self.caller_branch(1080, len(symbol) > 6):
                                    if raw > 0xffff:
                                        dependencies.append("extended LCID calendar/numerals: " + symbol)
                    if self.caller_branch(1093, not cancel):
                        if self.caller_branch(1095, canonical == symbol):
                            pass
                        else:
                            replacement = ""
                            if self.caller_branch(1102, bool(canonical)):
                                replacement = "[" + canonical + "]"
                            self.replace(start, self.pos, replacement, "canonical prefix :1101-1110")
                if prefix(kind) and not cancel:
                    token["consumed"] = "".join(self.buf[start:self.pos])
                    token["prefix_end"] = self.pos
                    section["prefixes"].append(dict(token))
                if not self.caller_branch(1116, not cancel and prefix(kind)):
                    break
            if self.caller_branch(1119, not cancel):
                if self.caller_branch(1121, kind == "FORMAT"):
                    if self.caller_branch(1123, index == 1 and op1 is None):
                        op1 = "GT"
                    elif self.caller_branch(1127, index == 2 and op2 is None):
                        op2 = "LT"
                    section["leftover"] = symbol
                    if self.caller_branch(1131, not symbol):
                        section["type"] = "EMPTY"
                    else:
                        # :1138-1225: ScanFormat, its type result, rewrites and
                        # text-section relocation are explicitly dependencies.
                        section["type"] = "TEXT" if index == 3 else "SCAN"
                        # :1176-1182. ScanFormat's spelling/type/validation is
                        # external; its splice removes the consumed separator.
                        # Model that splice even when its body is unchanged.
                        self.replace(start, self.pos, symbol, "ScanFormat identity splice :1176")
                        if self.caller_branch(1179, self.pos < len(self.buf)):
                            self.replace(self.pos, self.pos, ";", "section separator :1181")
                elif self.caller_branch(1227, kind == "ERROR"):
                    error, cancel = "scanner error", True
                elif self.caller_branch(1232, prefix(kind)):
                    error, cancel = "prefix in string", True
            # :1238-1248,1279-1281 are error-cursor/numeral date-language
            # metadata, independent of the lexical handoffs reported here.
            if self.caller_branch(1250, self.pos == len(self.buf)):
                if self.caller_branch(1252, index < 3 and self.code.endswith(";")):
                    if self.caller_branch(1259, index == 0 and op1 is None):
                        op1 = "GT"
                    elif self.caller_branch(1263, index == 1 and op2 is None):
                        op2 = "LT"
                    sections.append(dict(index=index + 1, prefixes=[], leftover="", scanned=False, type="EMPTY"))
                    if self.caller_branch(1268, bool(self.buf) and self.buf[self.pos - 1] != ";"):
                        self.replace(self.pos, self.pos, ";", "trailing empty section :1268")
                if self.caller_branch(1271, index == 2 and kind == "FORMAT" and bool(self.pos) and self.buf[self.pos - 1] == ";"):
                    # #83510: test the buffer AFTER deletions and insertions.
                    fourth = next((s for s in sections if s["index"] == 3), None)
                    if fourth is None:
                        fourth = dict(index=3, prefixes=[], leftover="", scanned=False, synthetic_type=True)
                        sections.append(fourth)
                    fourth["type"] = "TEXT"
                cancel = True
            index += 1
        fourth = next((s for s in sections if s["index"] == 3), None)
        text_mode = ("hidden" if not fourth["leftover"] else "format") if fourth and fourth["type"] == "TEXT" else "passthrough"
        return dict(code=self.code, sections=sections, text_mode=text_mode, operators=[op1, op2],
                    limits=[limit1, limit2], drops=self.drops,
                    rewrites=self.rewrites, calls=self.calls, mutated="".join(self.buf),
                    unscanned="".join(self.buf[self.pos:]), error=error,
                    dependencies=dependencies, trace=sorted(self.trace))


def scan(code):
    return SectionScan(code).sections()


def handoff_code(result):
    """Serialize the port's EFFECT, not its input or branch labels.

    Calc independently normalizes this spelling; its returned FormatString
    must equal the original's. Keep a second observation of mutated so the
    1176/1268 splice cannot disappear behind reconstructing section separators.
    Explicit conditions use the returned operators AND limits. Implicit
    defaults are observed by literal_selection, without adding conditions
    that could change Calc's negative-sign rules.
    """
    parts = []
    spell = dict(LT="<", GT=">", EQ="=", NE="<>", LE="<=", GE=">=")
    for section in result["sections"]:
        if section.get("synthetic_type"):
            continue  # 1271 changes a type; it does not add source text
        if (not section["scanned"] and not section["leftover"] and parts
                and result["sections"][section["index"] - 1]["leftover"].count('"') % 2):
            # :1252 can create an implied empty slot after a semicolon
            # INSIDE an unclosed quoted region. No source separator was
            # consumed, and :1268 appends none when the last char is ';'.
            # Serializing another ';' would extend the literal body.
            continue
        prefixes = []
        for token in section["prefixes"]:
            if "number" in token:
                index = section["index"]
                number = result["limits"][index]
                text = token["number"] if number is None else str(number)
                prefixes.append("[" + spell.get(result["operators"][index], "MISSING") + text + "]")
            else:
                prefixes.append(token["consumed"])
        parts.append("".join(prefixes) + (section["leftover"] or ""))
    # An empty fourth FORMAT skips ScanFormat's separator-removing splice
    # (:1131-1138), so its consumed terminal separator stays in the buffer.
    trailing = (len(parts) == 4 and result["sections"][-1]["type"] == "EMPTY"
                and result["calls"][-1]["consumed"] == ";")
    return ";".join(parts) + (";" if trailing else "") + ((";" + result["unscanned"]) if result["unscanned"] else "")


def selected_section(result, value):
    """Select a port handoff; no numeric renderer in the bar.

    Source: ImpCheckCondition:2149-2172, GetSubformatIndex:2450-2472;
    two-section zero adjustment:1362-1366. None means an external body/type
    or numeric-input dependency, never an invented displayed string.
    """
    if result["error"]:
        return None
    sections = {s["index"]: s for s in result["sections"]}
    if value.startswith('"'):
        if any("@" in (s["leftover"] or "") for s in sections.values()):
            return None  # ScanFormat's TEXT typing/relocation dependency
        if result["text_mode"] == "passthrough":
            return None
        index = 3
    else:
        number = float(value)
        operators = list(result["operators"])
        limits = result["limits"]
        if any(n is None for n in limits):
            return None
        # This post-loop adjustment is observable at zero, including a
        # specified EMPTY second section (0;). Keep lexical operators intact.
        if (operators == ["GT", None] and limits == [0.0, 0.0]
                and not (sections.get(2, {}).get("leftover"))):
            operators[0] = "GE"
        def test(op, limit):
            return {None: True, "LT": number < limit, "GT": number > limit,
                    "EQ": number == limit, "NE": number != limit,
                    "LE": number <= limit, "GE": number >= limit}[op]
        index = 0 if test(operators[0], limits[0]) else 1 if test(operators[1], limits[1]) else 2
    section = sections.get(index)
    if (section and not section["leftover"] and len(sections) == 1
            and any("number" in t for t in section["prefixes"])
            and not result["mutated"].endswith(";")):
        return None  # 1306: missing conditional first body becomes GENERAL
    return section


def literal_selection(result, value, standard=None):
    if value.startswith('"') and result["text_mode"] == "passthrough":
        if any("@" in (s["leftover"] or "") for s in result["sections"]):
            return None
        return json.loads(value)
    section = selected_section(result, value)
    if not section:
        return None  # post-loop GENERAL/ScanFormat text relocation
    body = section["leftover"] or ""
    if not body:
        if value.startswith('"') or section["type"] == "EMPTY":
            return ""
        # :2591-2599: zero tokens with a non-EMPTY type uses Standard.
        # Its text comes from Calc's separately measured GENERAL row.
        return standard
    if re.fullmatch(r'"[^";]*"', body):
        return body[1:-1]
    return None


def body_query(result, value):
    """Replay the SELECTED body in Calc, without rejoining its separators.

    Nonnegative numeric inputs avoid external negative-sign policy. All
    prefixes other than selection conditions stay with the body. Text typing
    and missing implicit GENERAL sections stay explicitly external.
    """
    if value.startswith('"') or float(value) < 0:
        return None
    if any("@" in (s["leftover"] or "") for s in result["sections"]):
        return None
    section = selected_section(result, value)
    if not section or not section["leftover"]:
        return None  # literal_selection observes EMPTY versus Standard
    return "".join(t["consumed"] for t in section["prefixes"] if "number" not in t) + section["leftover"]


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
    cancellations = {
        "[RED][BLUE]0": "color prefix", "0;[>0]0": "condition position",
        "[>0][<0]0": "condition position", "0;0;[>0]0": "condition position",
        "[NatNum1][NatNum2]0": "numeral prefix", "[DBNum1][DBNum2]0": "numeral prefix",
        "[NatNum1 p]0": "numeral prefix", "[$-409][$-409]0": "locale prefix",
    }
    for code, expected in cancellations.items():
        got = scan(code)["error"]
        if got != expected:
            print("FAIL caller cancel %r: %r expected %r" % (code, got, expected))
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
    print("format_code_sections: caller cancellations=%d" % len(cancellations))
    print("format_code_sections: handoffs=%d failed=%d" % (len(witnesses), failures))
    # Match each port handoff to an independently spelled control, then
    # require the actual TSV display strings of BOTH to agree on all cells.
    # Only syntax in the handoff is canonicalized; Calc text stays byte exact.
    import format_code_calc as fcc
    answers = {}
    for line in open(fcc.TSV, encoding="utf-8").read().splitlines()[1:]:
        _key, code, value, shown = fcc.parse_record(line)
        k = (code, value)
        assert k not in answers or answers[k] == shown, "inconsistent Calc ledger"
        answers[k] = shown
    for code in cancellations:
        for value in fcc.VALUE_SETS["num+text"]:
            if answers.get((code, value)) != "REJECTED":
                print("FAIL caller cancellation Calc %r | %s: %s" %
                      (code, value, answers.get((code, value))))
                failures += 1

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
    terminal_failures = 0
    for code in fcc.raw_terminal_codes():
        result = scan(code)
        for value in fcc.VALUE_SETS["num+text"]:
            if value.startswith('"'):
                expected = '""' if result["text_mode"] == "hidden" else '"each"'
                if result["text_mode"] == "format":
                    body = result["sections"][3]["leftover"]
                    expected = json.dumps(body.replace("\\;", ";").replace("_;", " ").replace("*;", "").replace('"', ''), ensure_ascii=False)
            else:
                index = 1 if float(value) < 0 and len(result["sections"]) > 1 else 0
                if float(value) == 0 and len(result["sections"]) > 2:
                    index = 2
                section = result["sections"][index]
                if section["type"] != "EMPTY":
                    continue
                expected = '""'
            shown = answers.get((code, value))
            if result["error"] or shown != expected:
                print("FAIL raw terminal %r | %s: calc=%s expected=%s" % (code, value, shown, expected))
                terminal_failures += 1
    failures += terminal_failures
    print("format_code_sections: raw terminal codes=%d failed=%d" % (len(fcc.raw_terminal_codes()), terminal_failures))
    whitespace_failures = 0
    for code in fcc.leading_whitespace_codes():
        result = scan(code)
        char = next(c for c in code if c in "\t\u00a0\u200b")
        if result["error"] or result["drops"] or not any(char in (s["leftover"] or "") for s in result["sections"]):
            print("FAIL retained whitespace %r: %r" % (code, result["drops"]))
            whitespace_failures += 1
        # Every SUPPORT case must carry actual accepted Calc strings, including
        # tabs and NBSP. Never normalize the ledger's displayed text.
        for value in fcc.VALUE_SETS["num+text"]:
            shown = answers.get((code, value))
            if shown is None or shown == "REJECTED":
                print("FAIL whitespace Calc %r | %s: %s" % (code, value, shown))
                whitespace_failures += 1
    for char, shown in (("\t", "\t1235"), ("\u00a0", "\u00a01235"), ("\u200b", "\u200b1235")):
        if answers.get((char + "0", "1234.5")) != json.dumps(shown, ensure_ascii=False):
            print("FAIL whitespace displayed bytes U+%04X" % ord(char))
            whitespace_failures += 1
    failures += whitespace_failures
    print("format_code_sections: retained whitespace codes=%d cells=%d failed=%d" %
          (len(fcc.leading_whitespace_codes()), len(fcc.leading_whitespace_codes()) * 5, whitespace_failures))
    bracket_failures = 0
    for code in fcc.bracket_whitespace_codes():
        result = scan(code)
        if any(d["char"] != " " for d in result["drops"]):
            print("FAIL bracket whitespace deletion %r: %r" % (code, result["drops"]))
            bracket_failures += 1
        for value in fcc.VALUE_SETS["num+text"]:
            if (code, value) not in answers:
                print("FAIL missing bracket whitespace Calc row %r" % code)
                bracket_failures += 1
    failures += bracket_failures
    print("format_code_sections: bracket whitespace codes=%d failed=%d" % (len(fcc.bracket_whitespace_codes()), bracket_failures))
    transport_failures = 0
    for code in ("0", "\t0", "\u00a00", "\u200b0", "\n0", "json:0"):
        cells = [("transport", code, "1234.5")]
        line = fcc.render(cells, ["\t1235"]).splitlines()[1]
        if fcc.parse_record(line) != (*cells[0], '"\\t1235"'):
            print("FAIL TSV transport %r" % code)
            transport_failures += 1
    failures += transport_failures
    print("format_code_sections: TSV transport cases=6 failed=%d" % transport_failures)
    for value in fcc.VALUE_SETS["num+text"]:
        if answers.get(("", value)) != "REJECTED" or answers.get(("[RED ]0", value)) != "REJECTED":
            print("FAIL Calc rejection: empty code / trailing colour blank | %s" % value)
            failures += 1
    if answers.get(("[$ EUR]0", "1234.5")) != '" EUR1235"' or scan("[RED ]0")["error"] != "color prefix":
        print("FAIL bracket-space source/Calc witnesses")
        failures += 1
    import format_code_bindings as bindings
    binding_failures, _bound = bindings.check(answers)
    failures += binding_failures
    print("format_code_sections: failed=%d" % failures)
    return failures


if __name__ == "__main__":
    if sys.argv[1:] in ([], ["--self-test"]):
        sys.exit(bool(self_test()))
    if len(sys.argv) != 2:
        sys.exit("usage: format_code_sections.py CODE | --self-test")
    print(json.dumps(scan(sys.argv[1]), ensure_ascii=False, indent=2))
