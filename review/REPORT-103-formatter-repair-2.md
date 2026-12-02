# Formatter repair 2 after blind rejection of ba065b2

Code head before this report/evidence commit: `0f70f5d500773dcb509f4efa1ac745caadd58c84`. Builder verification only; independent blind review remains pending. Runtime `/home/jon/src/wt/es-pc3/src/eigenscript` was not rebuilt. Commands ran serially under timeouts, with every new LibreOffice profile and temporary driver under `/tmp/es103-fr3/`. No push. The critic report and 46 evidence files were committed unchanged first in `1d21583`.

1. **Criterion 1 — local PASS.** Full TSV, cross and live comparison, including 4b:

```text
bar-only SUPPORT examined=3162 differ=0
bar-only REFUSE examined=4384 differ=0
bar-only: examined=7546 status-violations=0 differ=0
text-arg examined=13038 differ=0
number-arg examined=17384 differ=0
cross builtin                examined=3288 differ=0
cross legacy                 examined=21920 differ=0
cross protected              examined=55896 differ=0
cross regression             examined=1096 differ=0
cross sample                 examined=59184 differ=0
live (bar codes on the live channel) examined=558 differ=0
examined=148930
differ=0
```

2. **Criterion 2 — PASS.** Live Calc remeasurement and old-row byte identity:

```text
format_code_calc: twins=8 cells=36 differ=0
format_code_calc: metadata codes=2640 differ=0
format_code_calc: rows=35776 rejected=354 SAME
```


```text
old rows 40bc0c20: rows=2180 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows 5365f52f: rows=2940 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows e41868f: rows=4004 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows c25507ec: rows=4419 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows ca1ddb0: rows=4459 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows ba065b2: rows=32557 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows c840034: rows=34041 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows cf30120: rows=34212 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old rows 034088f: rows=34560 in-order-byte-identical=True one-byte-plant=RED restored=PASS
old Calc normalized: entries=1047 changed=0
old Calc body_answers: entries=625 changed=0
critic report/evidence files=47 changed=0
current TSV rows=35776 sha256=688c118397e03f9ad8953e417789487cdbbc5c38028a38d04260591cbffb3fb8
```

3. **Criterion 3(a)/(b) — PASS.** Builder and critic sweep seeds, 20,000 codes each:

```text
format_code_one_sided: seed=10320261202 codes=20000 sha256=8bd4d69f886dc7b3f13cd435c65ba6c355176036689db574c1a1b6941db8b589 held-out=44
format_code_one_sided: cells=380000 checked=380000
examined=20000 status-violations=0 refused-display-violations=0
```


```text
format_code_one_sided: seed=61290377 codes=20000 sha256=e0a8751722c1d01eb1845bb493632bfff641a0f95205517d21e6ee5c935e4e8c held-out=44
format_code_one_sided: cells=380000 checked=380000
examined=20000 status-violations=0 refused-display-violations=0
```

`_fc_format` remains the single parser entry; status, numeric/text/Boolean cells, TEXT literals/references and display/export callers share it. Renderers receive parsed sections. The new split precedes token scanning; no alternate acceptor was added.

4. **Criteria 4 and 4b — PASS on all three generators.** Each has 750 distinct SUPPORT codes outside every TSV code, each recorded in its own fresh Calc document.

```text
support-generator=candidate seed=10320261213 proposals=1768 drawn-atoms=0 forced-held-out=0
format_code_support_sample: seed=10320261213 codes=750 sha256=c8bb4261f8d1eec8c9a9faa68a5eeeb277f5eeb28f0ecea37fd3ac7481ca0d4b hide-tsv=False
format_code_support_sample: codes=750 cells=3750 differ=0
text-arg examined=4500 differ=0
number-arg examined=6000 differ=0
examined=750 differ=0 seconds=195.892
```


