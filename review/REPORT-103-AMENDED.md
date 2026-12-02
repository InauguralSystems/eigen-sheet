# Formatter round under the referee amendment

The formatter/status work passes the numerical and status checks below.
Criterion 6 still has one contradictory named plant awaiting clarification:
section C requires `[COLOR05]0` to be refused, while amended criterion 6
asks that exact refusal to go red. The independent critic confirms the
correct refusal is baseline behavior. The separate proposed `[COLOR5]0`
refusal fault was tested, but is not silently substituted for the ruling.
No SUPPORT production was narrowed.

The requested worktree's Git metadata is read-only in this session:

```text
fatal: Unable to create '/home/jon/src/InauguralSystems/EigenScriptEcosystem/eigen-sheet/.git/worktrees/es103/index.lock': Read-only file system
```

The updated ruling and functional change are committed in a writable copy
at `/tmp/es103-fv/commit-artifact`, with an importable bundle/patch prepared
there. The requested worktree keeps the complete changes, but its branch
cannot advance under the current permission profile. Nothing was pushed.

## Criteria 1 to 8

1. **PASS.** Full bar, cross and live differential:

   ```text
   bar REFUSE                   examined=4262 differ=0
   bar SUPPORT                  examined=2288 differ=0
   live (bar codes on the live channel) examined=448 differ=0
   examined=123822
   differ=0
   ```

2. **PASS.** Full Calc remeasurement and old-row byte preservation:

   ```text
   format_code_calc: metadata codes=954 differ=0
   format_code_calc: rows=4419 rejected=309 SAME
   original Calc rows: changed=0
   ```

   All 2180, 2940 and 4004 old rows are byte-identical subsequences at
   `40bc0c20`, `5365f52f` and `e41868f`. No displayed text was normalized.

3. **PASS.** Explicit status, cell and TEXT(), all five values, seed
   10320261202, including all 691 required/source atoms and all four literal
   witnesses:

   ```text
   format_code_one_sided: cells=200000 checked=200000
   examined=20000 status-violations=0 refused-display-violations=0
   ```

   `_fc_format` is the only `_fc_parse` caller. Status, numeric/text/Boolean
   formatted cells, and TEXT use that entry. It returns status and display
   together; rendering consumes parsed sections. The scientific built-in
   lookup is parsed metadata. Refusal is decided before TEXT value coercion.
   The four literal witnesses have five-value Calc rows under `literal` and
   remain accepted. Public-API regressions print
   `format_code_status: examined=12 differ=0`.

4. **PASS.** Builder seed 10320261203, 750 wholly fresh SUPPORT codes,
   each in a fresh Calc document with num+text:

   ```text
   examined=750 differ=0 seconds=181.602
   ```

   The earlier sample's sole fourth-section grouping mismatch remains
   SUPPORT, is recorded in `tests/format_code_sampled.json` and five TSV
   rows, and is fixed by applying `zforscan.cxx:2392-2468` before the caller
   forces TEXT at `zformat.cxx:1217-1219`. No sampled code was refused.

5. **PASS.** With 44 independently spelled past findings/literal witnesses
   hidden from TSV membership exclusions, the one-sided check still prints
   the criterion-3 zero above. Every accepted held-out is forced into the
   separate live replay, with additional fresh codes to 50:

   ```text
   examined=50 differ=0 seconds=12.167
   ```

6. **PARTIAL — wording clarification pending.** Twelve unambiguous required
   mutants and the proposed COLOR5 refusal fault all went red and passed
   when restored (13 red/restored mutations). The required correct COLOR05
   refusal is a green negative control; it cannot honestly be reported as
   an incorrect behavior. Details and exact red/restored evidence follow.

7. **PASS.** Fresh-context critic on a frozen 133-file snapshot, using its
   own seeds and 750 fresh SUPPORT codes (zero TSV overlap):

   ```text
   examined=20000 status-violations=0 refused-display-violations=0
   examined=750 differ=0 seconds=172.552
   ```

   Sweep seed 782134091 took 276.725 s; live sample seed 918273647 took
   172.552 s. The critic reviewed the shared-entry architecture and amended
   claims. It found no actionable formatter mismatch. Its source manifest
   matched before and after. The later correction to the existing change
   note was reviewed separately as prose; runtime, tests, data and README
   remained byte-identical to the snapshot.

