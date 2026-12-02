# Blind critic r2: formatter round of eigen-sheet #103 at ba065b2d57e88c8cfff8720fee0e6b3d11b969f2

VERDICT: FAIL. REJECT at ba065b2d57e88c8cfff8720fee0e6b3d11b969f2.

The ruling's first stop fired: "On the critic's own seed, a SUPPORT code's formatter text
differs from live Calc."

I drew 600 SUPPORT codes from the builder's own full-alphabet sampler on my seed 73310977.
The call was `sample_codes(73310977, 600, False, "alphabet")`, and none of the codes is in
the TSV. I ran them through the builder's `format_code_support_sample.check` route in
200-code chunks. Each code gets a fresh Calc document, with num+text cells plus the 4b
`text-arg` and `number-arg` `TEXT()` formulas, both literal and from a cell. Chunk 3 printed:

    own-codes=200 sha=0e9ee8bfe318d54a
    DIFF SUPPORT code="\\\"(;" value=1234.5 eigen="\"(" calc="\"(;"
    DIFF SUPPORT code="\\\"(;" value=0 eigen="\"(" calc="\"(;"
    DIFF SUPPORT code="\\\"(;" value=45000.75 eigen="\"(" calc="\"(;"
    format_code_support_sample: codes=200 cells=1000 differ=3
    DIFF text-arg code="\\\"(;" value=text-arg:literal:"12" eigen="\"(" calc="\"(;"
    DIFF text-arg code="\\\"(;" value=text-arg:cell:"12" eigen="\"(" calc="\"(;"
    DIFF number-arg code="\\\"(;" value=number-arg:literal:1234.5 eigen="\"(" calc="\"(;"
    ...
    text-arg examined=1200 differ=2
    number-arg examined=1600 differ=6
    examined=200 differ=11 seconds=75.2

The failing code is the four characters `\"(;`: an escaped quote, `(`, and a section
separator. For it, `verdict()` is SUPPORT and eigen-sheet's `format_status` is `accepted`
(`logs/family-status.log`: `"\\\"(;" ('accepted', '"(')`).

## The family: after an escaped quote, Calc's section splitter and eigen-sheet's disagree about `;`

**Mechanism, from the vendored source.** `SvNumberformat::ImpNextSymbol` splits a code
into sections (`tests/vendor/libreoffice-d1b4743f/zformat.cxx:1677-1680, 1809-1833`).
- In `SsStart` and `SsGetString`, every `"` enters `SsGetQuoted`, and nothing checks for a
  preceding backslash. Only `;` gets the `IsCombiningSymbol` check.
- So in Calc, `\"` flips the splitter's quote state. From that point on Calc's idea of
  which `;` are separators is the inverse of eigen-sheet's, until the next `"`.
- `verdict()._split` and eigen-sheet's splitter both skip `\"` as an escape.
- Both directions differ:
  - an unquoted `;` after `\"` is a literal in Calc but a separator in eigen-sheet;
  - a quoted `";"` after `\"` is a separator in Calc but a literal in eigen-sheet.

**Direction 1: `\"` and then an unquoted `;`.** I hand-built 13 codes. All are SUPPORT,
none is in the TSV, and eigen-sheet's status for each is `accepted`
(`logs/family-escquote.log`, `family-escquote-calc.tsv`, `logs/family-status.log`):

    own-codes=13 sha=ec7135f6dd89444e
    DIFF SUPPORT code="\\\";" value=1234.5 eigen="\"" calc="\";"
    DIFF SUPPORT code="\\\"0;-0" value=1234.5 eigen="\"1235" calc="\"123;-5"
    DIFF SUPPORT code="0\\\";0" value=1234.5 eigen="1235\"" calc="123\";5"
    DIFF SUPPORT code="\\\"0;\"x\"" value=-1234.5 eigen="x" calc="-\"1235;x"
    DIFF SUPPORT code="0;\\\";0" value=-1234.5 eigen="\"" calc="\";1235"
    DIFF SUPPORT code="\"a\"\\\";0" value=1234.5 eigen="a\"" calc="a\";1235"
    DIFF SUPPORT code="0;-0;\\\";" value=0 eigen="\"" calc="\";"
    DIFF SUPPORT code="\\\"0.00;[RED]-0.00" value=1234.5 eigen="\"1234.50" calc=null
    format_code_support_sample: codes=13 cells=65 differ=29
    text-arg examined=78 differ=18
    number-arg examined=104 differ=56
    examined=13 differ=103 seconds=7.7

