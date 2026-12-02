#!/usr/bin/env python3
"""Fresh SUPPORT codes against Calc, with cells and TEXT literal/references.

Each code is recorded in its own fresh Calc document by format_code_calc's
normal API/CSV route. Two fixed-seed generators compose class productions or
concatenate the full one-sided alphabet; verdict only selects candidates.
The TSV supplies membership exclusions, never expected answers. --hide-tsv removes past findings
from those exclusions and forces their SUPPORT cases into the live sample.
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
import format_code_calc as calc
from diff_vs_format import eigen_values
from format_code_one_sided import VALUES, alphabet, candidate, held_out_codes
from format_code_verdict import verdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 10320261203
BROAD_SEED = 10320261204
CODES = 750
TEMP = os.environ.get("TMPDIR", "/tmp/es103-fv")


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
        (SEED, "candidate"), (BROAD_SEED, "alphabet"))
    excluded = tsv_codes(hide, include_formulas=not replay)
    forced = sorted(c for c in held_out_codes() if hide and c not in excluded and verdict(c) == "SUPPORT")
    assert len(forced) <= count, "sample too small for the held-out SUPPORT findings"
    rng = random.Random(seed)
    assert generator in ("candidate", "alphabet")
    proposals = broad_candidates(rng) if generator == "alphabet" else None
    codes = dict.fromkeys(forced)
    attempts = 0
    seen = set()
    while len(codes) < count and attempts < count * 10000:
        attempts += 1
        if proposals is None:
            code = candidate(rng)
        else:
            code, seen = next(proposals)
        if code not in excluded and verdict(code) == "SUPPORT":
            codes.setdefault(code, None)
    assert len(codes) == count, "only %d fresh SUPPORT codes after %d attempts" % (len(codes), attempts)
    assert not set(codes) & excluded
    assert all(verdict(code) == "SUPPORT" for code in codes)
    if proposals is not None:
        assert seen == set(alphabet()), "full alphabet was not drawn"
    print("support-generator=%s seed=%d proposals=%d drawn-atoms=%d forced-held-out=%d" %
          (generator, seed, attempts, len(seen), len(forced)), flush=True)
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
    parser.add_argument("--generator", choices=("candidate", "alphabet"), default="candidate")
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
    seed = args.seed if args.seed is not None else (SEED if args.generator == "candidate" else BROAD_SEED)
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
