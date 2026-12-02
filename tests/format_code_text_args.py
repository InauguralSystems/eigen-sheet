#!/usr/bin/env python3
"""Criterion 4b: Calc TEXT formulas, recorded independently of cell display.

The value column tags each literal/reference input. The two original samples
are pinned before adding these measurements, so recording them cannot move
the samples by changing their TSV membership exclusions.
"""
import argparse
import json
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import format_code_calc as calc
from format_code_verdict import verdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "tests", "format_code_text_samples.json")


def population():
    base = calc.population(calc.class_rows(open(calc.DOC, encoding="utf-8").read()))
    codes = dict.fromkeys(c for _k, c, _v in base if verdict(c) == "SUPPORT")
    samples = json.load(open(SAMPLES, encoding="utf-8"))
    assert [(s["seed"], s["generator"]) for s in samples] == [
        (10320261203, "candidate"), (10320261204, "alphabet")]
    for sample in samples:
        assert sample["seed"] in (10320261203, 10320261204)
        assert len(sample["codes"]) == len(set(sample["codes"])) == 750
        for code in sample["codes"]:
            assert verdict(code) == "SUPPORT", code
            codes.setdefault(code, None)
    return [("text-function", code, value) for code in codes for value in calc.FORMULA_VALUES]


def compare(cells, answers, sheet):
    from diff_vs_format import eigen_values
    inputs = []
    for _key, code, value in cells:
        position, raw = calc.formula_parts(value)
        inputs.append((raw, code, "text-format" if position == "literal" else "text-reference"))
    actual = eigen_values(inputs, sheet)
    assert len(cells) == len(answers) == len(actual) > 0
    counts = {"text-arg": [0, 0], "number-arg": [0, 0]}
    for (_key, code, value), expected, got in zip(cells, answers, actual):
        tag = value.split(":", 1)[0]
        bad = expected is None or expected.encode("utf-8") != got.encode("utf-8")
        counts[tag][0] += 1
        counts[tag][1] += bad
        if bad:
            print("DIFF %s code=%s value=%s eigen=%s calc=%s" %
                  (tag, json.dumps(code, ensure_ascii=False), value,
                   json.dumps(got, ensure_ascii=False), json.dumps(expected, ensure_ascii=False)))
    for tag, (examined, differ) in counts.items():
        if examined:
            print("%s examined=%d differ=%d" % (tag, examined, differ))
    return sum(c[1] for c in counts.values())


def recorded():
    rows = [calc.parse_record(line) for line in open(calc.TSV, encoding="utf-8").read().splitlines()[1:]]
    rows = [row for row in rows if calc.formula_value(row[2])]
    assert [row[:3] for row in rows] == population(), "4b TSV population changed or missing"
    return rows


def check_recorded(sheet):
    rows = recorded()
    return compare([row[:3] for row in rows],
                   [None if row[3] == "REJECTED" else json.loads(row[3]) for row in rows], sheet)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="append direct live Calc answers, preserving old bytes")
    parser.add_argument("--live", action="store_true", help="remeasure all formula answers against Calc")
    parser.add_argument("--sheet", default=os.path.join(ROOT, "sheet.eigs"))
    args = parser.parse_args()
    started = time.monotonic()
    if args.record or args.live:
        assert calc.version().startswith(calc.LIBREOFFICE + " ")
        cells = population()
        answers = calc.calc_answers(cells)
        assert all(a is not None for a in answers)
        if args.record:
            original = open(calc.TSV, "rb").read()
            assert original.endswith(b"\n")
            assert not any(calc.formula_value(calc.parse_record(l)[2]) for l in original.decode().splitlines()[1:])
            suffix = calc.render(cells, answers).split("\n", 1)[1].encode("utf-8")
            with open(calc.TSV, "ab") as stream:
                stream.write(suffix)
            assert open(calc.TSV, "rb").read() == original + suffix
            print("4b Calc recorded codes=%d rows=%d old-bytes-preserved=%d" %
                  (len({c for _k, c, _v in cells}), len(cells), len(original)))
        else:
            rows = recorded()
            assert answers == [json.loads(row[3]) for row in rows], "live Calc differs from recorded formula answers"
        differ = compare(cells, answers, args.sheet)
    else:
        differ = check_recorded(args.sheet)
    print("format_code_text_args: seconds=%.3f" % (time.monotonic() - started))
    return int(differ != 0)


if __name__ == "__main__":
    raise SystemExit(main())
