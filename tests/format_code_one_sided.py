#!/usr/bin/env python3
"""Seeded one-sided formatter/verdict differential; no Calc or TSV answers.

The alphabet is derived from the vendored character groups and keyword enum.
Required adversarial atoms are asserted individually and placed in the sample.
Every sampled code is sent through format_status and display on all five ruling
values, including refusals, and through TEXT() on each value. Each/empty/12
also run through TEXT() as literals and text-valued cell references. Accepted
display text is left to the Calc differential: a literal can correctly display
#FMT. The checked-cell count must equal the declared population.
"""
import argparse
import hashlib
import json
import os
import random
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import format_code_classes as source
from diff_vs_format import eigen_observations
from format_code_verdict import verdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 10320261202
CODES = 20000
VALUES = ("1234.5", "-1234.5", "0", "45000.75", '"each"')
LITERAL_WITNESSES = frozenset(('"#FMT"', '"#FMT"""', '"#F""MT"',
                               '"#FMT";"#FMT";"#FMT";"#FMT"'))


def section_length_codes():
    """Referee's raw-section bound, with independent literal verdicts."""
    codes = {'0.' + '0' * n: 'REFUSE' for n in (63, 99, 100, 200, 309)}
    codes.update({'0.' + '0' * 99 + '%': 'REFUSE',
                  '0.' + '#' * 99: 'REFUSE',
                  '#,' + '#' * 62: 'SUPPORT'})
    codes.update({'#,##0.' + '0' * n: 'REFUSE' for n in range(94, 99)})
    for size, expected in ((64, 'SUPPORT'), (65, 'REFUSE')):
        body = '0.' + '0' * (size - 2)
        codes[body] = expected
        for slot in range(4):
            parts = ['0', '-0', '0', '"t"']
            parts[slot] = body
            codes[';'.join(parts)] = expected
        # Prefixes and blanks count even though the scanner removes them.
        for prefix in (' ', '[RED]', '[$-409]', ' [COLOR5] '):
            codes[prefix + '0.' + '0' * (size - len(prefix) - 2)] = expected
        # Two- and four-byte characters count once, including quoted ';'.
        for char in ('é', '😀', ';'):
            codes['"' + char * (size - 2) + '"'] = expected
    codes[';'.join(['0.' + '0' * 62] * 4)] = 'SUPPORT'
    return codes


def section_length_value_codes():
    """Values in the ruling's table, beyond the sweep's standard five."""
    return ([('1E-300', '0.' + '0' * 309), ('0.5', '0.' + '0' * 309)] +
            [('0.3333333333333333', '0.' + '0' * n) for n in (99, 100, 200)] +
            [('0.3333333333333333', '0.' + '0' * 99 + '%'),
             ('0.3333333333333333', '0.' + '#' * 99),
             ('0.3333333333333333', '0.' + '0' * 62),
             ('1E-300', '0.' + '0' * 62)])


def held_out_codes():
    """Past findings written without consulting TSV membership or answers."""
    codes = {"0 0", "0  0", " ", "  ", "0;-0;0;;", "0;-0;0;\"t\";", "0;-0;0;0;",
             "[COLOR05]0", "[COLOR 5]0", "[COLOR5 ]0", "[color 5]0", "[COLOR\t5]0",
             "[COLOR0]0", "[COLOR65]0", "[RED\t]0", "[\tRED]0"}
    for n in (1, 2):
        for position in range(4):
            for length in dict.fromkeys((position + 1, 4)):
                parts = ["0", "-0", "0", ""][:length]
                parts[position] = " " * n
                codes.add(";".join(parts))
    for position in range(4):
        for terminal in ("\\;", "_;", "*;"):
            codes.add(";".join(["0", "-0", "0"][:position] + ["0" + terminal]))
    return codes | LITERAL_WITNESSES | section_length_codes().keys()


def mandatory_atoms():
    atoms = {"\t", chr(0xa0), chr(0x200b), " ", "  ", "   ", "\\;", "_;", "*;", ";;;;;"}
    for n in range(100):
        for spelling in (str(n), "%02d" % n, "%03d" % n):
            atoms.add("[COLOR" + spelling + "]")
        atoms.update(("[COLOR " + str(n) + "]", "[COLOR" + str(n) + " ]",
                      "[COLOR  " + str(n) + "  ]", "[COLOR\t" + str(n) + "]"))
    return atoms


