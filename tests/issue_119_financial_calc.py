#!/usr/bin/env python3
"""#119 financial source paths against recorded AND live Calc results.

Population: cross the predicates in the pinned ScGetPMT/FV/PV, ScNper,
ScGetIpmt, ScNPV/IRR and RateIteration paths with boundary classes. This
enumerates source paths, not arbitrary numeric inputs. The display arms keep
the recorded main results, main-match/fix eligibility, and fixed-row list,
and also protect every row where main matches LIVE Calc's display. CI uses
--baseline to re-measure the recorded main column from its pinned source.
BASELINE_EIGENSCRIPT selects the legacy runtime for that rerun only.
Unlisted-fix accounting remains relative to the recording. Their Calc target is the recorded
display where live Calc agrees, otherwise that row's live display; the tiny
PMT arm follows the same rule. The raw arm always compares HEAD with LIVE Calc
on this machine: numeric getValue() bit-for-bit (including signed zero), errors
by the existing worksheet-category mapping. Recorded raw bits/error codes are
diagnostic provenance, not a cross-machine equality requirement. CALC-DRIFT
reports each changed recording cell once (display as well as raw), and does
not itself fail the test. An edited Calc display cannot remove a live main
match from regression coverage; rows differing from both targets remain
known differences unless they are in the required fixed-row list.
The two tiny formulas also occur in the main population; their drift uses those
canonical cell IDs. Only those witnesses enable the stopped #109 tiny formatter,
in a temporary module inside this test.
"""
import argparse
from collections import Counter
import hashlib
import json
import csv
import os
from pathlib import Path
import shutil
import subprocess
import struct
import sys
import tempfile
import time

sys.dont_write_bytecode = True
from issue_118_arith_cancellation import ROOT, sheet_text

BASE = '977766e2bc443b4f367759b3d0bb94cb69ef8782'
DATA = ROOT / 'tests/issue_119_financial_calc.json'
# Pin the reviewed cells separately from the recording. Dropping a cell
# and regressing its display together used to pass both comparisons (#127).
FIXED_CELLS_SHA256 = '3a54ba669588a7c937ec7da19fe074193a224c1f3222d2ca7e68c723d1b07fb5'
VENDOR = ROOT / 'tests/vendor/libreoffice-d1b4743f/interpr2-financial.cxx'

# The sheet exposes worksheet categories, not all of Calc's internal codes.
# Retain each original Calc code in the fixture; do not merge every error.
# IllegalArgument/IllegalParameter/NoValue are argument errors; failed numeric
# operations and nonconvergence are #NUM!. Unknown codes/tokens fail closed.
CALC_ERROR_KIND = {502: 'argument', 504: 'argument', 519: 'argument',
                   503: 'numeric', 523: 'numeric', 532: 'division-by-zero',
                   524: 'reference', 525: 'name', 32767: 'not-available'}
SHEET_ERROR_KIND = {'#VALUE!': 'argument', '#NUM!': 'numeric',
                    '#DIV/0!': 'division-by-zero', '#REF!': 'reference',
                    '#NAME?': 'name', '#N/A': 'not-available'}


def raw_equal(calc, candidate):
    if calc['kind'] != candidate['kind']:
        return False
    if calc['kind'] == 'number':
        return calc['bits'] == candidate['bits']
    calc_kind = CALC_ERROR_KIND.get(calc['code'])
    return calc_kind is not None and calc_kind == SHEET_ERROR_KIND.get(candidate['token'])


def calc_drifts(cases, recorded_text, live_text, recorded_raw, live_raw):
    assert len(cases) == len(recorded_text) == len(live_text) == len(recorded_raw) == len(live_raw) > 0
    return {c['cell']: dict(c, recorded_display=rt, live_display=lt,
                            recorded_bits=rv.get('bits'), live_bits=lv.get('bits'),
                            recorded_code=rv.get('code'), live_code=lv.get('code'))
            for c, rt, lt, rv, lv in zip(cases, recorded_text, live_text, recorded_raw, live_raw)
            if rt != lt or rv != lv}


