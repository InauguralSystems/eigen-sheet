#!/usr/bin/env python3
"""Fresh SUPPORT codes against Calc, with cells and TEXT literal/references.

Each code is recorded in its own fresh Calc document by format_code_calc's
normal API/CSV route. Three fixed-seed generators compose class productions,
concatenate the full one-sided alphabet, or cross all structural pairs/triples.
Verdict selects SUPPORT; the structural sample deals regression-family strata
before its general draw, without consulting expected display strings.
The TSV supplies membership exclusions, never expected answers. --hide-tsv removes past findings
from those exclusions and forces their SUPPORT cases into the live sample.
"""
import argparse
import hashlib
import itertools
import json
import os
import random
import re
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import format_code_calc as calc
from diff_vs_format import eigen_values
from format_code_one_sided import VALUES, alphabet, candidate, held_out_codes
from format_code_verdict import verdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 10320261213
BROAD_SEED = 10320261214
STRUCTURAL_SEED = 10320261215
CODES = 750
TEMP = os.environ.get("TMPDIR", "/tmp/es103-fr3")
STRUCTURAL_ATOMS = ('"', '\\', ';', '[', ']', '_x', '*x', '@', 'E+', ',', '$')


def structural_candidates(rng):
    """Every ordered pair/triple, crossed with masks and literal contexts.

    Draw a full shuffled deck before selecting SUPPORT. Coverage is over
    proposals: REFUSE shapes must remain reachable when an acceptor is
    mutated. Neither the deck nor its contexts consult either parser.
    """
    sequences = [s for n in (2, 3) for s in itertools.product(STRUCTURAL_ATOMS, repeat=n)]
    rng.shuffle(sequences)
    seen = set()
    for sequence in sequences:
        seen.add(sequence)
        raw = ''.join(sequence)
        contexts = [("", ""), ("0", "0"), ("#", "#"), ("?", "?"),
                    ("", '"x"'), ('"x"', ""), ('"x"0', '0"x"'),
                    ("0", ""), ("", "0")]
        for left, right in contexts:
            code = left + raw + right
            yield code, seen
            # Each section position has its own chance to interact with the
            # same short sequence. These are constructions, not TSV witnesses.
            yield ';'.join(['0', '-0', '0'][:rng.randrange(4)] + [code]), seen
        # Cross between atoms too: a backslash can now consume NBSP, a
        # placeholder, or a quoted literal rather than only another atom.
        for literal in (chr(0xa0), '0', '"x"'):
            yield literal.join(sequence), seen
        # Literal contexts beyond the atom deck keep quoted-dollar scanner
        # interactions fresh even after a measured spelling leaves the pool.
        for _ in range(4):
            literal = 'u%08x$' % rng.getrandbits(32)
            if rng.random() < .5:
                literal += '"'
            code = raw + literal
            yield code, seen
            yield ';'.join(['0', '-0', '0'][:rng.randrange(4)] + [code]), seen
    assert seen == set(sequences) and len(seen) == 11**2 + 11**3


def family_counts(codes):
    """Per-code counts from the independent source port's body handoffs.

    Quoted/escaped dollars and grouping commas do not count as the refused
    families. Token spelling is inspected here only for reporting; it never
    selects proposals or supplies an expected display.
    """
    from format_code_sections import scan
    counts = dict.fromkeys(('dollar-no-placeholder', 'comma-before-E',
                           'escaped-NBSP', 'escaped-quote-then-semicolon', 'quoted-auto-dollar'), 0)
    for code in codes:
        flags = set()
        for section in scan(code)['sections']:
            tokens = re.findall(r'"[^"]*(?:"|$)|\\[\s\S]?|[\s\S]', section['leftover'] or '')
            if '$' in tokens and not set(tokens) & set('0#?'):
                flags.add('dollar-no-placeholder')
            divisor = False
            for i, token in enumerate(tokens):
                if token == ',' and i and tokens[i - 1] in ('0', '#', '?', ','):
                    if i + 1 == len(tokens) or tokens[i + 1] not in ('0', '#', '?'):
                        divisor = True
                if divisor and token in ('E', 'e') and i + 1 < len(tokens) and tokens[i + 1] in ('+', '-', '0', '#'):
                    flags.add('comma-before-E')
            if '\\' + chr(0xa0) in tokens:
                flags.add('escaped-NBSP')
            if '\\"' in tokens and ';' in code[code.index('\\"') + 2:]:
                flags.add('escaped-quote-then-semicolon')
            if (not set(tokens) & set('0#?') and
                    re.search(re.escape(chr(92)*2+'"') + r'[^\"]*[^\"\\]\$', section['leftover'] or '')):
                flags.add('quoted-auto-dollar')
        for family in flags:
            counts[family] += 1
    return counts