```text
support-generator=alphabet seed=10320261214 proposals=37239 drawn-atoms=691 forced-held-out=0
format_code_support_sample: seed=10320261214 codes=750 sha256=3f251add3f2ff5b72939cf1855d0a51ae22bede0426f3438bdd4953d8cfd812b hide-tsv=False
format_code_support_sample: codes=750 cells=3750 differ=0
text-arg examined=4500 differ=0
number-arg examined=6000 differ=0
examined=750 differ=0 seconds=200.646
```


```text
structural pairs=121 triples=1331 orders=1452 proposals=42108 eligible=4075
format_code_support_sample: seed=10320261215 codes=750 sha256=6e43348fb30c137f3465bf25026d39165402f81155ced4c4a1dfcf4e92a32bea hide-tsv=False
format_code_support_sample: codes=750 cells=3750 differ=0
text-arg examined=4500 differ=0
number-arg examined=6000 differ=0
examined=750 differ=0 seconds=219.635
```

Per-family code counts for each 750-code sample (selected / proposals):

Generator | Bare dollar, no placeholder | Scaling comma before E | Escaped NBSP | Escaped quote then semicolon
--- | --- | --- | --- | ---
candidate | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0
alphabet | 0 / 1233 | 0 / 1 | 2 / 30 | 0 / 5
structural | 0 / 6933 | 0 / 208 | 10 / 209 | 9 / 55

Counts use the independent section port plus lexical token origins, excluding quoted/escaped dollars and grouping commas from the two refused families. The candidate generator still draws none of these four families; the structural generator supplies their proposal coverage. All 121 pairs and 1,331 triples appear in every structural proposal deck before filtering. Refused families correctly have zero selected codes on the restored tree. The joint comma plant below proves their re-admission is caught by sampling.

The structural sample deals eligible regression-family strata before its general draw, rather than relying on their frequency. It also crosses the atom sequences with fresh dollar-containing literal contexts and deals the newly found quoted automatic-dollar family. Its selected/proposed count is 6 / 8.

5. **Criterion 5 — PASS.** TSV exclusions hidden for the past findings; all 24 accepted held-out findings forced into a separate 750-code structural sample. Both 20,000-code sweeps independently include the 44 held-out spellings/literal witnesses.

```text
format_code_support_sample: seed=10320261216 codes=750 sha256=366642ce33dc2b3c6a646c5401aed242cb4f6f936f869cf1c0d0ee22791c4e19 hide-tsv=True
format_code_support_sample: codes=750 cells=3750 differ=0
text-arg examined=4500 differ=0
number-arg examined=6000 differ=0
examined=750 differ=0 seconds=260.822
```

6. **Criterion 6 — PASS.** All plants red, then restored. The COLOR05 refusal remains a green negative control. The two joint-parser faults use 200 freshly drawn structural SUPPORT codes each, rather than a fixed witness list.