8. **PASS.** README uses the amendment's explicit-status sentence and the
   allowed measured en-US claim. Both the actual existing change note and
   the detailed source-rule note are corrected. GetColor stripping and the
   1101-1104 rewrite are named; indexed-colour and extra-section refusals
   are recorded. No closed-population claim remains in the syntax document.
   The independent critic reviewed the prose. The one-time audit prints:

   ```text
   amended claim audit: canonical-colours=64 literal-witnesses=4 sections-extra=3 shared-parse-call-sites=1 sample=750 fresh forbidden-claims=0 PASS
   ```

## Plants

All red mutations exit 1; all restored checks exit 0. Every actual source
mutation was restored from its pre-mutation byte snapshot. Formatter
mutants used scratch copies, and the runtime was never rebuilt.

| Plant | Red evidence | Restored |
|---|---|---|
| status accepts COLOR65 | `STATUS-VIOLATION ... verdict=REFUSE status="accepted"` | rc=0, both violation counts zero |
| status refuses COLOR05 | **GREEN negative control**, rc=0: this is required baseline behavior | no refusal rule changed; clarification pending |
| status accepts COLOR05 | `STATUS-VIOLATION ... verdict=REFUSE status="accepted"` | rc=0, both counts zero |
| verdict admits bracket TAB | `STATUS-VIOLATION ... verdict=SUPPORT status="refused"` | rc=0, both counts zero |
| X2 loses colour blanks | `FAIL port/Calc verdict '[COLOR 5]0': port=False Calc=True` | rc=0, all sets examined |
| X3 accepts only five indices | `FAIL port/Calc verdict ... [COLOR48] ... port=False Calc=True` | rc=0, all sets examined |
| X4 loses colour rewrite | `FAIL indexed colour rewrite '[COLOR 5]0': port='[COLOR 5]0' Calc='[COLOR5]0'` | rc=0, all sets examined |
| bound 1..65 | `FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False` | rc=0, all sets examined |
| bound 1..99 | `FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False` | rc=0, all sets examined |
| divergence 1, accepted/FMT | `DIFF ... "0" ... status=accepted ... eigen="#FMT" calc="1235"` | rc=0, bar status violations and differ zero |
| divergence 2, refused/nonFMT | `REFUSED-DISPLAY-VIOLATION ... status=refused shown="wrong"` | rc=0, both counts zero |
| infer refusal from text | `STATUS-VIOLATION ... "\"#FMT\"" ... SUPPORT status="refused"` | rc=0, all four literal witnesses zero |
| empty fourth separator | `FAIL Calc handoff '0;-0;0;;' -> '0;-0;0;'` | rc=0, all sets examined |
| proposed COLOR5 refusal, additional test | `STATUS-VIOLATION ... verdict=SUPPORT status="refused"` | rc=0, both counts zero |

Divergence 1 also has the required discriminating control: the amended
one-sided check stays green because it does not grade accepted display
bytes; the real recorded Calc bar goes red. Calibration summary:

```text
format_code_plants: plants=13 red=13 restored=13 failed=0
```

That summary counts the proposed COLOR5 fault; it does **not** close the
contradictory COLOR05 wording. The full unedited calibration output is
[es103-amended-plants.txt](es103-amended-plants.txt).

## Commits and delivery

Requested worktree log, which cannot advance with read-only Git metadata:

```text
f7e8047 review: stop on literal SUPPORT collision with refusal-text iff (#103)
5c0cf41 test: apply indexed-colour and four-section ruling amendments (#103)
2245392 review: record formatter baseline gates and environment failures (#103)
8386438 review: preserve referee ruling for formatter round (#103)
```

Prepared commits in the writable copy start with:

```text
4087485 fix: unify formatter acceptance, explicit status and Calc display (#103)
2eb13a0 review: preserve referee amendment for separate formatter status (#103)
```

