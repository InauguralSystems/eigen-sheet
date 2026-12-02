#!/usr/bin/env python3
"""Public status regressions for literal output and formatted Booleans.

The four literal displays also have permanent live-Calc TSV witnesses.
Boolean acceptance preserves the existing cell display; refusal must reach
that display path instead of bypassing the common format entry point.
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diff_vs_format import eigen_observations

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    cases = []
    for formula, display in (("=TRUE()", "TRUE"), ("=FALSE()", "FALSE")):
        cases.append(((formula, "0", "cell-format"), ("accepted", display)))
        for code in ("[COLOR05]0", "[COLOR65]0"):
            cases.append(((formula, code, "cell-format"), ("refused", "#FMT")))
    for code in ('"#FMT"', '"#FMT"""', '"#F""MT"', '"#FMT";"#FMT";"#FMT";"#FMT"'):
        cases.append((("1234.5", code, "cell-format"), ("accepted", "#FMT")))
    for position in ("cell-format", "text-format"):
        cases.append((('"each"', "[COLOR65]0", position), ("refused", "#FMT")))
        for code in ("$", "-$", "[COLOR9]#;$", '"each"$', "0;0;0;$", '$YYYY-MM-DD'):
            for value in ("1234.5", "-1234.5", '"each"'):
                cases.append(((value, code, position), ("refused", "#FMT")))
        for code in ('?,,E+0', '#,,E+0', '0,E+0', '0.0,,,e-00', '0, " "E0', '[RED]0,,E#'):
            cases.append((("1234.5", code, position), ("refused", "#FMT")))
    # Quoting/escaping the symbol and using it with placeholders stay eligible.
    for code, shown in (('"$"', "$"), ('\\$', "$"), ('$0', '$1235'), ('0;0;0;$0', '1235'),
                        ('0,0E+0', '12E+2'), ('","0E+0', ',1E+3'), ('\\,0E+0', ',1E+3')):
        cases.append((("1234.5", code, "cell-format"), ("accepted", shown)))
    for literal in (chr(0xa0), chr(0x200b)):
        for code, shown in (("\\" + literal, literal), ("0\\" + literal, "1235" + literal),
                            ("0;\\" + literal, "1235"), ("0;0;0;\\" + literal, "1235")):
            cases.append((("1234.5", code, "cell-format"), ("accepted", shown)))
            cases.append((('"each"', code, "cell-format"), ("accepted", literal if code.startswith("0;0;0;") else "each")))
    sheet = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sheet.eigs")
    actual = eigen_observations([cell for cell, _expect in cases], sheet)
    assert len(actual) == len(cases)
    differ = 0
    for (cell, expect), got in zip(cases, actual):
        if got != expect:
            differ += 1
            print("FAIL status regression %r got=%r expected=%r" % (cell, got, expect))
    print("format_code_status: examined=%d differ=%d" % (len(cases), differ))
    return int(differ != 0)


if __name__ == "__main__":
    raise SystemExit(main())