```text
NEGATIVE-CONTROL status-refuses-COLOR05 rc=0 seconds=0.368 required baseline behavior per clarification
PLANT status-accepts-COLOR65 RED rc=1 seconds=0.374 STATUS-VIOLATION code="[COLOR65]0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED status-accepts-COLOR65 rc=0 seconds=0.373 examined=1 status-violations=0 refused-display-violations=0
PLANT status-refuses-COLOR5 RED rc=1 seconds=0.379 STATUS-VIOLATION code="[COLOR5]0" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED status-refuses-COLOR5 rc=0 seconds=0.420 examined=1 status-violations=0 refused-display-violations=0
PLANT status-accepts-COLOR05 RED rc=1 seconds=0.374 STATUS-VIOLATION code="[COLOR05]0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED status-accepts-COLOR05 rc=0 seconds=0.372 examined=1 status-violations=0 refused-display-violations=0
PLANT verdict-TAB RED rc=1 seconds=0.372 STATUS-VIOLATION code="[COLOR\t5]0" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED verdict-TAB rc=0 seconds=0.415 examined=1 status-violations=0 refused-display-violations=0
PLANT X2-no-colour-blanks RED rc=1 seconds=4.984 FAIL port/Calc verdict '[COLOR 5]0': port=False Calc=True
RESTORED X2-no-colour-blanks rc=0 seconds=4.763 format_code_classes: all sets examined
PLANT X3-five-indexed-colours RED rc=1 seconds=4.741 FAIL port/Calc verdict '  [blue] $###.?#?E-000#" units";\t "e"?0  #?); [COLOR48]YYYY-MM-DD;   "e"#,###??#??.# #?" units"': port=False Calc=True
RESTORED X3-five-indexed-colours rc=0 seconds=4.744 format_code_classes: all sets examined
PLANT X4-no-colour-rewrite RED rc=1 seconds=4.777 FAIL indexed colour rewrite '[COLOR 5]0': port='[COLOR 5]0' Calc='[COLOR5]0'
RESTORED X4-no-colour-rewrite rc=0 seconds=4.782 format_code_classes: all sets examined
PLANT bound-1-to-65 RED rc=1 seconds=4.648 FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False
RESTORED bound-1-to-65 rc=0 seconds=4.604 format_code_classes: all sets examined
PLANT bound-1-to-99 RED rc=1 seconds=4.707 FAIL port/Calc verdict '[COLOR65]0': port=True Calc=False
RESTORED bound-1-to-99 rc=0 seconds=5.240 format_code_classes: all sets examined
CONTROL divergence-1-accepted-FMT-display one-sided rc=0 seconds=0.376 accepted display belongs to Calc check
PLANT divergence-1-accepted-FMT-display RED rc=1 seconds=66.202 DIFF bar:digits | "0" | 1234.5 | cell-format | status=accepted expected-status=accepted eigen="#FMT" calc="1235"
RESTORED divergence-1-accepted-FMT-display rc=0 seconds=64.732 number-arg examined=17384 differ=0
PLANT divergence-2-refused-nonFMT-display RED rc=1 seconds=0.390 REFUSED-DISPLAY-VIOLATION code="[COLOR65]0" value=1234.5 position=cell-format status=refused shown="wrong"
RESTORED divergence-2-refused-nonFMT-display rc=0 seconds=0.388 examined=1 status-violations=0 refused-display-violations=0
PLANT sweep-infers-refusal-from-display RED rc=1 seconds=0.490 STATUS-VIOLATION code="\"#FMT\"" value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED sweep-infers-refusal-from-display rc=0 seconds=0.454 examined=4 status-violations=0 refused-display-violations=0
PLANT empty-fourth-separator RED rc=1 seconds=4.792 FAIL Calc handoff '0;-0;0;;' -> '0;-0;0;': canonical='0;-0;0;' expected='0;-0;0;;'
RESTORED empty-fourth-separator rc=0 seconds=4.822 format_code_classes: all sets examined
PLANT dollar-accepted-wrong-text RED rc=1 seconds=0.396 STATUS-VIOLATION code="$" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED dollar-accepted-wrong-text rc=0 seconds=0.372 examined=1 status-violations=0 refused-display-violations=0
PLANT comma-before-E-accepted RED rc=1 seconds=0.438 STATUS-VIOLATION code="0,E+0" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED comma-before-E-accepted rc=0 seconds=0.372 examined=1 status-violations=0 refused-display-violations=0
PLANT fourth-ignores-divisor-error RED rc=1 seconds=0.427 STATUS-VIOLATION code="0;-0;0;#,,,#" value=1234.5 position=cell-format verdict=REFUSE status="accepted"
RESTORED fourth-ignores-divisor-error rc=0 seconds=0.387 examined=1 status-violations=0 refused-display-violations=0
PLANT quoted-auto-dollar-omits-number RED rc=1 seconds=70.776 DIFF SUPPORT code="\\\\\"u8dc72c3a$\"" value=1234.5 eigen="\\u8dc72c3a$" calc="1235\\u8dc72c3a$"
RESTORED quoted-auto-dollar-omits-number rc=0 seconds=64.953 examined=200 differ=0 seconds=64.662
PLANT escape-consumes-one-byte RED rc=1 seconds=0.415 STATUS-VIOLATION code="\\ " value=1234.5 position=cell-format verdict=SUPPORT status="refused"
RESTORED escape-consumes-one-byte rc=0 seconds=0.404 examined=2 status-violations=0 refused-display-violations=0
PLANT TEXT-coerces-text-first RED rc=1 seconds=56.730 DIFF text-arg code="\"items\"0" value=text-arg:literal:"each" eigen="#VALUE!" calc="each"
RESTORED TEXT-coerces-text-first rc=0 seconds=55.247 format_code_text_args: seconds=55.078
PLANT split-escapes-quote SAMPLER RED rc=1 seconds=65.208 DIFF SUPPORT code="0;-0;#\\\";#" value=0 eigen="\"" calc="\";"
RESTORED split-escapes-quote SAMPLER rc=0 seconds=64.915 examined=200 differ=0 seconds=64.615
PLANT joint-comma-before-E SAMPLER RED rc=1 seconds=62.522 DIFF SUPPORT code="0;-0;#,,E+#" value=1234.5 eigen="1235" calc=null
RESTORED joint-comma-before-E SAMPLER rc=0 seconds=65.373 examined=200 differ=0 seconds=64.998
format_code_plants: plants=21 red=21 restored=21 failed=0
```

