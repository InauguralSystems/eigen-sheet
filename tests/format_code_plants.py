#!/usr/bin/env python3
"""One-time calibration of the referee's named plants, each red/restored.

Run serially on an otherwise idle tree. Every changed file is restored from
its byte snapshot in finally; the runtime is never rebuilt. Only the two
formatter mutants live in scratch copies. Full sweeps are run separately;
calibration calls their real checking loop on the discriminating witnesses.
The clarification removes refusal of COLOR05 as a plant: it is required
baseline behavior, recorded as a green negative control. Refusal of COLOR5
tests under-acceptance, as the clarification requires.
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
TEMP = os.environ.get('TMPDIR', '/tmp/es103-fr3')


def run(name, command, folder):
    started = time.monotonic()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=TEMP)
    p = subprocess.run(command, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=300)
    (folder / (name + '.log')).write_text(p.stdout)
    return p.returncode, p.stdout, time.monotonic() - started


def witness(codes, sheet):
    code = ('import sys; sys.path.insert(0, %r); import format_code_one_sided as s; '
            'raise SystemExit(bool(s.check(%r, %r)))') % (str(TESTS), codes, str(sheet))
    return [sys.executable, '-c', code]


def insert_guard(text, signature, guard):
    """Mutate the invoked public/shared path, without copying its algorithm."""
    assert text.count(signature) == 1, signature
    return text.replace(signature, signature + guard, 1)


def status_plant(code, status):
    signature = 'define format_status(code) as:\n'
    guard = '    if code == "%s":\n        return "%s"\n' % (code, status)
    return lambda text: insert_guard(text, signature, guard)


def display_plant(code, status, display):
    signature = 'define _fc_format(value, code, mode, state) as:\n'
    guard = ('    if code == "%s":\n'
             '        return {"status": "%s", "display": "%s"}\n') % (code, status, display)
    return lambda text: insert_guard(text, signature, guard)


def replace_once(old, new):
    def mutate(text):
        assert text.count(old) == 1, (old, text.count(old))
        return text.replace(old, new, 1)
    return mutate


def main():
    os.makedirs(TEMP, exist_ok=True)
    folder = pathlib.Path(tempfile.mkdtemp(prefix='plants-', dir=TEMP))
    sheet = ROOT / 'sheet.eigs'
    port = TESTS / 'format_code_sections.py'
    verdict = TESTS / 'format_code_verdict.py'
    sweep = TESTS / 'format_code_one_sided.py'
    classes = [sys.executable, str(TESTS / 'format_code_classes.py')]
    literal_witnesses = ['"#FMT"', '"#FMT"""', '"#F""MT"', '"#FMT";"#FMT";"#FMT";"#FMT"']
    mutants = [
        ('status-accepts-COLOR65', sheet, status_plant('[COLOR65]0', 'accepted'), ['[COLOR65]0'], 'one-sided'),
        ('status-refuses-COLOR5', sheet, status_plant('[COLOR5]0', 'refused'), ['[COLOR5]0'], 'one-sided'),
        ('status-accepts-COLOR05', sheet, status_plant('[COLOR05]0', 'accepted'), ['[COLOR05]0'], 'one-sided'),
        ('verdict-TAB', verdict, replace_once('def _colour(word):', 'def _colour(word):\n    word = word.replace(chr(9), "")'), ['[COLOR\t5]0'], 'one-sided'),
        ('X2-no-colour-blanks', port, replace_once('r"COLOR *([0-9]+) *"', 'r"COLOR([0-9]+)"'), None, 'classes'),
        ('X3-five-indexed-colours', port, replace_once('1 <= lo_int32(indexed[1]) <= 64', 'indexed[1] in ("1", "5", "56", "57", "64")'), None, 'classes'),
        ('X4-no-colour-rewrite', port, replace_once('canonical = "COLOR" + symbol[5:].strip(" ") if indexed else name', 'canonical = symbol if indexed else name'), None, 'classes'),
        ('bound-1-to-65', port, replace_once('lo_int32(indexed[1]) <= 64', 'lo_int32(indexed[1]) <= 65'), None, 'classes'),
        ('bound-1-to-99', port, replace_once('lo_int32(indexed[1]) <= 64', 'lo_int32(indexed[1]) <= 99'), None, 'classes'),
        ('divergence-1-accepted-FMT-display', sheet, display_plant('0', 'accepted', '#FMT'), ['0'], 'bar'),
        ('divergence-2-refused-nonFMT-display', sheet, display_plant('[COLOR65]0', 'refused', 'wrong'), ['[COLOR65]0'], 'one-sided'),
        ('sweep-infers-refusal-from-display', sweep, replace_once('        checked += 1', '        status = "refused" if got == "#FMT" else "accepted"\n        checked += 1'), literal_witnesses, 'one-sided'),
        ('empty-fourth-separator', port, replace_once('(";" if trailing else "")', '""'), None, 'classes'),
        ('dollar-accepted-wrong-text', sheet, replace_once('if bare_dollar == 1 and placeholder == 0:', 'if bare_dollar == 1 and placeholder == 0 and false:'), ['$'], 'one-sided'),
        ('comma-before-E-accepted', sheet, replace_once('if exp == 1 or pct > 0 or thou > 0:', 'if exp == 1 or pct > 0:'), ['0,E+0'], 'one-sided'),
        ('fourth-ignores-divisor-error', sheet,
         replace_once('if (_fc_fourth_valid of raw[k]) == 0:', 'if false:'),
         ['0;-0;0;#,,,#'], 'one-sided'),
        ('quoted-auto-dollar-omits-number', sheet,
         replace_once('define _fc_auto_dollar(body) as:\n',
                      'define _fc_auto_dollar(body) as:\n    return 0\n'), None, 'sampler'),
        ('escape-consumes-one-byte', sheet, replace_once('local j is i + 2\n                    loop while j < n:', 'local j is i + 2\n                    loop while false:'), ['\\' + chr(0xa0), '\\' + chr(0x200b)], 'one-sided'),
        ('TEXT-coerces-text-first', sheet,
         replace_once('elif mode == 1 or (state != null and (type of value) == "str" and (_is_number of value) == 0):',
                      'elif mode == 1:'), ['0'], 'text-arg'),
    ]
    # Literal COLOR05 refusal is already correct. Demonstrate the exact
    # amendment mutation as a control rather than claiming that it went red.
    negative = folder / 'status-refuses-COLOR05-negative-control.eigs'
    negative.write_text(status_plant('[COLOR05]0', 'refused')(sheet.read_text()))
    rc, output, seconds = run('status-refuses-COLOR05-negative-control', witness(['[COLOR05]0'], negative), folder)
    assert rc == 0, (rc, output[-1000:])
    print('NEGATIVE-CONTROL status-refuses-COLOR05 rc=0 seconds=%.3f required baseline behavior per clarification' % seconds, flush=True)
    for name, target, mutate, codes, checker in mutants:
        original = target.read_bytes()
        text = original.decode()
        is_sheet = target == sheet
        destination = folder / (name + '.eigs') if is_sheet else target
        mutated = mutate(text)
        assert mutated != text, name
        destination.write_text(mutated)
        if checker == 'text-arg':
            command = [sys.executable, str(TESTS / 'format_code_text_args.py'), '--sheet', str(destination)]
        elif checker == 'bar':
            command = [sys.executable, str(TESTS / 'diff_vs_format.py'), '--bar-only', str(destination)]
        elif checker == 'sampler':
            command = [sys.executable, str(TESTS / 'format_code_support_sample.py'),
                       '--generator', 'structural', '--seed', '10320261215', '--count', '200',
                       '--sheet', str(destination)]
        else:
            command = witness(codes, destination if is_sheet else sheet) if codes else classes
        try:
            if checker == 'bar':
                control_rc, control_output, control_seconds = run(name + '-one-sided-control', witness(codes, destination), folder)
                assert control_rc == 0, (name, 'one-sided control', control_rc, control_output[-1000:])
                print('CONTROL %s one-sided rc=0 seconds=%.3f accepted display belongs to Calc check' %
                      (name, control_seconds), flush=True)
            rc, output, seconds = run(name + '-red', command, folder)
            assert rc == 1 and any(mark in output for mark in ('VIOLATION ', 'DIFF ', 'FAIL', 'AssertionError')), (name, rc, output[-1000:])
            evidence = next((l for l in output.splitlines() if any(mark in l for mark in ('VIOLATION ', 'DIFF ', 'FAIL', 'AssertionError'))), '')
            print('PLANT %s RED rc=%d seconds=%.3f %s' % (name, rc, seconds, evidence), flush=True)
        finally:
            if not is_sheet:
                target.write_bytes(original)
        if checker == 'text-arg':
            restored = [sys.executable, str(TESTS / 'format_code_text_args.py'), '--sheet', str(sheet)]
        elif checker == 'bar':
            restored = [sys.executable, str(TESTS / 'diff_vs_format.py'), '--bar-only', str(sheet)]
        elif checker == 'sampler':
            restored = [sys.executable, str(TESTS / 'format_code_support_sample.py'),
                        '--generator', 'structural', '--seed', '10320261215', '--count', '200',
                        '--sheet', str(sheet)]
        else:
            restored = witness(codes, sheet) if codes else classes
        rc, output, seconds = run(name + '-restored', restored, folder)
        assert rc == 0, (name, rc, output[-1000:])
        print('RESTORED %s rc=0 seconds=%.3f %s' % (name, seconds, output.splitlines()[-1]), flush=True)
    # Mutate BOTH recognizers: their agreement must not conceal wrong text.
    # These checks use freshly drawn structural samples, with no witness list.
    joint = [
        ('split-escapes-quote',
         replace_once('        if ch == "\\\"":\n            quoted is 1 - quoted',
                      '        if ch == "\\\"" and (i == 0 or (char_at of [code, i - 1]) != "\\\\"):\n            quoted is 1 - quoted'),
         replace_once('        if ch == \x27"\x27:\n            quoted = not quoted',
                      '        if ch == \x27"\x27 and (i == 0 or code[i - 1] != chr(92)):\n            quoted = not quoted')),
        ('joint-comma-before-E',
         replace_once('if exp == 1 or pct > 0 or thou > 0:', 'if exp == 1 or pct > 0:'),
         replace_once('            if exps:\n                return False',
                      '            if False:\n                return False')),
    ]
    for name, sheet_mutation, verdict_mutation in joint:
        snapshot = {p: p.read_bytes() for p in (sheet, verdict)}
        command = [sys.executable, str(TESTS / 'format_code_support_sample.py'),
                   '--generator', 'structural', '--seed', '10320261215', '--count', '200']
        try:
            sheet.write_text(sheet_mutation(snapshot[sheet].decode()))
            verdict.write_text(verdict_mutation(snapshot[verdict].decode()))
            rc, output, seconds = run(name + '-red', command, folder)
            assert rc == 1 and 'DIFF SUPPORT ' in output, (name, rc, output[-2000:])
            evidence = next(l for l in output.splitlines() if 'DIFF SUPPORT ' in l)
            print('PLANT %s SAMPLER RED rc=1 seconds=%.3f %s' % (name, seconds, evidence), flush=True)
        finally:
            for p, contents in snapshot.items():
                p.write_bytes(contents)
        rc, output, seconds = run(name + '-restored', command, folder)
        assert rc == 0, (name, rc, output[-2000:])
        print('RESTORED %s SAMPLER rc=0 seconds=%.3f %s' % (name, seconds, output.splitlines()[-1]), flush=True)
    total = len(mutants) + len(joint)
    print('format_code_plants: plants=%d red=%d restored=%d failed=0' % (total, total, total))
    print('evidence=' + str(folder))


if __name__ == '__main__':
    main()
