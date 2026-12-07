#!/usr/bin/env python3
"""#119 statistical Calc source paths: live stored bits plus display arms.

The population follows the pinned reducers/readers/query paths documented in
 docs/issue-119-stats-source.md. Reuse the financial test's actual live Calc
 recorder (General, UNO String == shown-text CSV, getValue/getError), stored
 binary64 reader, error-category mapping and display classifier. Raw equality
 is always with LIVE Calc on this machine. Recording drift prints CALC-DRIFT
 once per cell and is diagnostic. Both ordinary and test-only tiny display
 arms protect recorded/live main matches, require every recorded fix, and
 reject unlisted recording-relative fixes. --baseline re-measures both main
 display columns from the fixture's pinned source. No production display edit.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from issue_119_financial_calc import (ROOT, calc_text, sheet_text, sheet_values,
    raw_equal as numeric_raw_equal, calc_drifts, display_checks, display_drift_checks, inputs_hash,
    tiny_source)

BASE = '15f0a9e4a1651ba6b32bd56340b3a7acb81bcc92'
DATA = ROOT / 'tests/issue_119_stats_calc.json'
VENDOR = ROOT / 'tests/vendor/libreoffice-d1b4743f'


def raw_equal(calc, candidate):
    # Preserve Calc's circular-reference code in the recording and compare its
    # worksheet category with the engine's existing #CYCLE token.
    if calc == dict(kind='error', code=522):
        return candidate == dict(kind='error', token='#CYCLE')
    return numeric_raw_equal(calc, candidate)


def population():
    cells = dict(A1='0.1', A2='0.2', A3='-0.3', B1='1E16', B2='1', B3='-1E16',
                 C1='1', C2='text', C4='3', C5='=TRUE()', C6='="7"',
                 D1='=1/0', D2='=NA()', E1='=NA()', E2='=1/0',
                 F1='1', F2='2', F3='3', F4='4', G1='1', G2='1', G3='1', G4='0',
                 I1='=1', I2='=-1', J1='=1E-15', J2='=0',
                 K1='1000000000000', K2='1000000000001', K3='1000000000002',
                 L1='Apple', L2='apple', L3='a*', L4='a?', L5='banana', L6='0',
                 M1='10', M2='20', M3='30', M4='40', M5='50', M6='60',
                 N1='1', N2='text', N4='3', N5='=TRUE()', N6='="7"',
                 O1='=1/0', P1='=NA()', O2='1', P2='1',
                 Q1='1', R1='1', Q2='=1/0', R2='=NA()',
                 S1='=1', S2='=1', S3='=1', S4='=1', S5='=1', S6='=1')
    cases=[]
    def add(fn,path,expr):
        cases.append(dict(function=fn,path=path,formula='='+expr,cell='H%d'%(len(cases)+1)))
    for fn in ('AVERAGE','VAR','VARP','STDEV','STDEVP','MEDIAN'):
        for args in ('0.1,0.2,-0.3','1E16,1,-1E16','-1E16,1,1E16','0','1','1,2',
                     '1,2,3','4,1,3,2','1E12,1000000000001,1000000000002',
                     'A1:A3','B1:B3','C1:C6','C3:C3','F1:F4','I1:J2','K1:K3',
                     'TRUE(),2','"2",4','"x",4','C5,C6,2',
                     'D1:D2','E1:E2','O1:P2','Q1:R2','D1,E1','E1,D1'):
            add(fn,'reader/order/count/magnitude',f'{fn}({args})')
    # Formula versus constant storage, longer runs, and reversed arguments.
    for i,v in enumerate(('0.1','0.2','-0.3','1E16','1','-1E16','0','2','4','-6'),10):
        cells['A'+str(i)]=v; cells['B'+str(i)]='='+v
    for fn in ('AVERAGE','VAR','VARP','STDEV','STDEVP'):
        for args in ('A10:A19','B10:B19','A1:A3,1E-15','1E-15,A1:A3','I1:I2,J1:J2','I1:J1,I2:J2'):
            add(fn,'storage/column-order/argument-order',f'{fn}({args})')
    for ref in ('F1:F4','A1:A3','B1:B3','C1:C6','C3:C3','D1:D2','E1:E2','O1:P2','Q1:R2','5'):
        for k in ('0','1','0.25','0.5','0.75','0.9999999999999999'):
            add('PERCENTILE','inclusive/rank/reader',f'PERCENTILE({ref},{k})')
    for k in ('-0.01','1.01'):
        add('PERCENTILE','invalid-alpha',f'PERCENTILE(F1:F4,{k})')
    for fn in ('SUMIF','AVERAGEIF'):
        for key,val in (('A1:A3','A1:A3'),('G1:G4','F1:F4'),('L1:L6','M1:M6'),('N1:N6','M1:M6'),
                        ('G1:G4','C1:C4'),('G1:G4','D1:D4'),('G1:G4','E1:E4'),
                        ('Q1:R2','O1:P2')):
            for crit in ('1','">=0"','"<>1"','"a*"','""'):
                add(fn,'criteria/numeric/text/blank/errors',f'{fn}({key},{crit},{val})')
        for crit in ('"apple"','"a~*"','"a~?"','"<>"','"=0"','"<2"'):
            add(fn,'criterion/forms',f'{fn}(L1:L6,{crit},M1:M6)')
        for ref in ('A1:A3','C1:C6','D1:D2','E1:E2'):
            add(fn,'omitted-value-range',f'{fn}({ref},">=0")')
        add(fn,'sum-range-top-left-extension',f'{fn}(G1:G4,1,F1)')
    for fn in ('SUMIFS','AVERAGEIFS'):
        for val,key in (('A1:A3','G1:G3'),('B1:B3','G1:G3'),('C1:C6','S1:S6'),
                        ('D1:D2','G1:G2'),('E1:E2','G1:G2'),('O1:P2','Q1:R2')):
            for crit in ('1','">=0"','0','"a*"'):
                add(fn,'criteria/value-eligibility/errors',f'{fn}({val},{key},{crit})')
        for crit in ('"apple"','"a*"','"a~*"','""','"<>"','">=0"'):
            add(fn,'criterion/forms',f'{fn}(M1:M6,L1:L6,{crit})')
        for crit in ('1','0','">=0"'):
            add(fn,'multiple-criteria',f'{fn}(F1:F4,G1:G4,{crit},F1:F4,">1")')
        add(fn,'shape-mismatch',f'{fn}(F1:F4,G1:G3,1)')
    for args in ('A1:A3','A1:A3,G1:G3','B1:B3','B1:B3,G1:G3','C1:C6','C1:C6,S1:S6',
                 'I1:J2','I1:J2,I1:J2','D1:D2','E1:E2','O1:P2','Q1:R2',
                 'F1:F4,G1:G3','F1:F4,F1:G2','2','2,3','"2"','TRUE()'):
        add('SUMPRODUCT','multiply/sum/shape/types/errors',f'SUMPRODUCT({args})')
    cells.update(T1='0', T3='=""', T4='="7"', T5='7', T6='="07"',
                 T7='=TRUE()', T8='=1/0', T9='=NA()', T10='0.3', T11='=1E-15',
                 U1='10', U2='20', U3='30', U4='40', U5='50', U6='60',
                 U7='70', U8='80', U9='90', U10='100', U11='110')
    for fn in ('SUMIF','AVERAGEIF','SUMIFS','AVERAGEIFS'):
        for row in range(1,10):
            for crit in ('0','7','"7"','"<>7"','">=0"','""','"="','"<>"','"*"','"#DIV/0!"'):
                args = f'T{row},{crit},U{row}' if fn.endswith('IF') else f'U{row},T{row},{crit}'
                add(fn,'query/typed-cell/numeric-string/empty/error',f'{fn}({args})')
        for crit in ('0.1+0.2','"=0.30000000000000004"','"<>0.30000000000000004"',
                     '"<0.30000000000000004"','"<=0.30000000000000004"',
                     '">0.30000000000000004"','">=0.30000000000000004"'):
            args=f'T10,{crit},U10' if fn.endswith('IF') else f'U10,T10,{crit}'
            add(fn,'query/approxEqual/all-six-operators',f'{fn}({args})')
        for ref in ('D1','E1'):
            args=f'G1,{ref},F1' if fn.endswith('IF') else f'F1,G1,{ref}'
            add(fn,'criterion-error-before-value-range',f'{fn}({args})')
    for fn in ('SUMIFS','AVERAGEIFS'):
        for value in ('5','"x"','TRUE()'):
            add(fn,'scalar-main-matrix',f'{fn}({value},G1,1)')
    for left,right in (('D1','"x"'),('D1:D1','"x"'),('E1','"x"'),('1/0','"x"'),
                       ('D1','E1'),('D1:D1','E1:E1'),('1E16','1E-16')):
        for args in (left+','+right,right+','+left):
            add('SUMPRODUCT','matrix/global-error/text-suppression/reverse-args',f'SUMPRODUCT({args})')
    for k in ('0.3333333333333333','0.6666666666666666','0.999999999999999'):
        add('PERCENTILE','approxFloor-neighbour',f'PERCENTILE(F1:F4,{k})')
    for fn in ('AVERAGE','VAR','VARP','STDEV','STDEVP','MEDIAN'):
        for args in ('1E308,1E308','1E-15,-1E-15','-0,0','0,-0'):
            add(fn,'numeric-limits/signed-zero',f'{fn}({args})')
    for k in ('0','0.5','1'):
        add('PERCENTILE','tiny/order-statistics',f'PERCENTILE(I1:J2,{k})')
    reviewer = json.loads((ROOT / 'tests/issue_119_stats_reviewer.json').read_text())
    assert not (set(cells) & set(reviewer['cells'])), 'review fixture overlaps original input cells'
    cells.update(reviewer['cells'])
    for case in reviewer['cases']:
        add(case['function'], case['path'], case['formula'][1:])
    fix1 = json.loads((ROOT / 'tests/issue_119_stats_fix1.json').read_text())
    assert not (set(cells) & set(fix1['cells'])), 'fix1 fixture overlaps original input cells'
    cells.update(fix1['cells'])
    for case in fix1['cases']:
        add(case['function'], case['path'], case['formula'][1:])
    from issue_119_criteria_matrix import population as criteria_population
    matrix_cells, matrix_cases = criteria_population()
    assert not (set(cells) & set(matrix_cells)), 'criteria matrix overlaps previous inputs'
    cells.update(matrix_cells)
    for case in matrix_cases:
        add(case['function'], case['path'], case['formula'][1:])
    add('SUMIF', 'referee/first-group-more-than-three-digits',
        'SUMIF(CA1:CA21,"1000,000",CB1:CB21)')
    dependencies = json.loads((ROOT / 'tests/issue_119_stats_dependencies.json').read_text())
    assert not (set(cells) & set(dependencies['cells'])), 'dependency fixture overlaps inputs'
    cells.update(dependencies['cells'])
    for case in dependencies['cases']:
        add(case['function'], case['path'], case['formula'][1:])
        assert cases[-1]['cell'] == case['cell']
    assert len({c['cell'] for c in cases})==len(cases)>0
    return cells,cases

def display_rows(cases, main, recorded, live, got):
    assert len(cases) == len(main) == len(recorded) == len(live) == len(got) > 0
    return [dict(c, main=m, recorded_calc=r, calc=w, candidate=g)
            for c, m, r, w, g in zip(cases, main, recorded, live, got)]


def raw_failures(cases, calc_values, stored):
    assert len(cases) == len(calc_values) == len(stored) > 0
    return [dict(c, calc_raw=w, candidate_raw=g)
            for c, w, g in zip(cases, calc_values, stored) if not raw_equal(w, g)]


def known_differences(frozen, source):
    """#130 residuals: live Calc observations and immutable pre-fix head answers.

    A changed head answer fails even when it moves toward Calc: that row must
    leave this list and enter the parity population in the scanner repair.
    Recording drift remains diagnostic, as in the parity arm.
    """
    known = frozen['criteria_known_differ']
    assert len(known) == 40
    assert len({r['path'] for r in known}) == len(known)
    assert Counter(r['population'] for r in known) == dict(pop8=28, pop6b=9, pop7=3)
    rows, bad, drifts = [], [], []
    for name, cells in frozen['criteria_known_differ_cells'].items():
        cases = [r for r in known if r['population'] == name]
        assert cases
        _, shown, raw = calc_text(cells, cases, raw=True)
        stored = sheet_values(cells, cases, source)
        for case, display, value, got in zip(cases, shown, raw, stored):
            assert not raw_equal(case['calc_raw'], case['head_raw']), case['path']
            row = dict(case, live_calc=display, live_calc_raw=value, candidate_raw=got)
            rows.append(row)
            if value != case['calc_raw'] or display != case['calc']:
                drifts.append(row)
                print('CALC-DRIFT-KNOWN ' + json.dumps(row, sort_keys=True))
            if got != case['head_raw']:
                bad.append(row)
                print('KNOWN-DIFFER-FAIL ' + json.dumps(row, sort_keys=True))
    assert len(rows) == len(known)
    print('criteria_known_differ: known-differ=%d changed=%d calc-drift=%d' %
          (len(rows), len(bad), len(drifts)))
    return rows, bad


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'sheet.eigs')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--record', type=Path)
    args = parser.parse_args()
    display_drift_checks()
    cells, cases = population()
    frozen = json.loads(DATA.read_text())
    assert frozen['main_commit'] == BASE
    assert frozen['inputs_sha256'] == inputs_hash(cells, cases), 'population changed since measurement'
    for name, sha in frozen['vendor_sha256'].items():
        assert hashlib.sha256((VENDOR / name).read_bytes()).hexdigest() == sha, name
    assert len(frozen['vendor_sha256']) == 16
    from issue_119_criteria_matrix import check_inputs
    version, calc, calc_values = calc_text(cells, cases, raw=True, check_inputs=check_inputs)
    drifts = calc_drifts(cases, frozen['calc'], calc, frozen['calc_raw'], calc_values)
    if args.baseline:
        baseline = args.baseline.read_text()
        assert hashlib.sha256(baseline.encode()).hexdigest() == frozen['main_source_sha256']
        assert sheet_text(cells, cases, baseline) == frozen['main'], 'main measurement changed'
        assert sheet_text(cells, cases, tiny_source(baseline)) == frozen['main_tiny'], 'tiny main measurement changed'
    source = args.source.read_text()
    got = sheet_text(cells, cases, source)
    tiny = sheet_text(cells, cases, tiny_source(source))
    stored = sheet_values(cells, cases, source)
    known_rows, known_bad = known_differences(frozen, source)
    assert len(stored) == len(calc_values) == len(cases) > 0
    rows = [dict(c, main=m, calc=w, candidate=g, calc_raw=cv, candidate_raw=sv,
                 recorded_calc=rw, recorded_calc_raw=rv)
            for c,m,w,g,cv,sv,rw,rv in zip(cases,frozen['main'],calc,got,calc_values,
                stored,frozen['calc'],frozen['calc_raw'])]
    raw_bad = raw_failures(cases, calc_values, stored)
    normal_rows = display_rows(cases, frozen['main'], frozen['calc'], calc, got)
    tiny_rows = display_rows(cases, frozen['main_tiny'], frozen['calc'], calc, tiny)
    groups = display_checks(normal_rows, frozen['fixed_cells'])
    tiny_groups = display_checks(tiny_rows, frozen['tiny_fixed_cells'])
    for required in (frozen['fixed_cells'], frozen['tiny_fixed_cells'], frozen['tiny_witnesses']):
        assert len(set(required)) == len(required) > 0
        assert set(required) <= {c['cell'] for c in cases}
    witness_bad = [r for r in tiny_rows if r['cell'] in frozen['tiny_witnesses'] and r['candidate'] != r['calc']]
    for fn, count in sorted(Counter(c['function'] for c in cases).items()):
        print('%s: examined=%d' % (fn, count))
    for row in groups[1]:
        print('FIXED ' + json.dumps(row, sort_keys=True))
    for row in normal_rows:
        if row['candidate'] != row['calc']:
            print('DIFF ' + json.dumps(row, sort_keys=True))
    for row in tiny_rows:
        if row['candidate'] != row['calc']:
            print('TINY-DIFF ' + json.dumps(row, sort_keys=True))
        if row['cell'] in frozen['tiny_witnesses']:
            print('TINY ' + json.dumps(row, sort_keys=True))
    for row in raw_bad:
        print('RAW-FAIL ' + json.dumps(row, sort_keys=True))
    for prefix, arm in (('', groups), ('TINY-', tiny_groups)):
        for row in arm[0] + arm[2] + arm[3]:
            print(prefix + 'FAIL ' + json.dumps(row, sort_keys=True))
    for row in drifts.values():
        print('CALC-DRIFT ' + json.dumps(row, sort_keys=True))
    from issue_119_stats_critic_deps import check as check_dependencies
    dependency_rows, dependency_bad = check_dependencies(
        source, args.baseline.read_text() if args.baseline else None, raw_equal)
    failed = bool(dependency_bad or known_bad or raw_bad or groups[0] or groups[2] or groups[3] or tiny_groups[0]
                  or tiny_groups[2] or tiny_groups[3] or witness_bad)
    receipt = dict(examined=len(cases), per_function=dict(Counter(c['function'] for c in cases)),
        calc_version=version, baseline_commit=BASE, rows=rows, raw_differences=raw_bad,
        raw_numeric=sum(v['kind'] == 'number' for v in calc_values),
        raw_errors=sum(v['kind'] == 'error' for v in calc_values),
        display_new=groups[0], display_fixed=groups[1], display_lost=groups[2], display_unlisted=groups[3],
        tiny_rows=tiny_rows, tiny_new=tiny_groups[0], tiny_fixed=tiny_groups[1],
        tiny_lost=tiny_groups[2], tiny_unlisted=tiny_groups[3], tiny_witness_bad=witness_bad,
        calc_drifts=list(drifts.values()), calc_drift_count=len(drifts), failed=failed,
        candidate_sha256=hashlib.sha256(source.encode()).hexdigest(),
        criteria_known_differ=known_rows, criteria_known_differ_changed=known_bad,
        dependency_rows=dependency_rows, dependency_failures=dependency_bad)
    if args.record:
        args.record.write_text(json.dumps(receipt, indent=2) + '\n')
    print('issue_119_stats_calc: examined=%d raw-numeric=%d raw-errors=%d raw-differ=%d '
          'display-differ=%d new-vs-main=%d fixed=%d/%d lost=%d unlisted=%d '
          'tiny-differ=%d tiny-new=%d tiny-fixed=%d/%d tiny-lost=%d tiny-unlisted=%d '
          'tiny-witness=%d/%d calc-drift=%d failed=%d' % (
        len(cases), receipt['raw_numeric'], receipt['raw_errors'], len(raw_bad),
        sum(g!=w for g,w in zip(got,calc)), len(groups[0]), len(groups[1]), len(frozen['fixed_cells']),
        len(groups[2]),len(groups[3]),sum(g!=w for g,w in zip(tiny,calc)),len(tiny_groups[0]),
        len(tiny_groups[1]),len(frozen['tiny_fixed_cells']),len(tiny_groups[2]),len(tiny_groups[3]),
        len(frozen['tiny_witnesses'])-len(witness_bad),len(frozen['tiny_witnesses']),len(drifts),failed))
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
