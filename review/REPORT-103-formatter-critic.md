# Blind critic: formatter round of eigen-sheet #103 at c25507ecea8699e5a5e4ec0689fe6ebf6723bfb1

VERDICT: FAIL. REJECT at c25507ecea8699e5a5e4ec0689fe6ebf6723bfb1.

The ruling's first stop fired: "On the critic's own seed, a SUPPORT code's formatter text
differs from live Calc."

The sample is my own criterion-4 sample, drawn under fixed seeds 777001 and 777002 by
`review/es103-formatter-critic-evidence/mygen.py` and `mygen2.py`. It holds 782 codes. All
are `verdict()==SUPPORT` and none is in the TSV; `run_support.py` asserts both. Each code went
into its own fresh Calc document through the builder's own
`format_code_support_sample.check` route, with num+text values.

Observed:

    own-codes=782
    sha=0a20bbc9d1876886
    format_code_support_sample: codes=782 cells=3910 differ=72
    examined=782 differ=72 seconds=154.5

The 27 failing codes (full lines in `review/es103-formatter-critic-evidence/own-support-calc.txt`):

    "$"  "-$"  ";$"  "\;$"  "  $"  "\" \"  $"  "$​+"  "$;\"\\\""  "$;\\-?"  "$\" \""
    "$\"\""  "$\\ "  "$\\0\\x\"each\"\"#FMT\""  "-$\\E \\ "  "$\"E\""  "$\"#FMT\"$"
    "$;\t 0."  "$\"x\"​-"  "$\"x\";"  "\\0$"  " \"a;b\"\\x$"  "[COLOR1]$;\"\\\""
    "[COLOR17]\t$"  "[COLOR9]#;$"  "[RED])?;\\ $"  "[ RED]\\0$"  "?,,E+0"

**Family 1: 26 codes.** Each has a section with an unquoted `$` and no digit placeholder.
Calc shows the number in front of the text and eigen-sheet does not:

    DIFF SUPPORT code="$" value=1234.5 eigen="$" calc="1235$"
    DIFF SUPPORT code="-$" value=-1234.5 eigen="-$" calc="-1235-$"
    DIFF SUPPORT code="\;$" value=1234.5 eigen=";$" calc="1235;$"
    DIFF SUPPORT code="[COLOR9]#;$" value=-1234.5 eigen="$" calc="1235$"

- Not every code of that shape differs. Of the 32 sampled codes with such a section, 26
  differ and 6 match: `"each"$`, `\;" "$`, `"each"$)`, `\-"\"$"E"`, `"E"$"#FMT"`, and
  `; #;[RED]$` for value 0.
- So the boundary is the observed one, not a mechanism I have confirmed.
- A second route, my own UNO probe with a formula cell `=1234.5`, agrees: `$` shows `1235$`,
  `-$` shows `1235-$`.

**Family 2: scaling commas before an exponent.**

    DIFF SUPPORT code="?,,E+0" value=1234.5 eigen="1E+3" calc=null

- Calc rejects `?,,E+0`, `#,,E+0` and `0,E+0` with `MalformedNumberFormatException`
  (probe, `calc-probe.json`).
- For each of the three, `verdict()` is SUPPORT and eigen-sheet's `format_status` is
  `accepted`, displaying `1E+3` on 1234.5. This was probed directly for all three.

`tests/format_code_verdict.py` is new in `e41868f..c25507ec`, so this round's grammar admits
both families. For these codes `verdict()` and `format_status` agree with each other, which
is why the one-sided sweep cannot see them.

## LARGEST GAP

The grammar marks SUPPORT a section that has an unquoted `$` and no digit placeholder, but
Calc puts the number in front of it.

- Input: `set_format` code `$` on a cell holding 1234.5.
- eigen-sheet shows `$`, with `format_status` `accepted`. LibreOffice 24.2.7.2 shows `1235$`.
  25 more sampled codes behave the same way.
- The builder's sampler `candidate()` never emits `$` outside a numeric affix position, and
  never a comma right before `E`, so a new seed on it cannot reach either family. My rerun of
  it with seed 5150501 was `differ=0`.
- The ruling offers two fixes:
  - narrow `verdict()` and the formatter, so that these codes become REFUSE and are listed
    as known differences. A safe over-refusal would be any section with an unquoted `$` and
    no digit placeholder, and any comma directly before an exponent;
  - or port Calc's display, with TSV rows.
