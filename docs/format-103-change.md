# Number-format changes in #103

The Python `verdict(code)` recognizer is a positive grammar independent of
EigenScript's formatter parser. The formatter accepts the literal, numeric,
percent, exponent, section, colour and numeric-date productions described in
[the syntax bar](format-code-syntax.md). Codes outside that grammar are
refused and show `#FMT` in formatted cells and TEXT().

`format_status of code` reports `accepted` or `refused`. Status and displayed
text come from one `_fc_format` entry point and its single `_fc_parse` call;
renderers receive parsed sections. The scientific built-in spelling lookup
is stored with those sections. Status never comes from comparing display
text with an error token. The four literal `#FMT` witnesses remain accepted
and have permanent Calc measurements under the literal TSV key.

The repairs follow these vendored rules:

- Section splitting is separate from token scanning. `ImpNextSymbol`
  toggles on every double quote, including after a backslash
  (`zformat.cxx:1677-1680,1809-1833`). Only semicolons test the odd/even
  combining run (`1480-1497`). The independently written Python and
  EigenScript splitters follow this rule. Their token passes then consume
  escapes and quoted strings (`zforscan.cxx:823-832,933-944`). At EOF, an
  opening quote or a lone backslash remains literal (`3259-3277`). The
  [quote/backslash audit](../review/REPORT-103-quote-backslash-audit.md)
  lists every relevant reader and its disposition.
- Leading U+0020 and bracket-start blanks: `zformat.cxx:1698-1702,1734-1738`.
  Retained TAB, NBSP and U+200B are passed as literal body text, preserving
  UTF-8 bytes.
- Prefixes and numeric bodies: `zforscan.cxx:823-840,1811-2468` and the
  corresponding fill routines in `zformat.cxx:4468-4777`. Interior blanks
  and combining semicolon/backslash literals remain in the body.
- Implied empty sections use the original raw final semicolon at
  `zformat.cxx:1252-1269`. Text hiding uses the mutated-buffer #83510 rule
  at `1271-1275`, keeping scanned blank-only sections distinct from implied
  empty sections.
- The fourth body is typed as text at `zformat.cxx:1217-1219`, after
  ScanFormat canonicalizes grouping at `zforscan.cxx:2392-2468`. The seeded
  sample's grouping regression is recorded in `format_code_sampled.json`.
  `PreviousChar`/`NextChar` look past string tokens
  (`zforscan.cxx:1128-1188,2057-2074`). Nine further fourth-body regressions
  found by structural sampling have measured rows; raw token spellings are
  retained for those character lookups before the fourth body becomes text.
  A subsequent sample found `0;-0;0;#,,,#`, rejected by Calc. The independent
  acceptors now retain FinalScan's divisor check even in section four
  (`zforscan.cxx:1964-1969`). Raw spaces keep their DEL origin until scanned;
  quoted/escaped spaces are STRING, which NextChar skips. A 24-code live
  probe covers that distinction and the fourth body's evolving string,
  decimal-point and comma-run states. Shared rejections are named as controls
  in the known-difference document.
- Indexed-colour acceptance follows the referee's stricter canonical
  spelling rule: exactly `[COLORn]`, with decimal n in 1..64. Calc's own
  looser spelling uses GetColor stripping at `zforscan.cxx:610,624` and
  the caller rewrite at `zformat.cxx:1101-1104`; its additional accepted
  spellings remain known formatter refusals.
- More than four sections, including `0;-0;0;;`, `0;-0;0;"t";` and
  `0;-0;0;0;`, remain refused under the sections-extra row.
- A section with an unquoted, unescaped `$` and no placeholder is refused,
  including fourth sections. This is deliberate over-refusal: the automatic
  path in `zforscan.cxx:1024-1046,1631-1635` treats a preceding quote or
  backslash specially. All 32 critic spellings are listed as known
  differences, including the six cases that previously matched Calc.
- Automatic `$` detection has its own quote rules
  (`zformat.cxx:5819-5898`, `zforscan.cxx:1024-1046,1631-1635`). A doubled
  backslash followed by a quoted dollar-containing literal can take that
  path even though the dollar is inside a STRING token. The shared parse
  retains the post-prefix raw body to detect this separately and emits
  optional rounded integer digits before its literal numeric section;
  zero disappears. Section four remains text. These literal codes remain
  SUPPORT, with 65 direct Calc cases and a 548-value cross check recorded;
  the earlier bare-dollar refusals remain refused.
