#!/usr/bin/env python3
"""#112 measurement recorder/checker, not an evaluator fix.

--record uses live Calc before recording sheet answers; the default replays
sheet answers and checks the committed measurements and class counts.
--accept checks display parity; candidate structural acceptance is separate.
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
import sys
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
ERROR_NAMES = ('div0', 'na', 'text', 'power', 'sqrt')
OWN_ERRORS = ('#DIV/0!', '#N/A', '#VALUE!', '#NUM!', '#NUM!')
KINDS = ('inline', 'reference', 'own_error')
for i, name in enumerate(ERROR_NAMES, 1):
    FIXTURE[f'C{i}'] = '=' + SOURCES[name]
    FIXTURE[f'E{i}'] = OWN_ERRORS[i-1]
# A syntax error in the referenced cell is distinct from bad syntax in D_i.
FIXTURE['C6'] = '=YEAR(-9.223372036854775808E18)"x"'
PREDICATES = ('ISERROR', 'ISERR', 'ISNA', 'ISBLANK', 'ISNUMBER', 'ISTEXT',
              'ISLOGICAL', 'ISEVEN', 'ISODD', 'N', 'T', 'TYPE')
# Raw Err: codes stay distinct in the TSV; this mapping defines the comparison.
TOKENS = {'Err:502': '#NUM!', 'Err:504': '#VALUE!',
          'Err:508': '#ERROR', 'Err:509': '#ERROR', 'Err:511': '#ERROR',
          'Err:514': '#ERROR', 'Err:518': '#ERROR'}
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
    def operand(name, kind):
        i = ERROR_NAMES.index(name) + 1
        return '(' + SOURCES[name] + ')' if kind == 'inline' else f'{"C" if kind == "reference" else "E"}{i}'
    for lk in KINDS:
        for rk in KINDS:
            for a in ERROR_NAMES:
                for b in ERROR_NAMES:
                    for op in OPS:
                        add('precedence_kind', a + ':' + b, lk + ':' + rk + ':' + op,
                            operand(a, lk) + op + operand(b, rk))
    for addr in ('C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'E1', 'E2', 'E3', 'E4', 'E5'):
        add('error_cell', addr, 'own-display-and-wrapper', addr)
    for kind in KINDS:
        for name in ERROR_NAMES:
            for op in OPS:
                for side in ('left', 'right'):
                    err = operand(name, kind)
                    expr = f'"a"{op}{err}' if side == 'left' else f'{err}{op}"a"'
                    add('text_operand', name, kind + ':' + op + ':' + side, expr)
    for fn in PREDICATES + ('IFERROR', 'IFNA'):
        for name in ('div0', 'na', 'datedif', 'year'):
            for inner_shape in ('direct', 'list'):
                expr = SOURCES[name]
                if inner_shape == 'list':
                    expr = f'SUM({expr},2)'
                call = wrapped(expr, fn)[1:]
                for shape, expr in (
                    ('IF', f'IF({call},1,2)'), ('arithmetic', f'{call}*2'),
                    ('list-first', f'SUM({call},5)'), ('list-middle', f'SUM(3,{call},5)'),
                    ('list-last', f'SUM(3,{call})'),
                    ('sibling', f'{call}+IFERROR(1/0,1)')):
                    add('parse_position', name, fn + ':' + inner_shape + ':' + shape, expr, ('none',))
    for expr in ('IF(ISERROR(DATEDIF(-9E18,9E18,"d")),1,2)',
                 'TYPE(SUM(1/0,2))*2', 'IF(ISERROR(1/0),1,2)',
                 'ISERROR(SUM(1/0,2))+1', 'IF(ISERROR(SUM(1/0,2)),1,2)+1',
                 'SUM(IFERROR(YEAR(-9.223372036854775808E18),0),5)',
                 'IFERROR(YEAR(-9.223372036854775808E18),0)+IFERROR(1/0,1)',
                 'IF(ISNUMBER(A1),A1*2,0)',
                 'IF(ISERROR(YEAR(-9.223372036854775808E18)"x"),1,2)'):
        add('review_witness', expr, 'continuation', expr, ('none',))
    syntax = {
        'missing_operand': ('1+', 'DATEDIF(-9E18,9E18,"d")+', 'A1:', 'ISERROR()', 'TYPE()'),
        'empty_argument': ('IFERROR(,7)', 'IFERROR(1/0,)', 'IFNA(NA(),)',
                           'IFERROR(SUM(1/0,2,),7)', 'IFERROR(SUM(1/0,,2),7)', 'SUM(1,,2)', 'SUM()'),
        'adjacency': ('1"x"', '1 5', 'SUM(1/0 2)', 'IF(1,1,1"x")', 'IF(0,1"x",2)'),
        'parenthesis': ('SUM(1,2', 'SUM(1,2))', '(1+2', 'ISERROR(SUM(1/0,2)'),
        'arity': ('IFERROR(1/0)', 'IFERROR(1/0,7,8)', 'IFNA(NA())'),
        'lexical': ('1@2', '"unterminated', '1E', 'A0', 'FOO(1)'),
    }
    for family, exprs in syntax.items():
        for expr in exprs:
            add('syntax', family, 'direct-and-wrapped', expr)
    for expr in ('IFERROR(DATEDIF(-9E18,9E18,"d")+,7)', 'IFERROR(A1:,7)',
                 'IFERROR(1,1+)', 'IFNA(1,1+)', 'IF(1,1,1+)', 'IF(0,1+,2)',
                 'IFERROR(1,SUM(1,,2))', 'IFNA(1,SUM(1,2,))'):
        add('syntax_branch', expr, 'taken-or-untaken', expr, ('none',))
    if seed is not None:
        rng = random.Random(seed)
        # Reviewer-chosen structural sample, not a sample of cached TSV answers.
        rows = []
        for _ in range(128):
            name = rng.choice(list(SOURCES))
            expr = rng.choice((SOURCES[name], rng.choice(tuple(FIXTURE))))
            shapes = []
            for _ in range(rng.randrange(1, 5)):
                shape = rng.randrange(9); shapes.append(str(shape))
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
                elif shape == 5:
                    expr = rng.choice((f'IFERROR({expr},NA())', f'IFNA({expr},1/0)'))
                elif shape == 6:
                    call = rng.choice(PREDICATES) + '(' + expr + ')'
                    expr = rng.choice((f'IF({call},1,2)', f'{call}*2', f'SUM(3,{call},5)'))
                elif shape == 7:
                    expr = f'({expr}){rng.choice(OPS)}{rng.choice(("C1", "C2", "E1", "E2"))}'
                else:
                    expr = rng.choice((f'SUM({expr},2,)', f'IFERROR({expr},)', f'({expr})+'))
            cls = 'sample_' + ('predicate' if '6' in shapes else 'reference' if '7' in shapes else 'syntax' if '8' in shapes else 'composition')
            add(cls, name, 'seed:' + str(seed) + ':shapes:' + ','.join(shapes), expr, (rng.choice(WRAPPERS),))
    return rows


def quote(s):
    return json.dumps(s, ensure_ascii=False)


def sheet_values(rows, source=None, trace=None):
    values = []
    with tempfile.TemporaryDirectory(prefix='es112-sheet-') as temp:
        tmp = Path(temp); mod = tmp / 'eigs_modules/sheet'; mod.mkdir(parents=True)
        for name in ('sheet.eigs', 'pdf.eigs', 'eigs.json'):
            shutil.copyfile(ROOT / name, mod / name)
        if source is not None:
            (mod / 'sheet.eigs').write_text(source)
        for start in range(0, len(rows), 128):
            chunk = rows[start:start+128]
            lines = ['import sheet', 's is sheet.new_sheet of null']
            for addr, raw in FIXTURE.items():
                lines.append(f'sheet.set_cell of [s,{quote(addr)},{quote(raw)}]')
            for i, row in enumerate(chunk, 1):
                addr = row.get('_address', f'D{start+i}')
                lines.append(f'sheet.set_cell of [s,{quote(addr)},{quote(row["formula"])}]')
            lines.append('sheet.recalc of s')
            for i, row in enumerate(chunk, 1):
                addr = row.get('_address', f'D{start+i}')
                lines.append(f'print of ("ROW\\t" + (sheet.display of [s,{quote(addr)}]))')
            app = tmp / 'app.eigs'; app.write_text('\n'.join(lines) + '\n')
            env = os.environ.copy(); env.pop('EIGS_STRICT', None)
            run = subprocess.run([EIGS, str(app)], cwd=tmp, env=env, text=True,
                                 capture_output=True, timeout=60)
            got = [s[4:] for s in run.stdout.splitlines() if s.startswith('ROW\t')]
            if trace is not None:
                trace.extend(s.split('\t')[1:] for s in run.stdout.splitlines() if s.startswith('CURSOR\t'))
            if run.returncode or len(got) != len(chunk):
                raise RuntimeError(f'sheet failed at row {start+1}: rc={run.returncode}\n{run.stderr}\n{run.stdout[-2000:]}')
            values.extend(got)
    return values


def calc_ready():
    import openpyxl
    # Don't start another session while this host is busy or Calc is running.
    while True:
        print(subprocess.check_output(['uptime'], text=True).strip(), flush=True)
        busy = subprocess.run(['pgrep', '-x', 'soffice.bin'], capture_output=True).returncode == 0
        if os.getloadavg()[0] <= 3 and not busy:
            break
        print('Waiting 15s for load <= 3 and no soffice.bin', flush=True); time.sleep(15)
    print(subprocess.check_output(['soffice', '--version'], text=True).strip(), flush=True)


def calc_values(rows, export_path=None):
    import openpyxl
    calc_ready()
    with tempfile.TemporaryDirectory(prefix='es112-calc-') as temp:
        tmp = Path(temp); wb = openpyxl.Workbook(); ws = wb.active
        for addr, raw in FIXTURE.items():
            ws[addr] = int(raw) if raw.lstrip('-').isdigit() else raw
            if addr.startswith('E'):
                ws[addr].data_type = 'e'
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
        if len(csvrows) != max(len(rows), 6) or any(len(r) < 4 for r in csvrows[:len(rows)]):
            raise RuntimeError('Calc CSV row/column loss')
        if export_path is not None:
            calc_ready()
            cmd = cmd.copy()
            cmd[cmd.index('csv')] = 'xlsx'
            cmd[cmd.index('--outdir') + 1] = str(tmp / 'export')
            print('Calc export argv: ' + json.dumps(cmd), flush=True)
            run = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            if run.returncode or not (tmp / 'export/error_exit.xlsx').is_file():
                raise RuntimeError('Calc xlsx export failed: ' + run.stdout + run.stderr)
            cache = openpyxl.load_workbook(tmp / 'export/error_exit.xlsx', data_only=True).active
            with export_path.open('w', newline='') as f:
                w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(('formula', 'calc', 'xlsx_cached'))
                for i, row in enumerate(rows, 1):
                    w.writerow((row['formula'], csvrows[i-1][3], cache.cell(i, 4).value))
        return [r[3] for r in csvrows[:len(rows)]]


def canonical(value):
    # Unlisted raw codes remain required distinct tokens, including live samples.
    value = TOKENS.get(value, value)
    try:
        return ('number', Decimal(value))
    except InvalidOperation:
        return ('token-or-text', value)


def required(row):
    return row['role'] == 'required' and not (row['class'] == 'nesting' and row['calc'].startswith('Err:'))


def calc_digest(rows):
    # Pin raw answers and their row identities, rather than aggregate differ counts.
    payload = [[r['id'], r['calc']] for r in rows]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def independent_spans(rows):
    """Delimiter indices from formula text, independent of sheet's lexer/parser.

    This matcher covers the declared balanced position population; it does not
    decide syntax validity. Calc's recorded answers decide acceptance.
    """
    token = re.compile(r'"(?:[^"]|"")*"|(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?|[A-Za-z_$][A-Za-z0-9_$]*|<>|<=|>=|[^\s]')
    out = []
    for row in rows:
        if row['class'] not in ('parse_position', 'review_witness') or row['calc'] == 'Err:509':
            continue
        toks = token.findall(row['formula'][1:])
        stack = []
        for i, tk in enumerate(toks):
            if tk == '(':
                stack.append([i, i+1, []])
            elif tk == ',':
                opening, start, args = stack[-1]
                args.append((start, i)); stack[-1][1] = i+1
            elif tk == ')':
                opening, start, args = stack.pop()
                if start != i:
                    args.append((start, i))
                if opening and re.fullmatch('[A-Za-z_]+', toks[opening-1]):
                    for a, b in args:
                        out.append((row['id'], opening-1, a, b, i+1, row['formula']))
        if stack:
            raise ValueError('unbalanced measured position row: ' + row['id'])
    return out


def spans_text(rows):
    import io
    out = io.StringIO(newline='')
    w = csv.writer(out, delimiter='\t', lineterminator='\n')
    w.writerow(('id', 'call_start', 'argument_start', 'argument_end', 'list_end', 'formula'))
    w.writerows(independent_spans(rows))
    return out.getvalue()


def position_check(rows, source):
    pick = [dict(r, _address='D' + str(i)) for i, r in enumerate(rows, 1)
            if r['class'] in ('parse_position', 'review_witness') and r['calc'] != 'Err:509']
    wanted = {}
    for rid, call, a, b, end, formula in independent_spans(pick):
        # Functions that inspect or wrap errors are executed in these contexts.
        lex = re.compile(r'"(?:[^"]|"")*"|(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?|[A-Za-z_$][A-Za-z0-9_$]*|<>|<=|>=|[^\s]')
        if lex.findall(formula[1:])[call] in PREDICATES + ('IFERROR', 'IFNA'):
            wanted[(rid, call)] = end
    instrument = '''define _eval_factor_raw(st) as:
    local r2_start is st.i
    local r2_value is _r2_factor_body of st
    if st.self_col == 4 and r2_start < (len of st.toks):
        if st.toks[r2_start].t == "func":
            print of ("CURSOR\\t" + (str of st.self_row) + "\\t" + (str of r2_start) + "\\t" + (str of st.i))
    return r2_value

'''
    source = source.replace('define _eval_factor_raw(st) as:', 'define _r2_factor_body(st) as:', 1) + '\n' + instrument
    trace = []
    sheet_values(pick, source, trace)
    ids = {r['_address'][1:]: r['id'] for r in pick}
    actual = {(ids[n], int(start)): int(end) for n, start, end in trace}
    bad = [(rid, start, end, actual.get((rid, start), 'not returned'))
           for (rid, start), end in wanted.items() if actual.get((rid, start)) != end]
    print(f'positions: rows={len(pick)} expected_calls={len(wanted)} bad={len(bad)}')
    for item in bad[:8]:
        print('CURSOR FAIL:', *item)
    return len(bad)


def plant_checks(rows):
    source = (ROOT / 'sheet.eigs').read_text()
    def compare(name, pick, mutant):
        pick = [dict(r, _address='D' + str(int(r['id'][1:]))) for r in pick]
        got = sheet_values(pick, mutant)
        bad = [r for r, v in zip(pick, got) if canonical(r['calc']) != canonical(v)]
        lost = [r for r, v in zip(pick, got) if canonical(r['calc']) == canonical(r['sheet']) and canonical(r['calc']) != canonical(v)]
        print(f'{name}: required={len(pick)} differ={len(bad)} previously_matching_lost={len(lost)}')
        for r in (lost or bad)[:4]:
            print('RED:', r['id'], r['formula'], 'Calc=' + r['calc'])
        if not bad:
            raise SystemExit('SURVIVED: ' + name)
        return bad
    for name, rhs_kind in (('left_wins_two_references', 'cell'), ('reference_wins_mixed', 'lp')):
        begin = source.index('define _eval_expr(st) as:')
        end = source.index('# Concatenation level:', begin)
        body = source[begin:end]
        body = body.replace('    local v is _eval_term of st',
                            '    local r2_lhs_kind is (_peek of st).t\n    local v is _eval_term of st', 1)
        body = body.replace('        local raw_r is _eval_term of st',
                            '        local r2_rhs_kind is (_peek of st).t\n        local raw_r is _eval_term of st', 1)
        body = body.replace('        if right_err != "":\n            continue',
                            '        if right_err != "":\n            if left_err != "" and r2_lhs_kind == "cell" and r2_rhs_kind == "' + rhs_kind + '":\n                st.err is left_err\n            continue', 1)
        mutant = source[:begin] + body + source[end:]
        kind = 'reference:reference:' if rhs_kind == 'cell' else 'reference:inline:'
        pick = [r for r in rows if r['class'] == 'precedence_kind' and r['position'].startswith(kind) and r['position'].split(':')[-1] in ('+', '-')]
        compare(name, pick, mutant)
    anchor = '''            local a is _arg_ref_or_val of st
            if (_peek of st) != null and (_peek of st).t == "rp":
                st.i is st.i + 1'''
    assert source.count(anchor) == 1
    mutant = source.replace(anchor, anchor.rsplit('st.i is st.i + 1', 1)[0] + 'st.i is len of st.toks')
    compare('read_to_end_predicate', [r for r in rows if r['class'] in ('parse_position', 'review_witness')], mutant)
    print('unplanted ' , end=''); base_bad = position_check(rows, source)
    print('read_to_end ', end=''); mutant_bad = position_check(rows, mutant)
    assert mutant_bad > base_bad
    # Historical recovery catch. The positive control uses an independently
    # calculated argument end for each *single witness*, not a candidate parser.
    helper = '''
define _r2_caught(st) as:
    local r2_start is st.i
    try:
        return _eval_cmp of st
    catch r2_error:
        if (type of r2_error) != "dict" or r2_error.kind != "value":
            throw of r2_error
        RECOVERY
        st.err is "#NUM!"
        return 0
'''
    routed = source.replace('local v1 is _eval_cmp of st', 'local v1 is _r2_caught of st', 1)
    begin = routed.index('define _arg_ref_or_val(st) as:'); end = routed.index('define _eval_factor_raw', begin)
    routed = routed[:begin] + routed[begin:end].replace('local v is _eval_cmp of st', 'local v is _r2_caught of st') + routed[end:]
    begin = routed.index('define _skip_arg(st) as:'); end = routed.index('# ---- date', begin)
    armed = routed[:begin] + 'define _skip_arg(st) as:\n    throw of "R2_RECOVERY_SKIP"\n\n' + routed[end:]
    trips = 0
    for fn in ('IFERROR', 'IFNA', 'ISERROR', 'ISERR', 'ISNA', 'ISNUMBER', 'TYPE'):
        formula = wrapped(SOURCES['datedif'], fn)
        row = next(r for r in rows if r['formula'] == formula)
        # First argument starts after function and '(' (index 2). Use a
        # formula-text delimiter match to supply its expected end.
        span = next(s for s in independent_spans([dict(row, **{'class': 'parse_position'})]) if s[1] == 0 and s[2] == 2)
        control = routed + helper.replace('RECOVERY', 'st.i is ' + str(span[3]))
        if canonical(sheet_values([row], control)[0]) != canonical(row['calc']):
            raise SystemExit('BROKEN: no-skip positive control ' + fn)
        # IFNA does not catch the numeric error: its legitimate fallback skip
        # would trigger this tripwire too, so exclude it from armed controls.
        if fn == 'IFNA':
            continue
        control = armed + helper.replace('RECOVERY', 'st.i is ' + str(span[3]))
        if canonical(sheet_values([row], control)[0]) != canonical(row['calc']):
            raise SystemExit('BROKEN: armed no-skip control ' + fn)
        mutant = armed + helper.replace('RECOVERY', 'st.i is r2_start\n        _skip_arg of st')
        try:
            sheet_values([row], mutant)
        except RuntimeError as error:
            if 'R2_RECOVERY_SKIP' not in str(error):
                raise
            trips += 1
            print('rewind_skip RED:', row['id'], formula, 'R2_RECOVERY_SKIP')
        else:
            raise SystemExit('SURVIVED: rewind-skip ' + fn)
    print(f'rewind_skip: positive_controls=7 armed_controls=6 required_rows_lost={trips}')
    assert trips == 6
    # Restore control: source never changed; rerun the focused production rows.
    pick = [r for r in rows if r['class'] == 'review_witness']
    assert sheet_values(pick) == [r['sheet'] for r in pick]
    print('PASS: scratch plants red; restored production answers unchanged')


def integrity_checks(rows, doc):
    with tempfile.TemporaryDirectory(prefix='es112-integrity-') as temp:
        tmp = Path(temp)
        changed = [dict(r) for r in rows]
        row = next(r for r in changed if r['id'] == 'r00049')
        assert canonical(row['calc']) != canonical(row['sheet'])
        row['calc'] = '#N/A'
        assert canonical(row['calc']) != canonical(row['sheet'])
        assert summary(changed) == summary(rows)
        cases = (('calc-already-different', changed, doc.read_text(), 'raw Calc column SHA256'),
                 ('drop-row', rows[1:], doc.read_text(), 'TSV membership'),
                 ('wrong-doc-count', rows, doc.read_text().replace(summary(rows), summary(rows).replace('differ=1354', 'differ=1355')), 'recomputed summary'))
        for name, data, prose, expected in cases:
            path = tmp / (name + '.tsv')
            with path.open('w', newline='') as f:
                w = csv.DictWriter(f, FIELDS, delimiter='\t'); w.writeheader(); w.writerows(data)
            docpath = tmp / (name + '.md'); docpath.write_text(prose)
            run = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), '--tsv', str(path), '--doc', str(docpath)], capture_output=True, text=True, timeout=30)
            output = run.stdout + run.stderr
            if run.returncode != 1 or expected not in output:
                raise SystemExit(f'BROKEN: {name}: rc={run.returncode}\n{output}')
            print(f'{name}: rc={run.returncode} ' + output.strip())
    print('PASS: 3/3 integrity plants rejected before sheet replay')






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
    ap.add_argument('--token-export', action='store_true', help='measure Calc CSV versus xlsx cached errors')
    ap.add_argument('--accept', action='store_true', help='compare required rows with Calc instead of main')
    ap.add_argument('--plants', action='store_true', help='calibrate named evaluator faults in disposable modules')
    ap.add_argument('--positions', action='store_true', help='compare actual cursors with independent text indices')
    ap.add_argument('--integrity-selftest', action='store_true')
    args = ap.parse_args()
    if args.integrity_selftest:
        with args.tsv.open(newline='') as f:
            integrity_checks(list(csv.DictReader(f, delimiter='\t')), args.doc)
        return
    if args.plants or args.positions:
        with args.tsv.open(newline='') as f:
            saved = list(csv.DictReader(f, delimiter='\t'))
        if args.plants:
            plant_checks(saved)
        else:
            raise SystemExit(bool(position_check(saved, (ROOT / 'sheet.eigs').read_text())))
        return
    if args.token_export:
        with args.tsv.open(newline='') as f:
            saved = list(csv.DictReader(f, delimiter='\t'))
        codes = sorted({r['calc'] for r in saved if r['calc'].startswith('Err:')})
        pick = [next(r for r in saved if r['calc'] == code) for code in codes]
        pick += [{'formula': f} for f in ('=1/0', '=NA()', '=POWER(10,400)', '=1+1', '=SQRT(-1)', '=1+', '=A1:', '=IFERROR(,7)')]
        calc_values(pick, ROOT / 'tests/issue_112_error_exit_tokens.tsv')
        return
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
                writer = csv.DictWriter(f, FIELDS, delimiter='\t', lineterminator='\n')
                writer.writeheader(); writer.writerows(rows)
            print(summary(rows)); print('Sample TSV: ' + str(path)); return
        with args.tsv.open('w', newline='') as f:
            w = csv.DictWriter(f, FIELDS, delimiter='\t', lineterminator='\n'); w.writeheader(); w.writerows(rows)
        (ROOT / 'tests/issue_112_error_exit_spans.tsv').write_bytes(spans_text(rows).encode())
    else:
        with args.tsv.open(newline='') as f:
            saved = list(csv.DictReader(f, delimiter='\t'))
        if [{k: r[k] for k in FIELDS[:7]} for r in saved] != rows:
            raise SystemExit('FAIL: TSV membership/order/formulas differ from generator')
        if 'Calc column SHA256: ' + calc_digest(saved) not in args.doc.read_text():
            raise SystemExit('FAIL: raw Calc column SHA256 differs from doc pin')
        if (ROOT / 'tests/issue_112_error_exit_spans.tsv').read_bytes() != spans_text(saved).encode():
            raise SystemExit('FAIL: independent formula-text spans differ')
        if summary(saved) not in args.doc.read_text():
            raise SystemExit('FAIL: doc does not contain recomputed summary verbatim')
        actual = sheet_values(rows)
        if args.accept:
            bad = [(r, now) for r, now in zip(saved, actual) if required(r) and canonical(r['calc']) != canonical(now)]
            for r, now in bad[:12]:
                print(f'FAIL: {r["id"]} {r["formula"]}: Calc {r["calc"]!r}, sheet {now!r}')
            print(f'acceptance: required={sum(map(required, saved))} differ={len(bad)}')
            raise SystemExit(bool(bad))
        for row, now in zip(saved, actual):
            if row['sheet'] != now:
                raise SystemExit(f'FAIL: sheet drift at {row["id"]}: {row["sheet"]!r} -> {now!r}')
        rows = saved
    out = summary(rows)
    print(out)
    print('Calc column SHA256: ' + calc_digest(rows))
    if not args.record:
        doc = args.doc.read_text()
        if out not in doc:
            raise SystemExit('FAIL: doc does not contain recomputed summary verbatim')
        print('PASS: generated membership, current sheet answers, and doc counts agree')
    print('sheet SHA256: ' + hashlib.sha256((ROOT / 'sheet.eigs').read_bytes()).hexdigest())
    print('runtime SHA256: ' + hashlib.sha256(Path(shutil.which(EIGS) or EIGS).read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
