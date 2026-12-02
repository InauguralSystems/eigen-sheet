# Formatter repair 1 after c25507ec

Code head at report creation: `85ac1096f3f914942fb2ea157107b14bf6b317e1`. Runtime `/home/jon/src/wt/es-pc3/src/eigenscript` was not rebuilt. Commands ran serially under timeouts with `TMPDIR=/tmp/es103-fr2`; Calc used fresh headless profiles and one document per code. No push. The critic report and all 11 evidence files were committed unchanged first, in `de7d454`. The ruling, amendment and clarification are the bar.

1. **Criterion 1 — PASS.** Full bar SUPPORT/REFUSE, cross and live differential:

```text
bar-only SUPPORT examined=2328 differ=0
bar-only REFUSE examined=4262 differ=0
bar-only: examined=6590 status-violations=0 differ=0
diff_vs_format: seed=103 values=548 cross-codes=107 (builtin=3 legacy=20 protected=29 regression=1 sample=54) per-class=6 refusal=#FMT sheet=sheet.eigs
skip OUT OF SCOPE fill codes=0:
skip OUT OF SCOPE internal codes=0:
skip OUT OF SCOPE locale-only codes=0:
skip OUT OF SCOPE sentinels codes=0:
skip OUT OF SCOPE thai codes=0:
bar REFUSE                   examined=4262 differ=0
bar SUPPORT                  examined=2328 differ=0
class bare                   examined=100 differ=0
class blank                  examined=156 differ=0
class bracket-error          examined=48 differ=0
class builtin                examined=3288 differ=0
class calendar               examined=32 differ=0
class ccc                    examined=24 differ=0
class colour                 examined=405 differ=0
class colour-spelling        examined=70 differ=0
class condition              examined=930 differ=0
class currency               examined=440 differ=0
class dash                   examined=32 differ=0
class date-named             examined=104 differ=0
class date-numeric           examined=288 differ=0
class decsep                 examined=32 differ=0
class digits                 examined=304 differ=0
class elapsed                examined=40 differ=0
class era                    examined=88 differ=0
class exponent               examined=304 differ=0
class fdiv                   examined=32 differ=0
class fill                   examined=260 differ=0
class fraction               examined=32 differ=0
class general                examined=70 differ=0
class legacy                 examined=21920 differ=0
class literal                examined=220 differ=0
class locale-only            examined=336 differ=0
class numeral                examined=40 differ=0
class percent                examined=32 differ=0
class percent-repeat         examined=32 differ=0
class protected:literal      examined=20824 differ=0
class protected:sections     examined=10960 differ=0
class regression             examined=1096 differ=0
class sample:colour          examined=6576 differ=0
class sample:date-numeric    examined=6576 differ=0
class sample:decsep          examined=6576 differ=0
class sample:digits          examined=6576 differ=0
class sample:exponent        examined=6576 differ=0
class sample:literal         examined=6576 differ=0
class sample:percent         examined=6576 differ=0
class sample:sections        examined=6576 differ=0
class sample:thsep           examined=6576 differ=0
class section-edge           examined=1025 differ=0
class sections               examined=730 differ=0
class sections-extra         examined=60 differ=0
class text                   examined=120 differ=0
class thai                   examined=32 differ=0
class thsep                  examined=52 differ=0
class time                   examined=80 differ=0
class time100                examined=40 differ=0
cross builtin                examined=3288 differ=0
cross legacy                 examined=21920 differ=0
cross protected              examined=31784 differ=0
cross regression             examined=1096 differ=0
cross sample                 examined=59184 differ=0
live (bar codes on the live channel) examined=448 differ=0
examined=123862
differ=0
```

2. **Criterion 2 — PASS.** Calc remeasurement and byte-identical in-order subsequences (including all 4,419 rows at the rejected head):

```text
format_code_calc: twins=8 cells=36 differ=0
format_code_calc: metadata codes=962 differ=0
format_code_calc: rows=4459 rejected=309 SAME
```


```text
old rows 40bc0c20: rows=2180 changed=0 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows 5365f52f: rows=2940 changed=0 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows e41868f: rows=4004 changed=0 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows c25507ec: rows=4419 changed=0 in-order-byte-identical=True one-byte-plant=RED restored=PASS
original Calc rows: changed=0
```

3. **Criterion 3(a)/(b) — PASS.** Builder seed 10320261202, 20,000 codes; critic sweep seed 4242424, 25,000 codes. Both include every asserted source/adversarial atom and all 44 independently spelled held-out findings. Status and both cell/TEXT refusal output are checked on all five values:

```text
format_code_one_sided: seed=10320261202 codes=20000 sha256=d1fda464ebcb677e0bcbcdec4c0c3c23264ff07100089fc213414fda62725950 held-out=44
format_code_one_sided: cells=200000 checked=200000
format_code_one_sided: seconds=301.684
examined=20000 status-violations=0 refused-display-violations=0
```


```text
format_code_one_sided: seed=4242424 codes=25000 sha256=181725cc4aa7bec6cd866ae78c686ed579466293c7cb3975ae22dcd6bfc556b7 held-out=44
format_code_one_sided: cells=250000 checked=250000
format_code_one_sided: seconds=376.408
examined=25000 status-violations=0 refused-display-violations=0
```

Reading: `_fc_format` remains the only caller of `_fc_parse`; it returns status and display together. Numeric, text, Boolean, TEXT and `format_status` paths share this entry. Rendering does not rescan. The dollar-origin check occurs inside that parse, including section four.

4. **Criterion 4 — PASS on both generators.** Each final sample contains 750 distinct SUPPORT codes with zero TSV overlap, each measured in its own fresh Calc document on the five ruling values:

```text
support-generator=candidate seed=10320261203 proposals=1732 drawn-atoms=0 forced-held-out=0
format_code_support_sample: seed=10320261203 codes=750 sha256=d8e7f3a70b87b674670197925272229b451af54147cf791e9d98c39996e0882a hide-tsv=False
format_code_support_sample: codes=750 cells=3750 differ=0
format_code_support_sample: seconds=184.704
examined=750 differ=0 seconds=184.704
```


```text
support-generator=alphabet seed=10320261204 proposals=75367 drawn-atoms=691 forced-held-out=0
format_code_support_sample: seed=10320261204 codes=750 sha256=ac14b4f8a99e768c79d4dff3f2de9b08564cf558d80ae2b8982c5276b0219401 hide-tsv=False
format_code_support_sample: codes=750 cells=3750 differ=0
format_code_support_sample: seconds=169.371
examined=750 differ=0 seconds=169.371
```

The candidate population is the existing seven body productions with numeric/literal affixes, dates, colours and up to four sections. The second population is all finite concatenations of the sweep's full 691-atom alphabet, filtered only by SUPPORT and TSV membership. Half its proposals use all atoms uniformly; half use single-character atoms uniformly to counter the many indexed-colour atoms. Geometric length has no fixed cap. Every finite atom sequence therefore has positive probability in the full arm; quote/escape/semicolon/dollar/comma/exponent combinations have no syntactic exclusion. Each alphabet run asserts that all 691 atoms were drawn.

This answers systematic unsampling, not exhaustive coverage: a finite sample cannot measure every shape/combination of an infinite population. The first broad run actually went red (`750 codes, 3,750 cells, differ=40`): eight escaped NBSP/U+200B codes were refused because the EigenScript lexer consumed one byte after a backslash. All eight remain SUPPORT, have 40 new Calc TSV rows, and are fixed using `zforscan.cxx:828-832,933-936`. Their direct live replay is `codes=8 cells=40 differ=0`.

5. **Criterion 5 — PASS.** With held-out TSV membership hidden, both generators force all 24 accepted past findings into their 750-code samples; both display comparisons are zero. The 44 findings/literal witnesses are included independently in both one-sided sweeps:

```text
format_code_support_sample: codes=750 cells=3750 differ=0
format_code_support_sample: seconds=201.910
examined=750 differ=0 seconds=201.910
```


```text
format_code_support_sample: codes=750 cells=3750 differ=0
format_code_support_sample: seconds=187.334
examined=750 differ=0 seconds=187.334
```

6. **Criterion 6 — PASS.** Sixteen actual mutants went red and passed after restoration. COLOR05 refusal is the clarification's green negative control, excluded from the plant count. The new dollar/comma plants remove the real refusal guard, preserving the original wrong formatter output; the additional UTF-8 plant restores one-byte consumption. Full red/restored output:

