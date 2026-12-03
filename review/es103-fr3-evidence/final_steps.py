"""Run after acceptance.py; never concurrently with it."""
import json,shutil,subprocess,sys
from pathlib import Path
tmp=Path('/tmp/es103-fr3'); P='/usr/bin/python3'
assert 'calc-check' in json.loads((tmp/'acceptance-state.json').read_text())
steps=[
 ('critic-fresh',[P,'tests/format_code_support_sample.py','--generator','alphabet','--seed','73310977','--count','750','--save','/tmp/es103-fr3/critic-fresh.jsonl']),
 ('issues',[P,'/tmp/es103-fr3/issues.py']),
 ('immutability',[P,'/tmp/es103-fr3/immutability.py']),
 ('claims',[P,'/tmp/es103-fr3/claims.py']),
]
state=tmp/'final-steps-state.json'
done=json.loads(state.read_text()) if state.exists() else []
for name,command in steps:
    if name in done:continue
    rc=subprocess.run([P,'/tmp/es103-fr3/run_gate.py',name]+command).returncode
    if rc:sys.exit(rc)
    done.append(name);state.write_text(json.dumps(done)+'\n')
print('FINAL-STEPS-DONE',flush=True)
