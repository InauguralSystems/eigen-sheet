from pathlib import Path
import os
import subprocess
import sys
import time
env=dict(os.environ,TMPDIR='/tmp/es103-4b',PYTHONDONTWRITEBYTECODE='1',EIGENSCRIPT='/home/jon/src/wt/es-pc3/src/eigenscript')
names=['issue_100_pdf_export','issue_72_readme_standalone','issue_74_aggregate_args','issue_89_scientific_notation']
for name in names:
    before=Path('/tmp/es103-4b/baseline')/'tests'/(name+'.py')
    started=time.monotonic()
    p=subprocess.run(['timeout','600','python3',str(before)],cwd='/tmp/es103-4b/baseline',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    Path('/tmp/es103-4b/baseline-'+name+'.log').write_text(p.stdout)
    assert p.returncode==1, (name,p.returncode,p.stdout[-1000:])
    marker='required oracle tool missing: qpdf' if name=='issue_100_pdf_export' else 'inflate: compiled without zlib support'
    current=Path('/tmp/es103-4b/'+name+'.log').read_text()
    assert marker in p.stdout and marker in current, (name,marker)
    print('baseline d7adcbc %s rc=%d seconds=%.3f' % (name,p.returncode,time.monotonic()-started),flush=True)
print('baseline environment failures: reproduced=4')
