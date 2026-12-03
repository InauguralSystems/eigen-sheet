#!/usr/bin/env python3
"""#112 measurement recorder/checker, not an evaluator fix or acceptance gate.

--record uses live Calc before recording sheet answers; the default replays
sheet answers and checks the committed measurements and class counts.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
TSV = ROOT / 'tests/issue_112_error_exit_calc.tsv'
EIGS = os.environ.get('EIGENSCRIPT', '/home/jon/src/wt/es2642/build/release/eigenscript')
FIXTURE = {'A1': '1', 'A2': '2', 'A3': '3', 'B1': '10', 'B2': '20',
           'B3': '30', 'Z1': '5000000000', 'Z2': '5000000000'}
WRAPPERS = ('none', 'IFERROR', 'IFNA', 'ISERROR', 'ISERR', 'ISNA', 'TYPE')
SOURCES = {
    'div0': '1/0', 'na': 'NA()', 'text': '"a"+1',
    'power': 'POWER(10,400)', 'sqrt': 'SQRT(-1)',
    'datedif': 'DATEDIF(-9E18,9E18,"d")', 'edate': 'EDATE(1,9E18)',
    'year': 'YEAR(-9.223372036854775808E18)',
    'mid': 'LEN(MID(REPT("a",2000),1500,9.2233720368547748E18))',
    'index': 'INDEX(A1:A3,-9.223372036854775808E18)',
    'mod_inf': 'MOD(1E308,1E-300)', 'mod_inf2': 'MOD(1E300,1E-10)',
    'ceiling_inf': 'CEILING(1E308,1E-308)',
    'floor_inf': 'FLOOR(1E308,1E-308)',
    'ceiling_inf_normal': 'CEILING(1E308,1E-300)',
    'floor_inf_normal': 'FLOOR(1E308,1E-300)',
    'nan_power': 'POWER(-1,0.5)', 'overflow_mul': '1E308*10',
}
OPS = ('+', '-', '*', '/', '^', '&', '=', '<>', '<', '<=', '>', '>=')
# Raw Err: codes stay distinct in the TSV; this mapping defines the comparison.
TOKENS = {'Err:502': '#NUM!', 'Err:504': '#VALUE!',
          'Err:509': '#ERROR', 'Err:514': '#ERROR'}
FIELDS = ('id', 'class', 'source', 'position', 'wrapper', 'role', 'formula', 'calc', 'sheet')


def wrapped(expr, wrapper):
    if wrapper == 'none':
        return '=' + expr
    return '=' + wrapper + '(' + expr + (',7)' if wrapper in ('IFERROR', 'IFNA') else ')')


def population(seed=None):
    rows = []
    def add(cls, source, pos, expr, wrappers=WRAPPERS, role='required'):
        for wrapper in wrappers:
            rows.append(dict(zip(FIELDS[:7], (f'r{len(rows)+1:05}', cls, source, pos,
                                             wrapper, role, wrapped(expr, wrapper)))))
    for name, expr in SOURCES.items():
        add('source', name, 'direct', expr)
        for fn, args in [('SUM', ['1', '2', '3']), ('MIN', ['1', '2', '3']),
                         ('VLOOKUP', ['2', 'A1:B3', '2']), ('INDEX', ['A1:B3', '1', '1'])]:
            for i, pos in enumerate(('first', 'middle', 'last')):
                argv = args.copy(); argv[i] = expr
                add('argument_list', name, fn + ':' + pos, fn + '(' + ','.join(argv) + ')')
            if fn in ('SUM', 'MIN'):
                add('argument_list', name, fn + ':single', fn + '(' + expr + ')')
        for op in OPS:
            for side in ('left', 'right'):
                text = f'({expr}){op}2' if side == 'left' else f'2{op}({expr})'
                add('operator', name, op + ':' + side, text)
        for tail in ('"x"', ' 5'):
            add('malformed_tail', name, repr(tail), expr + tail)
        # The sibling predicates in main, plus N/T which share their reader.
        for fn in ('ISBLANK', 'ISNUMBER', 'ISTEXT', 'ISLOGICAL', 'ISEVEN', 'ISODD', 'N', 'T'):
            add('other_predicate', name, fn, f'{fn}({expr})', ('none',))
            add('other_predicate', name, fn + ':SUM', f'{fn}(SUM({expr},2))', ('none',))
    for a in ('div0', 'na', 'text', 'power', 'sqrt', 'mod_inf'):
        for b in ('div0', 'na', 'text', 'power', 'sqrt', 'mod_inf'):
            for op in OPS:
                add('precedence', a + ':' + b, op, f'({SOURCES[a]}){op}({SOURCES[b]})')
    for expr in ('POWER(2,Z1:Z2)', 'FIND("a",Z1:Z2)', 'ROUND(1,Z1:Z2)', 'REPT("a",Z1:Z2)'):
        add('scalar_range', expr.split('(')[0], 'second', expr)
    for fn in ('MAX', 'AVERAGE', 'COUNTIF', 'SUMPRODUCT'):
        expr = f'{fn}(A1:A3,1/0)' if fn == 'COUNTIF' else f'{fn}(1/0,2)'
        add('reader_sibling', fn, 'error-list', expr)
    for expr in ('IFERROR(SUM(1/0,2),7)+1', '1/0+"a"', '"a"+1/0', '1/0*"a"', '"a"*(1/0)'):
        add('precedence_control', expr, 'direct', expr, ('none',))
    for expr in ('IFERROR(1/0,NA())', 'IFNA(NA(),1/0)',
                 'IFERROR(1,1/0)', 'IFNA(1,1/0)',
                 'IFERROR(1,1"x")', 'IFNA(1,1 5)',
                 'IFERROR(1/0,NA()"x")', 'IFNA(NA(),1/0 5)'):
        add('fallback_phase', expr, 'fallback', expr, ('none',))
    for expr in ('MOD(1E17,0.3)', 'MOD(-1E17,0.3)', 'MOD(1E17,-0.3)',
                 'MOD(1E16,0.7)', 'MOD(123456789012345678,0.1)',
                 'MOD(10,3)', 'MOD(-7,3)', 'MOD(5.5,2)'):
        add('mod_rounding', expr, 'direct', expr, role='observe-110')
    for expr in ('1E-300', '1.5E-20', '-2E-100', '1E-308', '4.9E-324',
                 '2.2250738585072014E-308', '2.225073858507201E-308', '1E-300*1E-20'):
        add('tiny_literal', expr, 'direct', expr, role='observe-109')
    for n in range(1, 106):
        add('nesting', str(n), 'IFERROR-depth', 'IFERROR(' * n + '1' + ',7)' * n, ('none',))
    if seed is not None:
        rng = random.Random(seed)
        # Reviewer-chosen structural sample, not a sample of cached TSV answers.
        rows = []
        for _ in range(128):
            name = rng.choice(list(SOURCES)); expr = SOURCES[name]
            for _ in range(rng.randrange(1, 5)):
                shape = rng.randrange(6)
                if shape == 0:
                    expr = f'SUM(1,{expr},2)'
                elif shape == 1:
                    expr = f'MIN({expr},3)'
                elif shape == 2:
                    expr = f'({expr}){rng.choice(OPS)}({rng.choice(list(SOURCES.values()))})'
                elif shape == 3:
                    expr = f'IFERROR({expr},7)'
                elif shape == 4:
                    expr += rng.choice(('"x"', ' 5'))
                else:
                    expr = rng.choice((f'IFERROR({expr},NA())', f'IFNA({expr},1/0)'))
            add('sample', name, 'seed:' + str(seed), expr, (rng.choice(WRAPPERS),))
    return rows


def quote(s):
    return json.dumps(s, ensure_ascii=False)


def sheet_values(rows):
    values = []
    with tempfile.TemporaryDirectory(prefix='es112-sheet-') as temp:
        tmp = Path(temp); mod = tmp / 'eigs_modules/sheet'; mod.mkdir(parents=True)
        for name in ('sheet.eigs', 'pdf.eigs', 'eigs.json'):
            shutil.copyfile(ROOT / name, mod / name)
        for start in range(0, len(rows), 128):
            chunk = rows[start:start+128]
            lines = ['import sheet', 's is sheet.new_sheet of null']
            for addr, raw in FIXTURE.items():
                lines.append(f'sheet.set_cell of [s,{quote(addr)},{quote(raw)}]')
            for i, row in enumerate(chunk, 1):
                lines.append(f'sheet.set_cell of [s,"D{start+i}",{quote(row["formula"])}]')
            lines.append('sheet.recalc of s')
            for i in range(1, len(chunk)+1):
                lines.append(f'print of ("ROW\\t" + (sheet.display of [s,"D{start+i}"]))')
            app = tmp / 'app.eigs'; app.write_text('\n'.join(lines) + '\n')
            env = os.environ.copy(); env.pop('EIGS_STRICT', None)
            run = subprocess.run([EIGS, str(app)], cwd=tmp, env=env, text=True,
                                 capture_output=True, timeout=60)
            got = [s[4:] for s in run.stdout.splitlines() if s.startswith('ROW\t')]
            if run.returncode or len(got) != len(chunk):
                raise RuntimeError(f'sheet failed at row {start+1}: rc={run.returncode}\n{run.stderr}\n{run.stdout[-2000:]}')
            values.extend(got)
    return values


def calc_values(rows):
    import openpyxl
    # Don't start another session while this host is busy or Calc is running.
    while True:
        print(subprocess.check_output(['uptime'], text=True).strip(), flush=True)
        busy = subprocess.run(['pgrep', '-x', 'soffice.bin'], capture_output=True).returncode == 0
        if os.getloadavg()[0] <= 3 and not busy:
            break
        print('Waiting 15s for load <= 3 and no soffice.bin', flush=True); time.sleep(15)
    print(subprocess.check_output(['soffice', '--version'], text=True).strip(), flush=True)
    with tempfile.TemporaryDirectory(prefix='es112-calc-') as temp:
        tmp = Path(temp); wb = openpyxl.Workbook(); ws = wb.active
        for addr, raw in FIXTURE.items():
            ws[addr] = int(raw)
        for i, row in enumerate(rows, 1):
            ws.cell(i, 4).value = row['formula'].replace('IFNA(', '_xlfn.IFNA(')
        wb.calculation.fullCalcOnLoad = True
        book = tmp / 'error_exit.xlsx'; wb.save(book)
        cmd = ['soffice', '--headless', '--norestore', '--nolockcheck',
               '-env:UserInstallation=' + (tmp / 'profile').as_uri(),
               '--convert-to', 'csv', '--outdir', str(tmp), str(book)]
        print('Calc argv: ' + json.dumps(cmd), flush=True)
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if run.returncode or not (tmp / 'error_exit.csv').is_file():
            raise RuntimeError('Calc failed: ' + run.stdout + run.stderr)
        with (tmp / 'error_exit.csv').open(newline='') as f:
            csvrows = list(csv.reader(f))
        if len(csvrows) != max(len(rows), 3) or any(len(r) < 4 for r in csvrows[:len(rows)]):
            raise RuntimeError('Calc CSV row/column loss')
        return [r[3] for r in csvrows[:len(rows)]]


def canonical(value):
    if value.startswith('Err:') and value not in TOKENS:
        raise ValueError('unmapped Calc error: ' + value)
    value = TOKENS.get(value, value)
    try:
        return ('number', Decimal(value))
    except InvalidOperation:
        return ('token-or-text', value)


def summary(rows):
    totals = Counter(r['class'] for r in rows)
    diffs = Counter(r['class'] for r in rows if canonical(r['calc']) != canonical(r['sheet']))
    lines = [f'{cls}\trows={totals[cls]}\tdiffer={diffs[cls]}' for cls in sorted(totals)]
    lines.append(f'TOTAL\trows={len(rows)}\tdiffer={sum(diffs.values())}')
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record', action='store_true')
    ap.add_argument('--tsv', type=Path, default=TSV)
    ap.add_argument('--doc', type=Path, default=ROOT / 'docs/evaluator-error-exit.md')
    ap.add_argument('--sample', type=int, metavar='SEED')
    ap.add_argument('--depth', action='store_true', help='measure isolated main IFERROR depth boundary')
    args = ap.parse_args()
    if args.depth:
        probes = []
        lo, hi = 0, 1024
        while hi - lo > 1:
            n = (lo + hi) // 2
            row = {'formula': '=' + 'IFERROR(' * n + '1' + ',7)' * n}
            try:
                value = sheet_values([row])[0]
                ok, diagnostic = value == '1', 'none'
            except RuntimeError as error:
                value = '<abort>'
                ok, diagnostic = False, 'limit: call stack overflow'
                if 'call stack overflow' not in str(error):
                    raise
            probes.append({'depth': n, 'completed': int(ok), 'display': value,
                           'diagnostic': str(diagnostic)})
            if ok:
                lo = n
            else:
                hi = n
        path = ROOT / 'tests/issue_112_error_exit_depth.tsv'
        with path.open('w', newline='') as f:
            writer = csv.DictWriter(f, probes[0].keys(), delimiter='\t')
            writer.writeheader(); writer.writerows(probes)
        print(f'main IFERROR depth: largest completed={lo}; first failed={hi}')
        return
    rows = population(args.sample)
    if args.record or args.sample is not None:
        calc = calc_values(rows)
        sheet = sheet_values(rows)
        for row, lo, eigs in zip(rows, calc, sheet):
            row.update(calc=lo, sheet=eigs)
        if args.sample is not None:
            path = args.tsv
            if path == TSV:
                fd, name = tempfile.mkstemp(prefix=f'es112-sample-{args.sample}-', suffix='.tsv')
                os.close(fd); path = Path(name)
            with path.open('w', newline='') as f:
                writer = csv.DictWriter(f, FIELDS, delimiter='\t')
                writer.writeheader(); writer.writerows(rows)
            print(summary(rows)); print('Sample TSV: ' + str(path)); return
        with args.tsv.open('w', newline='') as f:
            w = csv.DictWriter(f, FIELDS, delimiter='\t'); w.writeheader(); w.writerows(rows)
    else:
        with args.tsv.open(newline='') as f:
            saved = list(csv.DictReader(f, delimiter='\t'))
        if [{k: r[k] for k in FIELDS[:7]} for r in saved] != rows:
            raise SystemExit('FAIL: TSV membership/order/formulas differ from generator')
        if summary(saved) not in args.doc.read_text():
            raise SystemExit('FAIL: doc does not contain recomputed summary verbatim')
        actual = sheet_values(rows)
        for row, now in zip(saved, actual):
            if row['sheet'] != now:
                raise SystemExit(f'FAIL: sheet drift at {row["id"]}: {row["sheet"]!r} -> {now!r}')
        rows = saved
    out = summary(rows)
    print(out)
    if not args.record:
        doc = args.doc.read_text()
        if out not in doc:
            raise SystemExit('FAIL: doc does not contain recomputed summary verbatim')
        print('PASS: generated membership, current sheet answers, and doc counts agree')
    print('sheet SHA256: ' + hashlib.sha256((ROOT / 'sheet.eigs').read_bytes()).hexdigest())
    print('runtime SHA256: ' + hashlib.sha256(Path(shutil.which(EIGS) or EIGS).read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