- Scaling commas before an exponent are refused. FinalScan's divisor count
  survives the exponent (`zforscan.cxx:2137-2147,1849-1868`) and makes its
  first digit fail the check at `1964-1969`. Grouping commas remain allowed.
- An escaped character carries its UTF-8 continuation bytes with it, matching
  `Next_Symbol`'s `SsGetChar` at `zforscan.cxx:828-832,933-936`. The new
  full-alphabet sample found eight escaped NBSP/U+200B cases; all eight have
  measured Calc rows and remain SUPPORT.

The amendment also requires refusal to be determined before TEXT() value
coercion. Every formatted numeric, text and Boolean cell path obtains its
result from the common entry point. Existing accepted Boolean displays are
preserved; refused codes cannot bypass the formatter through that path.

Criterion 4b adds TEXT() text arguments. Calc first tries numeric conversion
and then uses text formatting for nonnumeric strings, including empty text
(`interpr1-text.cxx:23-103`, excerpt of `ScText` at upstream
`interpr1.cxx:9868-9948`). The shared entry point now takes that text fallback
without setting a value error; numeric strings such as `12` still use numeric
formatting. Refusal is decided before either path. Cell display is unchanged.

The TSV records direct Calc formulas under `text-arg:literal` and
`text-arg:cell` value tags for `each`, empty text and `12`. These are separate
measurements from formatted cells; for example a text cell containing `12`
keeps its text while TEXT() can format it as a number. A referenced empty
text is stored with `=""`, so it remains text rather than a blank cell.
`number-arg` tags also measure the four numbers in both positions. Every
SUPPORT code in the original TSV and both original 750-code samples is
measured in its own fresh Calc document. The sample manifest preserves the
codes drawn with seeds 10320261203 and 10320261204 before these append-only
observations were added. Replaying those two original samples retains their
original cell-population exclusions; new seeds exclude every TSV code,
including the new formula observations. Other text arguments are not claimed.

The [known-difference list](format-known-differences.md) records the measured
Calc-displayed spellings that this grammar refuses, with a Done-when for
additional support. No original Calc row was edited. The old 2,180, 2,940 and
4,004, 4,419 and 4,459 rows are checked as byte-identical subsequences.

The current SUPPORT check has three proposal populations, each drawing 750
fresh codes outside every TSV code, including formula measurements.
`candidate()` composes numeric, literal, date, colour and section
productions, under seed 10320261213. The second generator uses the one-sided sweep's 691 atoms,
derived from the vendored character groups and keyword table plus the
required adversarial atoms, under seed 10320261214. It concatenates atoms
without consulting the grammar, then retains only SUPPORT codes outside
the TSV. Half its proposals draw uniformly from all atoms; half draw from
their single-character subset to balance the many indexed-colour atoms.
Geometric length has no fixed cap. Consequently every finite concatenation
of the full alphabet is reachable, including quote, escape, separator and
exponent combinations absent from `candidate()`. Each run asserts that all
691 atoms were drawn. This does not mean that a finite 750-code sample
exhausts the combinations. The third generator, seed 10320261215, deals all
121 ordered pairs and 1,331 ordered triples over double quote, backslash,
semicolon, `[`, `]`, `_x`, `*x`, `@`, `E+`, comma and `$`. Each sequence is
crossed with digit masks, literals, and section contexts before SUPPORT
filtering. Every order appears among the proposals; the 750 accepted codes
sample that larger population. The structural draw first deals up to eight
eligible codes from each of the four regression-family strata, then fills
the remaining places from the general pool. It also deals the newly found
quoted automatic-dollar family, using fresh literal contexts. This keeps an accepted rare
family in the live sample as measured examples leave the pool; re-admitted
refused families are dealt too. Proposal and selected-code family counts are
printed separately. With `--hide-tsv`, the 24 accepted past findings
are forced into a separate held-out recall run.

The full-alphabet sampler first found 40 differing cells in eight escaped
NBSP/U+200B codes. Those cases now have TSV rows and a character-consumption
repair; the sampler is retained independently of that repair.