7. **Criterion 7 — critic seed replay PASS; new blind review pending.** Exact preserved 600-code list from seed 73310977, all still SUPPORT, with 3(a)/(b), cells, and both formula groups. The separate critic-seed 20,000-code sweep is shown above.

```text
critic exact seed=73310977 codes=600 source=alpha600.json sha256=335c862b78a88ccff22e2d41859e3677eaac47aeccd6cbdde269d7064ecaccd3
format_code_one_sided: cells=11400 checked=11400
examined=600 status-violations=0 refused-display-violations=0
format_code_support_sample: codes=600 cells=3000 differ=0
text-arg examined=3600 differ=0
number-arg examined=4800 differ=0
critic exact replay examined=600 differ=0
```

A fresh 750-code draw from the current alphabet generator on the same critic seed also passes, with every TSV code excluded:

```text
format_code_support_sample: seed=73310977 codes=750 sha256=bbcaed5e5b2b2ede4460e903559107d38a5b5f937224ede4c448e47471aeba99 hide-tsv=False
format_code_support_sample: codes=750 cells=3750 differ=0
text-arg examined=4500 differ=0
number-arg examined=6000 differ=0
examined=750 differ=0 seconds=204.592
```

8. **Criterion 8 — PASS locally.** README and change note state all three seeds and sizes, retain the amendment status/refusal sentence and the 4b scope, and link known differences. The source-change note explains the independent section split, EOF handling, fourth-body scanner states and refusal controls.

```text
claims: three seeds/sizes, 4b scope, refusal/status wording, known-difference link PASS
claims: forbidden population claims=0 README currency mentions=0
shared parse: parse-call-sites=1 lex-call-sites=1 split-call-sites=1 independent-split-imports=0
known differences: total=425 quote-overflow=5 critic-dollar=32 all-refused=True
criterion 8 audit: PASS
```

## Quote/backslash handling sites

[The full site audit](REPORT-103-quote-backslash-audit.md) gives each Python/EigenScript source line, the corresponding vendored source line, and whether the behavior was fixed or refused. It covers section quoting/parity; closed and unclosed quoted tokens; backslash characters/EOF/UTF-8; literal semicolons; raw-space origin; interior literals; brackets; dollar detection; fourth-body normalization/validation; terminal-semicolon reads; unsupported underscore/star controls; and the scientific built-in lookup. The implementations are independent.

