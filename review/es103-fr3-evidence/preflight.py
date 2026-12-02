import subprocess,sys
steps=[
 ('record-new-fourth',['/usr/bin/python3','/tmp/es103-fr3/record_missing.py']),
 ('metadata-fourth',['/usr/bin/python3','tests/format_code_bindings.py','--extend']),
 ('body-metadata',['/usr/bin/python3','tests/format_code_bindings.py','--extend-bodies']),
 ('classes',['/usr/bin/python3','tests/format_code_classes.py']),
 ('sections',['/usr/bin/python3','tests/format_code_sections.py']),
 ('status',['/usr/bin/python3','tests/format_code_status.py']),
 ('bar-only',['/usr/bin/python3','tests/diff_vs_format.py','--bar-only']),
]
for name,command in steps:
    rc=subprocess.run(['/usr/bin/python3','/tmp/es103-fr3/run_gate.py',name]+command).returncode
    if rc: sys.exit(rc)
print('PREFLIGHT-DONE')