def display_checks(rows, required):
    # Keep recorded coverage; live main matches add protection independently
    # of the editable recording. Drift alone remains diagnostic.
    regressions = [r for r in rows if r['main'] in (r['recorded_calc'], r['calc'])
                   and r['candidate'] != r['calc']]
    fixed = [r for r in rows if r['main'] != r['recorded_calc'] and r['candidate'] == r['calc']]
    lost = [r for r in rows if r['cell'] in required and r['candidate'] != r['calc']]
    unlisted = [r for r in rows if r['main'] != r['candidate'] == r['recorded_calc'] and r['cell'] not in required]
    return regressions, fixed, lost, unlisted


def display_drift_checks():
    # Exercise the production classifier with live-display drift. Following
    # the new oracle must not invent an unlisted fix; retaining stale text on
    # an originally protected row must still fail. Keep the recorded ban on
    # unlisted fixes even if live Calc no longer displays the recorded text.
    rows = [dict(cell=cell, main='1', recorded_calc=recorded, calc=live, candidate=head)
            for cell, recorded, live, head in (
                ('match-stale', '1', '2', '1'), ('match-live', '1', '2', '2'),
                ('different-live', '2', '3', '3'), ('different-main', '2', '1', '1'),
                ('different-recorded', '2', '3', '2'), ('required-stale', '2', '3', '2'),
                ('edited-recording', '2', '1', '3'))]
    groups = display_checks(rows, ['required-stale'])
    assert [[r['cell'] for r in group] for group in groups] == [
        ['match-stale', 'edited-recording'], ['different-live', 'different-main'],
        ['required-stale'], ['different-recorded']]


def calc_text(cells, cases, raw=False, check_inputs=None):
    """Formula strings -> xlsx -> Calc -> explicit General -> shown-text CSV.

    Financial formulas auto-select currency/percent on import. Reset General
    AFTER calculation, and independently require CSV == each cell's String.
    No numeric result from Python is used as an expected value.
    """
    import openpyxl
    import uno
    from com.sun.star.beans import PropertyValue
    from com.sun.star.lang import Locale

    def prop(name, value):
        p = PropertyValue()
        p.Name, p.Value = name, value
        return p

    office = shutil.which('soffice') or shutil.which('libreoffice')
    assert office, 'Calc is required'
    version = subprocess.check_output([office, '--version'], text=True).strip()
    assert version.startswith('LibreOffice 24.2.7.2 '), version
    with tempfile.TemporaryDirectory(prefix='sheet-financial-calc-') as tmp:
        base = Path(tmp)
        wb = openpyxl.Workbook()
        for addr, input_value in cells.items():
            if input_value.startswith('='):
                wb.active[addr] = input_value
            else:
                try:
                    wb.active[addr] = float(input_value)
                except ValueError:
                    wb.active[addr] = input_value
        for c in cases:
            wb.active[c['cell']] = c['formula']
            assert wb.active[c['cell']].data_type == 'f'
        wb.calculation.fullCalcOnLoad = True
        wb.save(base / 'cases.xlsx')
        pipe = 'financial%d' % os.getpid()
        proc = subprocess.Popen([office, '--headless', '--invisible', '--norestore', '--nolockcheck',
                                 '-env:UserInstallation=' + (base / 'profile').as_uri(),
                                 '--accept=pipe,name=%s;urp;' % pipe],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env=dict(os.environ, LC_ALL='C.UTF-8'), start_new_session=True)
        desk = None
        try:
            local = uno.getComponentContext()
            resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
            context = None
            for _ in range(120):
                try:
                    context = resolver.resolve('uno:pipe,name=%s;urp;StarOffice.ComponentContext' % pipe)
                    break
                except Exception:
                    time.sleep(0.25)
            assert context is not None, 'Calc did not answer on its pipe'
            desk = context.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', context)
            doc = desk.loadComponentFromURL((base / 'cases.xlsx').as_uri(), '_blank', 0, (prop('Hidden', True),))
            doc.calculateAll()
            general = doc.NumberFormats.getStandardFormat(0, Locale('en', 'US', ''))
            sh = doc.Sheets.getByIndex(0)
            if check_inputs is not None:
                check_inputs(doc, sh)
            shown, values = [], []
            for c in cases:
                cell = sh.getCellRangeByName(c['cell'])
                cell.NumberFormat = general
                shown.append(cell.getString())
                error = cell.getError()
                values.append(dict(kind='error', code=error) if error else
                              dict(kind='number', bits=struct.pack('>d', cell.getValue()).hex()))
            doc.storeToURL((base / 'shown.csv').as_uri(), (
                prop('FilterName', 'Text - txt - csv (StarCalc)'),
                prop('FilterOptions', '44,34,76,1,,0,false,true,true')))
            with (base / 'shown.csv').open(newline='') as stream:
                grid = list(csv.reader(stream))
            result = [grid[int(c['cell'][1:]) - 1][ord(c['cell'][0]) - ord('A')] for c in cases]
            assert len(result) == len(cases) > 0 and result == shown, 'CSV differs from displayed String'
            doc.close(True)
            return (version, result, values) if raw else (version, result)
        finally:
            if desk is not None:
                try:
                    desk.terminate()
                except Exception:
                    pass
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait(timeout=15)


