PR #103 BAR amendment, round 3 — builder report

Worktree /home/jon/src/wt/es103; runtime-next; base 5365f52faff87c123ceb83d1a7bb6fd6d01b5815.
BAR only. sheet.eigs is byte-identical to the base. No push.
The second blind review was committed unchanged FIRST as 5ea35e1.

1. Final raw semicolons and every raw-code reader

The sections population includes final backslash/underscore/star semicolons in
all four section positions, plus quoted controls (21 terminal codes). Both
sections and literal prose explicitly state 1252's ORIGINAL-STRING last-character
rule. It is separate from 1815's scanner separator test. Terminal underscore
and star measurements under sections are controls, preserving blank REFUSE and
fill OUT OF SCOPE. No existing row verdict changes.

Measured Calc strings (1234.5, -1234.5, 0, text each):

| Code | positive | negative | zero | text |
|---|---|---|---|---|
| `0\;` | "1235;" | "" | "0;" | "each" |
| `0;-0;0\;` | "1235" | "-1235" | "0;" | "" |
| `0;\;` | "1235" | ";" | "" | "each" |
| `0_;` | "1235 " | "" | "0 " | "each" |
| `0*;` | "1235" | "" | "0" | "each" |

The raw-reader census now includes the ENTIRE constructor, not just its loop,
and local scanner helpers: 39 reads, exact source expressions, Calc codes and
rows for each. It includes current-token reads, locale lookahead, combining
lookbehind, condition-body/locale reads, keyword copies/slices/uppercase,
condition/prefix closing brackets, original and mutated final characters,
post-loop GENERAL fallbacks and input/output copies. Write-only edits are
excluded. Non-en-US and service boundaries are named rather than ported.

Closing outputs:
  raw-code reads with Calc witnesses: examined=39 derived=39
  format_code_sections: raw terminal codes=21 failed=0

2. Only U+0020 is deleted at the four sites

The actual C++ predicates are cToken == ' ' at 1698 and 1449, and case ' ':
at 1734 and 1910. Character-case Python AST arguments are now checked against
source labels. The ImpGetNumber loop, closing bracket and deletion decisions
are included, not only the original if-statements in ImpNextSymbol.

The 36 bracket codes cross U+0020/TAB/NBSP/U+200B with bracket-leading colour,
colour suffix, bracket-leading condition, locale suffix, between operator
characters, before the number, between digit runs and after the number. The
18 existing non-U+0020 section-start cases and the one/two-blank pairs remain.

Calc observations include [TAB RED]0 rejected versus [ RED]0 accepted; TAB
between < and > changes the condition; TAB between 5 and 000 changes the
limit relative to U+0020. These are actual characters in the encoded TSV,
never normalized. G, H and I each go red independently.

Closing outputs:
  section-scan conditions matched: examined=33 derived=33
  format_code_sections: bracket whitespace codes=36 failed=0

3. Effects, including K, M, N, O and Q

The port returns operators and limits and performs the 1176/1181 separator
splice. Therefore 0; reaches caller@1268:then; deleting its insert changes the
mutated-buffer observation. 1268:then is PORT, not a dependency.

Every code's lexical accept/reject is compared to the TSV and to Calc metadata.
For accepted codes, reconstructed handoff AND mutable buffer are independently
normalized by Calc and compared with the original FormatString. Colours stay
exact. Only numeric spelling in actual condition prefixes is compared as a
double; displayed text is always byte exact.

Joining sections alone was insufficient: Calc can recover a wrong partition.
The final check also renders selected bodies separately in Calc for all three
nonnegative values, keeping non-condition prefixes. There are 553 body controls
and 1,657 independently recorded cells, used for 2,308 comparisons. Distinct
literal sections observe all 36 operator pairs with two unequal limit pairs
(72 codes), three-way first-limit witnesses, endpoint/equality second-limit
probes and default/empty-section selection. Calc metadata independently
observes both assigned limits.