```text
NEGATIVE-CONTROL status-refuses-COLOR05 rc=0 seconds=0.367 required baseline behavior per clarification
PLANT status-accepts-COLOR65 RED rc=1 seconds=0.358 STATUS-VIOLATION code="[COLOR65]0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED status-accepts-COLOR65 rc=0 seconds=0.362 examined=1 status-violations=0 refused-display-violations=0
PLANT status-refuses-COLOR5 RED rc=1 seconds=0.360 STATUS-VIOLATION code="[COLOR5]0" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED status-refuses-COLOR5 rc=0 seconds=0.369 examined=1 status-violations=0 refused-display-violations=0
PLANT status-accepts-COLOR05 RED rc=1 seconds=0.370 STATUS-VIOLATION code="[COLOR05]0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED status-accepts-COLOR05 rc=0 seconds=0.375 examined=1 status-violations=0 refused-display-violations=0
PLANT verdict-TAB RED rc=1 seconds=0.365 STATUS-VIOLATION code="[COLOR\t5]0" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED verdict-TAB rc=0 seconds=0.367 examined=1 status-violations=0 refused-display-violations=0
PLANT X2-no-colour-blanks RED rc=1 seconds=3.872 FAIL port/Calc verdict '[COLOR 5]0': port=False Calc=True
RESTORED X2-no-colour-blanks rc=0 seconds=3.520 format_code_classes: all sets examined
PLANT X3-five-indexed-colours RED rc=1 seconds=3.499 FAIL port/Calc verdict '  [blue] $###.?#?E-000#" units";\t "e"?0  #?); [COLOR48]YYYY-MM-DD;   "e"#,###??#??.# #?" units"': port=False Calc=True
RESTORED X3-five-indexed-colours rc=0 seconds=3.530 format_code_classes: all sets examined
PLANT X4-no-colour-rewrite RED rc=1 seconds=3.506 FAIL indexed colour rewrite '[COLOR 5]0': port='[COLOR 5]0' Calc='[COLOR5]0'
RESTORED X4-no-colour-rewrite rc=0 seconds=3.518 format_code_classes: all sets examined
PLANT bound-1-to-65 RED rc=1 seconds=3.533 FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False
RESTORED bound-1-to-65 rc=0 seconds=3.542 format_code_classes: all sets examined
PLANT bound-1-to-99 RED rc=1 seconds=3.516 FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False
RESTORED bound-1-to-99 rc=0 seconds=3.533 format_code_classes: all sets examined
CONTROL divergence-1-accepted-FMT-display one-sided rc=0 seconds=0.358 accepted display belongs to Calc check
PLANT divergence-1-accepted-FMT-display RED rc=1 seconds=7.017 DIFF bar:digits | "0" | 1234.5 | cell-format | status=accepted expected-status=accepted eigen="#FMT" calc="1235"
RESTORED divergence-1-accepted-FMT-display rc=0 seconds=6.967 bar-only: examined=6590 status-violations=0 differ=0
PLANT divergence-2-refused-nonFMT-display RED rc=1 seconds=0.368 REFUSED-DISPLAY-VIOLATION code="[COLOR65]0" value=1234.5 position=cell-format status=refused shown="wrong"
RESTORED divergence-2-refused-nonFMT-display rc=0 seconds=0.359 examined=1 status-violations=0 refused-display-violations=0
PLANT sweep-infers-refusal-from-display RED rc=1 seconds=0.389 STATUS-VIOLATION code="\"#FMT\"" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED sweep-infers-refusal-from-display rc=0 seconds=0.390 examined=4 status-violations=0 refused-display-violations=0
PLANT empty-fourth-separator RED rc=1 seconds=3.616 FAIL Calc handoff '0;-0;0;;' -> '0;-0;0;': canonical='0;-0;0;' expected='0;-0;0;;'
RESTORED empty-fourth-separator rc=0 seconds=3.565 format_code_classes: all sets examined
PLANT dollar-accepted-wrong-text RED rc=1 seconds=0.363 STATUS-VIOLATION code="$" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED dollar-accepted-wrong-text rc=0 seconds=0.356 examined=1 status-violations=0 refused-display-violations=0
PLANT comma-before-E-accepted RED rc=1 seconds=0.369 STATUS-VIOLATION code="0,E+0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED comma-before-E-accepted rc=0 seconds=0.366 examined=1 status-violations=0 refused-display-violations=0
PLANT escape-consumes-one-byte RED rc=1 seconds=0.368 STATUS-VIOLATION code="\\ " value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED escape-consumes-one-byte rc=0 seconds=0.376 examined=2 status-violations=0 refused-display-violations=0
format_code_plants: plants=16 red=16 restored=16 failed=0
evidence=/tmp/es103-fr2/plants-m2xfvsx6
```

7. **Criterion 7 — exact critic replay PASS.** The preserved sample from seeds 777001/777002 is checked byte-for-byte by its original SHA-256 `0a20bbc9d18768869fd3e18ddbc6a18db0f75971ab8a24e7a7082ce3361e9ed6`. All 782 codes run through 3(a)/(b). The 749 still marked SUPPORT are remeasured against live Calc; 33 are now refused (32 dollar-family spellings and `?,,E+0`):

```text
format_code_one_sided: cells=7820 checked=7820
format_code_one_sided: seconds=10.498
examined=782 status-violations=0 refused-display-violations=0
format_code_support_sample: codes=749 cells=3745 differ=0
critic exact replay: examined=782 support=749 refused=33 violations=0 differ=0
```

The independent repair review found no defect in the new guards, sampler or UTF-8 advance. It performed static/lightweight Python probes only; a new full blind acceptance review on this head is pending.