def sheet_values(cells, cases, source):
    """Read stored results through f64_bits, never through display or str(float).

    Calc's getValue() exposes logical results as 0/1; unwrap the sheet's
    logical storage wrapper to the same numeric value before encoding it.
    Every worksheet error retains its actual token for the error-kind arm.
    """
    with tempfile.TemporaryDirectory(prefix='sheet-financial-raw-') as tmp:
        base = Path(tmp)
        module = base / 'eigs_modules/sheet'
        module.mkdir(parents=True)
        (module / 'sheet.eigs').write_text(source)
        for name in ('pdf.eigs', 'eigs.json'):
            shutil.copy(ROOT / name, module / name)
        lines = ['import sheet', 's is sheet.new_sheet of null']
        for addr, value in list(cells.items()) + [(c['cell'], c['formula']) for c in cases]:
            lines.append('sheet.set_cell of [s, %s, %s]' % (json.dumps(addr), json.dumps(value)))
        lines.append('sheet.recalc of s')
        for c in cases:
            addr = json.dumps(c['cell'])
            lines += ['if (has_key of [s.err, %s]):' % addr,
                      '    print of ("ERROR|" + s.err[%s])' % addr,
                      'else:', '    local v is s.vals[%s]' % addr,
                      '    if (type of v) == "dict":', '        v is v.b',
                      '    if (type of v) == "num":',
                      '        print of ("BITS|" + (str of (f64_bits of v)))',
                      '    else:', '        print of ("NONNUMERIC|" + (str of v))']
        app = base / 'app.eigs'
        app.write_text('\n'.join(lines) + '\n')
        from calc_formula_text import EIGS
        p = subprocess.run([EIGS, str(app)], cwd=base, capture_output=True, text=True, timeout=180)
        assert p.returncode == 0, p.stdout + p.stderr
        outputs = p.stdout.splitlines()
        assert len(outputs) == len(cases) > 0, 'raw population did not run completely'
        values = []
        for value in outputs:
            tag, payload = value.split('|', 1)
            if tag == 'BITS':
                values.append(dict(kind='number', bits=struct.pack('>q', int(payload)).hex()))
            elif tag == 'ERROR':
                values.append(dict(kind='error', token=payload))
            else:
                values.append(dict(kind='nonnumeric', value=payload))
        return values


