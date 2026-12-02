# Formatter criterion 4b — eigen-sheet PR #103

Worktree `/home/jon/src/wt/es103`, branch `runtime-next`; started at `d7adcbc`. Runtime `/home/jon/src/wt/es-pc3/src/eigenscript` was not rebuilt. No push.

1. **Criterion 1 — PASS.** Full recorded bar, cross and live differential:

```text
bar-only SUPPORT examined=2328 differ=0
bar-only REFUSE examined=4262 differ=0
bar-only: examined=6590 status-violations=0 differ=0
text-arg examined=12042 differ=0
number-arg examined=16056 differ=0
bar REFUSE                   examined=4262 differ=0
bar SUPPORT                  examined=2328 differ=0
cross builtin                examined=3288 differ=0
cross legacy                 examined=21920 differ=0
cross protected              examined=31784 differ=0
cross regression             examined=1096 differ=0
cross sample                 examined=59184 differ=0
live (bar codes on the live channel) examined=448 differ=0
```


```text
examined=123862
differ=0
```

2. **Criterion 2 — PASS.** Calc regeneration and all five historical populations:

```text
format_code_calc: twins=8 cells=36 differ=0
format_code_calc: metadata codes=2462 differ=0
format_code_calc: rows=32557 rejected=309 SAME
```


```text
old Calc rows: 40bc0c20 rows=2180 byte-identical-subsequence PASS
old Calc rows: 5365f52f rows=2940 byte-identical-subsequence PASS
old Calc rows: e41868f rows=4004 byte-identical-subsequence PASS
old Calc rows: 4087485 rows=4419 byte-identical-subsequence PASS
old Calc rows: d7adcbc rows=4459 byte-identical-subsequence PASS
known differences: codes=422 unchanged PASS
support-generator=candidate seed=10320261203 proposals=1732 drawn-atoms=0 forced-held-out=0
support-generator=alphabet seed=10320261204 proposals=75367 drawn-atoms=691 forced-held-out=0
samples: both original seeds reproduce exact 750-code lists PASS
4b population: codes=2007 text-arg=12042 number-arg=16056 PASS
criterion 2 / 4b integrity: PASS
```

The metadata line counts all 2,462 observed codes; its pinned-format comparison retains the 962 original codes. New sample displays are checked through direct formula and cell measurements.

3. **Criterion 3 — PASS.** Original population retained, plus each/empty/12 in formatted text cells and TEXT literal/reference positions. The alphabet remains source-derived and every mandatory atom is asserted:

```text
format_code_one_sided: seed=10320261202 codes=20000 sha256=d1fda464ebcb677e0bcbcdec4c0c3c23264ff07100089fc213414fda62725950 held-out=44
format_code_one_sided: cells=380000 checked=380000
format_code_one_sided: seconds=587.790
examined=20000 status-violations=0 refused-display-violations=0
```

4. **Criterion 4 — PASS.** The exact original 750-code samples are retained. Each code receives its own fresh Calc document, with cell display and independently evaluated TEXT formulas:

```text
format_code_calc: documents=700/750
format_code_support_sample: codes=750 cells=3750 differ=0
text-arg examined=4500 differ=0
number-arg examined=6000 differ=0
format_code_support_sample: seconds=322.528
examined=750 differ=0 seconds=322.528
```


```text
format_code_calc: documents=700/750
format_code_support_sample: codes=750 cells=3750 differ=0
text-arg examined=4500 differ=0
number-arg examined=6000 differ=0
format_code_support_sample: seconds=296.154
examined=750 differ=0 seconds=296.154
```

**Criterion 4b — PASS.** 2,007 distinct codes: every SUPPORT code of the original TSV plus both original samples. Direct Calc answers were appended under text-arg literal/cell value tags; numeric literal/reference tags also substantiate the README sentence. No cell answer was used to infer a TEXT answer. References to empty text use `=""`, preserving text type:

```text
4b Calc recorded codes=2007 rows=28098 old-bytes-preserved=156691
text-arg examined=12042 differ=0
number-arg examined=16056 differ=0
format_code_text_args: seconds=734.218
```


```text
text-arg examined=12042 differ=0
number-arg examined=16056 differ=0
format_code_text_args: seconds=44.333
```

