import ast,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
root=Path('/home/jon/src/wt/es103')
sys.path.insert(0,str(root/'tests'))
from format_code_verdict import verdict
import format_code_support_sample as s
readme=(root/'README.md').read_text()
fragment=(root/'changes/fixed/103-format-code-tokens.md').read_text()
note=(root/'docs/format-103-change.md').read_text()
for seed in (s.SEED,s.BROAD_SEED,s.STRUCTURAL_SEED):
    assert str(seed) in readme and str(seed) in fragment and str(seed) in note
assert (s.SEED,s.BROAD_SEED,s.STRUCTURAL_SEED)==(10320261213,10320261214,10320261215)
assert 'three samples of 750 codes each' in readme
assert 'Other text arguments to `TEXT()` are not claimed.' in readme
assert 'format_status' in readme and 'Every code that `verdict()` does' in readme
assert 'docs/format-known-differences.md' in readme
assert 'docs/format-known-differences.md' in fragment
for file,text in [('README.md',readme),('fragment',fragment),('source note',note)]:
    assert not re.search(r'closed|complete|reads codes the way|refuses what Calc',text,re.I),file
assert not re.search('currency',readme,re.I)
sheet=(root/'sheet.eigs').read_text()
assert sheet.count('_fc_parse of')==1
assert sheet.count('_fc_lex of')==1
assert sheet.count('_fc_split of')==1
tree=ast.parse((root/'tests/format_code_verdict.py').read_text())
imports=[n for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))]
assert all(not any('format_code' in a.name for a in n.names) for n in imports)
assert 'format_code_verdict' not in sheet[sheet.index('define _fc_split'):sheet.index('define _fc_lex')]
known=json.loads((root/'docs/format-known-differences.json').read_text())
assert len(known)==425 and all(verdict(x['code'])=='REFUSE' for x in known)
assert len([x for x in known if 'quote-section-overflow' in x['keys']])==5
assert len([x for x in known if 'critic-dollar' in x['keys']])==32
assert all(x['calc'] for x in known)
print('claims: three seeds/sizes, 4b scope, refusal/status wording, known-difference link PASS')
print('claims: forbidden population claims=0 README currency mentions=0')
print('shared parse: parse-call-sites=1 lex-call-sites=1 split-call-sites=1 independent-split-imports=0')
print('known differences: total=425 quote-overflow=5 critic-dollar=32 all-refused=True')
print('criterion 8 audit: PASS')