## Known differences

[The measured list](../docs/format-known-differences.md) links 425 Calc-displayed spellings: the earlier 422, minus the now-matching `0-0` and quote-only code, plus five fourth-position quote spellings whose correct split overflows the ruling’s four-section grammar. There is no blanket escaped-quote refusal. All measured one-to-four-section quote-family codes match Calc. The four bracket-containing quote variants and the sampled fourth-body divisor failure are rejected by Calc too and are explicitly named refusal controls.

## Regressions

```text
Calc answers (codes x values): examined=35776 derived=35776
format_code_classes: all sets examined
```


```text
format_code_bindings: arm outputs examined=159 derived=159
format_code_sections: failed=0
```


```text
format_code_status: examined=83 differ=0
```


```text
PASS: recalc model (chain, SUM, precedence, cycle, topo order) byte-exact
PASS: private helpers stay out of the import surface
```


```text
behaviour_table: rows=2694 same-as-main=2457 listed-changes=237 differ=0
```


```text
format_code_sweep: seed=7 codes=6000 values=9 examined=54000 crashed=0
```


```text
{"name": "issue_100_pdf_export", "rc": 1, "seconds": 0.168, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_100_pdf_export.py"]}
{"name": "issue_100_pdf_library", "rc": 0, "seconds": 0.167, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_100_pdf_library.py"]}
{"name": "issue_101_nonfinite_recalc", "rc": 0, "seconds": 6.666, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_101_nonfinite_recalc.py"]}
{"name": "issue_103_negative_zero", "rc": 0, "seconds": 0.267, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_103_negative_zero.py"]}
{"name": "issue_70_blank_lookups", "rc": 0, "seconds": 0.567, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_70_blank_lookups.py"]}
{"name": "issue_71_irr_no_root", "rc": 0, "seconds": 0.317, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_71_irr_no_root.py"]}
{"name": "issue_72_readme_standalone", "rc": 1, "seconds": 1.123, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_72_readme_standalone.py"]}
{"name": "issue_74_aggregate_args", "rc": 1, "seconds": 1.579, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_74_aggregate_args.py"]}
{"name": "issue_75_bad_input_test", "rc": 0, "seconds": 1.277, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_75_bad_input_test.py"]}
{"name": "issue_76_malformed_formulas", "rc": 0, "seconds": 0.369, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_76_malformed_formulas.py"]}
{"name": "issue_78_error_paths_test", "rc": 0, "seconds": 0.369, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_78_error_paths_test.py"]}
{"name": "issue_88_truncated_xlsx_xml", "rc": 0, "seconds": 1.823, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_88_truncated_xlsx_xml.py"]}
{"name": "issue_89_scientific_notation", "rc": 1, "seconds": 0.519, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_89_scientific_notation.py"]}
{"name": "issue_90_exact_blank_lookups", "rc": 0, "seconds": 0.573, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_90_exact_blank_lookups.py"]}
{"name": "issue_98_malformed_args_recalc", "rc": 0, "seconds": 0.872, "command": ["/usr/bin/python3", "/home/jon/src/wt/es103/tests/issue_98_malformed_args_recalc.py"]}
{"name": "baseline-issue_100_pdf_export", "rc": 1, "seconds": 0.168, "command": ["/usr/bin/python3", "/tmp/es103-fr3/baseline-ba065b2/tests/issue_100_pdf_export.py"]}
{"name": "baseline-issue_72_readme_standalone", "rc": 1, "seconds": 0.681, "command": ["/usr/bin/python3", "/tmp/es103-fr3/baseline-ba065b2/tests/issue_72_readme_standalone.py"]}
{"name": "baseline-issue_74_aggregate_args", "rc": 1, "seconds": 1.579, "command": ["/usr/bin/python3", "/tmp/es103-fr3/baseline-ba065b2/tests/issue_74_aggregate_args.py"]}
{"name": "baseline-issue_89_scientific_notation", "rc": 1, "seconds": 0.468, "command": ["/usr/bin/python3", "/tmp/es103-fr3/baseline-ba065b2/tests/issue_89_scientific_notation.py"]}
issue regressions: total=15 passed=11 baseline-environment-failures=4 new-failures=0
```

