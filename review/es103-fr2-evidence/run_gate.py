import json, os, pathlib, subprocess, sys, time
name, budget, *command = sys.argv[1:]
base = pathlib.Path('/tmp/es103-fr2')
env = dict(os.environ, EIGENSCRIPT='/home/jon/src/wt/es-pc3/src/eigenscript', TMPDIR=str(base), PYTHONDONTWRITEBYTECODE='1')
start = time.monotonic()
log = base / (name + '.log')
with log.open('w') as out:
    p = subprocess.run(command, cwd='/home/jon/src/wt/es103', env=env, stdout=out, stderr=subprocess.STDOUT, timeout=int(budget))
seconds = time.monotonic() - start
record = dict(name=name, command=command, rc=p.returncode, seconds=round(seconds,3), log=str(log))
with (base / 'runs.jsonl').open('a') as out:
    out.write(json.dumps(record) + '\n')
print(json.dumps(record), flush=True)
print('\n'.join(log.read_text().splitlines()[-12:]), flush=True)
raise SystemExit(p.returncode)
