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

Measured known-difference codes: 390.