The change follows vendored `interpr1-text.cxx:23-103` (upstream `ScText`, `interpr1.cxx:9868-9948`): numeric strings take the numeric path; nonnumeric strings, including empty text, use text formatting. Code refusal still precedes either path. The old cell display path is unchanged.

5. **Criterion 5 — PASS.** Past-finding/literal-witness TSV rows are actually hidden. All 44 witnesses run through status/refusal checks; the 24 accepted witnesses also run against live Calc, including 4b:

```text
format_code_one_sided: cells=836 checked=836
format_code_one_sided: seconds=1.043
examined=44 status-violations=0 refused-display-violations=0
format_code_support_sample: codes=24 cells=120 differ=0
text-arg examined=144 differ=0
number-arg examined=192 differ=0
heldout examined=44 support=24 hidden-TSV=True differ=0
```

6. **Criterion 6 — PASS.** Every named plant is red, then restored. COLOR05 refusal remains a green negative control, per clarification:

```text
NEGATIVE-CONTROL status-refuses-COLOR05 rc=0 seconds=0.353 required baseline behavior per clarification
PLANT status-accepts-COLOR65 RED rc=1 seconds=0.353 STATUS-VIOLATION code="[COLOR65]0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED status-accepts-COLOR65 rc=0 seconds=0.366 examined=1 status-violations=0 refused-display-violations=0
PLANT status-refuses-COLOR5 RED rc=1 seconds=0.357 STATUS-VIOLATION code="[COLOR5]0" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED status-refuses-COLOR5 rc=0 seconds=0.363 examined=1 status-violations=0 refused-display-violations=0
PLANT status-accepts-COLOR05 RED rc=1 seconds=0.355 STATUS-VIOLATION code="[COLOR05]0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED status-accepts-COLOR05 rc=0 seconds=0.356 examined=1 status-violations=0 refused-display-violations=0
PLANT verdict-TAB RED rc=1 seconds=0.362 STATUS-VIOLATION code="[COLOR\t5]0" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED verdict-TAB rc=0 seconds=0.352 examined=1 status-violations=0 refused-display-violations=0
PLANT X2-no-colour-blanks RED rc=1 seconds=4.048 FAIL port/Calc verdict '[COLOR 5]0': port=False Calc=True
RESTORED X2-no-colour-blanks rc=0 seconds=4.053 format_code_classes: all sets examined
PLANT X3-five-indexed-colours RED rc=1 seconds=4.034 FAIL port/Calc verdict '  [blue] $###.?#?E-000#" units";\t "e"?0  #?); [COLOR48]YYYY-MM-DD;   "e"#,###??#??.# #?" units"': port=False Calc=True
RESTORED X3-five-indexed-colours rc=0 seconds=4.054 format_code_classes: all sets examined
PLANT X4-no-colour-rewrite RED rc=1 seconds=4.179 FAIL indexed colour rewrite '[COLOR 5]0': port='[COLOR 5]0' Calc='[COLOR5]0'
RESTORED X4-no-colour-rewrite rc=0 seconds=4.057 format_code_classes: all sets examined
PLANT bound-1-to-65 RED rc=1 seconds=4.066 FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False
RESTORED bound-1-to-65 rc=0 seconds=4.081 format_code_classes: all sets examined
PLANT bound-1-to-99 RED rc=1 seconds=4.097 FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False
RESTORED bound-1-to-99 rc=0 seconds=4.277 format_code_classes: all sets examined
CONTROL divergence-1-accepted-FMT-display one-sided rc=0 seconds=0.354 accepted display belongs to Calc check
PLANT divergence-1-accepted-FMT-display RED rc=1 seconds=50.829 DIFF bar:digits | "0" | 1234.5 | cell-format | status=accepted expected-status=accepted eigen="#FMT" calc="1235"
RESTORED divergence-1-accepted-FMT-display rc=0 seconds=51.282 number-arg examined=16056 differ=0
PLANT divergence-2-refused-nonFMT-display RED rc=1 seconds=0.349 REFUSED-DISPLAY-VIOLATION code="[COLOR65]0" value=1234.5 position=cell-format status=refused shown="wrong"
RESTORED divergence-2-refused-nonFMT-display rc=0 seconds=0.353 examined=1 status-violations=0 refused-display-violations=0
PLANT sweep-infers-refusal-from-display RED rc=1 seconds=0.413 STATUS-VIOLATION code="\"#FMT\"" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED sweep-infers-refusal-from-display rc=0 seconds=0.411 examined=4 status-violations=0 refused-display-violations=0
PLANT empty-fourth-separator RED rc=1 seconds=4.069 FAIL Calc handoff '0;-0;0;;' -> '0;-0;0;': canonical='0;-0;0;' expected='0;-0;0;;'
RESTORED empty-fourth-separator rc=0 seconds=4.077 format_code_classes: all sets examined
PLANT dollar-accepted-wrong-text RED rc=1 seconds=0.355 STATUS-VIOLATION code="$" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED dollar-accepted-wrong-text rc=0 seconds=0.354 examined=1 status-violations=0 refused-display-violations=0
PLANT comma-before-E-accepted RED rc=1 seconds=0.379 STATUS-VIOLATION code="0,E+0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED comma-before-E-accepted rc=0 seconds=0.356 examined=1 status-violations=0 refused-display-violations=0
PLANT escape-consumes-one-byte RED rc=1 seconds=0.364 STATUS-VIOLATION code="\\ " value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED escape-consumes-one-byte rc=0 seconds=0.370 examined=2 status-violations=0 refused-display-violations=0
PLANT TEXT-coerces-text-first RED rc=1 seconds=44.625 DIFF text-arg code="\"items\"0" value=text-arg:literal:"each" eigen="#VALUE!" calc="each"
RESTORED TEXT-coerces-text-first rc=0 seconds=44.369 format_code_text_args: seconds=44.214
format_code_plants: plants=17 red=17 restored=17 failed=0
evidence=/tmp/es103-4b/plants-04yuc30x
```

