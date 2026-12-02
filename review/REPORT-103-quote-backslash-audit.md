# Quote and backslash audit for formatter repair 2

Scope: every quote/backslash reader in `verdict()` and the call graph of
`_fc_parse`, against vendored LibreOffice `d1b4743f`. Formula string quoting,
CSV quoting, and UI keyboard bindings are different input languages.

Implementation locations on the repaired tree (the table below gives the
corresponding vendored source lines and disposition):

| Reader | Python site | EigenScript site |
| --- | --- | --- |
| Quote toggle / combining parity | `tests/format_code_verdict.py:44` | `sheet.eigs:3437` |
| Quoted token / unmatched EOF | `tests/format_code_verdict.py:59` | `sheet.eigs:3486` |
| Backslash token / unmatched EOF / UTF-8 | `tests/format_code_verdict.py:69` | `sheet.eigs:3527` |
| Literal semicolon after splitting | `tests/format_code_verdict.py:93` | `sheet.eigs:3556` |
| Raw versus quoted/escaped space origin | `tests/format_code_verdict.py:88` | `sheet.eigs:3718` |
| Interior quoted/escaped literal constraints | `tests/format_code_verdict.py:169` | `sheet.eigs:3830` |
| Bracket-prefix handling | `tests/format_code_verdict.py:222` | `sheet.eigs:3486` |
| Dollar origin and refusal | `tests/format_code_verdict.py:243` | `sheet.eigs:3971` |
| Automatic-dollar quote state / literal numeric prefix | literal grammar unchanged | `sheet.eigs:3932`; `sheet.eigs:3997` |
| Fourth-body scanner rejection | `tests/format_code_verdict.py:203` | `sheet.eigs:3911` |
| Fourth-body normalization | `tests/format_code_verdict.py:246` | `sheet.eigs:3990` |
| Original/mutated terminal character | no display renderer | `sheet.eigs:3591` |
| Unsupported bare underscore/star | `tests/format_code_verdict.py:112` | `sheet.eigs:3583` |
| Whole-code scientific built-in lookup | no quote/backslash reader | `sheet.eigs:4303` |

| Site | Calc source and rule | Disposition |
| --- | --- | --- |
| Python `_split`; EigenScript `_fc_split` | `zformat.cxx:1677-1680,1809-1833`: every double quote toggles section quoting, including a quote preceded by backslash. `1480-1497`: only `;` tests parity of a contiguous backslash/underscore/star run. | Fixed independently: Python carries parity forward; EigenScript walks backward from each candidate separator. Neither imports or generates the other. |
| Python `_tokens` quote branch; EigenScript `_fc_lex` quote branch | `zforscan.cxx:823-827,938-944`: consume through the next quote; backslash has no escape role inside the string. `3259-3277`: strip an opening/closing pair only. | Closed strings already matched. Fixed EOF: preserve the opening quote and the entire remaining string instead of refusing it. Adjacent quote pairs are separate string tokens, rather than a double-quote escape. |
| Python `_tokens` backslash branch; EigenScript `_fc_lex` backslash branch | `zforscan.cxx:828-832,933-936`: outside quotes, consume the next character. `3259-3277`: a lone backslash is retained. | Fixed EOF: keep the final backslash. Preserve the existing UTF-8 character advance, including NBSP/U+200B; do not consume only their first byte. Calc uses UTF-16 units; adjacent literal units concatenate to the same UTF-8 display. |
| Python `_tokens` ordinary semicolon; EigenScript `_fc_lex` ordinary semicolon | `zforscan.cxx:919-929`: a nonseparator semicolon is a STRING. Only the earlier `ImpNextSymbol` pass owns boundaries. | Added literal semicolon tokenization within an already separated body. Previously the combined lexer could never reach this case after an escaped quote. |
| Python `_number` literal/interior-dash productions; EigenScript `_fc_number_section` interior literal check | `zforscan.cxx:1929-1954,1994-2031`; number fill at `zformat.cxx:4468-4777`: retained string symbols are interleaved with digits; a bare dash immediately after the decimal point has a separate placeholder meaning. | Permit retained quote and dash literals, keeping the decimal-dash refusal. This matches `0\\";0`, `\\"0;-0`, and the existing `0-0` observation. Other unimplemented interior literals remain outside the positive grammar; there is no fallback acceptance. |
| Python `_section` and `_tokens` bracket handling; EigenScript `_fc_lex` prefix handling | `zformat.cxx:1682-1686,1710-1806,1430-1462`; `zforscan.cxx:541-654`: prefixes have their own scanner and colour validation, not string escapes. | No quote/backslash escape is interpreted inside a prefix by either acceptor. Only canonical supported colours or the explicit `[$-409]` production can pass. A bracket in an ordinary body is refused. Thus `\\"0.00;[RED]-0.00` is rejected after the correct split, as in Calc; no quote-family blacklist was added. |
| Python `_section` dollar-origin check; EigenScript `_fc_parse` dollar-origin check and `_fc_auto_dollar` | `zforscan.cxx:1024-1046,1631-1635`; `zformat.cxx:5819-5898`: automatic dollar detection uses a third quote rule, from `GetQuoteEnd`/`IsInQuote`. | Existing bare-dollar refusal retained. Fixed the additional case where a doubled backslash precedes a quoted dollar-containing literal: the token scanner opens that quote, while automatic detection ignores it. Preserve the post-prefix raw body, detect this separately during the shared parse, and prefix optional rounded integer digits for a literal numeric section. Zero disappears; section four remains literal text. All 32 earlier bare-dollar refusals remain named and refused. |
| Python fourth-section production; EigenScript `_fc_parse` fourth-section normalization | `zforscan.cxx:1128-1188,2057-2074,2392-2468`; `zformat.cxx:1217-1219`: grouping looks past STRING tokens and is normalized before the caller forces the fourth type to TEXT. | Structural sampling found nine failures where quoted/escaped literals separated a comma from placeholders. Fixed the fourth-body normalization: retain raw string-token spellings for source character lookups, look through strings, and run grouping with unrestricted literal placement before joining the text. Ordinary numeric acceptance stays unchanged. |
| EigenScript `_fc_lex` final-semicolon checks | `zformat.cxx:1252-1275`: the first test reads the original final character, even inside a quote/escape; the text-hiding branch observes the mutated buffer. | Retained separately from section splitting. Corrected split bodies do not erase the original terminal character. The implied-empty and blank-only witnesses remain in the gates. |
| Unquoted `_` and `*` in the token pass | `zforscan.cxx:813-822,991-1005`: consume the following character, including a quote/backslash. | No body production: both acceptors refuse these controls. The section pass still uses their source combining parity; quoted/escaped `_` and `*` are ordinary strings. Width behavior remains outside the README claim. |
| `_fc_builtin_e` | This whole-code lookup is outside the vendored scanner and only recognizes the three measured scientific built-in spellings. | It never unquotes or unescapes a code; a quoted/escaped spelling cannot equal a built-in key. No alternate quote/backslash interpretation. |

