#!/usr/bin/env python3
"""#112 generated-tree recorder and offline model/Calc evidence checker.

Default needs only Python's standard library and committed data (CI).
--record needs pinned Calc; --sheet/--plants need EIGENSCRIPT. All jobs serial.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

import issue_112_calc_model as m
import issue_112_error_exit_bar as old

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'tests/issue_112_generated.json'
MANIFEST = ROOT / 'tests/issue_112_generated_manifest.json'
SEEDS = (112031, 112032, 112033, 112034, 112035, 112036)


def fixture():
    return {a: '=' + m.render(v) if isinstance(v, list) else v for a, v in m.FIXTURE.items()}


def predict(tree, plant=None, position='D1000'):
    try:
        return m.evaluate(tree, plant=plant, position=position)
    except (ValueError, TypeError, OverflowError, ZeroDivisionError) as e:
        return 'MODEL_EXCEPTION:' + type(e).__name__ + ':' + str(e)


def exclusion(tree):
    """Semantic exclusions, not a list of observed row identities. See doc."""
    faults = [t[1] for t in m.walk(tree) if t[0] == 'bad']
    if 'unclosed' in faults: return 'xlsx_unclosed_repair'
    if 'empty_wrapper' in faults: return 'missing_wrapper_argument'
    if len(faults) > 1: return 'multiple_compiler_diagnostics'
    return ''


def equivalent(a, b):
    return old.canonical(a) == old.canonical(b)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def locate(rows):
    return [dict(r, _address='D' + str(i)) for i, r in enumerate(rows, 1)]


def expected(row, plant=None):
    return predict(row['tree'], plant, row['_address'])


def features(tree):
    """Overlapping syntactic census, derived from AST nodes, not row labels."""
    nodes = list(m.walk(tree)); out = set()
    for t in nodes:
        if t[0] == 'bin': out.add('binary:' + t[1])
        if t[0] in ('neg', 'paren', 'chain', 'bad'): out.add(t[0])
        if t[0] == 'lit' and isinstance(t[1], str): out.add('text')
        if t[0] == 'ref' and t[1][0] in 'CE': out.add('error_reference:' + t[1][0])
        if t[0] == 'call':
            out.add('function:' + t[1])
            if t[1] in m.INSPECT + m.WRAP and t is not tree: out.add('nested_inspector')
            if t in m.RAISERS: out.add('runtime_raiser_input')
            if t[1] in m.AGG + ('VLOOKUP', 'INDEX', 'COUNTIF', 'SUMPRODUCT'):
                def has_source(a):
                    return any(n[0] == 'ref' and n[1][0] in 'CE' or n[0] == 'range' and n[1][0] in 'CE'
                        or n == m.DIV0 or n == m.NA or n in m.RAISERS for n in m.walk(a))
                if sum(has_source(a) for a in t[2]) >= 2: out.add('multi_source_args:' + t[1])
    return out


def score(rows, values, label):
    counts = Counter()
    for r, v in zip(rows, values, strict=True):
        if exclusion(r['tree']): continue
        counts[(r['class'], 'rows')] += 1
        counts[(r['class'], 'differ')] += not equivalent(expected(r), v)
    for cls in sorted({k[0] for k in counts}):
        print(f'{label} {cls}: rows={counts[cls,"rows"]} differ={counts[cls,"differ"]}')
    total = sum(v for (c, k), v in counts.items() if k == 'rows')
    differ = sum(v for (c, k), v in counts.items() if k == 'differ')
    print(f'{label} TOTAL: rows={total} differ={differ} excluded={len(rows)-total}')
    feature_counts = Counter()
    for r, v in zip(rows, values, strict=True):
        if exclusion(r['tree']): continue
        for feature in features(r['tree']):
            feature_counts[(feature, 'rows')] += 1
            feature_counts[(feature, 'differ')] += not equivalent(expected(r), v)
    for feature in sorted({k[0] for k in feature_counts}):
        print(f'feature {feature}: rows={feature_counts[feature,"rows"]} differ={feature_counts[feature,"differ"]}')
    return differ


def load():
    raw = DATA.read_bytes(); manifest = json.loads(MANIFEST.read_text())
    assert digest(raw) == manifest['sha256'], 'generated evidence digest drift'
    rows = json.loads(raw)
    generated = locate([r for seed in manifest['seeds'] for r in m.generate(seed, manifest['size_per_seed'])])
    assert len(rows) == len(generated) > 0
    for r, g in zip(rows, generated, strict=True):
        for key in g: assert r[key] == g[key], (r['id'], key, 'generator drift')
    return rows


def integrity_selftest():
    """Exercise the actual loader: byte drift and dropped membership go red."""
    import tempfile
    global DATA, MANIFEST
    original_data, original_manifest = DATA, MANIFEST
    try:
        with tempfile.TemporaryDirectory(prefix='es112-integrity-r3-') as tmp:
            DATA = Path(tmp) / 'data.json'; MANIFEST = Path(tmp) / 'manifest.json'
            rows = json.loads(original_data.read_text())
            manifest = json.loads(original_manifest.read_text())
            DATA.write_bytes(original_data.read_bytes())
            MANIFEST.write_text(json.dumps(manifest))
            assert len(load()) == len(rows)
            for name in ('answer-byte', 'membership'):
                changed = [dict(r) for r in rows]
                if name == 'answer-byte': changed[0]['calc'] = 'PLANTED_WRONG_ANSWER'
                else: changed.pop()
                raw = json.dumps(changed, separators=(',', ':')).encode()
                DATA.write_bytes(raw)
                if name == 'membership': manifest['sha256'] = digest(raw)
                MANIFEST.write_text(json.dumps(manifest))
                try: load()
                except AssertionError: print('integrity plant=' + name + ' RED')
                else: raise AssertionError('survived ' + name)
    finally:
        DATA, MANIFEST = original_data, original_manifest


def record(args):
    rows = locate([r for seed in args.seeds for r in m.generate(seed, args.size)])
    old.FIXTURE = fixture()
    # Assert the version, rather than merely printing an arbitrary Calc version.
    import subprocess
    version = subprocess.check_output(['soffice', '--version'], text=True).strip()
    assert '24.2.7.2' in version, version
    calc = old.calc_values(rows)
    for r, c in zip(rows, calc, strict=True): r['calc'] = c
    raw = (json.dumps(rows, ensure_ascii=False, separators=(',', ':')) + '\n').encode()
    args.data.write_bytes(raw)
    if args.data == DATA:
        MANIFEST.write_text(json.dumps({'seeds': args.seeds, 'size_per_seed': args.size,
            'sha256': digest(raw), 'version': version, 'depth': 4, 'max_nodes': 160}, indent=2) + '\n')
    print(f'recorded rows={len(rows)} seeds={args.seeds} path={args.data}')
    return rows


def disagreements(rows, path):
    bad = []
    for r in rows:
        p = expected(r)
        if p != r['calc']:
            bad.append(dict(r, model=p, excluded_class=exclusion(r['tree'])))
    path.write_text(json.dumps(bad, indent=2) + '\n')
    print(f'raw model-vs-Calc disagreements={len(bad)} listed={path}')
    return bad


def plants(rows):
    eligible = [r for r in rows if not exclusion(r['tree'])]
    baseline = [expected(r) for r in eligible]
    results = []
    for name in ('left_wins', 'right_wins', 'args_stop', 'args_last'):
        values = [expected(r, name) for r in eligible]
        lost = [r for r, a, b in zip(eligible, baseline, values, strict=True) if not equivalent(a, b)]
        assert lost, name + ' is not discriminated'
        results.append({'plant': name, 'target': 'model', 'rows': len(eligible), 'lost': len(lost),
                        'witnesses': [r['formula'] for r in lost[:8]]})
    source = (ROOT / 'sheet.eigs').read_text()
    # Reviewer kind_fixed, byte-for-byte logic in _eval_expr (+/- only).
    b = source.index('define _eval_expr(st) as:'); e = source.index('# Concatenation level:', b)
    body = source[b:e].replace('    local v is _eval_term of st',
        '    local lk is "none"\n    if (_peek of st) != null:\n        lk is (_peek of st).t\n    local v is _eval_term of st', 1)
    body = body.replace('        if right_err != "":\n            continue',
        '        if right_err != "":\n            if left_err != "" and lk != "cell":\n                st.err is left_err\n            continue', 1)
    kind_fixed = source[:b] + body + source[e:]
    read_end = source.replace('''            if (_peek of st) != null and (_peek of st).t == "rp":
                st.i is st.i + 1
            local blank is 0''', '''            if (_peek of st) != null and (_peek of st).t == "rp":
                st.i is len of st.toks
            local blank is 0''', 1)
    assert kind_fixed != source and read_end != source
    helper = '''
define _r3_scan(st) as:
    local depth is 0
    loop while (_peek of st) != null:
        local tk is _peek of st
        if depth == 0 and (tk.t == "comma" or tk.t == "rp"):
            return 0
        if tk.t == "lp":
            depth is depth + 1
        elif tk.t == "rp":
            depth is depth - 1
        st.i is st.i + 1
    return 0

define _r3_caught(st) as:
    local start is st.i
    try:
        return _eval_cmp of st
    catch err:
        if (type of err) != "dict" or err.kind != "value":
            throw of err
        st.i is start
        _r3_scan of st
        st.err is "#NUM!"
        return 0
'''
    rewind = source.replace('local v1 is _eval_cmp of st', 'local v1 is _r3_caught of st', 1)
    b = rewind.index('define _arg_ref_or_val(st) as:'); e = rewind.index('define _eval_factor_raw', b)
    rewind = rewind[:b] + rewind[b:e].replace('local v is _eval_cmp of st', 'local v is _r3_caught of st') + rewind[e:] + helper
    old.FIXTURE = fixture()
    # Score the same trees before and after; saved current sheet answers aren't
    # an oracle. The model supplies expected answers in both comparisons.
    original = old.sheet_values(eligible)
    for name, mutant in [('kind_fixed', kind_fixed), ('read_to_end', read_end), ('rewind_skip', rewind)]:
        got = old.sheet_values(eligible, mutant)
        lost = [r for r, want, a, v in zip(eligible, baseline, original, got, strict=True)
                if equivalent(want, a) and not equivalent(want, v)]
        assert lost, name + ' lost no previously matching rows'
        results.append({'plant': name, 'target': 'sheet', 'rows': len(eligible), 'lost': len(lost),
                        'witnesses': [r['formula'] for r in lost[:8]]})
        if name == 'rewind_skip':
            # Behavioural tripwire: a malformed source must not become a value.
            trips = [r['formula'] for r, v in zip(eligible, got, strict=True)
                     if any(t[0] == 'bad' for t in m.walk(r['tree']))
                     and expected(r).startswith('Err:')
                     and not v.startswith(('#', 'Err:'))]
            assert trips, 'rewind catch did not reach malformed-to-value tripwire'
            results[-1]['malformed_to_value'] = trips
    assert old.sheet_values(eligible) == original, 'scratch mutation leaked'
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record', action='store_true')
    ap.add_argument('--seeds', type=int, nargs='+', default=list(SEEDS))
    ap.add_argument('--size', type=int, default=2048)
    ap.add_argument('--data', type=Path, default=DATA)
    ap.add_argument('--sheet', action='store_true')
    ap.add_argument('--accept', action='store_true')
    ap.add_argument('--plants', action='store_true')
    ap.add_argument('--sample', type=int, metavar='SEED', help='fresh unmeasured trees, optionally --record to measure Calc')
    ap.add_argument('--integrity-selftest', action='store_true')
    ap.add_argument('--out', type=Path, default=Path('/tmp/es112-generated'))
    args = ap.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    if args.accept: args.sheet = True
    if args.integrity_selftest: integrity_selftest()
    if args.sample is not None:
        args.seeds = [args.sample]
        if args.data == DATA: args.data = args.out / f'sample-{args.sample}.json'
        rows = record(args) if args.record else locate(m.generate(args.sample, args.size))
    else:
        rows = record(args) if args.record else load() if args.data == DATA else json.loads(args.data.read_text())
    measured = all('calc' in r for r in rows)
    bad = disagreements(rows, args.out / 'model_calc_disagreements.json') if measured else []
    unexcluded = [r for r in bad if not r['excluded_class']]
    print(f'model-vs-Calc measured={len(rows) if measured else 0} unexcluded_disagreements={len(unexcluded)}')
    if not measured: print('UNMEASURED: this sample has no live Calc comparison')
    if args.sheet:
        old.FIXTURE = fixture(); got = old.sheet_values(rows)
        differ = score(rows, got, 'sheet-vs-model')
        (args.out / 'sheet.json').write_text(json.dumps([dict(r, model=expected(r), sheet=v, excluded_class=exclusion(r['tree'])) for r, v in zip(rows, got, strict=True)], separators=(',', ':')) + '\n')
        if args.accept and differ: sys.exit(1)
    if args.plants:
        result = plants(rows)
        (args.out / 'plants.json').write_text(json.dumps(result, indent=2) + '\n')
        for r in result: print(f'plant={r["plant"]} target={r["target"]} rows={r["rows"]} lost={r["lost"]}')
    if unexcluded: sys.exit(1)
    if measured:
        print('PASS: model agrees with measured Calc data within the named scope')


if __name__ == '__main__':
    main()
