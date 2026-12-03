import json,os,subprocess,tarfile,time
from pathlib import Path
root=Path('/home/jon/src/wt/es103')
scratch=Path('/tmp/es103-fr3')
expected={'issue_100_pdf_export','issue_72_readme_standalone','issue_74_aggregate_args','issue_89_scientific_notation'}
env=dict(os.environ,TMPDIR=str(scratch),PYTHONDONTWRITEBYTECODE='1',EIGENSCRIPT='/home/jon/src/wt/es-pc3/src/eigenscript')
baseline=scratch/'baseline-ba065b2'
baseline.mkdir(exist_ok=True)
archive=scratch/'baseline-ba065b2.tar'
if not (baseline/'sheet.eigs').exists():
    with archive.open('wb') as out:
        subprocess.run(['git','-C',str(root),'archive','ba065b2'],stdout=out,check=True)
    with tarfile.open(archive) as tar:
        tar.extractall(baseline,filter='data')
def run(path,name,cwd):
    start=time.monotonic()
    with (scratch/(name+'.log')).open('w') as out:
        try: rc=subprocess.run(['/usr/bin/python3',str(path)],cwd=cwd,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=600).returncode
        except subprocess.TimeoutExpired: rc=124
    record=dict(name=name,rc=rc,seconds=round(time.monotonic()-start,3),command=['/usr/bin/python3',str(path)])
    with (scratch/'timings.jsonl').open('a') as out:out.write(json.dumps(record)+'\n')
    print(json.dumps(record),flush=True)
    return rc
failed=set()
paths=sorted((root/'tests').glob('issue_*.py'))
assert paths
for path in paths:
    if run(path,path.stem,root):failed.add(path.stem)
assert failed==expected,(failed,expected)
for name in sorted(expected):
    assert run(baseline/'tests'/(name+'.py'),'baseline-'+name,baseline)!=0,name
print('issue regressions: total=%d passed=%d baseline-environment-failures=%d new-failures=0'%(len(paths),len(paths)-len(failed),len(failed)),flush=True)
