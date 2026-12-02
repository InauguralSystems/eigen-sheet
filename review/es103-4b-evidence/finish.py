import json
from pathlib import Path
import subprocess
import sys
base=Path('/tmp/es103-4b')
p=subprocess.run([sys.executable,str(base/'train.py'),'--remaining'])
rows=[json.loads(l) for l in (base/'timings.jsonl').read_text().splitlines()]
bad={r['name'] for r in rows if r['rc']}
expected={'issue_100_pdf_export','issue_72_readme_standalone','issue_74_aggregate_args','issue_89_scientific_notation'}
assert p.returncode==1 and bad==expected,(p.returncode,bad)
for name,command in [
 ('baseline-failures',['python3',str(base/'baseline_failures.py')]),
 ('final-identity',['python3',str(base/'check_identity.py')]),
 ('final-diff-check',['git','-C','/home/jon/src/wt/es103','diff','--check']),
]:
    p=subprocess.run([sys.executable,str(base/'run_gate.py'),name,'600']+command)
    assert p.returncode==0,name
print('FINAL gates: unexpected-failures=0 known-environment-failures=4 baseline-reproduced=4',flush=True)
