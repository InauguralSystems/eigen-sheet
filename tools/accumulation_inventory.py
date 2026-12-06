#!/usr/bin/env python3
"""Census arithmetic sites and conservative dispatch support in sheet.eigs.

The snapshot classifies a population derived from source tokens. `--write`
reuses each reviewed occurrence once; additional occurrences are UNCLASSIFIED.
Every logical source statement is retained as full token expressions and source
literals. Statements containing fname are labeled separately; all others are
conservative support, not proven callable aliases. This deliberately includes
unrelated source changes so initializers, helpers, callers and reflective calls
cannot hide source-derived dispatch inputs. Runtime values are not evaluated.
Ordinary single-line double-quoted strings are supported. F-strings, multiline
strings, other quote forms, and unbalanced delimiters are refused visibly.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / 'tests/accumulation_inventory.json'
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|\#[^\n]*|0[xX][0-9a-fA-F]+|(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?|[A-Za-z_]\w*|\+=|-=|==|!=|<=|>=|[^\s]')
CALLS = {'add', 'subtract', 'sum', '_calc_approx_add', '_calc_approx_sub',
         '_calc_sum_step', '_calc_sum_add', '_calc_sum_merge', '_calc_sum_get',
         '_calc_sum_array', '_calc_sum_flush', '_calc_sum'}
OPERATIONS = {'+', '-', '+=', '-='}
SITE_FIELDS = ('function', 'line', 'column', 'operation', 'source', 'occurrence')
DISPOSITION = ('kind', 'entrypoints', 'reason')


def statements(source):
    """Yield logical statements; delimiter continuations never change owners.

    No expression grammar is filtered here: every non-string/comment token is
    retained, so unfamiliar dispatch operators cannot silently hide fname uses.
    """
    pending, stack = [], []
    for number, line in enumerate(source.splitlines(), 1):
        tokens = [t for t in TOKEN.finditer(line) if not t.group().startswith('#')]
        values = [t.group() for t in tokens]
        for i, value in enumerate(values):
            if value in ("'", '"') or (value == 'f' and i + 1 < len(values) and values[i + 1].startswith('"')):
                raise ValueError('unsupported string form at line %d' % number)
            if value in ('(', '[', '{'):
                stack.append(value)
            elif value in (')', ']', '}'):
                if not stack or stack.pop() != {')': '(', ']': '[', '}': '{'}[value]:
                    raise ValueError('unbalanced delimiter at line %d' % number)
            pending.append((value, number, tokens[i].start() + 1, line))
        if pending and not stack:
            yield pending
            pending = []
    if pending or stack:
        raise ValueError('unterminated logical statement')


def scan(source):
    owners, records, sites, aliases = [], [], [], []
    occurrences = Counter()
    for statement in statements(source):
        values = [t[0] for t in statement]
        first_line = statement[0][3]
        indent = len(first_line) - len(first_line.lstrip())
        while owners and indent <= owners[-1][0]:
            owners.pop()
        if values[0] == 'define':
            owners.append((indent, values[1]))
        scope = tuple(o[1] for o in owners)
        function = '/'.join(scope) or '<module>'
        code_lines = {}
        for value, number, column, line in statement:
            code_lines[number] = line[:column - 1 + len(value)]
        records.append(dict(function=function, values=values,
                            expression='\n'.join(code_lines.values())))
        for i, (value, number, column, line) in enumerate(statement):
            # Count references as well as calls, excluding declarations and
            # property names (stats.sum is not a reference to builtin sum).
            reference = value in CALLS and not (values[0] == 'define' and i == 1) and not (i and values[i - 1] == '.')
            if value in OPERATIONS or reference:
                site = dict(function=function, line=number, column=column,
                            operation=value, source=line.strip())
                key = identity(site)
                site['occurrence'] = occurrences[key]
                occurrences[key] += 1
                sites.append(site)
    for record in records:
        values = record['values']
        names = [json.loads(v) for v in values if v.startswith('"')]
        direct = 'fname' in values
        # Dynamic uses have no statically knowable alias name. Supporting
        # initializers/helpers expose source literals and syntax, not proven aliases.
        for name in names or [None]:
            aliases.append(dict(function=record['function'], name=name,
                                kind='fname-statement' if direct else 'dispatch-support',
                                expression=record['expression']))
    return dict(source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                aliases=aliases, sites=sites)


def identity(site):
    return tuple(site[k] for k in ('function', 'column', 'operation', 'source'))


def regenerate(actual, reviewed):
    dispositions, occurrences = {}, Counter()
    for site in reviewed['sites']:
        key = identity(site)
        occurrence = occurrences[key]
        occurrences[key] += 1
        dispositions[key + (occurrence,)] = {k: site[k] for k in DISPOSITION}
    result = deepcopy(actual)
    for site in result['sites']:
        key = identity(site) + (site['occurrence'],)
        site.update(dispositions.get(key, dict(kind='UNCLASSIFIED', entrypoints=[], reason='')))
    return result


def check(actual, reviewed):
    errors = []
    # source_sha256 is provenance only. Census checks below pin the protected
    # populations directly, without a redundant whole-file drift rule.
    if actual['aliases'] != reviewed['aliases']:
        errors.append('alias drift: review changed dispatch statements or source dependencies')
    expected = [{k: s[k] for k in SITE_FIELDS} for s in reviewed['sites']]
    if actual['sites'] != expected:
        errors.append('unclassified site / census drift: review every changed arithmetic site')
    if not actual['sites']:
        errors.append('population must be positive')
    for site in reviewed['sites']:
        if site['kind'] not in ('structural', 'value'):
            errors.append('unclassified disposition at line %s' % site['line'])
        if not site['reason']:
            errors.append('missing disposition reason at line %s' % site['line'])
        if site['kind'] == 'value' and not site['entrypoints']:
            errors.append('missing value entrypoints at line %s' % site['line'])
    return errors


def selftest():
    """Live in-memory plants call the same scan/write/check paths as the CLI."""
    total, failures = 0, []

    def expect(name, condition):
        nonlocal total
        total += 1
        if not condition:
            failures.append(name)
            print('FAIL: selftest ' + name)

    source = 'define dispatch(fname, x) as:\n    if fname == "BASE":\n        return x + 1\n'
    actual = scan(source)
    expect('fixture-positive', bool(actual['sites']))
    if not actual['sites']:
        print('accumulation_inventory selftest: examined=1 passed=0 failed=1')
        return 1
    reviewed = regenerate(actual, {'sites': []})
    for site in reviewed['sites']:
        site.update(kind='value', entrypoints=['BASE'], reason='fixture value')
    expect('clean', not check(actual, reviewed))

    for kind, replacement in (
        ('kind', {'kind': 'UNCLASSIFIED'}), ('reason', {'reason': ''}),
        ('entrypoints', {'entrypoints': []}),
    ):
        plant = deepcopy(reviewed)
        plant['sites'][0].update(replacement)
        expect('disposition-' + kind, bool(check(actual, plant)))
    # A classified census mismatch isolates the census rule from disposition.
    plant = deepcopy(reviewed)
    plant['sites'][0]['operation'] = '-'
    expect('site-census', bool(check(actual, plant)))
    empty = scan('# no sites\n')
    expect('positive-population', bool(check(empty, regenerate(empty, {'sites': []}))))

    forms = [
        'fname == "EXTRA"', '"EXTRA" == fname', 'not (fname != "EXTRA")',
        '(index_of of [["EXTRA"], fname]) >= 0',
        '(index_of of [["EXTRA"], (fname)]) != -1',
        '(has_key of [{"EXTRA": 1}, fname])',
        '((fname)) <= ("EXTRA")', '("EXTRA") > (fname)',
    ]
    for form in forms:
        plant = scan(source.replace('fname == "BASE"', form))
        # Equate sites so *only* the independent alias census can fire.
        snapshot = deepcopy(reviewed)
        snapshot['sites'] = regenerate(plant, reviewed)['sites']
        for site in snapshot['sites']:
            site.update(kind='structural', entrypoints=[], reason='fixture')
        expect('alias-drift ' + form, bool(check(plant, snapshot)))
        expect('alias-name ' + form, 'EXTRA' in [a['name'] for a in plant['aliases']])
    for comparison in ('fname == "EXTRA"', '"EXTRA" == fname'):
        plant = scan(source.replace('    if fname', '    if ' + comparison + ':\n        fname is "BASE"\n    if fname'))
        expect('rename ' + comparison, 'EXTRA' in [a['name'] for a in plant['aliases']] and len(plant['aliases']) > len(actual['aliases']))
    dynamic = scan(source.replace('fname == "BASE"', '(custom of fname) == alias'))
    expect('dynamic-dispatch-retained', any('alias' in a['expression'] for a in dynamic['aliases']))

    supports = {
        'local-initializer': 'define dispatch(fname) as:\n    local names is ["BASE"]\n    if (index_of of [names, fname]) >= 0:\n        return 1 + 1\n',
        'caller-argument': 'define dispatch(fname, names) as:\n    if (index_of of [names, fname]) >= 0:\n        return 1 + 1\ndefine caller() as:\n    local names is ["BASE"]\n    return dispatch of ["PAY", names]\n',
        'helper-return': 'define names() as:\n    return ["BASE"]\ndefine dispatch(fname) as:\n    if (index_of of [names of null, fname]) >= 0:\n        return 1 + 1\n',
        'reflective-helper-body': 'define helper() as:\n    return "BASE"\ndefine dispatch(fname) as:\n    local code is "helper of null"\n    local name is eval of code\n    if fname == name:\n        return 1 + 1\n',
        'reflective-helper-name': 'define BASE() as:\n    return "A"\ndefine PAYMENT() as:\n    return "B"\ndefine dispatch(fname) as:\n    local which is "BASE"\n    local code is which + " of null"\n    local name is eval of code\n    if fname == name:\n        return 1 + 1\n',
        'global-constant': 'NAMES is ["BASE"]\ndefine dispatch(fname) as:\n    if (index_of of [NAMES, fname]) >= 0:\n        return 1 + 1\n',
        'soft-keyword-global': 'local how is ["BASE"]\ndefine dispatch(fname) as:\n    if (index_of of [how, fname]) >= 0:\n        return 1 + 1\n',
        'recursive-helper': 'define names() as:\n    return other of null\ndefine other() as:\n    return ["BASE"]\ndefine dispatch(fname) as:\n    if (index_of of [names of null, fname]) >= 0:\n        return 1 + 1\n',
        'outer-scope': 'define outer() as:\n    local names is ["BASE"]\n    define dispatch(fname) as:\n        if (index_of of [names, fname]) >= 0:\n            return 1 + 1\n',
        'mutation-call': 'define dispatch(fname) as:\n    local names is []\n    append of [names, "BASE"]\n    if (index_of of [names, fname]) >= 0:\n        return 1 + 1\n',
        'control-producer': 'FLAG is "BASE"\ndefine dispatch(fname) as:\n    local names is []\n    if FLAG == "ON":\n        append of [names, "PAYMENT"]\n    if (index_of of [names, fname]) >= 0:\n        return 1 + 1\n',
        'module-control-producer': 'FLAG is "BASE"\nif FLAG == "ON":\n    NAMES is ["PAYMENT"]\ndefine dispatch(fname) as:\n    if (index_of of [NAMES, fname]) >= 0:\n        return 1 + 1\n',
    }
    for name, text in supports.items():
        before = scan(text)
        after = scan(text.replace('"BASE"', '"PAYMENT"'))
        names = [a['name'] for a in after['aliases']]
        expect('support-name ' + name, 'PAYMENT' in names)
        expect('support-change ' + name, before['aliases'] != after['aliases'])
        # Same arithmetic sites; only the source dependency census can red.
        snapshot = regenerate(before, {'sites': []})
        for site in snapshot['sites']:
            site.update(kind='structural', entrypoints=[], reason='fixture')
        expect('support-check ' + name, bool(check(after, snapshot)))
    layout_source = 'define dispatch(fname) as:\n    if fname == "BASE":\n        local chosen is "BASE"\n    return 1 + 1\n'
    layout_before = scan(layout_source)
    layout_after = scan(layout_source.replace('        local chosen', '    local chosen'))
    layout_snapshot = regenerate(layout_before, {'sites': []})
    for site in layout_snapshot['sites']:
        site.update(kind='structural', entrypoints=[], reason='fixture')
    expect('significant-source-layout', bool(check(layout_after, layout_snapshot)))
    bounded = scan('define unrelated() as:\n    return "IGNORED"\n' + source)
    expect('unrelated-source-retained', any(a['name'] == 'IGNORED' and a['kind'] == 'dispatch-support' for a in bounded['aliases']))
    # No fname, string literal, or arithmetic on the changed statement. Only
    # retaining identifier-only support can detect this data-source change.
    support = 'define dispatch(fname, nums, vals) as:\n    local chosen is nums\n    return 1 + 1\n'
    before = scan(support)
    after = scan(support.replace('chosen is nums', 'chosen is vals'))
    snapshot = regenerate(before, {'sites': []})
    for site in snapshot['sites']:
        site.update(kind='structural', entrypoints=[], reason='fixture')
    expect('identifier-only-support', bool(check(after, snapshot)))
    expect('fname-label', any(a['kind'] == 'fname-statement' for a in actual['aliases']))

    forms = ['x + 1', '-x', '(x - 1)', 'pow of [1 + x, 2]', '[-1, 2]',
             '[x,\n1 - x]', '(x\n        - 1)', '"#" + "x"',
             '"a\\\\" + "b"', 'x + 1 # "quoted', '2e-1-x',
             'add of [x, 1]', 'subtract of [x, 1]', 'sum of xs', '_calc_sum_add']
    for form in forms:
        plant = scan(source + '    local y is ' + form + '\n')
        regenerated = regenerate(plant, reviewed)
        expect('site-added ' + form, len(plant['sites']) > len(actual['sites']))
        expect('unclassified ' + form, any(s['kind'] == 'UNCLASSIFIED' for s in regenerated['sites']) and bool(check(plant, regenerated)))
    for operation in ('+=', '-='):
        plant = scan(source + '    x ' + operation + ' 1\n')
        expect('compound ' + operation, len(plant['sites']) == len(actual['sites']) + 1 and bool(check(plant, regenerate(plant, reviewed))))
    for name in ('add subtract sum _calc_approx_add _calc_approx_sub _calc_sum_step '
                 '_calc_sum_add _calc_sum_merge _calc_sum_get _calc_sum_array '
                 '_calc_sum_flush _calc_sum').split():
        plant = scan(source + '    local h is ' + name + '\n')
        expect('reference ' + name, len(plant['sites']) == len(actual['sites']) + 1)
    for form in ['"a + b - c"', '"a\\" + b"', '2e-1', '.2e-1', 'stats.sum', '1 # + -']:
        expect('non-site ' + form, len(scan(source + '    local y is ' + form + '\n')['sites']) == len(actual['sites']))
    expect('builtin-declaration', not scan('define sum(xs) as:\n    return xs\n')['sites'])
    duplicate = scan(source + '        return x + 1\n')
    expect('duplicate-occurrence', sum(s['kind'] == 'UNCLASSIFIED' for s in regenerate(duplicate, reviewed)['sites']) == 1)
    continued = scan(source + '    local y is [x,\n1 - x]\n')
    expect('continued-owner', continued['sites'][-1]['function'] == 'dispatch')
    for form in ['f"{x + 1}"', "'x + 1'", '"unterminated', '(x + 1', 'x]', '"bad\\q"']:
        try:
            scan(source + '    local y is ' + form + '\n')
        except ValueError:
            refused = True
        else:
            refused = False
        expect('refuse ' + form, refused)
    print('accumulation_inventory selftest: examined=%d passed=%d failed=%d' % (total, total - len(failures), len(failures)))
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'sheet.eigs')
    parser.add_argument('--snapshot', type=Path, default=SNAPSHOT)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    try:
        actual = scan(args.source.read_text())
        reviewed = json.loads(args.snapshot.read_text()) if args.snapshot.exists() else {'sites': []}
        if args.write:
            args.snapshot.write_text(json.dumps(regenerate(actual, reviewed), indent=2) + '\n')
            return 0
        errors = check(actual, reviewed)
    except (ValueError, KeyError, OSError) as error:
        print('FAIL: ' + str(error))
        return 1
    print('accumulation_inventory: examined=%d snapshot=%d aliases=%d functions=%d dispositions=%s' % (
        len(actual['sites']), len(reviewed['sites']), len(actual['aliases']),
        len({s['function'] for s in actual['sites']}), dict(Counter(s['kind'] for s in reviewed['sites']))))
    for error in errors:
        print('FAIL: ' + error)
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