def broad_candidates(rng):
    """All finite concatenations of the sweep alphabet have positive probability.

    Half the proposals use all atoms uniformly; half use single-character
    atoms uniformly to counter the many indexed-colour atoms. Length is
    geometric, without a fixed cap. Neither arm knows the positive grammar.
    Finite runs sample combinations; they do not exhaust this population.
    """
    atoms = alphabet()
    characters = [a for a in atoms if len(a) == 1]
    seen = set()
    while True:
        pool = atoms if rng.random() < .5 else characters
        pieces = [rng.choice(pool)]
        while rng.random() < .75:
            pieces.append(rng.choice(pool))
        seen.update(pieces)
        yield "".join(pieces), seen


def tsv_codes(hide=False, include_formulas=True):
    with open(calc.TSV, encoding="utf-8") as stream:
        lines = stream.read().split("\n")
    assert lines[0] == "key\tcode\tvalue\tcalc"
    codes = {calc.parse_record(line)[1] for line in lines[1:] if line
             and (include_formulas or not calc.formula_value(calc.parse_record(line)[2]))}
    return codes - held_out_codes() if hide else codes


def sample_codes(seed=SEED, count=CODES, hide=False, generator="candidate"):
    assert 1 <= count <= 1000
    # The requested original samples replay their population before 4b was
    # recorded. New seeds exclude EVERY measured code, including 4b rows.
    replay = not hide and count == CODES and (seed, generator) in (
        (10320261203, "candidate"), (10320261204, "alphabet"))
    excluded = tsv_codes(hide, include_formulas=not replay)
    forced = sorted(c for c in held_out_codes() if hide and c not in excluded and verdict(c) == "SUPPORT")
    assert len(forced) <= count, "sample too small for the held-out SUPPORT findings"
    rng = random.Random(seed)
    assert generator in ("candidate", "alphabet", "structural")
    if generator == "structural":
        proposals = list(structural_candidates(rng))
        drawn = [code for code, _seen in proposals]
        eligible = list(dict.fromkeys(c for c in drawn if c not in excluded and verdict(c) == "SUPPORT"))
        # Deal each regression family from its eligible stratum before the
        # general draw. A finite uniform sample can miss a rare family even
        # when its whole proposal deck contains it. Re-admitting a refused
        # family must put its shapes into the live sample as well.
        tagged = {c: family_counts([c]) for c in eligible}
        codes = list(forced)
        for family in ('dollar-no-placeholder', 'comma-before-E',
                       'escaped-NBSP', 'escaped-quote-then-semicolon', 'quoted-auto-dollar'):
            pool = [c for c in eligible if c not in codes and tagged[c][family]]
            quota = min(8, count - len(codes), len(pool))
            codes.extend(rng.sample(pool, quota))
        remaining = [c for c in eligible if c not in codes]
        assert len(remaining) >= count - len(codes), len(remaining)
        codes += rng.sample(remaining, count - len(codes))
        assert len(set(codes)) == count and not set(codes) & excluded
        print('structural pairs=121 triples=1331 orders=1452 proposals=%d eligible=%d' %
              (len(drawn), len(eligible)), flush=True)
        print('proposal-families=' + json.dumps(family_counts(drawn), sort_keys=True), flush=True)
        print('selected-families=' + json.dumps(family_counts(codes), sort_keys=True), flush=True)
        return codes
    proposals = broad_candidates(rng) if generator == "alphabet" else None
    codes = dict.fromkeys(forced)
    attempts = 0
    seen = set()
    drawn = []
    while len(codes) < count and attempts < count * 10000:
        attempts += 1
        if proposals is None:
            code = candidate(rng)
        else:
            code, seen = next(proposals)
        drawn.append(code)
        if code not in excluded and verdict(code) == "SUPPORT":
            codes.setdefault(code, None)
    assert len(codes) == count, "only %d fresh SUPPORT codes after %d attempts" % (len(codes), attempts)
    assert not set(codes) & excluded
    assert all(verdict(code) == "SUPPORT" for code in codes)
    if proposals is not None:
        assert seen == set(alphabet()), "full alphabet was not drawn"
    print("support-generator=%s seed=%d proposals=%d drawn-atoms=%d forced-held-out=%d" %
          (generator, seed, attempts, len(seen), len(forced)), flush=True)
    print('proposal-families=' + json.dumps(family_counts(drawn), sort_keys=True), flush=True)
    print('selected-families=' + json.dumps(family_counts(codes), sort_keys=True), flush=True)
    return list(codes)


