"""Serial, resumable acceptance commands for the ruling; one heavy job."""
import json,subprocess,sys
from pathlib import Path
P='/usr/bin/python3'
steps=[
 ('smoke',['bash','tests/test_smoke.sh']),
 ('behaviour',[P,'tests/behaviour_table.py','--check']),
 ('support-candidate',[P,'tests/format_code_support_sample.py','--generator','candidate','--save','/tmp/es103-fr3/candidate.jsonl']),
 ('support-alphabet',[P,'tests/format_code_support_sample.py','--generator','alphabet','--save','/tmp/es103-fr3/alphabet.jsonl']),
 ('support-structural-final',[P,'tests/format_code_support_sample.py','--generator','structural','--save','/tmp/es103-fr3/structural-final.jsonl']),
 ('critic-exact',[P,'/tmp/es103-fr3/critic_replay.py']),
 ('heldout-structural',[P,'tests/format_code_support_sample.py','--generator','structural','--seed','10320261216','--hide-tsv','--save','/tmp/es103-fr3/heldout.jsonl']),
 ('plants',[P,'tests/format_code_plants.py']),
 ('sweep',[P,'tests/format_code_sweep.py']),
 ('one-sided',[P,'tests/format_code_one_sided.py']),
 ('critic-one-sided',[P,'tests/format_code_one_sided.py','--seed','61290377']),
 ('diff',[P,'tests/diff_vs_format.py']),
 ('calc-check',[P,'tests/format_code_calc.py','--check']),
]
state=Path('/tmp/es103-fr3/acceptance-state.json')
done=json.loads(state.read_text()) if state.exists() else []
for name,command in steps:
    if name in done: continue
    rc=subprocess.run([P,'/tmp/es103-fr3/run_gate.py',name]+command).returncode
    if rc: sys.exit(rc)
    done.append(name)
    state.write_text(json.dumps(done)+'\n')
print('ACCEPTANCE-DONE',flush=True)