- 9 of the 13 differ: `\"(;` again, plus 8 more.
- Calc rejects `\"0.00;[RED]-0.00` outright.
- The 4 that match are the ones the mechanism predicts:
  - `\"0`, `0\"` and `\"(` have no `;`;
  - in `\"\";0`, the second quote closes the region before the `;`.

**Direction 2: `\"` and then a quoted `";"`.** All 5 of 5 SUPPORT codes differ
(`logs/family-quoted.log`, `family-quoted-calc.tsv`):

    DIFF SUPPORT code="\\\"\";\"" value=1234.5 eigen="\";" calc="\"\""
    DIFF SUPPORT code="\\\"0\";\"" value=1234.5 eigen="\"1235;" calc="\"1235\""
    DIFF SUPPORT code="\\\"\";\"0" value=-1234.5 eigen="-\";1235" calc="\"0"
    DIFF SUPPORT code="0;\\\"\";\"" value=0 eigen="0" calc="\""
    DIFF SUPPORT code="\\\"0\";\"0" value=1234.5 eigen="\"123;5" calc="\"1235\""
    format_code_support_sample: codes=5 cells=25 differ=18
    text-arg examined=30 differ=8
    number-arg examined=40 differ=36
    examined=5 differ=62 seconds=4.6

**A second, independent channel agrees.** `uno_probe.py` uses its own profile under
`/tmp/es103-fc2/` and one fresh document per code, with a `setValue` cell and a
`=TEXT(1234.5;...)` formula (`logs/uno-probe.log`). Values are 1234.5, -1234.5 and 0:

    "\\\";" ["\";", "", "\";"] TEXT: "\";"
    "0\\\";0" ["123\";5", "-123\";5", "0\";0"] TEXT: "123\";5"
    "\\\"(;" ["\"(;", "", "\"(;"] TEXT: "\"(;"
    "\\\"\\\";0" ["\"\"", "1235", "\"\""] TEXT: "\"\""
    "\\\"0.00;[RED]-0.00" REJECTED com.sun.star.util.MalformedNumberFormatException

**Where the samples stand.** I counted codes where an escaped quote changes the split
(`\"` with a later `;`):
- the builder's pinned samples, seeds 10320261203 and 10320261204: 0;
- my sweep's 4,315 SUPPORT codes: 0;
- my `mutgen` 600: 0;
- my alphabet 600: 1, the code that failed.

## LARGEST GAP

`verdict()` marks SUPPORT codes in which an escaped quote `\"` is followed by any `;`.
Calc's section splitter ignores the backslash and treats that `"` as opening a quote. So
Calc and eigen-sheet put the section boundaries in different places.

- **Reproducing input:** `set_format` code `\";` (backslash, quote, semicolon) on a cell
  holding 1234.5.
  - eigen-sheet shows `"`, with `format_status` `accepted`.
  - LibreOffice 24.2.7.2 shows `";`.
  - `TEXT(1234.5;"\"";")` also shows `";` in Calc.
- **More inputs:**
  - `0\";0` shows `1235"` in eigen-sheet and `123";5` in Calc.
  - `\"0";"` shows `"1235;` in eigen-sheet and `"1235"` in Calc.
  - `\"0.00;[RED]-0.00` is rejected by Calc but shown by eigen-sheet.
- **Fix, as with last round's families:**
  - **Narrow:** refuse, in both `verdict()` and `_fc_parse`, any code that contains an
    unquoted `\"` and any later `;`, quoted or not. List the codes Calc displays as known
    differences.
  - **Port:** make the section split follow `ImpNextSymbol`'s quoting, with TSV rows.
  - In either case, add a sampler arm or plant that draws `\"` plus `;`, so the repair is
    guarded.

