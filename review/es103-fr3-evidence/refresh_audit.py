from pathlib import Path
root=Path('/home/jon/src/wt/es103')
def loc(file,needle,after=''):
    s=(root/file).read_text()
    i=s.index(needle,s.index(after) if after else 0)
    return '`%s:%d`'%(file,s.count('\n',0,i)+1)
py='tests/format_code_verdict.py'; eig='sheet.eigs'; bs=chr(92)
rows=[
 ('Quote toggle / combining parity',loc(py,'if ch ==', 'def _split'),loc(eig,'if ch ==','define _fc_split')),
 ('Quoted token / unmatched EOF',loc(py,'if ch ==','def _tokens'),loc(eig,'if ch ==','define _fc_lex')),
 ('Backslash token / unmatched EOF / UTF-8',loc(py,'elif ch == "'+bs+bs+'":'),loc(eig,'elif ch == "'+bs+bs+'":','define _fc_lex')),
 ('Literal semicolon after splitting',loc(py,'elif ch in "+();":'),loc(eig,'elif ch == ";" or ch == "$"')),
 ('Raw versus quoted/escaped space origin',loc(py,'elif ch == " ":'),loc(eig,'elif sym.s == " ":','define _fc_number_section')),
 ('Interior quoted/escaped literal constraints',loc(py,'elif kind in ("literal", "space"):'),loc(eig,'if text_body == 0 and (t == "str"')),
 ('Bracket-prefix handling',loc(py,'if body.startswith("["):'),loc(eig,'elif ch == "[" and starting == 1:')),
 ('Dollar origin and refusal',loc(py,'if any(k == "dollar"'),loc(eig,'if bare_dollar == 1')),
 ('Automatic-dollar quote state / literal numeric prefix','literal grammar unchanged',loc(eig,'define _fc_auto_dollar')+'; '+loc(eig,'if sec.kind == "text" and (_fc_auto_dollar')),
 ('Fourth-body scanner rejection',loc(py,'def _fourth_valid'),loc(eig,'define _fc_fourth_valid')),
 ('Fourth-body normalization',loc(py,'if fourth:\n        # Calc scans'),loc(eig,'local numbered is')),
 ('Original/mutated terminal character','no display renderer',loc(eig,'if (len of cur) > 0 and')),
 ('Unsupported bare underscore/star',loc(py,'else:\n            return None','def _tokens'),loc(eig,'else:\n                    return null\n                mutable_last','define _fc_lex')),
 ('Whole-code scientific built-in lookup','no quote/backslash reader',loc(eig,'define _fc_builtin_e')),
]
table='| Reader | Python site | EigenScript site |\n| --- | --- | --- |\n'+''.join('| %s | %s | %s |\n'%row for row in rows)
p=root/'review/REPORT-103-quote-backslash-audit.md'
s=p.read_text(); start=s.index('| Reader |');end=s.index('| Site |',start)
s=s[:start]+table+'\n'+s[end:]
marker='\n## Fourth-body scanner state follow-up\n'
if marker in s:s=s[:s.index(marker)]
s+=marker+'''
The next structural sample drew `0;-0;0;#,,,#`, which Calc rejects before
the fourth type is forced to TEXT. Both acceptors now check the divisor
counter against subsequent placeholders (`zforscan.cxx:1964-1969`). The
sampled spelling and four sibling refusal controls are named in the known
difference document, explicitly as shared Calc rejections.

This also exposed an origin distinction: a raw space is DEL in Next_Symbol
(`zforscan.cxx:795-811`), whereas a quoted or escaped space is STRING
(`823-832`). NextChar looks forward before FinalScan converts raw spaces
to strings. Python now carries that raw-space origin separately; EigenScript
already did. `0, 0` therefore fails the divisor check, while `0,\\ 0` groups.
The fourth-body normalizer also preserves FinalScan's evolving symbol types:
processed spaces/dashes become strings, grouping commas become empty,
ordinary comma runs stay one string, and repeated decimal points remain
literal (`zforscan.cxx:2057-2203`). Literal placement constraints for ordinary
numeric formatting are unchanged.

A live probe of 24 fourth-body codes covered raw/quoted/escaped spaces,
comma runs, grouping across literals, repeated points, percent signs, and
dash literals. All five rejections agreed; all 19 SUPPORT codes matched on
95 cells, 114 text-argument formulas and 152 number-argument formulas.
'''
p.write_text(s)
print('AUDIT-SITES-REFRESHED',len(rows))
