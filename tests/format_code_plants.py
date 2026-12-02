#!/usr/bin/env python3
"""One-time calibration of the referee's named plants, each red/restored.

Run serially on an otherwise idle tree. Every changed file is restored from
its byte snapshot in finally; the runtime is never rebuilt. Only the two
formatter mutants live in scratch copies. Full sweeps are run separately;
calibration calls their real checking loop on the discriminating witnesses.
The amendment's instruction to plant refusal of COLOR05 is a required baseline
behavior, so it is recorded as a green negative control, never counted as a red
plant. A separately named COLOR5 refusal plant tests under-acceptance.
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


def run(name, command, folder):
    started = time.monotonic()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR='/tmp/es103-fv')
    p = subprocess.run(command, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=90)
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
    os.makedirs('/tmp/es103-fv', exist_ok=True)
    folder = pathlib.Path(tempfile.mkdtemp(prefix='plants-', dir='/tmp/es103-fv'))
    sheet = ROOT / 'sheet.eigs'
    port = TESTS / 'format_code_sections.py'
    verdict = TESTS / 'format_code_verdict.py'
    sweep = TESTS / 'format_code_one_sided.py'
    classes = [sys.executable, str(TESTS / 'format_code_classes.py')]
    literal_witnesses = ['"#FMT"', '"#FMT"""', '"#F""MT"', '"#FMT";"#FMT";"#FMT";"#FMT"']
    mutants = [
        ('status-accepts-COLOR65', sheet, status_plant('[COLOR65]0', 'accepted'), ['[COLOR65]0'], 'one-sided'),
        ('status-refuses-COLOR5-correction-pending', sheet, status_plant('[COLOR5]0', 'refused'), ['[COLOR5]0'], 'one-sided'),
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
    ]
    # Literal COLOR05 refusal is already correct. Demonstrate the exact
    # amendment mutation as a control rather than claiming that it went red.
    negative = folder / 'status-refuses-COLOR05-negative-control.eigs'
    negative.write_text(status_plant('[COLOR05]0', 'refused')(sheet.read_text()))
    rc, output, seconds = run('status-refuses-COLOR05-negative-control', witness(['[COLOR05]0'], negative), folder)
    assert rc == 0, (rc, output[-1000:])
    print('NEGATIVE-CONTROL status-refuses-COLOR05 rc=0 seconds=%.3f required baseline behavior; correction pending' % seconds, flush=True)
    for name, target, mutate, codes, checker in mutants:
        original = target.read_bytes()
        text = original.decode()
        is_sheet = target == sheet
        destination = folder / (name + '.eigs') if is_sheet else target
        mutated = mutate(text)
        assert mutated != text, name
        destination.write_text(mutated)
        if checker == 'bar':
            command = [sys.executable, str(TESTS / 'diff_vs_format.py'), '--bar-only', str(destination)]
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
        if checker == 'bar':
            restored = [sys.executable, str(TESTS / 'diff_vs_format.py'), '--bar-only', str(sheet)]
        else:
            restored = witness(codes, sheet) if codes else classes
        rc, output, seconds = run(name + '-restored', restored, folder)
        assert rc == 0, (name, rc, output[-1000:])
        print('RESTORED %s rc=0 seconds=%.3f %s' % (name, seconds, output.splitlines()[-1]), flush=True)
    print('format_code_plants: plants=%d red=%d restored=%d failed=0' % (len(mutants), len(mutants), len(mutants)))
    print('evidence=' + str(folder))


if __name__ == '__main__':
    main()
