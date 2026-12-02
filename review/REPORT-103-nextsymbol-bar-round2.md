# PR #103 bar amendment, round 2

BAR-only repair on runtime-next; no push. The first commit preserves the blind review verbatim (SHA256 5dc5a9525c7fc3571e53164d4e2365c94c6ac6b29c1544ece08c7b7b009d71a3). sheet.eigs is byte-identical to 792d86e9.

1. One verdict per code. Interior U+0020 codes 0 0 / 0  0 are SUPPORT. Measurement controls retain the original ledger key, and take the code’s checked effective verdict. No conflicting verdict claims are accepted.
```text
codes with exactly one verdict: examined=666 derived=666
original Calc rows: unchanged=2180 changed=0
cross verdict conflicts: 0
format_code_classes: all sets examined
```

2. Blank-only sections. Port the mutated-buffer #83510 branch and retain scanned/inferred section types. Twenty-two generated blank-only/control codes cover all four positions, terminal/followed by separator, one/two blanks, whole blank codes, and colour-only blanks. All four numeric cells are checked against recorded empty-section controls; text selection is checked against the port.
```text
format_code_sections: blank-only codes=22 failed=0
'0;-0; '    text=''
'0;-0;'     text='each'
'0;-0;0; '  text='each'
'0;-0;0;'   text=''
'  '        numeric='' text='each'; empty code REJECTED
```

3. Caller population and predicates. The entire C++ caller contributes 132 arms. The table compares source C++ tokens and actual Python AST predicates; it is an explicit reviewed translation, not a proof of equivalence.
```text
section-scan conditions matched: examined=19 derived=19
caller loop table: examined=132 derived=132
caller loop executable arms: examined=80 derived=80
caller loop reached by BAR codes: examined=76 derived=76
caller loop accounted arms: examined=132 derived=132
caller loop scope: port=76 dependencies=53 unreachable=3
caller-scan conditions matched: examined=64 derived=64
```

4. Retained whitespace and bracket spaces. Eighteen codes put TAB/NBSP/U+200B in every section and after colour. Tagged JSON transports delimiter-containing code fields without changing existing ledger bytes. All displayed answers stay byte exact.
```text
TAB+0   -> "\t1235"
NBSP+0  -> "\u00a01235"
U+200B+0 -> "\u200b1235"
[$ EUR]0 -> " EUR1235"
[RED ]0 -> REJECTED
format_code_sections: retained whitespace codes=18 cells=90 failed=0
format_code_sections: failed=0
format_code_calc: rows=2940 rejected=137 SAME
```

Every plant was run in the authorized tree, returned exit 1, then restored from a byte snapshot and rerun with exit 0. The final TAB plant ran standalone sections, independently of the predicate-contract check.

duplicate-verdict:
```text
FAIL: codes with conflicting verdicts: {'0 0': ['REFUSE', 'SUPPORT']}
RESTORED: format_code_classes: all sets examined
```

blank-third-text:
```text
FAIL blank-only ';-0;0;': mode=passthrough calc="" expected="each"
FAIL blank-only '0;;0;': mode=passthrough calc="" expected="each"
FAIL blank-only '0;-0;;': mode=passthrough calc="" expected="each"
FAIL blank-only '0;-0;0;': mode=passthrough calc="" expected="each"
FAIL blank-only ' ;-0;0;': mode=passthrough calc="" expected="each"
FAIL blank-only '0; ;0;': mode=passthrough calc="" expected="each"
FAIL blank-only '0;-0; ': mode=passthrough calc="" expected="each"
FAIL blank-only '0;-0; ;': mode=passthrough calc="" expected="each"
FAIL blank-only '  ;-0;0;': mode=passthrough calc="" expected="each"
FAIL blank-only '0;  ;0;': mode=passthrough calc="" expected="each"
FAIL blank-only '0;-0;  ': mode=passthrough calc="" expected="each"
FAIL blank-only '0;-0;  ;': mode=passthrough calc="" expected="each"
RESTORED: format_code_sections: blank-only codes=22 failed=0
```

swapped-labels:
```text
FAIL: section-scan port condition differs at if@1682:else: c == ';' expected c == '['
FAIL: section-scan port condition differs at if@1682:then: c == ';' expected c == '['
FAIL: section-scan port condition differs at if@1687:else: c == '[' expected c == ';'
FAIL: section-scan port condition differs at if@1687:then: c == '[' expected c == ';'
RESTORED: format_code_classes: all sets examined
```

