import pathlib, subprocess, sys
root = pathlib.Path('/home/jon/src/wt/es103')
runner = '/tmp/es103-fr2/run_gate.py'
plan = [
    ('support-alphabet-restored',600,['python3',str(root/'tests/format_code_support_sample.py'),'--generator','alphabet','--hide-tsv','--save','/tmp/es103-fr2/support-alphabet-restored.jsonl']),
    ('support-candidate',600,['python3',str(root/'tests/format_code_support_sample.py'),'--generator','candidate','--hide-tsv','--save','/tmp/es103-fr2/support-candidate.jsonl']),
    ('critic-replay',600,['python3','/tmp/es103-fr2/critic_replay.py']),
    ('classes',180,['python3',str(root/'tests/format_code_classes.py')]),
    ('sections',120,['python3',str(root/'tests/format_code_sections.py')]),
    ('status',120,['python3',str(root/'tests/format_code_status.py')]),
    ('smoke',120,['bash',str(root/'tests/test_smoke.sh')]),
    ('behaviour',180,['python3',str(root/'tests/behaviour_table.py'),'--check']),
    ('one-sided',600,['python3',str(root/'tests/format_code_one_sided.py'),'--hide-tsv']),
    ('critic-sweep',600,['python3',str(root/'tests/format_code_one_sided.py'),'--seed','4242424','--count','25000','--hide-tsv']),
    ('diff',600,['python3',str(root/'tests/diff_vs_format.py')]),
    ('calc',600,['python3',str(root/'tests/format_code_calc.py'),'--check']),
    ('old-rows',60,['python3','/tmp/es103-fr2/old_rows.py']),
    ('plants',180,['python3',str(root/'tests/format_code_plants.py')]),
]
plan += [(p.stem,600,['python3',str(p)]) for p in sorted((root/'tests').glob('issue_*.py'))]
for name,budget,command in plan:
    print('START ' + name,flush=True)
    p = subprocess.run(['python3',runner,name,str(budget),'timeout',str(budget),*command])
    if p.returncode and not name.startswith('issue_'):
        print('STOP nonzero ' + name,flush=True)
        raise SystemExit(p.returncode)
print('SERIAL_PLAN_DONE',flush=True)
