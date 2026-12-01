#!/usr/bin/env python3
"""Check that the documented Calc scanner symbol population is fully mapped."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "format-code-syntax.md"
text = DOC.read_text(encoding="utf-8")

block = re.search(
    r"<!-- scanner-types-begin -->\s*```text\n(.*?)\n```\s*<!-- scanner-types-end -->",
    text,
    re.DOTALL,
)
assert block, "scanner type population block is missing"
types = set(re.findall(r"^NF_SYMBOLTYPE_[A-Z0-9_]+$", block.group(1), re.MULTILINE))

rows = [line for line in text.splitlines() if line.startswith("| ")]
examined = set()
for token in types:
    owners = [row for row in rows if re.search(r"`" + re.escape(token) + r"`", row)]
    assert len(owners) == 1, "%s has %d class rows (expected exactly one)" % (token, len(owners))
    examined.add(token)

assert examined == types and len(types) > 0
print("examined=%d types=%d" % (len(examined), len(types)))
