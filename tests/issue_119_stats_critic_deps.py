"""Permanent review5 dependency scenarios, driven through real edit/paste paths.

The original 91 and two additional populations (78 and 178 probes) run in
both insertion orders and through xlsx and UNO Calc entry.
Two UDF-shadow probes are app-only: Calc has no equivalent builtin override.
Legacy Calc differences are pinned to their pre-round-5 result; any main match
must remain a live Calc match. Record drift is diagnostic, never an oracle.
"""
import json, os, re, shutil, struct, subprocess, tempfile, time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from issue_119_financial_calc import ROOT
from calc_formula_text import EIGS
DATA = ROOT / 'tests/issue_119_stats_critic_deps.json'

def parts(addr):
    m = re.fullmatch(r'([A-Z]+)(\d+)', addr)
    col = 0
    for ch in m.group(1):
        col = col * 26 + ord(ch) - 64
    return col, int(m.group(2))

def probe_lines(tag, probes):
    out = []
    for a in probes:
        q = json.dumps(a)
        out += ['if (has_key of [s.err, %s]):' % q,
                '    print of (%s + s.err[%s])' % (json.dumps(tag + '|' + a + '|ERROR|'), q),
                'elif not (has_key of [s.vals, %s]):' % q,
                '    print of %s' % json.dumps(tag + '|' + a + '|EMPTY|'),
                'else:', '    local v is s.vals[%s]' % q,
                '    if (type of v) == "dict":', '        v is v.b',
                '    if (type of v) == "num":',
                '        print of (%s + (str of (f64_bits of v)))' % json.dumps(tag + '|' + a + '|BITS|'),
                '    else:', '        print of (%s + (str of v))' % json.dumps(tag + '|' + a + '|NONNUM|')]
    return out

def program(scen_list, reverse):
    L = ['import sheet', 'define fake_sumif(a, b, c) as:', '    return 7', '']
    for sc in scen_list:
        L.append('s is sheet.new_sheet of null')
        for n, d in sc['names'].items():
            L.append('sheet.define_name of [s, %s, %s]' % (json.dumps(n), json.dumps(d.replace('$', ''))))
        if sc['udf']:
            L.append('sheet.register_udf of [s, "SUMIF", fake_sumif]')
        items = list(sc['cells'].items())
        if reverse:
            items.reverse()
        for a, v in items:
            L.append('sheet.set_cell of [s, %s, %s]' % (json.dumps(a), json.dumps(v)))
        L.append('sheet.recalc of s')
        L += probe_lines(sc['name'] + '|0', sc['probes'])
        for k, step in enumerate(sc['edits'], 1):
            for act in step['actions']:
                if act[0] == 'commit':
                    c, r = parts(act[1])
                    L.append('sheet.critic_commit_cell of [s, %d, %d, %s]' % (c - 1, r - 1, json.dumps(act[2])))
                else:
                    c, r = parts(act[1]); tc, tr = parts(act[2])
                    L.append('clip is sheet.copy_block of [s, %d, %d, %d, %d]' % (c - 1, r - 1, c - 1, r - 1))
                    L.append('sheet.paste_block of [s, clip, %d, %d]' % (tc - 1, tr - 1))
            L += probe_lines('%s|%d' % (sc['name'], k), step['probes'])
    return '\n'.join(L) + '\n'

def decode(kind, payload):
    if kind == 'BITS':
        return dict(kind='number', bits=struct.pack('>q', int(payload)).hex(), value=struct.unpack('>d', struct.pack('>q', int(payload)))[0])
    if kind == 'ERROR':
        return dict(kind='error', token=payload)
    if kind == 'EMPTY':
        return dict(kind='empty')
    return dict(kind='nonnumeric', value=payload)

def app_values(source, scenarios, reverse):
    with tempfile.TemporaryDirectory(prefix='critic-deps-') as tmp:
        base = Path(tmp)
        mod = base / 'eigs_modules/sheet'; mod.mkdir(parents=True)
        (mod / 'sheet.eigs').write_text(source + '\n# critic scratch wrapper: exposes the UI commit path unchanged\ndefine critic_commit_cell(sheet, c, r, buf) as:\n    return _commit_cell of [sheet, c, r, buf]\n')
        for n in ('pdf.eigs', 'eigs.json'):
            shutil.copy(ROOT / n, mod / n)
        res = {}
        # one process per scenario so one crash cannot hide the others
        for sc in scenarios:
            app = base / 'app.eigs'; app.write_text(program([sc], reverse))
            p = subprocess.run([EIGS, str(app)], cwd=base, capture_output=True, text=True, timeout=300)
            if p.returncode != 0:
                res[sc['name']] = dict(crash=(p.stdout + p.stderr)[-1500:])
                continue
            for line in p.stdout.splitlines():
                name, step, cell, kind, payload = line.split('|', 4)
                res.setdefault(name, {})['%s:%s' % (step, cell)] = decode(kind, payload)
        return res


