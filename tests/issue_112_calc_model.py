#!/usr/bin/env python3
"""Bounded Calc interpreter model, NOT an eigen-sheet implementation.

Trees are JSON arrays. evaluate(tree, fixture) returns a raw Calc display.
Source citations use upstream line numbers at d1b4743f; see vendor/SOURCE.
No measured answers or sheet code are consulted by the evaluator/generator.
The CLI delegates recording/replay to issue_112_generated.py.
"""
from dataclasses import dataclass
import json
import math
import random

OPS = ('+', '-', '*', '/', '^', '&', '=', '<>', '<', '<=', '>', '>=')
INSPECT = ('ISERROR', 'ISERR', 'ISNA', 'ISNUMBER', 'ISTEXT', 'TYPE')
WRAP = ('IFERROR', 'IFNA')
AGG = ('SUM', 'MIN', 'MAX', 'AVERAGE')
ERRFUNCS = INSPECT + WRAP


@dataclass(frozen=True)
class Error:
    code: str


@dataclass(frozen=True)
class Ref:
    first: str
    last: str


class Halt(Exception):
    pass


class Logical(float):
    """A number carrying Calc's logical display format (including -TRUE)."""


def children(t):
    if t[0] == 'bin':
        return t[2:]
    if t[0] in ('neg', 'paren', 'bad'):
        return [t[-1]]
    if t[0] == 'call':
        return t[2]
    if t[0] == 'chain':
        return t[2]
    return []


def walk(t):
    yield t
    for c in children(t):
        yield from walk(c)


def render(t):
    kind = t[0]
    if kind == 'lit':
        return json.dumps(t[1]) if isinstance(t[1], str) else str(t[1])
    if kind == 'ref':
        return t[1]
    if kind == 'range':
        return t[1] + ':' + t[2]
    if kind == 'neg':
        return '-(' + render(t[1]) + ')'
    if kind == 'paren':
        return '(' + render(t[1]) + ')'
    if kind == 'bin':
        return '(' + render(t[2]) + t[1] + render(t[3]) + ')'
    if kind == 'chain':
        return '(' + t[1].join(render(c) for c in t[2]) + ')'
    if kind == 'call':
        return t[1] + '(' + ','.join(render(c) for c in t[2]) + ')'
    if kind == 'bad':
        return {'adjacency': '(' + render(t[2]) + ')"x"',
                'missing_operand': '(' + render(t[2]) + '+)',
                'dangling_range': 'SUM(A1:)',
                'unclosed': 'SUM(' + render(t[2]),
                'empty_inspector': 'ISERROR()',
                'empty_wrapper': 'IFERROR(,7)'}[t[1]]
    raise ValueError(t)


def addresses(ref):
    # Generator uses rectangular A:E fixture references (no sheet names).
    a, b = ref.first, ref.last
    for col in range(ord(a[0]), ord(b[0]) + 1):
        for row in range(int(a[1:]), int(b[1:]) + 1):
            yield chr(col) + str(row)


def display(x):
    if isinstance(x, Error):
        return x.code
    if isinstance(x, (bool, Logical)):
        return 'TRUE' if x else 'FALSE'
    if isinstance(x, str):
        return x
    return format(float(x) or 0, '.15g').replace('e+', 'E+').replace('e-', 'E-')


