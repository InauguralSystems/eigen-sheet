from pathlib import Path
import hashlib
import json
import subprocess
root=Path('/home/jon/src/wt/es103')
paths=subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode().split(chr(0))
data={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths if p and not p.startswith('review/')}
assert data == json.loads(Path('/tmp/es103-4b/source-identity.json').read_text()), 'source changed during gates'
print('final non-review source identity: files=%d changed=0' % len(data))