def reverse_xlsx(path):
    # openpyxl sorts cells on save. Reverse the actual input XML, rather
    # than just the dictionary used to build the workbook.
    target = path.with_suffix('.reversed.xlsx')
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(target, 'w') as dst:
        for entry in src.infolist():
            data = src.read(entry.filename)
            if entry.filename == 'xl/worksheets/sheet1.xml':
                root = ET.fromstring(data)
                rows = root.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheetData')
                assert rows is not None
                for row in rows:
                    row[:] = list(row)[::-1]
                rows[:] = list(rows)[::-1]
                data = ET.tostring(root)
            dst.writestr(entry, data)
    target.replace(path)


def calc_values(scenarios, uno_entry, reverse):
    import openpyxl, uno
    from openpyxl.workbook.defined_name import DefinedName
    from com.sun.star.beans import PropertyValue
    from com.sun.star.table import CellAddress, CellRangeAddress
    def prop(n, v):
        p = PropertyValue(); p.Name, p.Value = n, v; return p
    office = shutil.which('soffice')
    version = subprocess.check_output([office, '--version'], text=True).strip()
    assert version.startswith('LibreOffice 24.2.7.2 '), version
    out = {'_version': version}
    with tempfile.TemporaryDirectory(prefix='critic-calc-') as tmp:
        base = Path(tmp)
        pipe = 'criticdeps%d' % os.getpid()
        proc = subprocess.Popen([office, '--headless', '--invisible', '--norestore', '--nolockcheck',
                                 '-env:UserInstallation=' + (base / 'profile').as_uri(),
                                 '--accept=pipe,name=%s;urp;' % pipe],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env=dict(os.environ, LC_ALL='C.UTF-8'), start_new_session=True)
        desk = None
        try:
            local = uno.getComponentContext()
            resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
            ctx = None
            for _ in range(160):
                try:
                    ctx = resolver.resolve('uno:pipe,name=%s;urp;StarOffice.ComponentContext' % pipe); break
                except Exception:
                    time.sleep(0.25)
            assert ctx is not None
            desk = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
            def read(sh, a):
                cell = sh.getCellRangeByName(a)
                e = cell.getError()
                if e:
                    return dict(kind='error', code=e, formula=cell.getFormula())
                if cell.getType().value == 'EMPTY':
                    return dict(kind='empty')
                v = cell.getValue()
                return dict(kind='number', bits=struct.pack('>d', v).hex(), value=v, formula=cell.getFormula())
            for i, sc in enumerate(scenarios):
                if not sc['calc']:
                    continue
                wb = openpyxl.Workbook(); ws = wb.active
                for a, v in (list(sc['cells'].items())[::-1] if reverse else sc['cells'].items()):
                    if v.startswith('='):
                        ws[a] = v
                    else:
                        try: ws[a] = float(v)
                        except ValueError: ws[a] = v
                for n, d in sc['names'].items():
                    wb.defined_names[n] = DefinedName(n, attr_text="'%s'!%s" % (ws.title, d))
                wb.calculation.fullCalcOnLoad = True
                f = base / ('s%d.xlsx' % i); wb.save(f)
                if reverse and not uno_entry:
                    reverse_xlsx(f)
                if uno_entry:
                    doc = desk.loadComponentFromURL('private:factory/scalc', '_blank', 0, (prop('Hidden', True),))
                    sh = doc.Sheets.getByIndex(0)
                    for n, d in sc['names'].items():
                        doc.NamedRanges.addNewByName(n, d, sh.getCellRangeByName('A1').getCellAddress(), 0)
                    items = list(sc['cells'].items())
                    if reverse:
                        items.reverse()
                    for a, v in items:
                        cell = sh.getCellRangeByName(a)
                        if v.startswith('='):
                            cell.setFormula(v.replace(',', ';'))
                        else:
                            try: cell.setValue(float(v))
                            except ValueError: cell.setString(v)
                else:
                    doc = desk.loadComponentFromURL(f.as_uri(), '_blank', 0, (prop('Hidden', True),))
                    sh = doc.Sheets.getByIndex(0)
                doc.calculateAll()
                r = {'autocalc': doc.isAutomaticCalculationEnabled()}
                for a in sc['probes']:
                    r['0:' + a] = read(sh, a)
                for k, step in enumerate(sc['edits'], 1):
                    for act in step['actions']:
                        if act[0] == 'commit':
                            cell = sh.getCellRangeByName(act[1])
                            if act[2].startswith('='):
                                cell.setFormula(act[2])
                            else:
                                cell.setValue(float(act[2]))
                        else:
                            src = sh.getCellRangeByName(act[1]).getRangeAddress()
                            dst = sh.getCellRangeByName(act[2]).getCellAddress()
                            sh.copyRange(dst, src)
                    for a in step['probes']:
                        r['%d:%s' % (k, a)] = read(sh, a)          # autocalc, no explicit recalc
                    doc.calculateAll()
                    for a in step['probes']:
                        r['%d:%s:full' % (k, a)] = read(sh, a)
                out[sc['name']] = r
                doc.close(True)
        finally:
            if desk is not None:
                try: desk.terminate()
                except Exception: pass
            try: proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.terminate(); proc.wait(timeout=20)
    return out