- Then rerun criterion 4 on a generator other than `candidate()`.

## LAYER

The gap is in the feature: the positive grammar in `verdict()`, which the formatter mirrors,
admits codes where Calc's display differs.

Under it there is a second gap in the oracle: the criterion-4 sampler cannot draw these
shapes, so its zero did not reach them.

The brief names no previous-round gap, so I cannot say whether the layer is the same.

## BLOCKING

- Criterion 7 fails: 72 differing cells on my own SUPPORT sample. This is the ruling's
  first listed stop.

## ACCEPTANCE

Status of each criterion:

- **Criterion 1: VERIFIED.**
  - A full `diff_vs_format.py` run at the head returned rc=0, with `bar-only: examined=6550
    status-violations=0 differ=0`, `cross sample examined=59184 differ=0` and `live ...
    examined=448 differ=0`.
  - Totals: `examined=123822` `differ=0`.
- **Criterion 2: VERIFIED.**
  - `format_code_calc.py --check`, run in a scratch copy, printed
    `rows=4419 rejected=309 SAME`, `twins=8 cells=36 differ=0` and
    `metadata codes=954 differ=0`. The TSV was unchanged afterwards (cmp).
  - The TSV at `40bc0c20` (2,180 rows), `5365f52f` (2,940) and `e41868f` (4,004) is each an
    in-order, byte-identical subsequence of the head.
  - Plant: changing one byte of an old row in a copy of the head turns the check False.
- **Criterion 3, by reading: VERIFIED.**
  - Every display path calls `_fc_format` (sheet.eigs:4260), which calls `_fc_parse` once
    and returns `{status, display}`. The paths:
    - `format_status`, mode 2 (:4281);
    - text cells, mode 1 (:4310, :4327);
    - Boolean cells, mode 3 (:4314);
    - numeric cells, mode 0 (:4319, :4324);
    - `TEXT()`, mode 0 with state (:2154, :4295).
  - No other caller of `_fc_parse` or `_fc_lex` exists.
  - `_fc_builtin_e of code` (:4137) is an equality test against three built-in scientific
    spellings. It feeds only the scientific renderer and cannot change status.
- **Criterion 3(a)/(b) sweep: VERIFIED.**
  - Seed 4242424, 25,000 codes:
    `verdicts Counter({'REFUSE': 19436, 'SUPPORT': 5564})`,
    `cells=250000 checked=250000`,
    `examined=25000 status-violations=0 refused-display-violations=0`.
  - My own atom distribution, 4,800 codes:
    `examined=4800 status-violations=0 refused-display-violations=0`.
  - Atom assertion plant: dropping `\;` from `mandatory_atoms()` makes `alphabet()` raise
    AssertionError at line 75. Restored after.
