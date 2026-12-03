#!/usr/bin/env python3
"""Independent positive grammar for the referee's formatter contract.

This recognizer does not read the measured TSV, the formatter, or Calc's
lexical port.  A spelling earns SUPPORT by parsing the productions below;
there is no fallback which accepts a spelling merely because it was not
recognized as an unsupported feature.  All other strings are REFUSE.

The grammar covers literal affixes, numeric masks, an optional percent or
scientific exponent, numeric Y/M/D dates, up to four sections, named colours
and canonical [COLOR1]..[COLOR64].  The literal en-US [$-409] prefix is kept
because the sections SUPPORT population contains it.  Its presence does not
admit any other locale or currency bracket.
"""
import re

SUPPORT = "SUPPORT"
REFUSE = "REFUSE"
OUT_OF_SCOPE = "OUT OF SCOPE"
MAX_SECTION_LENGTH = 64

_NAMES = frozenset(("BLACK", "BLUE", "GREEN", "CYAN", "RED", "MAGENTA",
                    "BROWN", "GREY", "YELLOW", "WHITE"))
_LEADING_LITERAL = "\t\u00a0\u200b"
_DIGIT = "0#?"


def _colour(word):
    # Named colours have the scanner's leading U+0020 skip.  Indexed colours
    # deliberately use the ruling's canonical spelling, not Calc's trim.
    if word.lstrip(" ").upper() in _NAMES:
        return True
    return bool(re.fullmatch(r"COLOR(?:[1-9]|[1-5][0-9]|6[0-4])", word))


def _split(code):
    """ImpNextSymbol, zformat.cxx:1677-1680,1809-1833.

    Every quote toggles this pass, even following a backslash. Only a
    semicolon tests IsCombiningSymbol's contiguous * / backslash / _ parity
    (:1480-1497). Token escapes belong to the later Next_Symbol pass.
    """
    parts, start, quoted, combining = [], 0, False, False
    for i, ch in enumerate(code):
        if ch == '"':
            quoted = not quoted
        elif ch == ";" and not quoted and not combining:
            parts.append(code[start:i])
            start = i + 1
        combining = not combining if ch in "*\\_" else False
    parts.append(code[start:])
    return parts if len(parts) <= 4 else None


def _tokens(body):
    """(kind, spelling) terminals; ordinary unlisted characters have no rule."""
    out, i = [], 0
    while i < len(body):
        ch = body[i]
        if ch == '"':
            end = body.find('"', i + 1)
            if end < 0:
                # Next_Symbol reaches EOF with the opening quote retained;
                # RemoveQuotes strips only a pair (zforscan.cxx:938-944,
                # 3259-3277). A backslash inside quotes has no escape role.
                out.append(("literal", body[i:]))
                break
            out.append(("literal", body[i + 1:end]))
            i = end + 1
        elif ch == "\\":
            if i + 1 == len(body):
                # SsGetChar at EOF keeps a lone backslash (:828-832,3259).
                out.append(("literal", ch))
                break
            out.append(("literal", body[i + 1]))
            i += 2
        elif ch in _DIGIT:
            out.append(("digit", ch))
            i += 1
        elif ch in ".,%/-":
            out.append((ch, ch))
            i += 1
        elif ch in _LEADING_LITERAL:
            out.append(("headspace", ch))
            i += 1
        elif ch == "$":
            out.append(("dollar", ch))
            i += 1
        elif ch == " ":
            # Next_Symbol's raw space is DEL, while a quoted/escaped
            # space is STRING. NextChar observes that distinction.
            out.append(("space", ch))
            i += 1
        elif ch in "+();":
            out.append(("literal", ch))
            i += 1
        elif ch in "Ee":
            nxt = body[i + 1:i + 2]
            if not nxt or nxt not in "+-0#":
                return None
            end = i + 1 + (nxt in "+-")
            out.append(("exponent", body[i:end]))
            i = end
        elif ch.upper() in "YMD":
            end = i + 1
            while end < len(body) and body[end].upper() == ch.upper():
                end += 1
            word = body[i:end].upper()
            if word not in ("YY", "YYYY", "M", "MM", "D", "DD"):
                return None
            out.append(("date", word))
            i = end
        else:
            return None
    return out


def _literals(tokens):
    return all(kind in ("literal", "headspace", "space", "-") for kind, _text in tokens)


def _date(tokens):
    indices = [i for i, (kind, _text) in enumerate(tokens) if kind == "date"]
    if len(indices) != 3 or indices[1] != indices[0] + 2 or indices[2] != indices[1] + 2:
        return False
    a, b, c = indices
    if not _literals(tokens[:a]) or not _literals(tokens[c + 1:]):
        return False
    if tokens[a + 1][0] not in ("-", "/", ".") or tokens[a + 1] != tokens[b + 1]:
        return False
    order = "".join(tokens[i][1][0] for i in indices)
    return order in ("YMD", "DMY", "MDY")