## LAYER

**Feature.** The positive grammar in `verdict()`, which the formatter mirrors, admits codes
whose Calc display differs.

This is the **same layer as last round's gap** (`review/REPORT-103-formatter-critic.md`:
the grammar admitted the bare-`$` and comma-before-E families), and the same shape: the
grammar and the formatter agree with each other, so the one-sided sweep cannot see it, and
only the live-Calc sample can.

**Under it, the oracle:**
- The full-alphabet sampler can draw this family, and did once in my 900 alphabet codes.
  The builder's pinned 750 drew none, so its zero did not cover the family.
- For last round's comma-before-E repair, I measured that both samplers drew zero
  newly-admitted codes across seeds 5550001 to 5550003 × two samplers × 300 (plant P4).
  Only the fixed witness list in the CI-wired `format_code_status.py` guards it.

## BLOCKING

- **Criterion 7:** `differ=11` on my own seed from the builder's full-alphabet sampler, at
  code `\"(;`. A further 8 + 5 hand-built codes of the same family differ, on two Calc
  channels. This is the ruling's first listed stop.

## ACCEPTANCE

### Criterion 1: VERIFIED

Full `tests/diff_vs_format.py` with live Calc, in a pristine `git archive` copy of the head
(`logs/diff_vs_format.log`):

    bar-only SUPPORT examined=2328 differ=0
    bar-only REFUSE examined=4262 differ=0
    bar-only: examined=6590 status-violations=0 differ=0
    text-arg examined=12042 differ=0
    number-arg examined=16056 differ=0
    cross sample examined=59184 differ=0
    live (bar codes on the live channel) examined=448 differ=0
    examined=123862
    differ=0
    rc=0

### Criterion 2: VERIFIED

**`format_code_calc.py --check`.** It re-records all 32,557 rows in live Calc, in the
pristine copy (`logs/calc-check.log`):

    format_code_calc: twins=8 cells=36 differ=0
    format_code_calc: metadata codes=2462 differ=0
    format_code_calc: rows=32557 rejected=309 SAME
    rc=0
    tests/format_code_calc.tsv: OK   (sha256 unchanged after the run)

This also re-measures the ~28k 4b `text-function` rows against live Calc.

**Old rows.** Each older TSV is an in-order, byte-identical subsequence of the head TSV
(`old_rows.py`):

    40bc0c20 rows=2180 prefix=False subsequence=True
    5365f52f rows=2940 prefix=False subsequence=True
    e41868f rows=4004 prefix=False subsequence=True
    c25507ec rows=4419 prefix=False subsequence=True
    ca1ddb0 rows=4459 prefix=True subsequence=True

Plant: changing one byte of an old row makes the check go False
(`plant one byte: False unplanted: True`).

### Criterion 3: VERIFIED

**By reading.** Every display path goes through `_fc_format` (sheet.eigs:4288). It calls
`_fc_parse` once and returns `{status, display}`. The callers:

| Caller | Line | Mode |
| --- | --- | --- |
| `format_status` | :4310 | 2 |
| `_fc_apply`, numeric cells | :4313 | 0 |
| `_fc_apply_text`, text cells | :4316 | 1 |
| `_apply_text_format`, `TEXT()` (called at :2154) | :4324 | 0, with state |
| Boolean formula cells | :4342 | 3 |

The 4b condition at :4298 sits inside `_fc_format`, after the `secs == null` refusal
return. So `TEXT()` on text takes its status from the same single parse. Further:
- `_fc_lex` is called only from `_fc_parse` (:3829).
- `to_csv` (:4750), `to_pdf` (:5049, :5054) and `draw_grid` (:5419) render only through
  `display()`.
- `main.eigs` and `pdf.eigs` do not reference `formats` or `_fc_*`.

