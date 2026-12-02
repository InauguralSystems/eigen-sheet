import json
import os
from pathlib import Path
import subprocess
import sys
import time

name, seconds, *command = sys.argv[1:]
base = Path('/tmp/es103-4b')
env = dict(os.environ, TMPDIR=str(base), PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1',
           EIGENSCRIPT='/home/jon/src/wt/es-pc3/src/eigenscript')
started = time.monotonic()
with (base / (name + '.log')).open('w') as stream:
    p = subprocess.run(['timeout', seconds] + command, env=env,
                       cwd='/home/jon/src/wt/es103', stdout=stream,
                       stderr=subprocess.STDOUT)
result = dict(name=name, rc=p.returncode, seconds=round(time.monotonic()-started, 3), command=command)
with (base / 'timings.jsonl').open('a') as stream:
    stream.write(json.dumps(result) + '\n')
print(json.dumps(result), flush=True)
print('\n'.join((base / (name + '.log')).read_text().splitlines()[-8:]), flush=True)
raise SystemExit(p.returncode)