def population():
    cells = dict(A1='-100', A2='60', A3='60', B1='100', B2='200', B3='300',
                 C1='0.1', C2='0.2', C3='-0.3', D1='-100', D3='60', D4='text',
                 D5='60', E1='-100', F1='50', E2='25', F2='75',
                 G1='=1/0', G2='=TRUE()', G3='="7"')
    cases = []

    def add(function, path, formula):
        cases.append(dict(function=function, path=path, formula=formula,
                          cell='H%d' % (len(cases) + 1)))

    # ScGetPMT/FV/PV: rate==0, advance/arrear. The magnitude and sign
    # partitions expose log1p cancellation and power overflow/domain exits.
    for fn in ('PMT', 'FV', 'PV'):
        for rate in ('0', '1E-10', '-0.01', '0.1'):
            for nper in ('1', '2', '2.5', '360', '100000000'):
                for typ in (0, 1):
                    add(fn, 'rate=%s/nper=%s/type=%d' % (rate, nper, typ),
                        '=%s(%s,%s,100,5,%d)' % (fn, rate, nper, typ))
        for args in ('0.1,2,100', '0.1,2,100,5', '0.1,2,100,5,2',
                     '0.1,2,100,5,-1', '0,0,100', '-1,2,100',
                     '-1.1,2.5,100', '0.1,-2,100', '1E-10,10000,1E12'):
            add(fn, 'defaults/bool/domain', '=%s(%s)' % (fn, args))
    for args in ('0.1,2,100,-121', '0.1,2,1,-1.21'):
        for typ in (0, 1):
            f = 'PMT(%s,%d)' % (args, typ)
            for expression in (f, f + '=0', '1/' + f):
                add('PMT', 'pv-fv-cancellation/type=%d' % typ, '=' + expression)
        add('PMT', 'issue-example/default-type', '=PMT(%s)' % args)

    # With one period, PMT is -pv*(1+rate) in arrears and -pv in
    # advance. Expose the denominator's near-zero accuracy through formula
    # cancellation/equality; the shipped four-place display hides the raw error.
    for rate, arrears in (('1E-10', '100.00000001'), ('-1E-10', '99.99999999')):
        for typ, payment in ((0, arrears), (1, '100')):
            residual = '(PMT(%s,1,100,0,%d)+%s)' % (rate, typ, payment)
            for expression in (residual + '=0', '1/' + residual):
                add('PMT', 'near-zero-denominator/one-period/type=%d' % typ, '=' + expression)

    # ScNper: pv+fv==0 precedes rate==0, then advance/arrear logarithms.
    for rate in ('0', '1E-10', '-0.01', '0.1'):
        for typ in (0, 1):
            for pmt, pv, fv in (('-10', '100', '0'), ('0', '100', '-100'),
                                ('-10', '100', '-100'), ('-10', '1E12', '0')):
                add('NPER', 'cancel/zero-rate/log/type=%d' % typ,
                    '=NPER(%s,%s,%s,%s,%d)' % (rate, pmt, pv, fv, typ))
    for args in ('0.1,-20,100', '0.1,-20,100,0', '0.1,-20,100,0,2',
                 '0,0,100', '-1,-10,100', '-1.1,-10,100', '0.1,10,100'):
        add('NPER', 'defaults/bool/domain', '=NPER(%s)' % args)

    # ScGetIpmt: per==1 (advance/arrear), otherwise FV(per-2)-pmt versus
    # FV(per-1); ScIpmt/ScPpmt reject per<1 and per>nper, without flooring.
    for fn in ('IPMT', 'PPMT'):
        for rate in ('0', '1E-10', '-0.01', '0.1'):
            for typ in (0, 1):
                for per in ('1', '1.5', '2', '360'):
                    add(fn, 'rate=%s/per=%s/type=%d' % (rate, per, typ),
                        '=%s(%s,%s,360,100,5,%d)' % (fn, rate, per, typ))
        for args in ('0.1,1,2,100', '0.1,2,2,100,5', '0.1,1.5,2,100,5,2',
                     '0.1,0,2,100', '0.1,3,2,100', '0,1,0,100',
                     '-1,1,2,100', '-1.1,1.5,2,100', '1E-10,2,10000,1E12'):
            add(fn, 'defaults/bool/per-domain/rate-domain', '=%s(%s)' % (fn, args))

    # ScNPV: scalar and reference readers, horizontal range order, numeric
    # cells only, ordered arguments and compensated cancellation.
    for args in ('0,0.1,0.2,-0.3', '0,C1:C3', '0,A1:A3', '0.1,A1:A3',
                 '1E-10,A1:A3', '-0.1,A1:A3', '0.1,D1:D5', '0.1,E1:F2',
                 '0.1,A1,A2:A3,5', '0.1,G1', '0.1,G2:G3', '-1,A1:A3',
                 '0.1,"text"', '0.1,1E16,1,-1E16', '0,1E16,1,-1E16'):
        add('NPV', 'scalar/reference/order/domain', '=NPV(%s)' % args)

    # ScIRR: default/-1/zero guesses, convergence/nonconvergence, zero
    # derivative and 20-iteration limit; reference text/blank and column order.
    for ref in ('A1:A3', 'B1:B3', 'D1:D5', 'E1:F2', 'G1:G3'):
        for guess in ('', ',0', ',-1', ',-0.5', ',0.9'):
            add('IRR', 'range/guess/convergence', '=IRR(%s%s)' % (ref, guess))
    for ref, values in (('I1:I2', ('-100', '100')), ('J1:J2', ('-100', '1000000')),
                        ('K1:K3', ('-800', '-400', '400')), ('L1:L3', ('0', '0', '0'))):
        col = ref[0]
        cells.update({col + str(i + 1): v for i, v in enumerate(values)})
        for guess in ('', ',0'):
            add('IRR', 'zero-adjust/large-root/zero-derivative', '=IRR(%s%s)' % (ref, guess))

    # RateIteration: integer/fractional nper, zero/nonzero guess, boolean
    # payment type, term/slope/step stopping, valid-domain and retry paths.
    for nper in ('1', '2', '2.5', '360', '10000'):
        for typ in (0, 1):
            for guess in ('', ',0', ',-0.01', ',-1.1'):
                add('RATE', 'integer/fractional/type/guess',
                    '=RATE(%s,-10,100,5,%d%s)' % (nper, typ, guess))
    for args in ('0,-10,100', '-1,-10,100', '1,0,0,1,0,0', '1,0,0,0,0,0',
                 '2.5,0,100,-100,0,0', '2,-10,100,5,2', '2,-10,100',
                 '2,-10,100,5', '360,-100,10000,0,0,0.1',
                 '2,-250,100,100', '2,-250,100,100,0,0.1',
                 '2,-250,100,100,0,0.3'):
        add('RATE', 'domain/zero-slope/extreme-root/defaults', '=RATE(%s)' % args)
    # Source-path witnesses from the blind review. These hold the exact
    # fractional domain clamp, integer validity, IRR step limit/zero cleanup,
    # and PV's addition order; none relies on four-place display rounding.
    cells.update(M1='-100', M2='1E10', N1='-100', N2='100.000001')
    for fn, path, formula in (
        ('RATE', 'fractional-guess-clamp', '=RATE(0.5,-10,100,5,0,-1.1)'),
        ('IRR', 'twenty-step-limit', '=IRR(M1:M2)'),
        ('IRR', 'explicit-zero-guess-cleanup', '=IRR(N1:N2,0)'),
        ('PV', 'advance-term-order-half-ulp', '=PV(1,2,1,18014398509481984,1)'),
        ('RATE', 'integer-root-minus-one-invalid', '=RATE(1,0,1,0,0,-1)'),
        # Directly pin both signs of zero through Calc getValue/f64_bits.
        ('PMT', 'negative-zero', '=PMT(0,2,0)'),
        ('NPER', 'positive-zero-cancellation', '=NPER(0,0,100,-100)')):
        add(fn, path, formula)
    # ScNPV 1366-1376 stops the horizontal iterator at its first error;
    # ScIRR 1497-1507 stops the column iterator at its first error. Cross the
    # two different error placements, dimensionality, and optional IRR guess.
    cells.update(V1='-100', V2='=1/0', W1='=NA()', W2='60',
                 X1='-100', X2='=NA()', Y1='=1/0', Y2='60',
                 AA1='-100', AA2='=1/0', AA3='=NA()', AA4='60',
                 AB1='-100', AB2='=NA()', AB3='=1/0', AB4='60',
                 V3='=1/0', X3='=NA()')
    for ref in ('V1:W2', 'X1:Y2', 'AA1:AA4', 'AB1:AB4'):
        for guess in ('', ',0.2'):
            add('IRR', 'first-range-error/order/dimensions/guess', '=IRR(%s%s)' % (ref, guess))
        add('NPV', 'first-range-error/order/dimensions', '=NPV(0.1,%s)' % ref)
    # ScNPV reverses the stack (1332) to read arguments in formula order.
    # Single references and text scalars exercise the cases surrounding its
    # range reader, so a later argument cannot overwrite the first error.
    for args in ('V1:W2,V3', 'V3,X1:Y2', 'AA1:AA4,X3', 'X3,AB1:AB4',
                 'V1:W2,"text"', '"text",V1:W2'):
        add('NPV', 'first-argument-error/scalar-and-range', '=NPV(0.1,%s)' % args)
    # ScIRR 1427 reads the optional guess before traversing the range.
    # Text guesses must win over range errors for both range dimensions;
    # D4 is the existing text cell (C1 remains numeric for the NPV rows).
    cells.update(AE1='-100', AE2='=1/0', AE3='=NA()', AE4='60', AE5='60')
    for formula in ('=IRR(V1:W2,"x")', '=IRR(AE1:AE5,D4)'):
        add('IRR', 'text-guess-before-range-error/dimensions', formula)
    assert len({c['cell'] for c in cases}) == len(cases) > 0
    return cells, cases


