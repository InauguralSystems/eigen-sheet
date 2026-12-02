import json
from pathlib import Path
root=Path('/home/jon/src/wt/es103')
p=root/'docs/format-known-differences.json'
entries=json.loads(p.read_text())
entries=[x for x in entries if x['code'] not in ('0-0','"')]
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'tests'))
import format_code_calc as c
rows=[c.parse_record(l) for l in Path(c.TSV).read_text().splitlines()[1:]]
for code in c.quote_escape_codes('REFUSE'):
    answers={v:json.loads(a) for k,co,v,a in rows if co==code and k=='section-edge' and a!='REJECTED'}
    if answers and not any(x['code']==code for x in entries):
        entries.append(dict(code=code,keys=['quote-section-overflow'],calc=answers,
                            reason='Correct ImpNextSymbol split has five sections; the ruling retains the four-section grammar.'))
p.write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n')
p=root/'docs/format-known-differences.md'
s=p.read_text().replace('Measured known-difference codes: 422 (including six over-refusal controls).',
    'Measured known-difference codes: %d (including six dollar over-refusal controls).'%len(entries))
s+='''
The quote repair matches the accepted one-to-four-section family, including
`\\";`, `0\\";0`, `\\"0;-0`, and `\\"\\";0`. Quote-only `"` and `0-0` now
match Calc and have been removed from the difference list. The five new
`quote-section-overflow` entries acquire a fifth section under Calc's actual
split; they retain the ruling's four-section refusal rule. Their exact
spellings and Calc text are in the JSON list. No quote-specific refusal was
added. The four `\\"0.00;[RED]-0.00` position variants are rejected by Calc
as well and are refusal controls, rather than known differences.
'''
p.write_text(s)
p=root/'docs/format-code-syntax.md'
s=p.read_text().replace('Up to 4 sections (the subformat loop of `zformat.cxx`).',
    'Up to 4 sections (the subformat loop of `zformat.cxx`). The section pass toggles on EVERY double quote, including after a backslash (1677-1680, 1809-1833). Only a semicolon tests the odd/even contiguous run of backslash, `_`, and `*` (1480-1497). The later token pass consumes escapes independently (zforscan.cxx:828-832, 933-944).')
s=s.replace('Quotes and backslash keep letters such as `e`/`E` from being keywords.',
    'Quotes and backslash keep letters such as `e`/`E` from being keywords in the token pass. An unclosed quote and a final backslash are retained literally at EOF (zforscan.cxx:938-944, 3259-3277). Interior quote and dash literals are retained by numeric fill; `0-0` is a measured SUPPORT control.')
s=s.replace('`0-0`;','control `0-0`;',1)
# Quote-only was already a section-edge measurement, now also SUPPORT.
s=s.replace('crossed (112 codes), e.g.', 'crossed (112 codes), control `"`; e.g.')
p.write_text(s)
for p in (root/'tests/__pycache__').iterdir():
    if p.name in ('format_code_calc.cpython-312.pyc','format_code_support_sample.cpython-312.pyc','format_code_verdict.cpython-312.pyc'):
        p.unlink()
print('DOCS-UPDATED known-differences=%d'%len(entries))