The new TEXT plant changes only the nonnumeric fallback, restoring the old SUPPORT numeric-first behavior. Its full result and restored control:

```text
text-arg examined=12042 differ=8028
number-arg examined=16056 differ=0
format_code_text_args: seconds=44.460
```


```text
text-arg examined=12042 differ=0
number-arg examined=16056 differ=0
format_code_text_args: seconds=44.214
```

7. **Criterion 7 — PASS.** Independent critic rerun with its own seed, including status/refusal, fresh SUPPORT cells and 4b. See [the independent report](es103-4b-evidence/critic-report.md). The critic was a fresh-context agent of the same model family.


```text
format_code_one_sided: seed=2718281828 codes=20000 sha256=9f55cb9c24b444096964608729671d5f83516a211ce0b060baabe1f9c96315d7 held-out=44
format_code_one_sided: cells=380000 checked=380000
format_code_one_sided: seconds=580.405
examined=20000 status-violations=0 refused-display-violations=0
```


```text
format_code_support_sample: codes=524 cells=2620 differ=0
text-arg examined=3144 differ=0
number-arg examined=4192 differ=0
critic support examined=524 fresh=500 held-out=24 differ=0 seconds=222.867
```

8. **Criterion 8 — PASS.** README uses the referee measurement sentence, filled with 750 codes for each of seeds 10320261203 and 10320261204. The change note names the Calc text fallback, input types, direct formula tags and sample replay. Both retain the explicit-status wording and known-difference link:

```text
critic report/evidence: files=12 unchanged=True
known differences: old=390 appended-critic-dollar=32 total=422
older Calc metadata and body answers: changed=0
claims: both seeds present forbidden-claims=0 shared-parse-call-sites=1 PASS
criterion 8 audit: PASS
```

## Commits

`git -C /home/jon/src/wt/es103 log --oneline e41868f..HEAD` (before this report/evidence commit):