The one-to-four-section quote family is matched, rather than refused. The
five fourth-position spellings whose **correct** split has five sections
retain the ruling's existing `sections-extra` refusal and are named with
their exact Calc text under `quote-section-overflow` in
`docs/format-known-differences.json`. The four position variants of
`\\"0.00;[RED]-0.00` are rejected by Calc too. These are the only quote-family
refusals in the new fixture. No blanket escaped-quote refusal exists.

Regression observations: 75 family codes × five formatted-cell values,
six text-argument formulas, and eight number-argument formulas all had
`differ=0`. The structural sampler additionally exposed nine fourth-body
grouping cases (`45` differences); replaying its same measured 750 codes
after the repair gave `cells=3750 differ=0`, `text-arg examined=4500 differ=0`,
and `number-arg examined=6000 differ=0`. Final live reruns and fault plants
are recorded in the round report.

## Fourth-body scanner state follow-up

The next structural sample drew `0;-0;0;#,,,#`, which Calc rejects before
the fourth type is forced to TEXT. Both acceptors now check the divisor
counter against subsequent placeholders (`zforscan.cxx:1964-1969`). The
sampled spelling and four sibling refusal controls are named in the known
difference document, explicitly as shared Calc rejections.

This also exposed an origin distinction: a raw space is DEL in Next_Symbol
(`zforscan.cxx:795-811`), whereas a quoted or escaped space is STRING
(`823-832`). NextChar looks forward before FinalScan converts raw spaces
to strings. Python now carries that raw-space origin separately; EigenScript
already did. `0, 0` therefore fails the divisor check, while `0,\ 0` groups.
The fourth-body normalizer also preserves FinalScan's evolving symbol types:
processed spaces/dashes become strings, grouping commas become empty,
ordinary comma runs stay one string, and repeated decimal points remain
literal (`zforscan.cxx:2057-2203`). Literal placement constraints for ordinary
numeric formatting are unchanged.

A live probe of 24 fourth-body codes covered raw/quoted/escaped spaces,
comma runs, grouping across literals, repeated points, percent signs, and
dash literals. All five rejections agreed; all 19 SUPPORT codes matched on
95 cells, 114 text-argument formulas and 152 number-argument formulas.

## Automatic-dollar quote helper follow-up

`GetQuoteEnd` is a third scanner, separate from both section boundaries and
token escapes. The [declarations at the same pinned commit](https://github.com/LibreOffice/core/blob/d1b4743f59aa401b340bb1d2c7993af8f266e9e2/include/svl/zformat.hxx#L403)
give its quote-helper defaults; the implementation is vendored at
`zformat.cxx:5819-5898`. An opening quote immediately following any
backslash is ignored by this helper, including after a doubled backslash.
The token scanner instead consumes that doubled backslash as one literal
backslash and opens the following quote. Thus a dollar inside the token's
quoted literal can still be detected by `Symbol_Division` as automatic
formatting (`zforscan.cxx:1024-1046,1631-1635`). The earlier bare-dollar guard
did not cover this case because the token's dollar is quoted.

A 12-code live probe found 132 differences. The formatter now preserves the
post-prefix raw body and computes this flag inside the shared parse, using
the helper's own quote rules. A literal numeric section on this path emits
optional rounded integer digits before its text; zero emits no digits.
The fourth body remains text. The Python literal acceptor stays unchanged;
these cases remain SUPPORT rather than acquiring a refusal. The 32 earlier
bare-dollar refusals stay refused.

The expanded live probe covered 65 codes, all four section positions,
colour/locale prefixes, closed and unclosed strings, and negative controls:
`cells=325 differ=0`, `text-arg examined=390 differ=0`, and
`number-arg examined=520 differ=0`. Four representative codes were also run
on all 548 differential values: `examined=2192 differ=0`. The structural
sampler now crosses its sequences with fresh dollar-containing literal
contexts and deals this additional family; a display-only sampler plant
removes the new automatic-detection rule.
