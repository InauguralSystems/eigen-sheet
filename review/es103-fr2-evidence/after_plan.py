import pathlib, subprocess
base = pathlib.Path('/tmp/es103-fr2')
assert (base/'serial-plan.log').read_text().splitlines()[-1] == 'SERIAL_PLAN_DONE'
commands = [
    ['timeout','1300','python3',str(base/'fresh_samples.py')],
    ['python3',str(base/'run_gate.py'),'baseline-failures','600','timeout','600','python3',str(base/'baseline_failures.py')],
    ['python3',str(base/'run_gate.py'),'claims','60','timeout','60','python3',str(base/'audit.py')],
    ['python3',str(base/'run_gate.py'),'source-identity','60','python3',str(base/'source_identity.py')],
    ['python3',str(base/'build_report.py')],
]
for command in commands:
    p = subprocess.run(command)
    if p.returncode:
        raise SystemExit(p.returncode)
print('SUPPLEMENTAL_PLAN_DONE',flush=True)