A subsequent evidence commit carries this report, raw outputs and timings.
The prepared bundle is `/tmp/es103-fv/formatter-amended.bundle`; the readable
series is `/tmp/es103-fv/formatter-amended.patch`. These commits have not
been applied to the requested worktree's Git metadata. That worktree retains
their full file changes.

## Known differences

The [known-difference list](../docs/format-known-differences.md) links to all
390 measured codes with exact Calc answers and a Done-when. Required entries:
`[COLOR05]0`, `[COLOR 5]0`, `[COLOR5 ]0`, `[color 5]0`, `0;-0;0;;`,
`0;-0;0;"t";`, `0;-0;0;0;`. Their Calc text-cell answers are respectively
`each`, `each`, `each`, `each`, `each`, `t`, `0`; their formatter status is
refused and display is `#FMT`. Literal #FMT witnesses are accepted and are
not converted into known REFUSE exclusions.

## Times, tooling and retries

[Timing JSON](es103-formatter-timings.json) retains every prior run and adds
all amended-round runs and independent-critic results. Main amended runs:

| Gate | seconds | result |
|---|---:|---|
| classes | 3.586 | all sets examined |
| sections | 1.106 | failed=0 |
| smoke | 0.617 | PASS |
| behaviour table | 20.551 | differ=0 |
| one-sided | 313.539 | both violation counts zero |
| full formatter differential | 222.812 | differ=0 |
| fresh SUPPORT sample | 181.995 wall / 181.602 printed | differ=0 |
| held-out live sample | 12.468 wall / 12.167 printed | differ=0 |
| full Calc check | 226.446 | SAME |
| byte-integrity check | 0.318 | changed=0 |
| status regressions | 0.292 | 12 cases, differ=0 |
| plant calibration | 58.520 | 13 red/restored; named refusal clarification pending |
| scientific-prefix concern probe | 6.769 | 15 codes / 75 cells, differ=0; no repair needed |
| CI wiring/self-test | 0.175 | 43/49 entry points, 6 explained helpers/manual gates |
| claim audit | 0.257 | PASS |
| critic one-sided | 276.725 | both violation counts zero |
| critic fresh sample | 172.552 | 750 codes, differ=0 |

All 15 issue scripts ran once under timeout 600 in the amended round. Eleven
pass; four retain setup blockers. Their individual times/exits are in the
JSON. There were no amended-round Calc retries/timeouts and no numerical
repair/retry was needed. The prior builder's fourth-section grouping fix was
carried forward and passes the new sample. The single blocked Git add was
not retried against unchanged read-only metadata. A packaging whitespace check
flagged five trailing spaces in the verbatim differential log; the raw log
was preserved, and source/docs were checked separately without that exact
evidence file.

Runtime: `/home/jon/src/wt/es-pc3/src/eigenscript`, not rebuilt; SHA256
`7d80a22b50b04b49f465c7bf5e2b510cb7057f00c20aeccf6a486ee2609d094b`.
LibreOffice 24.2.7.2 420(Build:2), headless, en-US, fresh profiles under
`/tmp/es103-fv`, one process at a time. qpdf 11.9.0 and its shared library
were extracted under `/tmp/es103-fv/qpdf-root`; the timed runner sets PATH
and LD_LIBRARY_PATH for that local tool without changing the system.

## Distillation

The referee amendment resolves the prior stop without narrowing literal
SUPPORT: one parse returns status and display separately. The permanent
literal rows, explicit-status sweep and inference plant now preserve that
lesson mechanically. The read-only audit also found a formatted-Boolean
bypass; it now reaches the same entry and has a direct public-API regression.
Repo source comments, tests and this evidence retain the incident; no
external skill or memory files were modified.

CAVEATS: criterion 6's correct COLOR05-refused behavior cannot be made an
incorrect black-box result without a ruling correction. The async request
for clarification remains unanswered. Actual commits on the requested
worktree remain blocked by read-only Git metadata; prepared commits/bundle
are in the writable copy. issue_100_pdf_export still needs Docker (qpdf is
now available); issue_72_readme_standalone, issue_74_aggregate_args and
issue_89_scientific_notation need zlib support absent from the supplied
runtime. These dependencies were not bypassed, and that runtime was not
rebuilt. No push occurred. No heavy test process remains.

OUT