def _number(tokens):
    indices = [i for i, (kind, _text) in enumerate(tokens) if kind == "digit"]
    if not indices:
        return False
    if any(kind in ("date", "/") for kind, _text in tokens):
        return False
    exps = [i for i, (kind, _text) in enumerate(tokens) if kind == "exponent"]
    points = [i for i, (kind, _text) in enumerate(tokens) if kind == "."]
    percents = [i for i, (kind, _text) in enumerate(tokens) if kind == "%"]
    if len(exps) > 1 or len(points) > 1 or len(percents) > 1 or (exps and percents):
        return False
    first, last = indices[0], indices[-1]
    # A decimal point may stand at either edge of a digit run.
    if points:
        first = min(first, points[0])
        last = max(last, points[0])
    exp = exps[0] if exps else len(tokens)
    if points and points[0] > exp:
        return False
    point = points[0] if points else exp
    if exps:
        if not any(kind == "digit" for kind, _ in tokens[:min(point, exp)]):
            return False
        if exp + 1 == len(tokens) or tokens[exp + 1][0] != "digit":
            return False
        exponent_digits = tokens[exp + 1:last + 1]
        if any(kind != "digit" or text not in "0#" for kind, text in exponent_digits):
            return False
    # Literal affixes may surround the numeric mask.  Within it, retained
    # spaces and combining-semicolon/backslash controls are explicit members
    # of the sections class; other interior characters have no production.
    for i, (kind, text) in enumerate(tokens):
        if kind == "headspace":
            if i >= first:
                return False
        elif kind in ("literal", "space"):
            if first < i < last and any(ch not in ' ;\\"-' for ch in text):
                return False
        elif kind == "-":
            if i > 0 and tokens[i - 1][0] == ".":
                return False
        elif kind == "%":
            if first < i < last:
                return False
        elif kind == ",":
            # Between integer placeholders: grouping.  Immediately after
            # the last mantissa placeholder: one or more scaling commas.
            if i >= exp:
                return False
            prev_digit = i > 0 and tokens[i - 1][0] == "digit"
            next_digit = i + 1 < len(tokens) and tokens[i + 1][0] == "digit"
            if prev_digit and next_digit and i < point:
                continue
            # FinalScan keeps nThousand after E and rejects the exponent's
            # digit at zforscan.cxx:1964-1969 (divisors set at 2137-2147).
            if exps:
                return False
            j = i
            while j > 0 and tokens[j - 1][0] == ",":
                j -= 1
            if j == 0 or tokens[j - 1][0] != "digit":
                return False
            if any(k == "digit" for k, _ in tokens[i + 1:exp]):
                return False
        elif kind not in ("digit", ".", "exponent"):
            return False
    return True


def _fourth_valid(tokens):
    # FinalScan runs before the fourth type becomes TEXT. A divisor comma
    # followed by another placeholder is an error even there
    # (zforscan.cxx:1964-1969,2057-2074,2137-2147).
    divisor = False
    for i, (kind, _text) in enumerate(tokens):
        if kind == "digit" and divisor:
            return False
        if kind == "," and i and tokens[i - 1][0] == "digit":
            j = i + 1
            while j < len(tokens) - 1 and tokens[j][0] in ("literal", "headspace", "dollar"):
                j += 1
            if j == len(tokens) or tokens[j][0] != "digit":
                divisor = True
    return True


def _section(raw, fourth=False):
    body = raw.lstrip(" ")
    if body.startswith("["):
        if fourth:
            return False
        end = body.find("]")
        if end < 0:
            return False
        prefix = body[1:end]
        if not (_colour(prefix) or prefix == "$-409"):
            return False
        body = body[end + 1:]
        # Prefix-only codes have no body production. A blank body is an
        # explicit empty FORMAT and remains part of the sections grammar.
        if not body:
            return False
        body = body.lstrip(" ")
    tokens = _tokens(body)
    if tokens is None:
        return False
    # Deliberate over-refusal of the critic's sampled dollar family. Calc's
    # automatic-format detection is quote-position sensitive (vendored
    # zforscan.cxx:1024-1046,1631-1635); do not treat it as plain literal text.
    if any(k == "dollar" for k, _ in tokens) and not any(k == "digit" for k, _ in tokens):
        return False
    tokens = [("literal" if k == "dollar" else k, s) for k, s in tokens]
    if fourth:
        # Calc scans its fourth body as TEXT: numeric placeholders there are
        # literal characters. Brackets and the @ placeholder remain refused.
        return (_fourth_valid(tokens) and
                all(kind in ("literal", "headspace", "space", "-", "digit", ".", ",", "%")
                    for kind, _text in tokens))
    if _literals(tokens):
        return True
    if any(kind == "date" for kind, _text in tokens):
        return _date(tokens)
    return _number(tokens)


def verdict(code):
    """Return exactly one verdict for every string, using positive grammar."""
    if not isinstance(code, str) or not code:
        return REFUSE
    parts = _split(code)
    if parts is None or any(len(part) > MAX_SECTION_LENGTH for part in parts):
        return REFUSE
    return SUPPORT if all(_section(body, i == 3) for i, body in enumerate(parts)) else REFUSE


if __name__ == "__main__":
    import sys
    for code in sys.argv[1:]:
        print(repr(code), verdict(code))