def alphabet():
    chars = set()
    groups = source.char_groups(source.read("zforscan.cxx"))
    for _site, group in groups:
        chars.update(" " if c == "SP" else c for c in group.split() if c != "default")
    keywords = source.enum_members(source.read("nfkeytab.hxx"), "NfKeywordIndex")
    aliases = {"AMPM": "AM/PM", "AP": "A/P", "MI": "M", "MMI": "MM", "EC": "E", "EEC": "EE",
               "THAI_T": "t"}
    sentinels = {"NONE", "FIRSTCOLOR", "LASTCOLOR", "LASTKEYWORD"}
    words = {aliases.get(k[7:], k[7:]) for k in keywords if k.startswith("NF_KEY_") and k[7:] not in sentinels}
    atoms = chars | words | mandatory_atoms()
    assert mandatory_atoms() <= atoms
    assert len(groups) > 0 and len(words) > 0 and len(chars) > 0
    # Assert each required family independently of the construction above.
    assert {"\t", chr(0xa0), chr(0x200b), "  ", "   ", "\\;", "_;", "*;", ";;;;;"} <= atoms
    for n in range(100):
        assert {"[COLOR%d]" % n, "[COLOR%02d]" % n, "[COLOR%03d]" % n, "[COLOR %d]" % n,
                "[COLOR%d ]" % n, "[COLOR\t%d]" % n} <= atoms
    return sorted(atoms)


def candidate(rng):
    """Compose numeric, literal, colour, date and section productions.

    This producer never calls the verdict parser or formatter internals. Its
    output is deliberately broader than SUPPORT; the Calc sampler filters it.
    """
    def body():
        shape = rng.randrange(7)
        if shape == 0:
            fields = {"Y": rng.choice(("YY", "YYYY")), "M": rng.choice(("M", "MM")), "D": rng.choice(("D", "DD"))}
            separator = rng.choice(("-", "/", "."))
            return separator.join(fields[k] for k in rng.choice(("YMD", "DMY", "MDY")))
        if shape == 1:
            return '"' + rng.choice(("each", "E", "q;v", "delta", "  ", "x%")) + '"'
        integer = "".join(rng.choice("0#?") for _ in range(rng.randrange(1, 7)))
        if rng.random() < .25:
            integer = rng.choice(("#,##", "0,00", "?,??")) + integer
        decimals = "".join(rng.choice("0#?") for _ in range(rng.randrange(0, 7)))
        number = integer + ("." + decimals if rng.random() < .7 else "")
        if shape == 2:
            number += rng.choice(("E+", "E-", "e+", "e-", "E")) + "".join(rng.choice("0#") for _ in range(rng.randrange(1, 5)))
        elif shape == 3:
            number += "," * rng.randrange(1, 4)
        elif shape == 4:
            number = rng.choice(("%", "% ", "")) + number
            if "%" not in number:
                number += rng.choice(("%", " %"))
        elif shape == 5:
            number += rng.choice((" ", "  ")) + rng.choice(("0", "00", "#?"))
        return rng.choice(("", "-", "$", "(", '"e"', "\\E")) + number + rng.choice(("", ")", '" units"', "\\;", " "))

    sections = []
    for _ in range(rng.randrange(1, 5)):
        prefix = rng.choice(("", "", "[RED]", "[blue]", "[COLOR%d]" % rng.randrange(1, 65)))
        sections.append(rng.choice(("", " ", "  ", "\t", chr(0xa0), chr(0x200b))) + prefix + rng.choice(("", " ")) + body())
    if len(sections) == 4 and rng.random() < .8:
        sections[3] = rng.choice(('"t"', '"each"', " ", "", '"unit;E"'))
    return ";".join(sections)