def check_population(source, baseline, raw_equal, data, population):
    frozen = json.loads(data.read_text())
    scenarios = frozen['scenarios']
    declared = {'critic-deps': (61, 91, 14), 'soft-cycles': (30, 78, 0),
                'soft-catches': (42, 178, 0)}
    scenario_count, probe_count, full_count = declared[population]
    assert len(scenarios) == scenario_count
    probes = {(sc['name'], '%d:%s' % (step, cell))
              for sc in scenarios
              for step, cells in enumerate([sc['probes']] + [e['probes'] for e in sc['edits']])
              for cell in cells}
    assert len(probes) == probe_count
    assert set(frozen['modes']) == {'xlsx', 'xlsx-rev', 'uno', 'uno-rev'}
    no_calc = {(sc['name'], key) for sc in scenarios if not sc['calc']
               for name, key in probes if name == sc['name']}
    assert no_calc == ({('udf-sumif', '0:C1'), ('udf-sumif', '0:B2')}
                       if population == 'critic-deps' else set())

    def same(a, b):
        return a == b

    def calc_equal(c, a):
        if c['kind'] in ('number', 'error'):
            # The shared comparator takes raw values, without the critic's
            # diagnostic formula/value fields (522 is an exact raw pair).
            return raw_equal({k: v for k, v in c.items() if k in ('kind', 'bits', 'code')},
                             {k: v for k, v in a.items() if k in ('kind', 'bits', 'token')})
        return c['kind'] == a['kind']

    rows, bad = [], []
    for reverse in (False, True):
        got = app_values(source, scenarios, reverse)
        assert {(name, key) for name, res in got.items() for key in res} == probes, got
        suffix = '-rev' if reverse else ''
        if baseline is not None:
            main = app_values(baseline, scenarios, reverse)
            assert main == frozen['modes']['xlsx' + suffix]['main'], 'critic-deps main measurement changed'
        for uno_entry in (False, True):
            mode = ('uno' if uno_entry else 'xlsx') + suffix
            record = frozen['modes'][mode]
            live = calc_values(scenarios, uno_entry, reverse)
            differing = regress = triples = drift = full_checks = 0
            for name, key in sorted(probes):
                before = record['before'][name][key]
                main = record['main'][name][key]
                head = got[name][key]
                row = dict(population=population, mode=mode, scenario=name, probe=key, main=main,
                           before=before, candidate=head, calc=live.get(name, {}).get(key))
                if (name, key) in no_calc:
                    failed = not same(main, head)
                else:
                    c = live[name][key]
                    if c != record['calc'][name][key]:
                        drift += 1
                        print('CALC-DRIFT-DEPS ' + json.dumps(row, sort_keys=True))
                    he, me, be = (calc_equal(c, v) for v in (head, main, before))
                    differing += not he
                    regress += me and not he
                    # Preserve prior Calc matches and only change a legacy
                    # mismatch toward live Calc. The pre-round-5 residual is
                    # immutable; the candidate cannot write its own waiver.
                    failed = ((me or be) and not he) or (not he and not same(head, before))
                    if population != 'critic-deps' and (name, key) != ('explicit-hard-cycle', '0:C1'):
                        failed |= not he
                    if not he and not me and not same(head, main):
                        triples += 1
                        print('DEPS-ALL-DIFFER ' + json.dumps(row, sort_keys=True))
                    full = live[name].get(key + ':full')
                    if full is not None:
                        full_checks += 1
                        failed |= ((calc_equal(full, main) or calc_equal(full, before))
                                   and not calc_equal(full, head))
                rows.append(row)
                if failed:
                    bad.append(row)
                    print('DEPS-FAIL ' + json.dumps(row, sort_keys=True))
            assert full_checks == full_count, full_checks
            print('%s: mode=%s rows=%d calc=%d app-only=%d full-recalc=%d '
                  'head!=calc=%d regress-vs-main=%d all-differ=%d calc-drift=%d failed=%d' %
                  (population, mode, probe_count, probe_count - len(no_calc), len(no_calc),
                   full_checks, differing, regress, triples, drift,
                   sum(r['mode'] == mode for r in bad)))
    assert len(rows) == 4 * probe_count
    return rows, bad


def check(source, baseline, raw_equal):
    rows, bad = check_population(source, baseline, raw_equal, DATA, 'critic-deps')
    extra_rows, extra_bad = check_population(source, baseline, raw_equal,
        ROOT / 'tests/issue_119_stats_soft_cycles.json', 'soft-cycles')
    catch_rows, catch_bad = check_population(source, baseline, raw_equal,
        ROOT / 'tests/issue_119_stats_soft_catches.json', 'soft-catches')
    return rows + extra_rows + catch_rows, bad + extra_bad + catch_bad


if __name__ == '__main__':
    import argparse
    from issue_119_stats_calc import raw_equal
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'sheet.eigs')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--record', type=Path)
    args = parser.parse_args()
    rows, bad = check(args.source.read_text(), args.baseline.read_text() if args.baseline else None, raw_equal)
    if args.record:
        args.record.write_text(json.dumps(dict(rows=rows, failures=bad), indent=2) + '\n')
    raise SystemExit(bool(bad))
