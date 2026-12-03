# Formatter round: STOP on literal SUPPORT / refusal-text collision

The stop required by the user's no-narrowing rule is in **literal**.
`verdict('"#FMT"') == SUPPORT`. Live Calc and eigen-sheet both display
`#FMT` for each of the four numeric ruling values. This is correct literal
formatting, but the required equivalence
`shown == '#FMT' iff verdict(code) != SUPPORT` fails.

The same happens with `"#F""MT"` and
`"#FMT";"#FMT";"#FMT";"#FMT"`. Appending empty quoted literals gives
arbitrarily many equivalent spellings. Refusing that family narrows the
literal SUPPORT production; individual sampled-code exclusions cannot cover
it. Changing correct displayed text would break Calc equality. No grammar
narrowing or weakening of the equivalence was applied.

The finite seeded sweep happens to avoid this family and passes. That does
not discharge the user's explicit general requirement: “whatever verdict()
decides, the formatter must show #FMT exactly when the code is not SUPPORT.”
A ruling distinguishing refusal status from literal display bytes is needed.

The live reproduction is preserved in
[es103-literal-sentinel-stop.txt](es103-literal-sentinel-stop.txt):

```text
Calc literal equality: examined=15 differ=0
examined=3 violations=13
literal collision: codes=3 one-sided-violations=13
```

A fresh-context critic independently tested `"#FMT"`, `"#FMT"""`, and
`"#F""MT"`: all are SUPPORT, and fresh live Calc and the formatter agree
on `#FMT` for all four numbers. It confirmed the general-contract conflict
and the nuance that a finite sample could avoid it. This was a stop audit,
not the 500-code criterion-7 acceptance run.

## Criteria 1 through 8 at the stop

1. **Not closed.** The baseline full differential reproduced
   `examined=121348` / `differ=9823`. After repair, the recorded bar alone
   prints `bar-only: examined=4359 differ=0`. The final cross/live full
   differential has not run.
2. **Partially checked.** Baseline live recheck prints
   `format_code_calc: rows=4004 rejected=294 SAME`.
   Current byte integrity prints `original Calc rows: changed=0`, after
   verifying the 2180, 2940 and 4004 rows as byte-identical subsequences at
   `40bc0c20`, `5365f52f`, and `e41868f`. The current 4359-row full live
   `--check` has not run. All 355 added cells were measured with Calc.
3. **Blocked by the literal collision.** The actual fixed-seed run prints
   `examined=20000 violations=0` (100000 checked displays, seed
   10320261202). The independently spelled literal witnesses then print
   `examined=3 violations=13` while matching Calc exactly.
4. **Not closed.** Seed 10320261203 drew 750 fresh SUPPORT codes and prints
   `examined=750 differ=1 seconds=168.613`. The one mismatch was a fourth
   numeric-looking section whose grouping commas Calc canonicalizes before
   displaying it as text. Its exact code is in
   `tests/format_code_sampled.json`; five new TSV cells record it. The
   formatter repair follows vendored `zforscan.cxx:2392-2468` and
   `zformat.cxx:1217-1219`; the repaired bar prints
   `bar-only: examined=4359 differ=0`. A new fresh 750-code run has not run.
   No SUPPORT code was narrowed.
5. **Partially checked.** The one-sided `--hide-tsv` run, with 40 hardcoded
   past-finding witnesses, prints `examined=20000 violations=0`. The live
   held-out SUPPORT replay has not run.
6. **Not run before STOP.** `tests/format_code_plants.py` is prepared but
   unexecuted. No red/restored claim is made for formatter COLOR65,
   formatter COLOR05, verdict TAB, X2, X3, X4, bounds 1..65/1..99, or the
   sweep-skips-FMT plant. It also includes the newly found empty-fourth
   separator port regression.
7. **Not run.** The independent critic's stop audit above is not a
   substitute for its own 20000-code sweep and 500-code live SUPPORT run.
8. **Prose corrected in the working tree.** The static audit prints
   `claim audit: colour=canonical64 sections-extra=3 blank-source=GetColor/1101-1104 forbidden-claims=0`.
   README retains only the refusal claim and known-difference link; it does
   not claim the unfinished seeded Calc verification succeeded.