skip-tab:
```text
FAIL: section-scan port condition differs at if@1698:else: c in ' \t' expected c == ' '
FAIL: section-scan port condition differs at if@1698:then: c in ' \t' expected c == ' '
RESTORED: format_code_classes: all sets examined
```

duplicate-colour-cancel:
```text
FAIL caller cancel '[RED][BLUE]0': None expected 'color prefix'
FAIL: section port self-test against Calc TSV
RESTORED: format_code_classes: all sets examined
```

condition-position-cancel:
```text
FAIL: caller loop no BAR code reaches caller@839:else
FAIL: caller loop reached by BAR codes: examined 75 of 76
FAIL: caller loop accounted arms: examined 131 of 132
FAIL caller cancel '0;[>0]0': None expected 'condition position'
FAIL caller cancel '[>0][<0]0': None expected 'condition position'
FAIL caller cancel '0;0;[>0]0': None expected 'condition position'
FAIL: section port self-test against Calc TSV
RESTORED: format_code_classes: all sets examined
```

skip-tab-behavior:
```text
FAIL retained whitespace '\t0;-0;0;"t"': [{'offset': 0, 'char': '\t', 'state': 'SsStart'}]
FAIL retained whitespace '0;\t-0;0;"t"': [{'offset': 2, 'char': '\t', 'state': 'SsStart'}]
FAIL retained whitespace '0;-0;\t0;"t"': [{'offset': 5, 'char': '\t', 'state': 'SsStart'}]
FAIL retained whitespace '0;-0;0;\t"t"': [{'offset': 7, 'char': '\t', 'state': 'SsStart'}]
FAIL retained whitespace '\t0': [{'offset': 0, 'char': '\t', 'state': 'SsStart'}]
FAIL retained whitespace '[RED]\t0': [{'offset': 5, 'char': '\t', 'state': 'SsStart'}]
RESTORED: format_code_sections: TSV transport cases=6 failed=0
```

Differential: review/es103-format-diff-before-r5.txt (exit 1, expected because formatter is unchanged).
```text
bar:bare=4
bar:colour=10
bar:section-edge=9
bar:sections=233
cross:protected:sections=6576
cross:sample:sections=3678
live (bar codes on the live channel) examined=418 differ=0
examined=119748
differ=10510
```

Times and retries (seconds, monotonic wall clock):
```text
{"name": "classes-final", "rc": 0, "seconds": 2.547}
{"name": "sections-final", "rc": 0, "seconds": 0.203}
{"name": "calc-final", "rc": 0, "seconds": 129.075}
{"name": "diff-final", "rc": 1, "seconds": 200.417}
new Calc cells: 105 in 7.356s; 80 in 12.328s; 100 in 5.751s
plants: 0.199–2.123s per arm; all red and restored
```

No LibreOffice or differential retries/timeouts. One NBSP self-test expectation was corrected from U+0020 to the measured U+00A0; no Calc output was normalized. Two skill-hook stops were resolved by loading the named skills. Tools: system Python 3.12, UNO, headless LibreOffice 24.2.7.2 420(Build:2), pinned EigenScript /home/jon/src/wt/es-pc3/src/eigenscript (not rebuilt). Every LO invocation used its own profile under /tmp/es103-nx2; one heavy job at a time.

Final cheap checks were rerun after prose/aggregate-reporting assertions. Their populations/verdict maps and the ledger bytes exactly match the snapshot used for the full Calc recheck and differential.

CAVEATS: 53 caller arms remain explicitly scoped to conversion/locale/numeric-input/ScanFormat services, post-ScanFormat buffer rewriting or metadata, and three arms are unreachable under the prefix-loop invariant. These are counted, not claimed as executed lexical coverage. The port is a lexical handoff/type instrument; Calc remains the acceptance/display oracle. Unicode offsets count code points, not UTF-16 units. There is no claim of every possible prefix combination or locale. The formatter remains unchanged and has 10,510 measured differences. Independent critic evidence: review/REPORT-103-nextsymbol-bar-round2-critic.txt.

Distillation: the review’s repeated failures now have mechanical checks in the bar: measurement provenance cannot decide grading; handoff identity includes text-section type; transition identity includes its predicate; whitespace witnesses retain their measured characters. Repo facts live in the syntax document and the port, with no formatter changes.

OUT