class Machine:
    def __init__(self, tree, fixture, plant=None, position='D1000'):
        self.fixture = fixture
        self.position = position
        self.error = None
        self.remaining = sum(t[0] == 'call' and t[1] in ERRFUNCS for t in walk(tree))
        self.plant = plant

    def set_error(self, code):
        # interpre.hxx:1016 SetError: sticky. PopError differs (interpr4:760-780).
        if self.error is None:
            self.error = code

    def finish(self, value, fn=None):
        # interpr4:3964-3994,4026-4035,4618-4647. An error token permits
        # continuation to a later error function; this is NOT globally sticky.
        if fn in ERRFUNCS:
            self.remaining -= 1
        if self.error:
            value = Error(self.error)
            if self.remaining <= 0:
                raise Halt(self.error)
            self.error = None
        return value

    def cell(self, addr):
        raw = self.fixture.get(addr, '0')
        if isinstance(raw, list):
            return result(raw, self.fixture, position=addr)
        if raw.startswith('#') or raw.startswith('Err:'):
            return Error(raw)
        try:
            return float(raw)
        except ValueError:
            return raw

    def scalar(self, x):
        if isinstance(x, Ref):
            # interpr4:179-189 restores prior global after reading a cell.
            if x.first != x.last:
                # interpr4:2018-2061 delegates scalar intersection to compiler.
                row = int(self.position[1:]); col = self.position[0]
                if x.first[0] <= col <= x.last[0] and x.first[1:] == x.last[1:]:
                    x = Ref(col + x.first[1:], col + x.first[1:])
                elif not x.first[0] <= col <= x.last[0] and x.first[0] == x.last[0] and int(x.first[1:]) <= row <= int(x.last[1:]):
                    x = Ref(x.first[0] + str(row), x.first[0] + str(row))
                else:
                    self.set_error('#VALUE!'); return 0
            value = self.cell(x.first)
            if isinstance(value, Error):
                self.set_error(value.code)
                return 0
            return value
        if isinstance(x, Error):
            self.error = x.code  # PopError assigns, it does NOT call SetError.
            return 0
        return x

    def number(self, x):
        # interpr4:2100-2186 GetDouble / 164-178 ConvertStringToValue.
        x = self.scalar(x)
        try:
            return float(x)
        except (TypeError, ValueError):
            self.set_error('#VALUE!')
            return 0.0

    def binary(self, op, left, right):
        # interpr5:1217-1675; ScCompare interpr1:886-978: RHS popped first.
        if self.plant in ('left_wins', 'right_wins'):
            before = self.error
            self.error = None
            self.scalar(left); le = self.error
            self.error = None
            self.scalar(right); re = self.error
            self.error = before
            if le or re:
                self.error = (le or re) if self.plant == 'left_wins' else (re or le)
                return self.finish(0)
        if op in ('+', '-', '*', '/', '^'):
            b = self.number(right); a = self.number(left)
        else:
            b = self.scalar(right); a = self.scalar(left)
        value = 0
        try:
            if op == '+': value = a + b
            elif op == '-': value = a - b
            elif op == '*': value = a * b
            elif op == '/':
                if b == 0: self.set_error('#DIV/0!')
                else: value = a / b
            elif op == '^':
                if a == 0 and b < 0: self.set_error('#NUM!')
                else:
                    # math.cxx:30-66: recognize reciprocals of odd integers.
                    reciprocal = 1 / b + (-.5 if b < 0 else .5) if a < 0 and b else 0
                    odd = int(reciprocal) if -2**63 <= reciprocal < 2**63 else 0
                    if odd % 2 and math.isclose(1 / odd, b, rel_tol=1e-15):
                        value = -math.pow(-a, b)
                    else: value = math.pow(a, b)
                    if value == 0 and a != 0: self.set_error('#NUM!')
            elif op == '&': value = display(float(a) if isinstance(a, Logical) else a) + display(float(b) if isinstance(b, Logical) else b)
            else:
                # interpr1 Compare: numeric < text, strings case insensitive.
                aa = (1, a.upper()) if isinstance(a, str) else (0, float(a))
                bb = (1, b.upper()) if isinstance(b, str) else (0, float(b))
                value = Logical({'=': aa == bb, '<>': aa != bb, '<': aa < bb,
                         '<=': aa <= bb, '>': aa > bb, '>=': aa >= bb}[op])
            if isinstance(value, float) and not math.isfinite(value):
                self.set_error('#NUM!')
        except OverflowError:
            self.set_error('#NUM!')
        except ValueError:
            self.set_error('#NUM!')  # sc::power: math.cxx:30-80 domain/pole/range
        return self.finish(value)

    def aggregate(self, fn, values):
        # interpr6:460-924 IterateParameters; interpr1:3686-3999 MIN/MAX.
        nums = []
        for i, x in enumerate(reversed(values)):
            if isinstance(x, Ref):
                for addr in addresses(x):
                    v = self.cell(addr)
                    if isinstance(v, Error):
                        self.set_error(v.code)
                        # SUM's fast range action returns at its first error.
                        if fn == 'SUM' and x.first != x.last: return 0
                    elif not isinstance(v, str): nums.append(float(v))
            elif isinstance(x, Error):
                self.error = x.code
            elif isinstance(x, str):
                self.set_error('#VALUE!' if fn in ('SUM', 'AVERAGE') else 'Err:504')
                if fn in ('SUM', 'AVERAGE'):
                    for earlier in values[:len(values)-i-1][::-1]:
                        if isinstance(earlier, Error): self.error = earlier.code
                    break
            else:
                nums.append(float(x))
        if fn == 'SUM': return sum(nums)
        if fn == 'MIN': return min(nums, default=0)
        if fn == 'MAX': return max(nums, default=0)
        if not nums:
            self.set_error('#DIV/0!'); return 0
        return sum(nums) / len(nums)

    def eval(self, t):
        kind = t[0]
        if kind == 'lit': return t[1]
        if kind == 'ref': return Ref(t[1], t[1])
        if kind == 'range': return Ref(t[1], t[2])
        if kind == 'paren': return self.eval(t[1])
        if kind == 'neg':
            raw = self.eval(t[1]); v = self.number(raw)
            return self.finish(Logical(-v) if isinstance(raw, Logical) else -v)  # interpr1:1568-1618
        if kind == 'bin':
            left = self.eval(t[2]); right = self.eval(t[3])
            return self.binary(t[1], left, right)
        if kind == 'chain':
            v = self.eval(t[2][0])
            for child in t[2][1:]:
                v = self.binary(t[1], v, self.eval(child))
            return v
        assert kind == 'call', t
        fn, args = t[1:]
        if fn in WRAP:
            v = self.eval(args[0])
            # interpr1:250-434: inspect, reset, conditionally jump fallback.
            old_error = self.error
            self.scalar(v)
            err = self.error; self.error = None
            self.remaining -= 1
            if err and (fn == 'IFERROR' or err == '#N/A'):
                return self.eval(args[1])
            self.error = old_error
            return self.finish(v)
        if fn in INSPECT:
            raw = self.eval(args[0]); v = self.scalar(raw); err = self.error
            self.error = None
            if fn == 'TYPE':
                out = 16 if err else 8 if isinstance(raw, Ref) and isinstance(self.fixture.get(raw.first), list) else 2 if isinstance(v, str) else 1
            elif fn == 'ISERROR': out = bool(err)
            elif fn == 'ISERR': out = bool(err and err != '#N/A')
            elif fn == 'ISNA': out = err == '#N/A'
            elif fn == 'ISTEXT': out = not err and isinstance(v, str)
            else: out = not err and isinstance(v, (int, float))
            if fn != 'TYPE': out = Logical(out)
            return self.finish(out, fn)  # interpr1:2153-2253,2654-3079
        if fn in ('IF', 'CHOOSE'):
            selector = self.number(self.eval(args[0]))
            if self.error: return self.finish(0)
            idx = (1 if selector else 2) if fn == 'IF' else int(selector)
            if idx < 1 or idx >= len(args):
                self.set_error('Err:502'); return self.finish(0)
            return self.eval(args[idx])  # interpr1:200-230,500-519: jump, preserve ref
        values = []
        for child in args:
            v = self.eval(child); values.append(v)
            if self.plant == 'args_stop' and isinstance(v, Error):
                self.error = v.code; return self.finish(0)
        if self.plant == 'args_last' and fn in AGG:
            errors = [v.code for v in values if isinstance(v, Error)]
            if errors:
                self.error = errors[-1]; return self.finish(0)
        out = 0
        if fn in AGG:
            out = self.aggregate(fn, values)
        elif fn == 'NA': self.set_error('#N/A')
        elif fn == 'SQRT':
            x = self.number(values[0])
            if x < 0: self.set_error('Err:502')
            else: out = math.sqrt(x)
        elif fn == 'POWER':
            return self.binary('^', *values)
        elif fn in ('YEAR', 'DATEDIF', 'EDATE'):
            # Generator restricts these to the raising boundary calls below.
            # interpr2:123-129,765-800; interpr4:2238-2253 (GetFloor32).
            # EDATE: analysis.cxx:394-400; interpr4:2770-2848 (addin GetInt32).
            if t not in RAISERS: raise ValueError('date call outside raising-input subset')
            for x in reversed(values): self.scalar(x)
            self.set_error('Err:502')
        elif fn == 'INDEX':
            # interpr1:8774-9017: pop area/column/row before reference.
            col = int(self.number(values[2])) if len(values) > 2 else 1
            # GetInt16 validates during its pop, before GetInt32 reads row.
            if col > 32767 or col < -32768: self.set_error('Err:502')
            row = int(self.number(values[1]))
            if row > 2147483647 or row < -2147483648:
                self.set_error('Err:502')
            if self.error: return self.finish(0)
            if col < 0 or row < 0:
                self.set_error('Err:502'); return self.finish(0)
            ref = values[0]
            if isinstance(ref, Ref):
                addr = chr(ord(ref.first[0]) + col - 1) + str(int(ref.first[1:]) + row - 1)
                if abs(row) > 2147483647 or abs(col) > 2147483647 or row < 0 or col < 0:
                    self.set_error('Err:502')
                elif row > int(ref.last[1:]) - int(ref.first[1:]) + 1 or col > ord(ref.last[0]) - ord(ref.first[0]) + 1:
                    self.set_error('#REF!')
                elif row == 0 or col == 0:
                    first = ref.first if row == 0 else ref.first[0] + str(int(ref.first[1:]) + row - 1)
                    last = ref.last if col == 0 else chr(ord(ref.first[0]) + col - 1) + ref.last[1:]
                    if row and col == 0: last = ref.last[0] + first[1:]
                    if col and row == 0: first = last[0] + ref.first[1:]
                    out = Ref(first, last)
                elif addr not in set(addresses(ref)):
                    self.set_error('#REF!')
                else: out = Ref(addr, addr)
            else:
                self.scalar(ref); self.set_error('#REF!')
        elif fn == 'VLOOKUP':
            # interpr1:7406-7510,7661-7728 (ScVLookup / ScLookup):
            # table type is tested without PopError; lookup error token is
            # IllegalParameter under error-function continuation.
            sorted_arg = self.number(values[3]) if len(values) > 3 else 1
            col = int(self.number(values[2])); ref = values[1]
            if not isinstance(ref, Ref): self.set_error('Err:504')
            elif col < 1 or col > ord(ref.last[0]) - ord(ref.first[0]) + 1: self.set_error('Err:502')
            elif not self.error:
                if isinstance(values[0], Error): self.set_error('Err:504')
                else:
                    lookup = self.scalar(values[0]); found = None
                    for row in range(int(ref.first[1:]), int(ref.last[1:]) + 1):
                        key = self.cell(ref.first[0] + str(row))
                        if isinstance(key, Error): continue
                        if key == lookup or (sorted_arg and type(key) == type(lookup) and key <= lookup): found = row
                    if found is None: self.set_error('#N/A')
                    else: out = self.scalar(Ref(chr(ord(ref.first[0]) + col - 1) + str(found), chr(ord(ref.first[0]) + col - 1) + str(found)))
        elif fn == 'COUNTIF':
            criterion = self.scalar(values[1]); ref = values[0]
            if not isinstance(ref, Ref): self.scalar(ref); self.set_error('Err:504')
            elif not self.error:
                try: criterion = float(criterion)
                except (ValueError, TypeError): pass
                out = sum(self.cell(a) == criterion for a in addresses(ref))
        elif fn == 'SUMPRODUCT':
            # interpr5:1676-1735: matrices read RHS first; first error element.
            arrays = []
            for v in reversed(values):
                if isinstance(v, Ref):
                    if v.first == v.last:
                        arr = [self.scalar(v)]
                    else:
                        if self.error: return self.finish(0)
                        arr = [self.cell(a) for a in addresses(v)]
                else:
                    if isinstance(v, Error): self.error = v.code
                    arr = [Error(self.error) if self.error else v]
                    self.error = None
                arrays.append(arr)
                if len(arrays) > 1 and len(arrays[0]) != len(arr):
                    self.set_error('#VALUE!'); return self.finish(0)
            if not self.error:
                for items in zip(*arrays):
                    err = next((x for x in items if isinstance(x, Error)), None)
                    if err: self.set_error(err.code); break
                    out += math.prod(0 if isinstance(x, str) else x for x in items)
        else: raise ValueError('unmodelled function ' + fn)
        return self.finish(out, fn)