## Work and commits

Committed items: ruling copy; baseline results; colour and four-section bar
amendments. The amendment measures all 64 canonical colours and the required
noncanonical/bounds/TAB spellings, and all three extra-section codes.

The amendment's first class check caught a missing terminal separator in the
port's empty fourth section. Preserving the separator that skips the
ScanFormat splice fixed it. The direct indexed-colour mutated-buffer check
also observes GetColor's rewrite before Calc re-entry can mask a lost strip.
Its final cheap checks print:

```text
format_code_bindings: verdicts=949 waivers=9 handoffs=1768 selections=817 bodies=2509 failed=0
Calc answers (codes x values): examined=4354 derived=4354
format_code_classes: all sets examined
```

The formatter, independent verdict, sweep/sample/plant harnesses, sampled
regression, CI wiring, and remaining prose are preserved **uncommitted** in
this worktree. The formatter item has not met its full gate. No push and no
runtime rebuild occurred.

## Known differences

[The readable list](../docs/format-known-differences.md) links to the full
390-code measured list with exact Calc text and a Done-when for follow-up.
The explicitly required entries are `[COLOR05]0`, `[COLOR 5]0`,
`[COLOR5 ]0`, `[color 5]0`, `0;-0;0;;`, `0;-0;0;"t";`, and
`0;-0;0;0;`. Their text-cell Calc outputs are respectively `each`, `each`,
`each`, `each`, `each`, `t`, and `0`; eigen-sheet refuses them with `#FMT`.
The literal collision is not a Calc text difference and is not added as a
REFUSE exclusion.

## Times and retries

[All timed invocations](es103-formatter-timings.json), including failed runs,
are preserved. The baseline report is [103-formatter-baseline.md](103-formatter-baseline.md).

| Check | Baseline seconds | Round seconds / result |
|---|---:|---|
| classes | 3.328 | amendment 3.135 red, 3.147 restored; rewrite check 3.154; grammar 3.453 |
| sections | 1.093 | 1.002 green |
| smoke | 0.484 | final not run |
| behaviour table | 15.894 | final not run; baseline differ=0 |
| full formatter differential | 169.176 | final not run |
| Calc full check | 191.904 | final not run |
| one-sided | absent | 82.704 and 82.490, both seeded sweeps zero |
| SUPPORT sample | absent | 168.887 wall seconds, one difference |
| added-row recording | — | 17.724 + 2.899 |
| metadata extension | — | 16.488 + 3.382 |
| body extension | — | 15.158 + 3.442 |
| bar-only formatter | — | 0.633 apparatus failure; 6.081 red; 3.364 green; sampled repair 3.508 green |
| literal-collision witness | — | 3.857, correct Calc equality / 13 iff violations |

One infrastructure retry: an outer hard virtual-memory cap prevented the
existing EigenScript runner's preexec cap from being set. The retry used an
outer soft cap. Its actual formatter result then exposed 64 differences
(UTF-8 byte offsets and implied-versus-scanned empty-section text selection),
which were repaired before the green bar. The sample's one genuine formatter
difference was also repaired and recorded, as described above. No LibreOffice
retry or timeout occurred. Each baseline issue test ran once under timeout
600; its exact time and exit status are in the timing JSON.

## Distillation

A text differential cannot infer refusal status from a string that valid
user literals can also produce. This round's 20000-code green sweep missed
that collision while a three-code live witness exposed it. Keep the literal
witnesses with the ruling correction; an independent acceptance status can
be checked separately from byte-exact display only after that change is
explicitly authorized. This repo evidence is the durable home for the
incident; no external skill or memory files were changed.

CAVEATS: the full acceptance criteria remain incomplete at this mandatory
STOP. Baseline issue_100_pdf_export fails because qpdf is absent.
issue_72_readme_standalone, issue_74_aggregate_args and
issue_89_scientific_notation fail because the supplied runtime lacks zlib.
The supplied runtime was not rebuilt. Formatter and harness WIP is retained
uncommitted. No remaining gate or process is running.

OUT
