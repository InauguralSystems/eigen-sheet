import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
import format_code_plants as p
tree=ast.parse((root/'tests/format_code_plants.py').read_text())
main=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='main')
assign=next(x for x in main.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='joint' for t in x.targets))
joint=eval(compile(ast.Expression(assign.value),'joint','eval'),vars(p))
for name,sm,vm in joint:
    st=(root/'sheet.eigs').read_text()
    vt=(root/'tests/format_code_verdict.py').read_text()
    sm(st); vm(vt)
    print('plant mutation reached source:',name)
for path in root.joinpath('tests').glob('*.py'):
    compile(path.read_text(),str(path),'exec')
print('all test Python files compile; joint mutations match exactly once')