def sample_codes(seed=SEED, count=CODES):
    assert count >= CODES, "the acceptance sweep cannot shrink below 20,000 codes"
    rng = random.Random(seed)
    atoms = alphabet()
    codes = held_out_codes() | set(atoms) | {a + "0" for a in atoms}
    codes.update(("$", "-$", "[COLOR9]#;$", '"each"$', "0;0;0;$", "0,E+0", "?,,E+0", "#,,E+0", '0, " "E0'))
    codes.update("\\" + c for c in (chr(0xa0), chr(0x200b)))
    codes.update(('0;-0;0;#,,,#', '0;-0;0;0, 0', '0;-0;0;0,\\ 0'))
    codes.update(chr(92)*2+'"'+suffix for suffix in ('e$', 'e$"', '$"'))
    # ImpNextSymbol toggles every quote, including one after a backslash.
    # These are independent of the TSV's family fixture and its answers.
    for slot in range(4):
        for body in ('\\";', '0\\";0', '\\"";"', '\\"\\";0', '"', '0\\'):
            codes.add(';'.join(['0', '-0', '0'][:slot] + [body]))
    while len(codes) < count:
        if rng.random() < .5:
            code = candidate(rng)
        else:
            code = "".join(rng.choice(atoms) for _ in range(rng.randrange(1, 9)))
        codes.add(code)
    assert len(codes) == count
    assert set(atoms) <= codes and held_out_codes() <= codes
    return sorted(codes)


def check(codes, sheet_src):
    started = time.monotonic()
    assert all(verdict(code) == "SUPPORT" for code in LITERAL_WITNESSES), "literal witnesses must stay SUPPORT"
    assert all(verdict(code) == expected for code, expected in section_length_codes().items()), "section-length verdicts"
    cells = [(v, c, position) for c in codes for v in VALUES
             for position in ("cell-format", "text-format")]
    # All three texts in formatted text cells, plus TEXT() both literal and
    # from a text-valued cell (including empty/numeric-looking text).
    # Keep the original cell/TEXT population unchanged above.
    cells += [(v, c, position) for c in codes for v in ('"each"', '""', '"12"')
              for position in ("text-cell-format", "text-format", "text-reference")]
    cells += [(v, c, p) for v, c in section_length_value_codes()
              for p in ('cell-format', 'text-format')]
    answers = eigen_observations(cells, sheet_src)
    status_violations = refused_display_violations = 0
    checked = 0
    for index, (value, code, position) in enumerate(cells):
        expected = verdict(code)
        assert expected in ("SUPPORT", "REFUSE", "OUT OF SCOPE"), (code, expected)
        status, got = answers[index] if index < len(answers) else ("MISSING", "MISSING")
        checked += 1
        expected_status = "accepted" if expected == "SUPPORT" else "refused"
        if status != expected_status:
            status_violations += 1
            print("STATUS-VIOLATION code=%s value=%s position=%s verdict=%s status=%s" %
                  (json.dumps(code, ensure_ascii=False), value, position, expected, json.dumps(status)))
        if (status == "refused" or expected_status == "refused") and got != "#FMT":
            refused_display_violations += 1
            print("REFUSED-DISPLAY-VIOLATION code=%s value=%s position=%s status=%s shown=%s" %
                  (json.dumps(code, ensure_ascii=False), value, position, status, json.dumps(got, ensure_ascii=False)))
    assert checked == len(cells) == len(answers) > 0, (checked, len(cells), len(answers))
    print("format_code_one_sided: cells=%d checked=%d" % (len(cells), checked))
    print("format_code_one_sided: seconds=%.3f" % (time.monotonic() - started))
    print("examined=%d status-violations=%d refused-display-violations=%d" %
          (len(codes), status_violations, refused_display_violations))
    return status_violations + refused_display_violations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet_pos", nargs="?")
    parser.add_argument("--sheet", default=os.path.join(ROOT, "sheet.eigs"))
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--count", type=int, default=CODES)
    parser.add_argument("--hide-tsv", action="store_true", help="include past findings independently of all TSV rows")
    args = parser.parse_args()
    tmp = os.environ.get("TMPDIR", "/tmp/es103-fr3")
    os.makedirs(tmp, exist_ok=True)
    os.environ["TMPDIR"] = tempfile.tempdir = tmp
    codes = sample_codes(args.seed, args.count)
    digest = hashlib.sha256(json.dumps(codes, ensure_ascii=False).encode()).hexdigest()
    print("format_code_one_sided: seed=%d codes=%d sha256=%s held-out=%d" %
          (args.seed, len(codes), digest, len(held_out_codes())))
    result = check(codes, args.sheet_pos or args.sheet)
    return int(result != 0)


if __name__ == "__main__":
    raise SystemExit(main())