def result(tree, fixture, plant=None, position='D1000'):
    # Compilation precedes interpretation, including untaken branches. This
    # syntax algebra models the single diagnostic subset, not Calc's compiler.
    # FormulaCompiler:2745-2756 adjacency,2021-2028 missing operand,
    # 1628-1632 parentheses; interpre.hxx:1056-1096 empty inspector;
    # interpr1:250-260 missing first wrapper argument. Loader repairs / multiple
    # simultaneous diagnostics are explicitly excluded by the harness.
    bad = next((t for t in walk(tree) if t[0] == 'bad'), None)
    if bad:
        return Error({'adjacency': 'Err:509', 'missing_operand': 'Err:511',
                      'dangling_range': 'Err:511', 'unclosed': 'Err:508',
                      'empty_inspector': 'Err:511', 'empty_wrapper': 'Err:518'}[bad[1]])
    m = Machine(tree, fixture, plant, position)
    try:
        value = m.eval(tree)
        if isinstance(value, Ref): value = m.scalar(value)
        return Error(m.error) if m.error else value
    except Halt as e:
        return Error(str(e))


def evaluate(tree, fixture=None, plant=None, position='D1000'):
    return display(result(tree, FIXTURE if fixture is None else fixture, plant, position))


def lit(x): return ['lit', x]
def ref(a): return ['ref', a]
def call(fn, *args): return ['call', fn, list(args)]
def binop(op, a, b): return ['bin', op, a, b]
DIV0 = binop('/', lit(1), lit(0))
NA = call('NA')
RAISERS = (call('YEAR', ['neg', lit(9.223372036854775808E18)]),
           call('DATEDIF', ['neg', lit(9E18)], lit(9E18), lit('d')),
           call('EDATE', lit(1), lit(9E18)),
           call('INDEX', ['range', 'A1', 'A3'], ['neg', lit(9.223372036854775808E18)]))