The independent audit found an EMPTY-to-SCAN survivor. The observer now reads
the type: source 2591-2599 returns empty for EMPTY and Standard for zero-token
non-EMPTY. Standard comes from the independently measured GENERAL row. Own
plant U reproduces and kills that survivor; V kills a lost interior-star
boundary with an actual Calc body rejection. No additional blind round was
started after this final audit.

Closing outputs:
  caller loop scope: port=79 dependencies=50 unreachable=3
  format_code_bindings: arm outputs examined=159 derived=159
  format_code_bindings: verdicts=879 waivers=9 handoffs=1634 selections=751 bodies=2308 failed=0

The effect count includes the six number-scanner arms. A code must pass its
verdict/handoff/body/selection observations to bind an arm. Waived codes do
not satisfy that count.

4. The six REFUSE disagreements

| Code | Lexical port | Calc | Required formatter result |
|---|---|---|---|
| empty string | handoff | REJECTED | #FMT |
| 0'e' | handoff | REJECTED | #FMT |
| 0 (E) | handoff | REJECTED | #FMT |
| 0.0E+0% | handoff | REJECTED | #FMT |
| SS,0 | handoff | REJECTED | #FMT |
| SS.0# | handoff | REJECTED | #FMT |

The empty code is rejected by the outer addNew boundary; the five bodies reach
downstream ScanFormat validation. All six retain REFUSE, so their lexical
acceptance cannot alter the required #FMT in a formatted cell or TEXT().
Exceptions are exact, required to be used, and pinned to REFUSE/Calc rejection.
There is no SUPPORT exception. The combining cross adds three analogous
fill-only OUT OF SCOPE rejects: 0***;0, 0*\*;0, 0*_*;0. They are separately
pinned OUT OF SCOPE; their width/font-dependent display is not promised.

All four requested commands were run to completion:

| Command | Exit | seconds | last line |
|---|---:|---:|---|
| python3 tests/format_code_classes.py | 0 | 3.14 | format_code_classes: all sets examined |
| python3 tests/format_code_sections.py | 0 | 0.98 | format_code_sections: failed=0 |
| python3 tests/format_code_calc.py --check | 0 | 128.77 | format_code_calc: rows=4004 rejected=294 SAME |
| python3 tests/diff_vs_format.py | 1 | 176.67 | differ=9823 |

The differential is a measured failing formatter baseline, not a green
formatter: examined=121348, differ=9823, live examined=418 differ=0.
It is saved in review/es103-format-diff-before-r6.txt as requested.
No formatter repair was made. Nonzero DIFF counts by class (bar plus
sample/protected runs merged):

  bare: 4
  blank: 8
  colour: 10
  section-edge: 14
  sections: 9787

Exact DIFF channel groups:

  bar:bare: 4
  bar:blank: 8
  bar:colour: 10
  bar:section-edge: 14
  bar:sections: 257
  cross:protected:sections: 6576
  cross:sample:sections: 2954

All other measured classes have zero DIFF lines. Changing the sections sample
changes which 548-value crosses run, so this total is not a formatter improvement
claim relative to r5.

5. Every fault plant, red then restored

The transcript is review/es103-bar-r3-plants.txt. Each red is exit 1 from the
REAL format_code_classes.py; each restoration is exit 0, all sets examined.
No expected-port-object snapshots are used as an oracle.