```text
19ad7c8 test(format): cover refused text arguments in all display positions
ac5a080 docs(format): state measured TEXT arguments and both sample seeds
89b4562 test(format): calibrate TEXT numeric-first regression plant
28b3177 fix(format): match Calc TEXT fallback for nonnumeric text
22e88a7 review: preserve referee criterion 4b for TEXT text arguments
d7adcbc review: record formatter repair gates and exact critic replay
85ac109 test(format): calibrate dollar, exponent and UTF-8 regression plants
105f54b test(format): sample SUPPORT from the full sweep alphabet
ca1ddb0 fix(format): consume escaped UTF-8 characters as one symbol
63c3d25 fix(format): reject divisor commas before scientific exponents
54fd949 fix(format): refuse bare dollar sections without placeholders
de7d454 review: preserve formatter critic rejection at c25507ec
c25507e review: referee clarification of criterion 6's colour plants (#103)
6e10adb review: preserve amended formatter gates, critic and pending constraints (#103)
4087485 fix: unify formatter acceptance, explicit status and Calc display (#103)
2eb13a0 review: preserve referee amendment for separate formatter status (#103)
f7e8047 review: stop on literal SUPPORT collision with refusal-text iff (#103)
5c0cf41 test: apply indexed-colour and four-section ruling amendments (#103)
2245392 review: record formatter baseline gates and environment failures (#103)
8386438 review: preserve referee ruling for formatter round (#103)
```

## Known differences

The [known-difference list](../docs/format-known-differences.md) and its JSON are byte-identical to d7adcbc: 422 codes. No refusal grammar was narrowed in this round.

## Gate times and retries

Final verification gates ran serially. Wall seconds below; commands and raw logs are in [the evidence directory](es103-4b-evidence/).

Gate | rc | seconds
--- | --- | ---
classes | 0 | 4.089
sections | 0 | 1.211
status | 0 | 0.329
smoke | 0 | 0.491
behaviour | 0 | 15.014
ci-wiring | 0 | 0.140
integrity | 0 | 3.045
claims | 0 | 0.262
text-arg-restored | 0 | 44.493
plants | 0 | 247.648
one-sided | 0 | 589.164
heldout | 0 | 13.959
issue_100_pdf_export | 1 | 0.131
issue_100_pdf_library | 0 | 0.139
issue_101_nonfinite_recalc | 0 | 4.049
issue_103_negative_zero | 0 | 0.251
issue_70_blank_lookups | 0 | 0.525
issue_71_irr_no_root | 0 | 0.262
issue_72_readme_standalone | 1 | 0.478
issue_74_aggregate_args | 1 | 1.487
issue_75_bad_input_test | 0 | 1.152
issue_76_malformed_formulas | 0 | 0.214
issue_78_error_paths_test | 0 | 0.323
issue_88_truncated_xlsx_xml | 0 | 1.491
issue_89_scientific_notation | 1 | 0.557
issue_90_exact_blank_lookups | 0 | 0.535
issue_98_malformed_args_recalc | 0 | 0.773
diff | 0 | 236.533
calc | 0 | 815.330
support-candidate | 0 | 322.806
support-alphabet | 0 | 296.430
baseline-failures | 0 | 2.385
final-identity | 0 | 0.140
final-diff-check | 0 | 0.010
critic-one-sided | 0 | 580.405
critic-support | 0 | 222.867


The initial direct-Calc recording took 734.218 s. One duplicate recording was accidentally launched while recovering a session handle, then stopped (rc 130) before it appended any TSV rows. Its partial 536-document directory was not accepted as evidence. The completed recording retained 2,007 documents and passed all formula comparisons. No text normalization, runtime rebuild or push occurred. The two original samples reproduce exact code lists; fresh seeds exclude every TSV code, including formula observations.

## CAVEATS

Four issue scripts fail for the same missing environment dependencies at d7adcbc and this head: qpdf for issue_100_pdf_export; inflate/zlib support in the prescribed runtime for issue_72_readme_standalone, issue_74_aggregate_args and issue_89_scientific_notation. They were run and failed, never skipped or counted green. Every other issue regression passed. No hosted CI ran on these unpushed commits. Claims remain finite-sample, en-US only, and limited to the named TEXT arguments.


The distill pass retained the durable repo facts in the change note and put the new behavior under a direct Calc gate, a permanent TSV population, CI wiring and a demonstrated regression plant.


## OUT

Criteria 1–8 and 4b are zero at the stated bar; all 17 plants are red/restored. Changes and evidence are committed locally. Nothing was pushed.
