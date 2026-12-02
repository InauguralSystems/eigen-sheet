"""Run one gate, preserve exact command/output/status/time under this round."""
import json, os, subprocess, sys, time
from pathlib import Path
scratch=Path('/tmp/es103-fr3')
name=sys.argv[1]
command=sys.argv[2:]
started=time.monotonic()
env=dict(os.environ, TMPDIR=str(scratch), PYTHONDONTWRITEBYTECODE='1',
         EIGENSCRIPT='/home/jon/src/wt/es-pc3/src/eigenscript')
if name == 'critic-one-sided' and not (scratch/'currency-quote-probe.done').exists():
    # Finish the scanner audit before spending the remaining long lanes.
    rc=subprocess.run(['/usr/bin/python3',str(scratch/'run_gate.py'),
                       'currency-quote-probe','/usr/bin/python3',str(scratch/'currency_quote_probe.py')],env=env).returncode
    if rc:sys.exit(rc)
with open(scratch/(name+'.log'),'w') as out:
    try:
        result=subprocess.run(command,cwd='/home/jon/src/wt/es103',env=env,stdout=out,stderr=subprocess.STDOUT,timeout=1800)
        rc=result.returncode
    except subprocess.TimeoutExpired:
        rc=124
entry=dict(name=name,command=command,rc=rc,seconds=round(time.monotonic()-started,3))
with open(scratch/'timings.jsonl','a') as out:
    out.write(json.dumps(entry)+'\n')
print(json.dumps(entry),flush=True)
for line in (scratch/(name+'.log')).read_text().splitlines()[-8:]:
    print(line)
sys.exit(rc)
