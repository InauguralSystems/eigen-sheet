#!/usr/bin/env python3
"""Fail unless the installed LibreOffice is the version the format-code table
was recorded with (the LIBREOFFICE constant in tests/format_code_calc.py).
The calc-oracle job compares live Calc against that table, so a different Calc
is a different oracle (26.2 prints U+2007 for the '?' placeholder, 24.2 a
space)."""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "tests", "format_code_calc.py"), encoding="utf-8").read()
m = re.search(r'^LIBREOFFICE = "([^"]+)"', src, re.M)
if not m:
    sys.exit("FAIL: no LIBREOFFICE constant in tests/format_code_calc.py")
want = m.group(1)
got = sys.argv[1] if len(sys.argv) > 1 else subprocess.run(
    ["soffice", "--version"], capture_output=True, text=True).stdout.strip()
print("want: %s\ngot:  %s" % (want, got))
if not got.startswith(want + " "):
    print("::error::Calc is not %s; the recorded oracle does not apply" % want)
    sys.exit(1)