8. **Criterion 8 — PASS.** README and the actual existing change note state both seeds and sizes, retain the amendment's explicit-status wording, and link the known differences. The source note names the refusal and escape rules. The audit also verifies that all old metadata/body answers and critic files are unchanged:

```text
critic report/evidence: files=12 unchanged=True
known differences: old=390 appended-critic-dollar=32 total=422
older Calc metadata and body answers: changed=0
claims: both seeds present forbidden-claims=0 shared-parse-call-sites=1 PASS
criterion 8 audit: PASS
```

## Commits

`git -C /home/jon/src/wt/es103 log --oneline e41868f..HEAD` before this evidence/report commit:

```text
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

[The list](../docs/format-known-differences.md) links to all 422 recorded codes: the unchanged 390 plus all 32 critic dollar spellings, including six intentional over-refusal controls. The rule refuses any section with an unquoted/unescaped `$` and no placeholder, including fourth sections. Examples: `$`, `-$`, `[COLOR9]#;$`, and `"each"$`. Quoted/escaped dollars and numeric `$` affixes remain eligible. Calc's quote-position-sensitive automatic-format detection is at `zforscan.cxx:1024-1046,1631-1635`; this repair deliberately refuses that path.

Scaling-comma/exponent codes such as `0,E+0`, `#,,E+0`, and `?,,E+0` are refusal controls because Calc also rejects them. The rejection follows the divisor counter at `zforscan.cxx:2137-2147` and the digit check at `1964-1969`, which still applies after E. Grouping and quoted/escaped comma affixes remain distinct. The indexed-colour and three fifth-section differences remain listed with their measured text and Done-when.

## Gate times and retries

Final main checks and every `issue_*.py` ran once; times are wall seconds from the command wrapper. The original e41868f baseline remains in [103-formatter-baseline.md](103-formatter-baseline.md). Raw commands, outputs and all calibration attempts are in [the evidence directory](es103-fr2-evidence/).

Gate | rc | seconds
--- | --- | ---
support-alphabet-restored | 0 | 187.645
support-candidate | 0 | 202.461
critic-replay | 0 | 206.713
classes | 0 | 3.785
sections | 0 | 1.222
status | 0 | 0.418
smoke | 0 | 0.672
behaviour | 0 | 16.020
one-sided | 0 | 303.098
critic-sweep | 0 | 378.201
diff | 0 | 222.452
calc | 0 | 253.778
old-rows | 0 | 0.721
plants | 0 | 64.379
fresh-candidate | 0 | 185.039
fresh-alphabet | 0 | 169.662
baseline-failures | 0 | 4.146
claims | 0 | 0.621
issue_100_pdf_export | 1 | 0.220
issue_100_pdf_library | 0 | 0.170
issue_101_nonfinite_recalc | 0 | 14.373
issue_103_negative_zero | 0 | 0.370
issue_70_blank_lookups | 0 | 0.775
issue_71_irr_no_root | 0 | 0.370
issue_72_readme_standalone | 1 | 5.252
issue_74_aggregate_args | 1 | 4.197
issue_75_bad_input_test | 0 | 1.323
issue_76_malformed_formulas | 0 | 0.421
issue_78_error_paths_test | 0 | 0.268
issue_88_truncated_xlsx_xml | 0 | 1.538
issue_89_scientific_notation | 1 | 0.522
issue_90_exact_blank_lookups | 0 | 0.874
issue_98_malformed_args_recalc | 0 | 0.822


Retries/corrections: the first full-alphabet sample had 40 real differences, repaired with measured rows. Its fresh and hidden-TSV reruns are zero. The first expanded classes check reported 20 missing selected-body observations; `--extend-bodies` measured 17 additional body/value cells from Calc, then classes passed. One grouping expectation and one unsupported interior-comma fixture were corrected; the replacement controls were measured in a three-code live Calc probe (`15 cells, differ=0`). No timeout, runtime rebuild or text normalization occurred. The planted-fault red runs are intentional and each has its own restored green.

## CAVEATS

The four existing environment failures reproduce at c25507ec with the prescribed runtime: `issue_100_pdf_export.py` lacks qpdf; `issue_72_readme_standalone.py`, `issue_74_aggregate_args.py` and `issue_89_scientific_notation.py` require inflate/zlib support absent from that runtime. They were run and failed, not skipped or counted green. Every other issue regression passed. No hosted CI was run on these unpushed commits. Sampling is finite, en-US only; other locales and fill widths are outside the claim. `TEXT("each","0")` is unchanged and remains with the referee.

## OUT

The requested local repair checks and exact critic replay are zero; all 16 plants are red/restored. The source and sampler changes are committed locally. Nothing was pushed.