**Sweep 3(a)/(b) on my seed** (`sweep-seed-61290377.log`):

    format_code_one_sided: seed=61290377 codes=20000 sha256=8ff6a7ec4cb705967d391f68f60972ff576660f856e58737b41a2aedbd19f683 held-out=44
    format_code_one_sided: cells=380000 checked=380000
    format_code_one_sided: seconds=590.292
    examined=20000 status-violations=0 refused-display-violations=0

- The verdict split is REFUSE 15,685 and SUPPORT 4,315.
- The cells include the three 4b texts in formatted text cells, as `TEXT()` literals, and
  as `TEXT()` references.

### Criterion 4 and 4b: REFUTED

Same evidence as criterion 7.

**My other runs, all `differ=0`:**
- **Alphabet sampler, seed 5550001, 300 codes:**
  - cells: 1,500;
  - text-arg: 1,800;
  - number-arg: 2,400.
- **`mutgen.py` seed 4040111, 600 codes, my own generator.** It mutates measured TSV
  SUPPORT codes. Its arms:
  - stacked token edits;
  - splices across `;`;
  - quoted and escaped affixes;
  - interior literals;
  - `$` at new positions;
  - a `[$-409]` prefix;
  - case flips;
  - sections moved to section four.

  Arm counts: `{'a': 92, 'c': 27, 'd': 63, 'f': 68, 'i': 121, 'j': 100, 'l': 87, 'm': 42}`.
  Results: cells 3,000, text-arg 3,600, number-arg 4,800.
- **63 targeted codes** (35 + 28):
  - `[$-409]` before literal-only bodies;
  - lowercase and mixed-case dates;
  - interior literals;
  - `$` with digits in new positions.

  Neither builder sampler can draw `[$-409]`: `4` and `9` are not in the 691-atom alphabet,
  and `candidate()` never emits it.

### Criterion 5: VERIFIED

My seed 6620011, alphabet generator, `--hide-tsv` (`logs/hide-tsv.log`):

    support-generator=alphabet seed=6620011 proposals=77185 drawn-atoms=691 forced-held-out=24
    format_code_support_sample: codes=500 cells=2500 differ=0
    text-arg examined=3000 differ=0
    number-arg examined=4000 differ=0

The 44 held-out codes are also in my 20,000-code sweep, at 0/0.

### Criterion 6: VERIFIED for the five plants I ran

I did not rerun the builder's other ruling plants (`format_code_plants.py`: COLOR65,
COLOR05, COLOR5, TAB, X2 to X4, bounds, divergence 1 and 2, sweep-infers, empty fourth).
Each plant ran in its own `git archive` copy under `/tmp/es103-fc2/`.

**P1: numeric-first `TEXT()`, the ADDITION's plant.** RED, then restored.
- Mutation: `elif mode == 1 or (state != null and ...)` becomes `elif mode == 1:`.
- Red: `format_code_text_args.py --sheet <mutant>` gave rc=1,
  `text-arg examined=12042 differ=8028`. For example:

      DIFF text-arg code="\"items\"0" value=text-arg:literal:"each" eigen="#VALUE!" calc="each"

- Restored: rc=0, `text-arg differ=0`, `number-arg differ=0`.

**P2: bare dollar, the builder's plant.** RED, then restored.
- Mutation: `... placeholder == 0 and false:`.
- Red: the one-sided check on `$`, `-$` and `[COLOR9]#;$` gave rc=1,
  `status-violations=57 refused-display-violations=57`.
- Restored: rc=0.

**P3: the original bug, with the dollar family re-admitted in BOTH `verdict()` and
`sheet.eigs`.** The sweep stays green; live Calc goes RED.
- The one-sided check on `$`, `-$`, `[COLOR9]#;$` and `"x"$`: rc=0.
- The alphabet sampler, fresh seed 5550001, 300 codes, live Calc: rc=1, with 121
  `DIFF SUPPORT` lines, for example:

      DIFF SUPPORT code="$" value=1234.5 eigen="$" calc="1235$"

- Restored head, same seed: rc=0, `differ=0`.

**P4: comma before E re-admitted in BOTH `verdict()` and `sheet.eigs`.**
- Stayed green:
  - the one-sided check;
  - `diff_vs_format.py --bar-only`: `examined=6590 ... differ=0`;
  - both samplers on three seeds, which drew 0 such codes.
