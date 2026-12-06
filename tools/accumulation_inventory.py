#!/usr/bin/env python3
"""Census every +/- token and compensated accumulation call in sheet.eigs.

The snapshot is a reviewed classification, not the source of the population.
Strings/comments and numeric exponent signs are lexed separately. Unsupported
string forms fail closed. --write preserves classifications only for identical
sites; new sites must be reviewed in the snapshot before --check can pass.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / 'tests/accumulation_inventory.json'
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|\#[^\n]*|0[xX][0-9a-fA-F]+|\b\d+(?:\.\d*)?(?:[Ee][+-]?\d+)?\b|[A-Za-z_]\w*|\+=|-=|==|[^\s]')
CALLS = {'_calc_approx_add', '_calc_approx_sub', '_calc_sum_step',
         '_calc_sum_add', '_calc_sum_merge', '_calc_sum_get',
         '_calc_sum_array', '_calc_sum_flush', '_calc_sum'}


def scan(source):
    owners, sites, aliases = [], [], []
    for number, line in enumerate(source.splitlines(), 1):
        tokens = list(TOKEN.finditer(line))
        code = [t for t in tokens if not t.group().startswith('#')]
        if not code:
            continue
        indent = len(line) - len(line.lstrip())
        while owners and indent <= owners[-1][0]:
            owners.pop()
        if code[0].group() == 'define':
            owners.append((indent, code[1].group()))
        function = '/'.join(o[1] for o in owners) or '<module>'
        values = [t.group() for t in code]
        # The current source uses ordinary one-line double-quoted strings.
        # Refuse extensions rather than silently lose arithmetic inside them.
        for i, value in enumerate(values):
            if value == "'" or value == '"' or (value == 'f' and i + 1 < len(values) and values[i + 1].startswith('"')):
                raise ValueError('unsupported string form at line %d' % number)
            # Every helper reference counts, including callable aliases and
            # parenthesized calls. Only the declaration's name is excluded.
            if value in ('+', '-', '+=', '-=') or (value in CALLS and not (values[0] == 'define' and i == 1)):
                sites.append(dict(function=function, line=number,
                                  column=code[i].start() + 1,
                                  operation=value, source=line.strip()))
            if values[i:i + 2] == ['fname', '=='] and i + 2 < len(values):
                aliases.append(dict(function=function, name=json.loads(values[i + 2])))
    # Pin all source bytes as well: an alternate dispatch spelling such as
    # "PAYMENT" == fname must not bypass the reviewed alias census.
    return dict(source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                aliases=aliases, sites=sites)


def identity(site):
    return tuple(site[k] for k in ('function', 'column', 'operation', 'source'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'sheet.eigs')
    parser.add_argument('--snapshot', type=Path, default=SNAPSHOT)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    actual = scan(args.source.read_text())
    reviewed = json.loads(args.snapshot.read_text()) if args.snapshot.exists() else {'sites': []}
    if args.write:
        dispositions = {identity(s): {k: s[k] for k in ('kind', 'entrypoints', 'reason')} for s in reviewed['sites']}
        for site in actual['sites']:
            site.update(dispositions.get(identity(site), dict(kind='UNCLASSIFIED', entrypoints=[], reason='')))
        args.snapshot.write_text(json.dumps(actual, indent=2) + '\n')
        return
    errors = []
    if actual['source_sha256'] != reviewed.get('source_sha256'):
        errors.append('unreviewed source drift (including alternate alias spellings)')
    if actual['aliases'] != reviewed['aliases']:
        errors.append('alias drift: review changed fname dispatch aliases')
    expected = [{k: s[k] for k in ('function', 'line', 'column', 'operation', 'source')} for s in reviewed['sites']]
    if actual['sites'] != expected:
        errors.append('unclassified site / census drift: review every changed +/- or accumulation site')
    for site in reviewed['sites']:
        if site['kind'] not in ('structural', 'value') or not site['reason'] or (site['kind'] == 'value' and not site['entrypoints']):
            errors.append('unclassified disposition at line %s' % site['line'])
    if len(actual['sites']) != len(reviewed['sites']) or not actual['sites']:
        errors.append('population must equal snapshot length and be positive')
    print('accumulation_inventory: examined=%d snapshot=%d aliases=%d functions=%d dispositions=%s' % (
        len(actual['sites']), len(reviewed['sites']), len(actual['aliases']),
        len({s['function'] for s in actual['sites']}), dict(Counter(s['kind'] for s in reviewed['sites']))))
    for error in errors:
        print('FAIL: ' + error)
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
