"""Source-derived #119 criteria inputs; expected results come only from Calc.

queryevaluator.cxx d1b4743f:150-178,267-332,350-590,642-656,794-818
partitions cells into numeric, string, logical, error and physical-empty
routes. Keep the finer requested kinds as separate power-of-two positions.
No matcher or expected-subset computation belongs in this generator.
"""
from itertools import product

OPERATORS = ('', '=', '<>', '<', '>', '<=', '>=')
KINDS = (
    ('number', '1'), ('negative', '-1'), ('zero', '0'),
    ('text', '="apple"'), ('numeric-text', '="1"'),
    ('true', '=TRUE()'), ('false', '=FALSE()'),
    ('na', '=NA()'), ('div0', '=1/0'), ('value', '="bad"+1'),
    ('ref', '=INDEX(CB1:CB2,3)'), ('name', '=NO_SUCH_FUNCTION()'),
    ('num', '=1E308*1E308'), ('blank', None), ('formula-empty', '=""'),
    # Nonvacuous scanner targets, plus values above and below each target.
    ('thousand', '1000'), ('negative-thousand', '-1000'),
    ('million', '1000000'), ('fraction', '0.5'), ('negative-fraction', '-0.5'),
    ('false-text', '="FALSE"'),
)
OPERANDS = (
    ('number', '1'), ('zero', '0'), ('negative', '-1'), ('fraction', '0.5'),
    ('text', 'm'), ('text-equal', 'apple'),
    ('wildcard', 'T*'), ('numeric-wildcard', '1*'), ('all-wildcard', '*'),
    ('false-wildcard', 'F*'), ('zero-wildcard', '0*'),
    ('true', 'TRUE'), ('false', 'FALSE'),
    ('na', '#N/A'), ('div0', '#DIV/0!'), ('value', '#VALUE!'),
    ('ref', '#REF!'), ('name', '#NAME?'), ('num', '#NUM!'),
    ('empty', ''),
    ('trailing-minus', '1-'), ('trailing-spaced-minus', '1 -'),
    ('trailing-plus', '1+'), ('trailing-spaced-plus', '1 +'),
    ('trailing-exponent', '1e3-'), ('trailing-thousand', '1000-'),
    ('trailing-fraction', '.5-'), ('parenthesis', '(1)'),
    ('spaced-parenthesis', '( 1 )'), ('grouped-parenthesis', '(1,000)'),
    ('fraction-parenthesis', '(0.5)'),
    ('thousands', '1,000'), ('millions', '1,000,000'),
    ('thousands-decimal', '1,000.0'), ('negative-thousands', '-1,000'),
    ('grouped-trailing', '1,000-'),
    ('leading-space', ' 1'), ('trailing-space', '1 '),
    ('leading-plus', '+1'), ('leading-minus', '-1'),
    ('spaced-sign', '+ 1'), ('both-spaces-sign', ' +1 '),
)
# Scanner rejection neighbours prevent a strip-all-signs/separators fix.
# Equality probes these without claiming ICU ordering of punctuation.
NEIGHBOURS = (
    ('double-sign', '+1-'), ('negative-double-sign', '-1-'),
    ('open-parenthesis', '(1'), ('close-parenthesis', '1)'),
    ('signed-parenthesis', '-(1)'), ('logical-parenthesis', '(TRUE)'),
    ('logical-trailing', 'TRUE-'), ('short-group', '1,00'),
    ('long-group', '1,0000'), ('empty-group', '1,'),
)
FUNCTIONS = ('SUMIF', 'SUMIFS', 'AVERAGEIFS')


def check_inputs(doc, sheet):
    """One-sided input postcondition, before the two result arms fan out.

    These are assertions about fixture cells, not computed SUMIF answers.
    In particular category-equivalent Err:502 cannot stand in for #NUM!.
    """
    errors = dict(na=32767, div0=532, value=519, ref=524, name=525, num=503)
    strings = {'text': 'apple', 'numeric-text': '1', 'false-text': 'FALSE',
               'formula-empty': ''}
    numbers = dict(number=1, negative=-1, zero=0, true=1, false=0,
                   thousand=1000, **{'negative-thousand': -1000},
                   million=1000000, fraction=0.5, **{'negative-fraction': -0.5})
    for row, (kind, value) in enumerate(KINDS, 1):
        cell = sheet.getCellRangeByName(f'CA{row}')
        expected_type = 'EMPTY' if value is None else ('FORMULA' if value.startswith('=') else 'VALUE')
        assert cell.getType().value == expected_type, (kind, cell.getType())
        assert cell.getError() == errors.get(kind, 0), (kind, cell.getError())
        if kind in strings:
            assert cell.getString() == strings[kind], (kind, cell.getString())
        if kind in numbers:
            assert cell.getValue() == numbers[kind], (kind, cell.getValue())
        if kind in ('true', 'false'):
            assert cell.getString() == kind.upper(), (kind, cell.getString())
        assert sheet.getCellRangeByName(f'CB{row}').getValue() == 2 ** (row - 1)
        assert sheet.getCellRangeByName(f'CC{row}').getValue() == 1
    print(f'criteria-inputs: kinds={len(KINDS)} verified={len(KINDS)} powers-of-two={len(KINDS)}')