- RED: `format_code_status.py` gave rc=1, `examined=83 differ=12`, for example:

      FAIL status regression ('1234.5', '0,E+0', 'text-format') got=('accepted', '1E+3') expected=('refused', '#FMT')

- Restored: rc=0.

**P5: the escape consumes one byte.** RED, then restored.
- Red: the one-sided check gave rc=1, `status-violations=76`.
- Restored: rc=0, with `\é0` showing `é1235`.

**`run_calc.py`, the oracle I used.** It went red on P3 and on the family, so it is not
inert. It asserts non-empty input, every code SUPPORT, and no TSV codes.

### Criterion 7: REFUTED

Seed 73310977, builder's alphabet sampler: `examined=200 differ=11` at `\"(;`. The 3(a)/(b)
half holds at 0/0 on 20,000 codes.

### Criterion 8: REFUTED, as a consequence of criterion 7

- **Wording: VERIFIED.**
  - The README carries the AMENDMENT refusal sentence and the ADDITION measurement sentence,
    with both seeds and the known-difference link.
  - `grep -i -E "closed|complete|reads codes the way|refuses what calc|currency"` finds
    nothing in the README, `changes/fixed/103-format-code-tokens.md` or
    `docs/format-103-change.md`.
- **Change-note figures:**
  - "691 atoms": VERIFIED.
  - "4,459 rows": VERIFIED.
  - The dollar spellings `$`, `-$`, `[COLOR9]#;$` and `"each"$` are present in
    `docs/format-known-differences.json`.
- **Why REFUTED:** the SUPPORT byte-for-byte sentence is false for the `\"` family.

### Regressions: VERIFIED

All four ran in the pristine copy:
- `behaviour_table.py --check`: rc=0,
  `rows=2694 same-as-main=2457 listed-changes=237 differ=0`.
- `test_smoke.sh`: rc=0.
- `format_code_classes.py`: rc=0, `all sets examined`, `examined=32557 derived=32557`.
- `format_code_status.py`: rc=0, `examined=83 differ=0`.

## UNVERIFIED / NOT CHECKED

- **Hosted CI on the head.** Everything ran locally.
- **The builder's other criterion-6 plants:** `format_code_plants.py` was not rerun.
- **Sections B to E were not re-verified this round.** My `docs/format-code-syntax.md`
  grep was truncated by `head`.
- **`tests/format_code_sweep.py`** was not run.
- **The two new `tests/behaviour_changes.tsv` rows** were not read.
- **Spot-checked only:**
  - the "32 critic spellings" claim;
  - the "eight escaped NBSP/U+200B cases" claim;
  - byte-exactness of the 422 known-difference entries.
- **The full boundary of the `\"` family.** It rests on reading `ImpNextSymbol`. My
  predictor matched all 18 hand-built outcomes, but it is not proven.
- **Outside the claim:** locales other than en-US, fill widths, and `TEXT()` text arguments
  other than `each`, empty and `12`.
- **Temp-directory deviation.** Three runs called `format_code_support_sample.py` without
  `TMPDIR`: P3 red, P3 restored, and `--hide-tsv`. They therefore used its default
  `/tmp/es103-fv` for their fresh LibreOffice profiles, not `/tmp/es103-fc2/`.
  - The script removes each profile afterwards; none is left (`ls /tmp/es103-fv/format-code-calc-*` is empty).
  - Each run still used a fresh profile and one LibreOffice process at a time.
- **The builder's reports** were not read before this verdict.

Evidence: `/home/jon/src/wt/es103/review/es103-formatter-critic-r2-evidence/`. It holds:
- the scripts `mutgen.py`, `run_calc.py`, `uno_probe.py` and `old_rows.py`;
- the code lists;
- the Calc records `alpha600-2-calc.jsonl`, `family-escquote-calc.tsv` and
  `family-quoted-calc.tsv`;
- every run log, under `logs/`.

— blind critic (Claude Opus 5.5)