- **Criterion 4 (builder's sampler): VERIFIED on its own population.**
  - Seed 5150501, 600 codes, `--hide-tsv`: `codes=600 cells=3000 differ=0`, with 24 held-out
    SUPPORT codes forced in.
  - Builder seed 10320261203, 750 codes: `codes=750 cells=3750 differ=0`.
- **Criterion 5: VERIFIED.**
  - The 44 held-out codes are in every sweep sample, at 0/0.
  - In the `--hide-tsv` Calc run, the 24 held-out SUPPORT codes were forced in, among them
    the 4 literal witnesses, `0 0`, the blank-only sections and the terminal `\;`, with differ=0.
- **Criterion 6: VERIFIED.** Plants ran in a `git archive` scratch copy and every file was
  restored (cmp).
  - My mechanism plants:

    | Plant | Result |
    | --- | --- |
    | P1: delete the leading-zero check (`[COLOR05]0` accepted) | red, 10 status violations |
    | P2: bound `<=65` | `[COLOR65]0` red |
    | P3: `k>=6`, so status refuses `[COLOR5]0` | red |
    | P4: `verdict()` strips TAB | `[COLOR\t5]0` red |
    | P5a, divergence 1: accepted codes display `#FMT` | `diff_vs_format --bar-only` `differ=2271` |
    | P5b: the P5a mutant under the sweep | green, by design (control) |
    | P6a, divergence 2: TEXT() reverted to coerce-first | `TEXT("each",<refused>)` shows `#VALUE!`, red |
    | P6b: refused display changed to `"#FMT "` | red |
    | P7: sweep infers status from display | red only on the four literal witnesses (8/8/8/9 lines) |
    | P8: sweep skips `#FMT` | `AssertionError: (267, 500, 500)` |
    | P9: allow a fifth section | `0;-0;0;;` red |

  - Restored control: `examined=9 ... 0 0`.
  - The builder's `format_code_plants.py`, rerun in the scratch copy, gave
    `plants=13 red=13 restored=13 failed=0`. That covers X2, X3, X4, bounds 1..65 and 1..99,
    and empty-fourth-separator.
- **Criterion 7: REFUTED.**
  - My own SUPPORT sample against live Calc (seeds 777001 and 777002, 782 codes) gave
    `differ=72`. Counterexample: code `$` on 1234.5 shows `$`; Calc shows `1235$`.
  - The 3(a)/3(b) half holds at 0/0.
- **Criterion 8: REFUTED, as a consequence of criterion 7.**
  - The README and the change note use the ruling's permitted wording. The forbidden phrases
    ("closed", "complete", "reads codes the way Calc reads them", "refuses what Calc
    refuses", "currency") are absent, and the amended refusal sentence is present.
  - The sentence "For codes that verdict() marks SUPPORT, eigen-sheet shows Calc's displayed
    text byte for byte" is false only because the grammar is too wide. Fix the grammar, not
    the README.
- **Section B: VERIFIED.** `format_code_classes.py` printed `all sets examined` and
  `codes with exactly one verdict: examined=954 derived=954`. The `code_verdicts()==verdict()`
  equality runs over 954 codes; the ruling's count of 879 has grown since.
- **Section C: VERIFIED.**
  - All 64 `[COLORn]` have num+text TSV rows.
  - The known-difference list names `[COLOR05]0`, `[COLOR 5]0`, `[COLOR5 ]0` and
    `[color 5]0`, and lists `[COLOR0]`, `[COLOR65]` and `[COLOR\t5]` as controls.
- **Section D: VERIFIED.**
  - The doc's `sections-extra` row (docs/format-code-syntax.md:150) lists the three codes
    as REFUSE.
  - The known-difference list carries `each`, `t` and `0`.
- **Section E: VERIFIED by grep.**
  - docs/format-code-syntax.md:594-596 names GetColor's strip and `zformat.cxx:1101-1104`.
  - "closed" does not occur.
- **Regressions: VERIFIED.**
  - `behaviour_table.py --check`: `rows=2694 same-as-main=2459 listed-changes=235 differ=0`.
  - `bash tests/test_smoke.sh`: rc=0.
  - `format_code_status.py`: `examined=12 differ=0`.

## Question for the referee (measured, not ruled)

`=TEXT("each","0")` shows `#VALUE!`; Calc shows `each`.

- My probe found the same on all 200 of my SUPPORT codes. Calc shows `""` for `0;-0;0;` and
  `t` for `0;-0;0;"t"`.
- It predates this round: `#VALUE!` appears identically at `40bc0c20` and `e41868f`.
- No criterion compares TEXT() on a text argument:
  - the bar and criterion-4 samples use the cell position;
  - the cross uses numbers only;
  - 3(b) checks refused codes only.
- The README sentence sits under "`set_format` / `TEXT`". Whether the SUPPORT claim covers
  `TEXT()` on text is a bar question for the referee.
- Boolean formula cells show `TRUE`/`FALSE` under a format in both products. The positive
  control is `=1+1` under `0.00`, which shows `2.00`.

## UNVERIFIED / NOT CHECKED

- Hosted CI on the head; I ran everything locally.
- Locales other than en-US, and fill widths (outside the claim).
- TEXT() with numeric values on SUPPORT codes outside `diff_vs_format`'s cross population.
- Byte-exactness of each of the 390 known-difference entries against Calc (I checked presence only).
- The exact rule Calc uses for the `$` family; I report only the observed boundary.
- The builder's reports and critic files: not read before this verdict.

Evidence: `review/es103-formatter-critic-evidence/` (generators, the runner, the own-sample
Calc records and DIFF lines, the Calc probe, the sweep summary, the plant log).

— blind critic (Claude Opus 5.5)
