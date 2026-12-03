import pathlib, subprocess
root = pathlib.Path('/home/jon/src/wt/es103')
for generator in ('candidate','alphabet'):
    command = ['python3','/tmp/es103-fr2/run_gate.py','fresh-'+generator,'600','timeout','600','python3',str(root/'tests/format_code_support_sample.py'),'--generator',generator,'--save','/tmp/es103-fr2/fresh-'+generator+'.jsonl']
    p = subprocess.run(command)
    if p.returncode:
        raise SystemExit(p.returncode)
print('FRESH_SAMPLES_DONE',flush=True)