| Plant | Red evidence | Restored |
|---|---|---|
| A | FAIL: section-scan port condition differs at if@1682:else: c == ';' expected c == '[' | exit 0 |
| B | FAIL: section-scan port condition differs at if@1698:else: c in ' \t' expected c == ' ' | exit 0 |
| E | FAIL caller cancel '[RED][BLUE]0': None expected 'color prefix' | exit 0 |
| F | FAIL: caller loop no BAR code reaches caller@839:else | exit 0 |
| G | FAIL: section-scan port condition differs at case@1734: c in ' \t' expected c == &#x27; &#x27; | exit 0 |
| H | FAIL: section-scan port condition differs at case@1910: c in ' \t' expected c == &#x27; &#x27; | exit 0 |
| I | FAIL: section-scan port condition differs at number@1449:then: self.buf[self.pos] in ' \t' expected self.buf[self.pos] == ' ' | exit 0 |
| K | FAIL Calc handoff '0;' -> '0': canonical='0' expected='0;' | exit 0 |
| M | FAIL Calc selection '  ;-0;0;' / -1234.5: port="" Calc="-1235" | exit 0 |
| N | FAIL Calc selection '"p";' / -1234.5: port="p" Calc="" | exit 0 |
| O | FAIL port/Calc verdict '[BROWN]0': port=False Calc=True | exit 0 |
| Q | FAIL Calc handoff '[<0]"p";[<45000.75]"n";"z"' -> '[<45000.75]"p";[<0.0]"n";"z"': canonical='UNMEASURED' expected='[<0]"p";[<45000.75]"n";"z"' | exit 0 |
| J-own-raw | FAIL: caller-scan port condition differs at caller@1252:else: index < 3 and self.code.endswith(';') and (not self.combining(len(self.buf) - 2)) expected index < 3 and self.code.endswith(';') | exit 0 |
| P-own-colour | FAIL Calc handoff '  [RED]0' -> '[BLUE]0': canonical='[BLUE]0' expected='[RED]0' | exit 0 |
| T-own-text | FAIL blank-only ';-0;0;': mode=passthrough calc="" expected="each" | exit 0 |
| U-own-empty-type | FAIL Calc selection '"p";' / -1234.5: port="-1234.5" Calc="" | exit 0 |
| V-own-interior-star | FAIL Calc selected body '0*;0' -> '0*' / 1234.5: body=REJECTED Calc="1235" | exit 0 |
| W-own-duplicate | FAIL: crossed row section-edge repeats a code | exit 0 |

6. Populations and why their lexical quotient is closed

- Terminal separators: 1252 has only original final-character == semicolon and
  index < 3; 1271 adds index == 2 and mutated final-character == semicolon.
  All four positions, the three combining labels and quoted-ending controls
  separate those predicates. Earlier spelling cannot change those tests once
  the same lexical state/position is reached. Blank-only endings exercise the
  independent difference between original and mutated strings.
- Combining: IsCombiningSymbol's alphabet is exactly backslash/underscore/star.
  All 39 words of lengths 1..3 cover each label, mixed adjacency and odd/even
  parity, followed by a nonmember 0. Longer runs repeat the same Boolean toggle;
  no fourth source label or additional parity state exists at this pin. The
  terminal position cross covers caller index effects; separate body rendering
  makes a wrong partition observable rather than letting Calc recover it.
- Blank deletion: each of the four sites compares exactly U+0020. All other
  code points take the nonblank arm; TAB/NBSP/U+200B distinguish common trimming
  alternatives at every location. One/two-blank controls test the self-loop.
  Repeating U+0020 adds loop iterations, not another transition. Later number
  parsing is a separately declared service, not silently treated as deletion.
- Conditions/defaults/limits: the six source operators are exhausted, including
  all ordered pairs. Unequal limits prevent swapped fields from agreeing;
  first-limit below/equal/above witnesses distinguish the six comparisons;
  second limits are endpoint/equality probes, with both fields independently
  observed through canonical metadata. One/two/three-body,
  trailing-empty and missing-condition-format controls cover defaults and the
  post-loop raw-semicolon tests. Arbitrary numeric spelling is external where
  the port reports no numeric value; it is not a new claimed parsed limit.
- Keywords/numerals: all accepted NatNum0..19 and DBNum1..9 values remain in the
  ledger, with range exits, no suffix, signs, whitespace, numeric-prefix tails,
  non-ASCII digits, int32 endpoints/overflow and ASCII case variants. Those
  cover the helper predicates and fixed keyword+ONE-character slice. Larger
  valid runs repeat integer accumulation; out-of-range results use the same
  fallback. Free NatNum12 parameters and locale services remain dependencies.
- Locale/raw readers/endpoints: the whole constructor/helper census prevents
  another indexed/copy/slice read disappearing outside the denominator. Hex
  digit/lower/upper/other classes, missing/8/excess characters, special locale
  sentinels, all EOF scanner states and source arms have explicit rows. Non-US
  pre-loop replacement and substitute-error positions are named dependencies,
  with Calc measurements, not claimed en-US executed arms.