def inputs_hash(cells, cases):
    return hashlib.sha256(json.dumps([cells, cases], sort_keys=True).encode()).hexdigest()


def tiny_source(source):
    marker = '    if n == (floor of n):'
    start = source.index('define _fmt(n) as:')
    pos = source.index(marker, start)
    source = source[:pos] + ('    if n != 0 and (abs of n) < 0.0001:\n'
                            '        return _fmt_small of n\n') + source[pos:]
    return source + '\n' + (ROOT / 'tests/issue_119_tiny_display.eigs').read_text()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'sheet.eigs')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--record', type=Path)
    args = parser.parse_args()
    # Unknown errors must reach the ordinary counted RAW-FAIL path, including
    # when both lookups are unknown (None == None must not accept the row).
    for code, token in ((511, '#VALUE!'), (532, '#ERROR'), (511, '#ERROR')):
        assert not raw_equal(dict(kind='error', code=code), dict(kind='error', token=token))
    display_drift_checks()
    cells, cases = population()
    frozen = json.loads(DATA.read_text())
    required = frozen.get('fixed_cells')
    if not isinstance(required, list) or not all(isinstance(cell, str) for cell in required):
        raise SystemExit('fixed_cells must be a list of cell addresses')
    if hashlib.sha256(json.dumps(sorted(required)).encode()).hexdigest() != FIXED_CELLS_SHA256:
        raise SystemExit('fixed_cells changed since review. Check the protected financial formulas.')
    assert frozen['main_commit'] == BASE
    assert frozen['inputs_sha256'] == inputs_hash(cells, cases), 'population changed since measurement'
    assert frozen['vendor_sha256'] == hashlib.sha256(VENDOR.read_bytes()).hexdigest()
    version, calc, calc_values = calc_text(cells, cases, raw=True)
    drifts = calc_drifts(cases, frozen['calc'], calc, frozen['calc_raw'], calc_values)
    if args.baseline:
        baseline = args.baseline.read_text()
        assert hashlib.sha256(baseline.encode()).hexdigest() == frozen['main_source_sha256']
        assert sheet_text(cells, cases, baseline, historical=True) == frozen['main'], 'main measurement changed'
    source = args.source.read_text()
    got = sheet_text(cells, cases, source)
    stored = sheet_values(cells, cases, source)
    rows = [dict(c, main=m, calc=w, candidate=g, calc_raw=cv, candidate_raw=sv,
                 recorded_calc=rw, recorded_calc_raw=rv)
            for c, m, w, g, cv, sv, rw, rv in zip(cases, frozen['main'], calc, got, calc_values, stored,
                                                frozen['calc'], frozen['calc_raw'])]
    assert len(rows) == len(cases) == len(frozen['main']) == len(calc) == len(got) > 0
    assert len(stored) == len(calc_values) == len(rows)
    raw_bad = [r for r in rows if not raw_equal(r['calc_raw'], r['candidate_raw'])]
    regressions, fixed, lost, unlisted = display_checks(rows, required)
    assert len(set(required)) == len(required) > 0
    assert set(required) <= {r['cell'] for r in rows}
    for fn, count in sorted(Counter(c['function'] for c in cases).items()):
        print('%s: examined=%d' % (fn, count))
    for r in fixed:
        print('FIXED ' + json.dumps(r, sort_keys=True))
    for r in rows:
        if r['candidate'] != r['calc']:
            print('DIFF ' + json.dumps(r, sort_keys=True))
    witnesses = [dict(function='PMT', path='tiny-only', formula=f, cell='H%d' % (i + 1))
                 for i, f in enumerate(('=PMT(0.1,2,100,-121)', '=PMT(0.1,2,1,-1.21)'))]
    _, tiny_calc = calc_text({}, witnesses)
    tiny = sheet_text({}, witnesses, tiny_source(source))
    # Same constant formulas as the population; report drift once at their
    # recording cells, even when both raw bits and displayed text changed.
    wi = [next(i for i, c in enumerate(cases) if c['formula'] == w['formula']) for w in witnesses]
    drifts.update(calc_drifts([cases[i] for i in wi], [frozen['calc'][i] for i in wi], tiny_calc,
                             [frozen['calc_raw'][i] for i in wi], [calc_values[i] for i in wi]))
    tiny_bad = sum(a != b for a, b in zip(tiny, tiny_calc))
    for c, g, w in zip(witnesses, tiny, tiny_calc):
        print('TINY ' + json.dumps(dict(c, candidate=g, calc=w), sort_keys=True))
    for drift in drifts.values():
        print('CALC-DRIFT ' + json.dumps(drift, sort_keys=True))
    failed = bool(regressions or lost or unlisted or tiny_bad or raw_bad)
    for r in raw_bad:
        print('RAW-FAIL ' + json.dumps(r, sort_keys=True))
    for r in regressions + lost + unlisted:
        print('FAIL ' + json.dumps(r, sort_keys=True))
    receipt = dict(examined=len(rows), per_function=dict(Counter(c['function'] for c in cases)),
                   calc_version=version, baseline_commit=BASE, rows=rows, fixed_rows=fixed,
                   new_differences=regressions, lost_fixed=lost, unlisted_fixed=unlisted,
                   raw_numeric=sum(v['kind'] == 'number' for v in calc_values),
                   raw_errors=sum(v['kind'] == 'error' for v in calc_values), raw_differences=raw_bad,
                   calc_drifts=list(drifts.values()), calc_drift_count=len(drifts),
                   tiny=tiny, tiny_calc=tiny_calc, failed=failed,
                   candidate_sha256=hashlib.sha256(source.encode()).hexdigest())
    if args.record:
        args.record.write_text(json.dumps(receipt, indent=2) + '\n')
    print('issue_119_financial_calc: examined=%d main-differ=%d head-differ=%d new-vs-main=%d fixed=%d required-fixed=%d lost-fixed=%d unlisted-fixed=%d tiny=%d/2 raw-numeric=%d raw-errors=%d raw-differ=%d calc-drift=%d failed=%d' % (
        len(rows), sum(r['main'] != r['calc'] for r in rows), sum(r['candidate'] != r['calc'] for r in rows),
        len(regressions), len(fixed), len(required), len(lost), len(unlisted), 2 - tiny_bad,
        receipt['raw_numeric'], receipt['raw_errors'], len(raw_bad), len(drifts), failed))
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
