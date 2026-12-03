import hashlib,json,pathlib,subprocess,sys
root=pathlib.Path('/home/jon/src/wt/es103')
paths=subprocess.check_output(['git','-C',str(root),'ls-files','-z']).decode().split('\0')
current={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths if p and not p.startswith('review/')}
path=pathlib.Path('/tmp/es103-fr2/source-identity.json')
if sys.argv[1:] == ['--record']:
    path.write_text(json.dumps(current,sort_keys=True,indent=2)+'\n')
    print('recorded non-review source identity: files=%d' % len(current))
else:
    assert current == json.loads(path.read_text()), 'source changed during final gates'
    print('final non-review source identity: files=%d changed=0' % len(current))