- The existing literal/digits/decimal/grouping/percent/exponent/colour/date
  generators retain their original finite cases. SUPPORT counts are 40, 76, 8,
  13, 8, 76, 21 and 72 respectively; sections now has 129. Original 2180 rows
  and all 2940 r2 rows are byte-preserved subsequences with zero missing lines.
  This round closes the listed lexical predicate classes; it does not claim
  exhaustive testing of every cross-product of unrelated formatter syntax.

The endpoint generator was found to list [RED ]0 twice. Its published count is
now 103 UNIQUE codes, and a duplicate plant fails the new cardinality check.
The final recorder manifest is EXACTLY the same 4004 ordered cells as the live
SAME run; the deduplication changes no Calc query or stored answer.

7. Times, tooling, retries, commits

Runtime: EIGENSCRIPT=/home/jon/src/wt/es-pc3/src/eigenscript, not rebuilt.
Calc: LibreOffice 24.2.7.2 420(Build:2), headless, one process at a time, one
fresh document per code and fresh profiles under /tmp/es103-nx3. Long commands
were under timeout. No GUI, concurrent heavy jobs, push or sheet.eigs edit.

Final timings are in review/es103-bar-r3-timings.json. The final 17-plant train
was 109.13 seconds; the additional duplicate plant plus restored gate was 6.62
seconds, 18/18 red and restored. Earlier calibration trains were expanded after
the independently found EMPTY/type and partition-observation defects; those
were observer repairs, not environmental flaky reruns.

The required Calc full-file check succeeded on its first final run (128.77 s).
The differential's first start failed in 0.72 s with KeyError: sections because
OUT OF SCOPE controls were measured under a SUPPORT row. Fixing ownership in
the skip ledger allowed the retry to complete in 176.67 s. The sampler and
SUPPORT-rejection check also use the effective code verdict. A controlled
sampler probe excludes underscore/star controls from the SUPPORT cross.
Draft metadata probes attempted before their recorder finished had no accepted
results; a constructor-census draft hit an append-only line before write-only
appends were excluded. Final fast/full checks above completed with no service
failure. Temporary drivers and raw debug logs stay under /tmp/es103-nx3.

The raw differential stdout retains two trailing blanks on empty OUT OF SCOPE
skip lines. The source whitespace check excludes only that unmodified raw log.

Code commits (a final report/evidence commit follows):

6655e65 test(format): preserve control verdicts and unique populations
9a4e1f6 docs(format): enumerate exact lexical and Calc verdict boundaries
941487a test(format): bind reached section arms to Calc effects
b727051 test(format): bind character cases and condition-number blank deletion
4194cb5 test(format): bind raw terminal semicolons and census raw readers
5ea35e1 docs: preserve second blind nextsymbol bar review

Distill: reaching a label does not observe its effect. A reconstructed input
can let the reference parser undo a bad partition. The durable repair is the
Calc metadata/verdict/body oracle plus the EMPTY-type and partition plants,
not another assertion that a trace label was visited.

CAVEATS

The formatter baseline still fails, as expected with sheet.eigs unchanged;
exit 1 from the completed differential must not be represented as a passing
formatter. IsNumberFormat, ScanFormat typing/normalization/text relocation,
conversion, installed locales/uppercase, extended-LCID calendar/numerals and
non-en-US pre-loop replacement retain explicit dependency boundaries (50 arms).
Three unreachable arms remain source-invariant claims. The six REFUSE and
three fill-only OUT OF SCOPE lexical/Calc disagreements are exact checked
exceptions, with no SUPPORT exception. The four vendored files do not include
all o3tl/rtl helper implementations. Unicode positions in the port are Python
code-point offsets rather than C++ UTF-16 code-unit offsets. The closure above
is for the declared lexical equivalence classes in the fixed en-US environment,
not all combinations of every number-format syntax or all locale data. The
final observer changes were proven by plants; no further blind round was run.

OUT