FIXTURE = {'A1': '1', 'A2': '2', 'A3': '3', 'B1': '10', 'B2': '20', 'B3': '30',
           'C1': DIV0, 'C2': NA, 'C3': binop('+', lit('a'), lit(1)),
           'C4': call('POWER', lit(10), lit(400)), 'C5': call('SQRT', ['neg', lit(1)]),
           'E1': '#DIV/0!', 'E2': '#N/A', 'E3': '#VALUE!', 'E4': '#NUM!', 'E5': '#NUM!'}


def generate(seed, size=2048, depth=4):
    """Seeded grammar, recursion budget 4 / at most 160 AST nodes (default).

    Selects from syntax productions, not a table of expression shapes.
    The first 384 draws cycle the root production for finite operator/function
    coverage; descendants and subsequent roots are independently random.
    """
    assert 0 <= depth <= 4 and size > 0
    rng = random.Random(seed)
    leaves = [lit(x) for x in (0, 1, 2, 3, 7, 'a', '2')] + [DIV0, NA,
        call('SQRT', ['neg', lit(1)]), call('POWER', lit(10), lit(400))]
    leaves += [ref(c + str(i)) for c in 'ACE' for i in range(1, 6) if c != 'A' or i < 4]
    productions = list(OPS) + ['neg', 'paren', 'chain', 'IF', 'INDEX', 'CHOOSE'] + list(AGG) + ['VLOOKUP', 'COUNTIF', 'SUMPRODUCT'] + list(ERRFUNCS) + ['raiser', 'bad']
    def tree(d, force=None):
        if d <= 0 or (force is None and rng.random() < .28): return rng.choice(leaves)
        p = force or rng.choice(productions)
        sub = lambda: tree(d - 1)
        if p in OPS: return binop(p, sub(), sub())
        if p in ('neg', 'paren'): return [p, sub()]
        if p == 'chain': return ['chain', rng.choice(('+', '-', '*', '&')), [tree(max(0, d-2)) for _ in range(rng.randint(3, 5))]]
        if p in AGG: return call(p, *[(['range', 'C1', 'C3'] if rng.random() < .12 else sub()) for _ in range(rng.randint(1, 4))])
        if p in INSPECT: return call(p, sub())
        if p in WRAP: return call(p, sub(), sub())
        if p == 'IF': return call(p, rng.choice([lit(0), lit(1), sub()]), sub(), sub())
        if p == 'CHOOSE': return call(p, rng.choice([lit(1), lit(2), sub()]), sub(), sub())
        if p == 'INDEX': return call(p, rng.choice([['range', 'C1', 'C5'], ['range', 'A1', 'B3'], sub()]), rng.choice([lit(1), lit(2), sub()]), rng.choice([lit(1), sub()]))
        if p == 'VLOOKUP': return call(p, rng.choice([lit(2), sub()]), rng.choice([['range', 'A1', 'B3'], sub()]), rng.choice([lit(2), sub()]), rng.choice([lit(0), sub()]))
        if p == 'COUNTIF': return call(p, rng.choice([['range', 'A1', 'A3'], sub()]), sub())
        if p == 'SUMPRODUCT':
            return call(p, *[rng.choice([['range', 'C1', 'C3'], ['range', 'A1', 'A3'], sub()]) for _ in range(rng.randint(1, 3))])
        if p == 'raiser': return rng.choice(RAISERS)
        return ['bad', rng.choice(('adjacency', 'missing_operand', 'dangling_range', 'unclosed', 'empty_inspector', 'empty_wrapper')), sub()]
    rows = []
    def bound(t, budget):
        if sum(1 for _ in walk(t)) <= budget: return t
        # Boundary-call leaves are atomic: pruning their date arguments could
        # create a normal date call outside the declared raising-input subset.
        if t in RAISERS: return lit(0)
        cs = children(t)
        if budget <= len(cs): return lit(0)
        limited = [bound(c, (budget - 1) // len(cs)) for c in cs]
        if t[0] == 'bin': return [t[0], t[1], *limited]
        if t[0] in ('call', 'chain'): return [t[0], t[1], limited]
        return [*t[:-1], limited[0]]
    for i in range(size):
        t = bound(tree(depth, productions[i % len(productions)] if i < 384 else None), 160)
        assert sum(1 for _ in walk(t)) <= 160
        rows.append({'id': f'{seed}:{i}', 'class': productions[i % len(productions)] if i < 384 else t[0], 'seed': seed, 'tree': t, 'formula': '=' + render(t)})
    return rows


if __name__ == '__main__':
    from issue_112_generated import main
    main()
