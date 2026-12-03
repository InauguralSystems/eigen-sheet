import os
import json
from pathlib import Path
import subprocess
import sys

root=Path('/home/jon/src/wt/es103')
tests=root/'tests'
runner='/tmp/es103-4b/run_gate.py'
gates=[
 ('classes',120,['python3',str(tests/'format_code_classes.py')]),
 ('sections',120,['python3',str(tests/'format_code_sections.py')]),
 ('status',120,['python3',str(tests/'format_code_status.py')]),
 ('smoke',120,['bash',str(tests/'test_smoke.sh')]),
 ('behaviour',180,['python3',str(tests/'behaviour_table.py'),'--check']),
 ('ci-wiring',120,['python3',str(root/'tools/check_ci_wiring.py'),'--self-test']),
 ('integrity',120,['python3','/tmp/es103-4b/integrity.py']),
 ('claims',120,['python3',str(root/'review/es103-fr2-evidence/audit.py')]),
 ('text-arg-restored',300,['python3',str(tests/'format_code_text_args.py')]),
 ('plants',600,['python3',str(tests/'format_code_plants.py')]),
 ('diff',900,['python3',str(tests/'diff_vs_format.py')]),
 ('calc',1500,['python3',str(tests/'format_code_calc.py'),'--check']),
 ('one-sided',1500,['python3',str(tests/'format_code_one_sided.py')]),
 ('support-candidate',900,['python3',str(tests/'format_code_support_sample.py'),'--save','/tmp/es103-4b/support-candidate.jsonl']),
 ('support-alphabet',900,['python3',str(tests/'format_code_support_sample.py'),'--generator','alphabet','--save','/tmp/es103-4b/support-alphabet.jsonl']),
 ('heldout',180,['python3','/tmp/es103-4b/heldout.py']),
]
gates += [(p.stem,600,['python3',str(p)]) for p in sorted(tests.glob('issue_*.py'))]
# Known issue regressions are seconds-long; expose any new failure before
# the remaining live-Calc lanes while keeping every command serial.
gates=[g for g in gates if g[0].startswith('issue_')] + [g for g in gates if not g[0].startswith('issue_')]
failed=[]
if sys.argv[1:] == ['--fast']:
    fast={'classes','sections','status','smoke','behaviour','ci-wiring','integrity','claims','text-arg-restored'}
    gates=[g for g in gates if g[0] in fast]
elif sys.argv[1:] == ['--remaining']:
    passed={json.loads(l)['name'] for l in Path('/tmp/es103-4b/timings.jsonl').read_text().splitlines() if json.loads(l)['rc']==0}
    gates=[g for g in gates if g[0] not in passed]
elif sys.argv[1:2] == ['--only']:
    gates=[g for g in gates if g[0] in sys.argv[2:]]
for name,deadline,command in gates:
    p=subprocess.run([sys.executable,runner,name,str(deadline)]+command)
    if p.returncode:
        failed.append(name)
        # Preserve the known environment failures; other failures need a fix
        # before expensive checks resume. Cheap remaining gates can be run
        # individually when diagnosing.
        if name not in ('issue_100_pdf_export','issue_72_readme_standalone','issue_74_aggregate_args','issue_89_scientific_notation'):
            print('TRAIN STOP '+name,flush=True)
            break
print('TRAIN failures='+repr(failed),flush=True)
raise SystemExit(bool(failed))
