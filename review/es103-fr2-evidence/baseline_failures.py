import io, json, os, pathlib, subprocess, tarfile, time
root = pathlib.Path('/home/jon/src/wt/es103')
base = pathlib.Path('/tmp/es103-fr2/baseline-c25507ec')
base.mkdir(exist_ok=True)
archive = subprocess.check_output(['git','-C',str(root),'archive','c25507ec'])
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
    tar.extractall(base,filter='data')
env = dict(os.environ,EIGENSCRIPT='/home/jon/src/wt/es-pc3/src/eigenscript',TMPDIR='/tmp/es103-fr2',PYTHONDONTWRITEBYTECODE='1')
names = ['issue_100_pdf_export','issue_72_readme_standalone','issue_74_aggregate_args','issue_89_scientific_notation']
for name in names:
    path = pathlib.Path('/tmp/es103-fr2/baseline-'+name+'.log')
    start = time.monotonic()
    with path.open('w') as out:
        p = subprocess.run(['timeout','120','python3',str(base/'tests'/(name+'.py'))],cwd=base,env=env,stdout=out,stderr=subprocess.STDOUT)
    assert p.returncode != 0, name
    text = path.read_text()
    assert 'qpdf' in text if name == 'issue_100_pdf_export' else 'compiled without zlib support' in text, text
    print('baseline c25507ec %s rc=%d seconds=%.3f %s' % (name,p.returncode,time.monotonic()-start,'missing qpdf' if name == 'issue_100_pdf_export' else 'runtime compiled without zlib support'),flush=True)
print('baseline environment failures: confirmed=4')