## Commits

`git -C /home/jon/src/wt/es103 log --oneline e41868f..HEAD`, before this report/evidence commit:

```text
0f70f5d test(format): kill joint parser regressions with live structural samples
d91b81a test(format): sample structural pairs and triples across section contexts
28ea6bc fix(format): match automatic dollar detection inside quoted literals
034088f fix(format): retain scanner validation before fourth-section text coercion
cf30120 fix(format): normalize fourth-body grouping through literal tokens
c840034 fix(format): split sections before scanning token escapes
1d21583 review: preserve blind critic r2 report and evidence unchanged
ba065b2 review: record criterion 4b gates, plants and independent Calc replay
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

## Gate times and retries

Full commands, outputs and every attempt are in [the evidence](es103-fr3-evidence/) and its `timings.jsonl`. Final wall times:

Gate | rc | seconds
--- | --- | ---
classes | 0 | 4.654
sections | 0 | 1.375
status | 0 | 0.370
bar-only | 0 | 75.628
smoke | 0 | 0.522
behaviour | 0 | 16.875
support-candidate | 0 | 196.232
support-alphabet | 0 | 201.007
support-structural-final | 0 | 219.974
critic-exact | 0 | 183.694
critic-fresh | 0 | 204.919
heldout-structural | 0 | 261.173
plants | 0 | 703.344
sweep | 0 | 13.928
one-sided | 0 | 732.592
critic-one-sided | 0 | 939.465
diff | 0 | 306.350
calc-check | 0 | 541.248

Retries: the first structural run found 45 differences in nine fourth-body grouping codes; the next fixed seed found 19 differences at `0;-0;0;#,,,#`. Both led to source-rule repairs and permanent Calc observations, not a quote-family blacklist. A 24-code sibling probe caught the raw-space versus escaped-space origin distinction. The audit of the separate automatic-dollar quote helper found 132 differences in 12 codes; all remain SUPPORT and are fixed by matching its optional integer prefix. Its expanded 65-code probe and 2,192-observation wide probe are zero. The structural draw was strengthened after a uniform cohort selected zero fresh escaped-quote/semicolon codes. All three acceptance samples and the long gates were restarted on the final scanner and sampler code. The census/handoff helpers were corrected to use the source section-boundary rule. Diagnostic recording/order failures were repaired while preserving all old row bytes. Intentional plant reds are separate from acceptance results.

## Durable lessons

The quote/backslash audit records the repository fact that section splitting, token scanning and automatic-dollar detection use three distinct quote rules. Regression enforcement lives in `format_code_support_sample.py` and `format_code_plants.py`: proposals alone do not guarantee a rare family reaches a finite selected sample, so eligible family strata are dealt before the general draw. Both recognizers are jointly mutated to prove that their agreement cannot hide wrong Calc text. The split and comma plants each went red in the live sampler and green when restored. Project state remains in this report; no external memory or skill file was edited.

## CAVEATS

The prescribed runtime still lacks inflate/zlib for three existing issue scripts; qpdf is absent for `issue_100_pdf_export.py`. All four failures were rerun at both this tree and ba065b2, and are not counted as passes. The remaining issue regressions passed. No hosted CI or new independent blind verdict exists for these unpushed commits. Sampling is finite, en-US only, with other locales/fill widths and other TEXT text arguments outside the claim.

## OUT

The requested local repairs, exact critic replay, samples, sweeps, Calc remeasurement and red/restored plants are recorded. Commits remain local on `runtime-next`; nothing was pushed.
