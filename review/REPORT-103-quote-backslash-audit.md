# Quote and backslash audit for formatter repair 2

Scope: every quote/backslash reader in `verdict()` and the call graph of
`_fc_parse`, against vendored LibreOffice `d1b4743f`. Formula string quoting,
CSV quoting, and UI keyboard bindings are different input languages.

| Site | Calc source and rule | Disposition |
| --- | --- | --- |
| Python `_split`; EigenScript `_fc_split` | `zformat.cxx:1677-1680,1809-1833`: every double quote toggles section quoting, including a quote preceded by backslash. `1480-1497`: only `;` tests parity of a contiguous backslash/underscore/star run. | Fixed independently: Python carries parity forward; EigenScript walks backward from each candidate separator. Neither imports or generates the other. |
| Python `_tokens` quote branch; EigenScript `_fc_lex` quote branch | `zforscan.cxx:823-827,938-944`: consume through the next quote; backslash has no escape role inside the string. `3259-3277`: strip an opening/closing pair only. | Closed strings already matched. Fixed EOF: preserve the opening quote and the entire remaining string instead of refusing it. Adjacent quote pairs are separate string tokens, rather than a double-quote escape. |
| Python `_tokens` backslash branch; EigenScript `_fc_lex` backslash branch | `zforscan.cxx:828-832,933-936`: outside quotes, consume the next character. `3259-3277`: a lone backslash is retained. | Fixed EOF: keep the final backslash. Preserve the existing UTF-8 character advance, including NBSP/U+200B; do not consume only their first byte. Calc uses UTF-16 units; adjacent literal units concatenate to the same UTF-8 display. |
| Python `_tokens` ordinary semicolon; EigenScript `_fc_lex` ordinary semicolon | `zforscan.cxx:919-929`: a nonseparator semicolon is a STRING. Only the earlier `ImpNextSymbol` pass owns boundaries. | Added literal semicolon tokenization within an already separated body. Previously the combined lexer could never reach this case after an escaped quote. |
| Python `_number` literal/interior-dash productions; EigenScript `_fc_number_section` interior literal check | `zforscan.cxx:1929-1954,1994-2031`; number fill at `zformat.cxx:4468-4777`: retained string symbols are interleaved with digits; a bare dash immediately after the decimal point has a separate placeholder meaning. | Permit retained quote and dash literals, keeping the decimal-dash refusal. This matches `0\\";0`, `\\"0;-0`, and the existing `0-0` observation. Other unimplemented interior literals remain outside the positive grammar; there is no fallback acceptance. |
| Python `_section` and `_tokens` bracket handling; EigenScript `_fc_lex` prefix handling | `zformat.cxx:1682-1686,1710-1806,1430-1462`; `zforscan.cxx:541-654`: prefixes have their own scanner and colour validation, not string escapes. | No quote/backslash escape is interpreted inside a prefix by either acceptor. Only canonical supported colours or the explicit `[$-409]` production can pass. A bracket in an ordinary body is refused. Thus `\\"0.00;[RED]-0.00` is rejected after the correct split, as in Calc; no quote-family blacklist was added. |
| Python `_section` dollar-origin check; EigenScript `_fc_parse` dollar-origin check | `zforscan.cxx:1024-1046,1631-1635`; `zformat.cxx:5819-5898`: automatic dollar detection uses `GetQuoteEnd`/`IsInQuote`, whose escape rules differ from the section splitter. | Existing deliberate refusal retained for a bare dollar with no digit placeholder. Quoted and escaped dollars retain their literal origin; numeric dollar affixes stay eligible. The 32 previously measured dollar codes remain named in the known-difference list. |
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
