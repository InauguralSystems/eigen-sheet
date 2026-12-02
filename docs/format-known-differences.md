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

Measured known-difference codes: 422 (including six over-refusal controls).

Scaling commas before an exponent (for example `?,,E+0`, `#,,E+0`,
`0,E+0`, `0.0,,,e-00`, and `0, " "E0`) are refusal controls: Calc also
rejects them. The rule covers any divisor-comma run before the exponent,
even with intervening literal text, any placeholder kind, either letter
case, any exponent sign or width, and any section position. Grouping
commas and quoted/escaped comma text are distinct from divisors.
