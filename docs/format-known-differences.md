# Known formatter differences for #103

Every code outside the positive grammar is refused by `format_status` and
shows `#FMT`. A SUPPORT literal can correctly display the same text while
its status remains accepted. Calc displays the
codes in the [full measured list](format-known-differences.json). The list
contains raw code spellings and exact recorded text, with no normalization.
Its entries include width and locale probes measured only in the recording
environment. Both products reject the bounds `[COLOR0]0`, `[COLOR65]0` and
the TAB spelling `[COLOR\t5]0`; these are refusal controls, not differences.

The referee explicitly retains these differences:

Any section longer than 64 code points as written is now REFUSE, including
its prefixes and leading blanks. Calc displays these longer spellings that
the sheet refuses with `#FMT`:

* `0.` + 63..98 zeros (65..100 characters);
* `#,##0.` + 59..93 zeros (65..99 characters);
* quoted literals of 65..100 characters, including the quotes.

The rule applies to each section after `_split()`, so a multi-section code
whose total exceeds 64 remains eligible when every section fits. Beyond
these displayed spellings, Calc can truncate a decimal run at its 100-symbol
limit or reject grouping insertion near the limit. The sheet refuses the
overlong section before rendering rather than dropping written characters.

Code | Calc for text `each` | eigen-sheet
--- | --- | ---
`[COLOR05]0` | `each` | `#FMT`
`[COLOR 5]0` | `each` | `#FMT`
`[COLOR5 ]0` | `each` | `#FMT`
`[color 5]0` | `each` | `#FMT`
`0;-0;0;;` | `each` | `#FMT`
`0;-0;0;"t";` | `t` | `#FMT`
`0;-0;0;0;` | `0` | `#FMT`

For the four indexed-colour variants, Calc displays `1235`, `-1235`, `0`
and `45001` for the four recorded numbers. Leading zeros and any blank
inside an indexed bracket remain outside the formatter grammar.

Follow-up for #103: support additional Calc spellings by extending the
positive grammar and the independent formatter acceptor together.
Done when: each added production has live Calc witnesses, byte-exact
display comparisons, a discriminating red/restored plant, and zero
violations in the one-sided sweep and independent-seed SUPPORT sample.

The formatter also refuses **any section containing an unquoted, unescaped
`$` and no digit placeholder**, including sections which happen to match
Calc. This is the repair's deliberate safe over-refusal. Quoted `"$"`,
escaped `\$`, and numeric affixes such as `$0` remain eligible for SUPPORT.
The critic measured 32 codes of this shape: 26 differed before the repair
and six matched. Their spellings and exact Calc text are appended to the
full measured list under `critic-dollar`. Examples: `$` displays `1235$`
for 1234.5 in Calc, `-$` displays `-1235-$` for -1234.5, and `[COLOR9]#;$`
displays `1235$` for -1234.5. eigen-sheet refuses each code with `#FMT`.
Calc's detection skips a symbol immediately following a quote or backslash
(`tests/vendor/libreoffice-d1b4743f/zforscan.cxx:1024-1046,1631-1635`);
the formatter does not port that automatic-format path in this repair.

Measured known-difference codes: 425 (including six dollar over-refusal controls).

Scaling commas before an exponent (for example `?,,E+0`, `#,,E+0`,
`0,E+0`, `0.0,,,e-00`, and `0, " "E0`) are refusal controls: Calc also
rejects them. The rule covers any divisor-comma run before the exponent,
even with intervening literal text, any placeholder kind, either letter
case, any exponent sign or width, and any section position. Grouping
commas and quoted/escaped comma text are distinct from divisors.

The structural sample also drew `0;-0;0;#,,,#`. Calc rejects it: ScanFormat
checks a placeholder after a scaling-comma run before the caller forces
section four to TEXT (`zforscan.cxx:1964-1969`; `zformat.cxx:1217-1219`).
It is now REFUSE in both acceptors, as are the measured refusal controls
`0;-0;0;0,,0`, `0;-0;0;0,,""0`, `0;-0;0;0, 0`, and `0;-0;0;0, ""0`.
These are shared rejections, not Calc-displayed differences. In contrast,
`0;-0;0;0,\ 0` remains SUPPORT: its escaped blank is a STRING and is skipped
by NextChar, while a raw blank is still a DEL at that point in the scan.

The quote repair matches the accepted one-to-four-section family, including
`\";`, `0\";0`, `\"0;-0`, and `\"\";0`. Quote-only `"` and `0-0` now
match Calc and have been removed from the difference list. The five new
`quote-section-overflow` entries acquire a fifth section under Calc's actual
split; they retain the ruling's four-section refusal rule. Their exact
spellings and Calc text are in the JSON list. No quote-specific refusal was
added. The four `\"0.00;[RED]-0.00` position variants are rejected by Calc
as well and are refusal controls, rather than known differences.

## Subnormal formula literals (#109)

Calc 24.2.7.2 refuses `=1E-308` and `=4.9E-324` with `Err:502` when it
reads the formula. eigen-sheet accepts these literals as finite IEEE 754
subnormal values and displays `1E-308` and `5E-324` in General format.
Its existing numeric reader accepts subnormals; this display repair keeps
that reader policy. Matching Calc's formula-read refusal is outside this
repair. The corresponding `General` entry in the JSON list records this
formula-literal difference separately from the 425 format-code records.

Reproduce all these observations with
`python3 tests/issue_109_tiny_general.py --record receipts.json`.
The script writes the formulas to XLSX, recalculates them with local Calc,
and records Calc's displayed text through the shown-text CSV filter alongside
eigen-sheet's displayed text.
