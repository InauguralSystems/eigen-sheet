#!/usr/bin/env python3
"""Calc metadata oracle for the section port, independent of sheet.eigs.

--record records Calc's canonical FormatString for every BAR input and each
port-produced handoff/buffer spelling. No expected port object is frozen.
The ordinary check reads those external observations, compares the current
effects, and requires witnesses for every reached source arm. Changed effects
need an actual Calc observation, not regeneration of a Python golden object.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import format_code_calc as calc
import format_code_sections as port

ORACLE = os.path.join(HERE, "format_code_sections_calc.json")

# Exact, externally rejected spellings whose lexical handoff is valid.
# Refusal owners remain REFUSE regardless of Calc; fill remains OUT OF SCOPE.
# Every entry must be used, keep its verdict, and remain Calc-REJECTED.
VERDICT_DEPENDENCIES = {
    "": "REFUSE", "0'e'": "REFUSE", "0 (E)": "REFUSE",
    "0.0E+0%": "REFUSE", "SS,0": "REFUSE", "SS.0#": "REFUSE",
    "0***;0": "REFUSE", "0*\\*;0": "REFUSE", "0*_*;0": "REFUSE",
    # Correct quote split leaves a bracket inside the numeric body;
    # ScanFormat rejects it after this lexical handoff (not a port error).
    '\\"0.00;[RED]-0.00': 'REFUSE',
    '0;\\"0.00;[RED]-0.00': 'REFUSE',
    '0;-0;\\"0.00;[RED]-0.00': 'REFUSE',
    '0;-0;0;\\"0.00;[RED]-0.00': 'REFUSE',
    '0;-0;0;#,,,#': 'REFUSE',
    '0;-0;0;0,,0': 'REFUSE',
    '0;-0;0;0,,""0': 'REFUSE',
    '0;-0;0;0, 0': 'REFUSE',
    '0;-0;0;0, ""0': 'REFUSE',
}


def metadata_effect(code):
    # Calc preserves numeric spelling in conditions (1E3 versus 1000.0).
    # Compare those numbers as doubles; every OTHER FormatString character
    # stays exact. This never normalizes a displayed answer or a raw code.
    number = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
    condition = re.compile(r"\[(<=|>=|<>|<|>|=)(" + number + r")\]")
    out, i, prefix = [], 0, True
    while i < len(code):
        c = code[i]
        if c == '"':
            stop = code.find('"', i+1)
            stop = len(code) if stop < 0 else stop+1
            out.append(code[i:stop]); i = stop; prefix = False
            continue
        if c in "\\_*":
            out.append(code[i:i+2]); i += 2; prefix = False
            continue
        if c == ";":
            prefix = True
        elif prefix and c == "[":
            stop = code.find("]", i+1)
            if stop >= 0:
                bracket = code[i:stop+1]
                match = condition.fullmatch(bracket)
                if match:
                    out.append("[" + match[1] + float(match[2]).hex() + "]")
                else:
                    out.append(bracket)
                    prefix = bool(re.match(r"\[(?:\$-|NATNUM|DBNUM|COLOR|BLACK|BLUE|GREEN|CYAN|RED|MAGENTA|BROWN|GREY|YELLOW|WHITE)", bracket, re.I))
                i = stop+1
                continue
        elif c != " ":
            prefix = False
        out.append(c); i += 1
    return "".join(out)


def spellings(result):
    # An accepted blank-only format has empty canonical text. addNew("")
    # refuses at the outer API; one raw blank submits that empty handoff.
    return [s or " " for s in (result["mutated"], port.handoff_code(result))]


def population():
    return {c for _k, c, _v in calc.population(calc.class_rows(open(calc.DOC).read()))}


def check(answers, waivers=None):
    oracle = json.load(open(ORACLE, encoding="utf-8"))
    assert oracle["version"].startswith(calc.LIBREOFFICE + " "), "Calc metadata version"
    normalized = oracle["normalized"]
    waivers = VERDICT_DEPENDENCIES if waivers is None else waivers
    verdict_map = calc.code_verdicts(calc.class_rows(open(calc.DOC).read()))
    assert all(verdict_map.get(c) == v for c, v in waivers.items()), "changed verdict dependency"
    codes = population()
    failures = verdicts = handoffs = selections = bodies = 0
    bound = set()
    used_waivers = set()
    for code in sorted(codes):
        result = port.scan(code)
        expected = normalized.get(code, "MISSING")
        actual_accept = result["error"] is None
        calc_accept = expected is not None
        verdicts += 1
        ok = True
        for value in calc.VALUE_SETS["num+text"]:
            if (code, value) in answers and (answers[code, value] != "REJECTED") != calc_accept:
                print("FAIL TSV/Calc metadata verdict %r | %s" % (code, value))
                failures += 1
                ok = False
        if expected == "MISSING":
            print("FAIL missing Calc metadata %r" % code)
            failures += 1
            ok = False
        elif actual_accept != calc_accept:
            if code in waivers and actual_accept and not calc_accept:
                used_waivers.add(code)
            else:
                print("FAIL port/Calc verdict %r: port=%s Calc=%s" % (code, actual_accept, calc_accept))
                failures += 1
                ok = False
        if actual_accept and calc_accept:
            # For this plain numeric body ScanFormat adds no spelling change.
            # Check GetColor's rewrite itself, before re-entry into Calc can
            # silently perform a missing strip for the port (:1101-1104).
            if re.fullmatch(r"\[COLOR *[0-9]+ *\]0", code, re.I) and result["mutated"] != expected:
                print("FAIL indexed colour rewrite %r: port=%r Calc=%r" %
                      (code, result["mutated"], expected))
                failures += 1
                ok = False
            for spelling in spellings(result):
                shown = normalized.get(spelling, "UNMEASURED")
                handoffs += 1
                if shown == "UNMEASURED" or shown is None or metadata_effect(shown) != metadata_effect(expected):
                    print("FAIL Calc handoff %r -> %r: canonical=%r expected=%r" % (code, spelling, shown, expected))
                    failures += 1
                    ok = False
            for value in calc.VALUE_SETS["num+text"]:
                if (code, value) not in answers:
                    continue
                standard = answers.get(("GENERAL", value))
                selected = port.literal_selection(result, value, json.loads(standard) if standard else None)
                if selected is not None:
                    selections += 1
                    shown = json.dumps(selected, ensure_ascii=False)
                    if shown != answers[code, value]:
                        print("FAIL Calc selection %r | %s: port=%s Calc=%s" % (code, value, shown, answers[code, value]))
                        failures += 1
                        ok = False
                query = port.body_query(result, value)
                if query is not None:
                    bodies += 1
                    shown = oracle["body_answers"].get(query, {}).get(value, "UNMEASURED")
                    if shown != answers[code, value]:
                        print("FAIL Calc selected body %r -> %r | %s: body=%s Calc=%s" % (code, query, value, shown, answers[code, value]))
                        failures += 1
                        ok = False
        if ok and code not in used_waivers:
            bound.update(result["trace"])
    if used_waivers != set(waivers):
        print("FAIL unused verdict waivers: %r" % (set(waivers) - used_waivers))
        failures += 1
    import format_code_classes as census
    text = open(calc.DOC, encoding="utf-8").read()
    expected_arms = census.section_source_sites(census.read("zformat.cxx"))
    expected_arms |= {"if@%d:%s" % (n, arm) for n in (1444, 1447, 1449) for arm in ("then", "else")}
    expected_arms |= {calc.spans(c[0])[0] for c in calc.table(text, "caller-scan") if c[5] == "PORT"}
    for arm in sorted(expected_arms - bound):
        print("FAIL arm has no Calc output binding: " + arm)
        failures += 1
    print("format_code_bindings: arm outputs examined=%d derived=%d" % (len(expected_arms & bound), len(expected_arms)))
    print("format_code_bindings: verdicts=%d waivers=%d handoffs=%d selections=%d bodies=%d failed=%d" %
          (verdicts, len(used_waivers), handoffs, selections, bodies, failures))
    return failures, bound


def record(extend=False):
    version = calc.version()
    assert version.startswith(calc.LIBREOFFICE + " "), version
    codes = population()
    controls = {s for code in codes for r in [port.scan(code)] if not r["error"] for s in spellings(r)}
    oracle = json.load(open(ORACLE, encoding="utf-8")) if extend else {}
    normalized = oracle.get("normalized", {})
    cells = [("metadata", c, "1234.5") for c in sorted((codes | controls) - set(normalized))]
    if cells:
        calc.calc_answers(cells, metadata=normalized)
    assert codes | controls <= set(normalized)
    oracle.update(version=version, normalized=normalized)
    with open(ORACLE, "w", encoding="utf-8") as stream:
        json.dump(oracle, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    print("format_code_bindings: recorded inputs=%d controls=%d measured=%d cache=%d" %
          (len(codes), len(controls), len(cells), len(normalized)))


def record_bodies(extend=False):
    assert calc.version().startswith(calc.LIBREOFFICE + " "), "Calc body oracle version"
    oracle = json.load(open(ORACLE, encoding="utf-8"))
    queries = {(port.body_query(r, v), v) for c in population() for r in [port.scan(c)]
               if not r["error"] and oracle["normalized"][c] is not None
               for v in calc.VALUE_SETS["num"] if port.body_query(r, v) is not None}
    # Negative controls for a lost combining boundary: EOF immediately after
    # each source combining label. They let a wrong partition compare to
    # measured Calc text rather than fail solely as an unmeasured spelling.
    queries |= {("0" + c, v) for c in "\\_*" for v in calc.VALUE_SETS["num"] if float(v) >= 0}
    bodies = oracle.get("body_answers", {}) if extend else {}
    cells = [("body", c, v) for c, v in sorted(queries) if v not in bodies.get(c, {})]
    answers = calc.calc_answers(cells) if cells else []
    for (_key, c, v), a in zip(cells, answers):
        bodies.setdefault(c, {})[v] = "REJECTED" if a is None else json.dumps(a, ensure_ascii=False)
    oracle["body_answers"] = bodies
    with open(ORACLE, "w", encoding="utf-8") as stream:
        json.dump(oracle, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    print("format_code_bindings: recorded bodies=%d cells=%d" % (len(bodies), len(cells)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--record"]:
        record()
    elif sys.argv[1:] == ["--extend"]:
        record(extend=True)
    elif sys.argv[1:] == ["--record-bodies"]:
        record_bodies()
    elif sys.argv[1:] == ["--extend-bodies"]:
        record_bodies(extend=True)
    else:
        raise SystemExit("Use format_code_sections.py for the check, --record then --record-bodies to measure Calc")