def population():
    cells, cases = {}, []
    for row, (_, value) in enumerate(KINDS, 1):
        if value is not None:
            cells[f'CA{row}'] = value
        cells[f'CB{row}'] = str(2 ** (row - 1))
        cells[f'CC{row}'] = '1'
    n = len(KINDS)
    keys, vals, gate = f'CA1:CA{n}', f'CB1:CB{n}', f'CC1:CC{n}'

    def add(fn, path, args):
        cases.append(dict(function=fn, path=path, formula=f'={fn}({args})',
                          cell=f'H{len(cases) + 1}'))

    covered = set()
    for op, (operand_kind, operand), fn in product(OPERATORS, OPERANDS, FUNCTIONS):
        criterion = '"' + op + operand + '"'
        path = f'fix2/matrix/{op or "none"}/{operand_kind}'
        args = f'{keys},{criterion},{vals}' if fn == 'SUMIF' else f'{vals},{gate},1,{keys},{criterion}'
        add(fn, path, args)
        covered.update((kind, op, operand_kind, fn) for kind, _ in KINDS)
    expected = set(product((k for k, _ in KINDS), OPERATORS,
                           (k for k, _ in OPERANDS), FUNCTIONS))
    assert covered == expected and len(cases) == 7 * 42 * 3
    assert len({k for k, _ in KINDS}) == len(KINDS) == 21
    assert len({k for k, _ in OPERANDS}) == len(OPERANDS) == 42
    for name, operand in NEIGHBOURS:
        for op in ('', '=', '<>'):
            for fn in FUNCTIONS:
                criterion = '"' + op + operand + '"'
                args = f'{keys},{criterion},{vals}' if fn == 'SUMIF' else f'{vals},{gate},1,{keys},{criterion}'
                add(fn, f'fix2/scanner-neighbour/{op or "none"}/{name}', args)
    # Scalar query has no original string; exercise that separate source path.
    for criterion in ('1', '0', '-1', 'TRUE()', 'FALSE()'):
        for fn in ('SUMIF', 'AVERAGEIF', 'SUMIFS', 'AVERAGEIFS'):
            args = f'{keys},{criterion},{vals}' if fn.endswith('IF') else f'{vals},{gate},1,{keys},{criterion}'
            add(fn, 'fix2/scalar-query', args)
    # First pair rejects a proper subset, in both source argument orders.
    for criterion in ('"<>T*"', '"<>1*"', '"<=#N/A"', '"1-"', '"1,000"'):
        for fn in ('SUMIFS', 'AVERAGEIFS'):
            add(fn, 'fix2/conjunction/second-pair', f'{vals},{vals},">4",{keys},{criterion}')
            add(fn, 'fix2/conjunction/first-pair', f'{vals},{keys},{criterion},{vals},">4"')
    # Each exact error name gets an isolated equality witness, independent of
    # the raw arm's coarser output-error category mapping.
    for row, (kind, _) in enumerate(KINDS, 1):
        if kind in ('na', 'div0', 'value', 'ref', 'name', 'num'):
            token = dict(OPERANDS)[kind]
            add('SUMIF', f'fix2/error-spelling/{kind}', f'CA{row},"{token}",CB{row}')
    # Critic pop5 preserved verbatim, with disjoint input coordinates.
    cells.update(CD1='=NA()', CD2='="apple"', CD3='=1/0', CD4='="pear"',
                 CE1='1', CE2='2', CE3='4', CE4='8')
    for criterion in ('"<m"', '">=a"', '"<=#N/A"', '">#"', '"<>m"', '"=#N/A"'):
        for fn in ('SUMIF', 'AVERAGEIF', 'SUMIFS', 'AVERAGEIFS'):
            args = f'CD1:CD4,{criterion},CE1:CE4' if fn.endswith('IF') else f'CE1:CE4,CD1:CD4,{criterion}'
            add(fn, 'fix2/critic-pop5', args)
    return cells, cases