def check(codes, sheet_src, save=None):
    cells = [("support-sample", c, v) for c in codes for v in VALUES]
    formula_cells = [("support-sample", c, v) for c in codes for v in calc.FORMULA_VALUES]
    assert calc.version().startswith(calc.LIBREOFFICE + " ")
    all_answers = calc.calc_answers(cells + formula_cells)
    answers = all_answers[:len(cells)]
    eigen = eigen_values([(v, c, "cell-format") for _k, c, v in cells], sheet_src)
    assert len(eigen) == len(answers) == len(cells) > 0
    differ = 0
    records = []
    for (_key, code, value), shown, actual in zip(cells, answers, eigen):
        records.append(dict(code=code, value=value, calc=shown, eigen=actual))
        if shown is None or shown.encode("utf-8") != actual.encode("utf-8"):
            differ += 1
            print("DIFF SUPPORT code=%s value=%s eigen=%s calc=%s" %
                  (json.dumps(code, ensure_ascii=False), value, json.dumps(actual, ensure_ascii=False),
                   json.dumps(shown, ensure_ascii=False)))
    if save:
        with open(save, "w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        # Retain direct formula observations too; never derive them from
        # the formatted-cell answers in the JSONL compatibility output.
        with open(save + ".tsv", "w", encoding="utf-8") as stream:
            stream.write(calc.render(cells + formula_cells, all_answers))
    print("format_code_support_sample: codes=%d cells=%d differ=%d" % (len(codes), len(cells), differ))
    from format_code_text_args import compare
    differ += compare(formula_cells, all_answers[len(cells):], sheet_src)
    return differ


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet_pos", nargs="?")
    parser.add_argument("--sheet", default=os.path.join(ROOT, "sheet.eigs"))
    parser.add_argument("--generator", choices=("candidate", "alphabet", "structural"), default="candidate")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--count", type=int, default=CODES)
    parser.add_argument("--hide-tsv", action="store_true")
    parser.add_argument("--save", help="write measured JSONL answers under TMPDIR")
    args = parser.parse_args()
    os.makedirs(TEMP, exist_ok=True)
    os.environ["TMPDIR"] = tempfile.tempdir = TEMP
    if args.save:
        assert os.path.abspath(args.save).startswith(os.path.abspath(TEMP) + os.sep)
    started = time.monotonic()
    seed = args.seed if args.seed is not None else {"candidate": SEED, "alphabet": BROAD_SEED,
                                                  "structural": STRUCTURAL_SEED}[args.generator]
    codes = sample_codes(seed, args.count, args.hide_tsv, args.generator)
    digest = hashlib.sha256(json.dumps(codes, ensure_ascii=False).encode()).hexdigest()
    print("format_code_support_sample: seed=%d codes=%d sha256=%s hide-tsv=%s" %
          (seed, len(codes), digest, args.hide_tsv), flush=True)
    differ = check(codes, args.sheet_pos or args.sheet, args.save)
    seconds = time.monotonic() - started
    print("format_code_support_sample: seconds=%.3f" % seconds)
    print("examined=%d differ=%d seconds=%.3f" % (len(codes), differ, seconds))
    return int(differ != 0)


if __name__ == "__main__":
    raise SystemExit(main())
