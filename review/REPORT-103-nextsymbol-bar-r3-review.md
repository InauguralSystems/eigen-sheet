# Blind BAR review, round 3 (final): eigen-sheet PR #103

**VERDICT: DEFECTIVE** at head `c9b64888c116b2c7d168e722435da4ec9a3c701a`

The round-2 gaps are repaired. Every pass-2 plant goes red, and so do my own
plants on the closures this round claims (terminal `;`, combining parity, #83510,
raw-code reads, waivers). The REFUSE exceptions are harmless.

One closure claim is false, and it lands on a SUPPORT row. The `colour` row's
indexed spelling `[COLORn]` is validated by `GetColor` (`zforscan.cxx:541-634`).
That function strips U+0020 and parses an integer in 1..64. The caller then
writes the stripped name back into the buffer (`zformat.cxx:1095-1104`). The bar
has five exact spellings and no row on either side of that predicate. Port
mutants of it stay green. The doc's sentence "Only `cToken == ' '` (1698, 1449),
and `case ' ':` (1734, 1910), delete a blank" is refuted live.

## Oracles, as run (output pasted)

`python3 tests/format_code_classes.py` (rc=0, 3.1 s), tail:
```
codes with exactly one verdict: examined=879 derived=879
raw-code reads with Calc witnesses: examined=39 derived=39
section-scan conditions matched: examined=33 derived=33
caller loop scope: port=79 dependencies=50 unreachable=3
format_code_sections: raw terminal codes=21 failed=0
format_code_sections: bracket whitespace codes=36 failed=0
format_code_bindings: arm outputs examined=159 derived=159
format_code_bindings: verdicts=879 waivers=9 handoffs=1634 selections=751 bodies=2308 failed=0
Calc answers (codes x values): examined=4004 derived=4004
format_code_classes: all sets examined
```
`python3 tests/format_code_sections.py`: rc=0, `format_code_sections: failed=0`.

`TMPDIR=/tmp/es103-bc6/check1 python3 tests/format_code_calc.py --check` (rc=0, live LibreOffice 24.2.7.2, fresh profile):
```
format_code_calc: LibreOffice 24.2.7.2 420(Build:2)
format_code_calc: twins=8 cells=36 differ=0
format_code_calc: metadata codes=879 differ=0
format_code_calc: rows=4004 rejected=294 SAME
```

`EIGENSCRIPT=/home/jon/src/wt/es-pc3/src/eigenscript python3 tests/diff_vs_format.py` (rc=1, as expected, since the formatter is unchanged):
```
live (bar codes on the live channel) examined=418 differ=0
examined=121348
differ=9823
```
The output is byte-identical to `review/es103-format-diff-before-r6.txt`: 9885 lines, and `diff` is empty.

Old rows, byte for byte (`git show <rev>:tests/format_code_calc.tsv` against head, as raw lines):
```
40bc0c20 lines 2181 header same True missing 0 subsequence True     (2180 data rows + final empty)
5365f52f lines 2941 header same True missing 0 subsequence True     (2940 data rows + final empty)
```
The class-row verdicts are identical at 40bc0c20, 5365f52f and c9b64888 (`section-edge` was added in round 2).

Body oracle spot check: `--check` re-measures neither `body_answers` nor the control spellings in
`tests/format_code_sections_calc.json`. I sampled them with seed 6 and re-measured them live, one
document per code:
```
bodies codes=30 cells=90 differ=0; controls=20 differ=0
```

## Plants (sandbox copy `/tmp/es103-bc6/plant`, real `format_code_classes.py`, each restored to rc=0; sandbox `diff -r` identical to the worktree afterwards)

Pass-1 plants, re-run by me (A is a condition swap, not the builder's label swap). All go red:
```
PLANT A-swap-1682-1687 rc=1  FAIL: ImpNextSymbol no BAR code reaches case@1714
PLANT B-SsStart-TAB rc=1       FAIL: section-scan port condition differs at if@1698:else: c in ' \t' expected c == ' '
PLANT E-no-duplicate-colour-cancel rc=1  FAIL: caller loop no BAR code reaches caller@903:then
PLANT F-no-condition-position-cancel rc=1  FAIL: caller loop no BAR code reaches caller@839:else
```
Pass-2 plants, re-run by me. All go red:
```
PLANT G rc=1  FAIL: section-scan port condition differs at case@1734: c in ' \t' expected c == &#x27; &#x27;
PLANT H rc=1  FAIL: section-scan port condition differs at case@1910: c in ' \t' ...
PLANT I rc=1  FAIL: section-scan port condition differs at number@1449:then: ...
PLANT M rc=1  FAIL Calc selected body '\t0;-0;0;"t"' -> '0' | 1234.5: body="1235" Calc="\t1235"
PLANT N rc=1  FAIL Calc selection '"p";' | -1234.5: port="p" Calc=""
PLANT Q rc=1  FAIL Calc handoff '[<\t=5]"a";"b"' -> '[<0.0]"a";"b"': canonical='UNMEASURED' ...
PLANT O rc=1  FAIL port/Calc verdict '[BROWN]0': port=False Calc=True
PLANT K rc=1  FAIL blank-only ';-0;0;': mode=passthrough calc="" expected="each"
```

My own plants, different from the builder's. Those on this round's claimed closures all go red:
```
Y1 combining alphabet without '*'           rc=1  FAIL raw terminal '0;-0;0;0*;' | "each": calc="0" expected="0*"
Y2 combining without parity (always True)   rc=1  FAIL Calc selected body '0**;0' -> '0**;0' | 1234.5: body=UNMEASURED Calc="1235"
Y3 #83510 sets EMPTY, not TEXT              rc=1  FAIL blank-only ';-0;0;': mode=passthrough calc="" expected="each"
Y4 raw code rstrip(" ") before 1252         rc=1  FAIL Calc handoff '0; ' -> '0;;': canonical='0;;' expected='0;'
Y5 add SUPPORT [COLOR56]0 as a waiver       rc=1  FAIL unused verdict waivers: {'[COLOR56]0'}
Y6 remove the SS,0 waiver                   rc=1  FAIL port/Calc verdict 'SS,0': port=True Calc=False
```
The plants on the indexed-colour predicate stay GREEN:
```
X2 regex  COLOR *([0-9]+) *  ->  COLOR([0-9]+)               rc=0  format_code_classes: all sets examined
X3 accept only COLOR1/5/56/57/64                              rc=0  format_code_classes: all sets examined
   bound 1..64 -> 1..65                                       rc=0  format_code_classes: all sets examined
   bound 1..64 -> 1..99                                       rc=0  format_code_classes: all sets examined
X4 canonical keeps the raw symbol (no strip)                  rc=0  format_code_classes: all sets examined
X1 bound 1..64 -> 0..65                                       rc=1  FAIL source integer overflow: oversized COLOR must cancel
```
X1's red comes only from the port's internal `[COLOR111...1]0` overflow assertion
(`lo_int32` returns 0 on overflow). It does not come from a Calc row. No TSV
code witnesses COLOR0.

## Scope: the colour finding sits on claims made in this round

`git diff 5365f52f c9b64888 -- docs/format-code-syntax.md` adds these lines:
```
+buffer. Full-symbol consumers (colour validation, condition numeric input,
+Only `cToken == ' '` (1698, 1449), and `case ' ':` (1734, 1910),
+bracket population crosses U+0020/TAB/NBSP/U+200B with leading/trailing colour,
```
- `tests/format_code_bindings.py` is a new file. Its arm-output binding ("replaces reachability as the effect check") is what counts `caller@912` as bound.
- The `[RED ]0` row (5 TSV rows), the line-41 sentence and `caller@912` PORT existed at `5365f52f`.
- So the generator is old, but this round newly claims three things that fail here: the four-site blank closure, the colour-validation accounting, and the effect binding of every PORT arm.

## Defect 1 (the largest gap): the indexed-colour spelling `[COLORn]` is unpinned on the SUPPORT `colour` row

Source: `GetColor` does three things for a `COLOR...` word. It strips U+0020
(`zforscan.cxx:610` and `:624`, `comphelper::string::strip(..., ' ')`), requires
`isAsciiNumeric` (`:626`), and accepts `toInt32` in `1..64` (`:629`). `zformat.cxx:1095-1104` then writes the changed
`sStr` back as `[COLOR5]`. That is a blank deletion outside the four sites the doc names.

Live Calc (fresh profile `/tmp/es103-bc6/probe1`, one document per code; values 1234.5, -1234.5, 0, 45000.75, "each"):
```
{"code": "[COLOR0]0",   "calc": [null, null, null, null, null], "FormatString": null}
{"code": "[COLOR65]0",  "calc": [null, null, null, null, null], "FormatString": null}
{"code": "[COLOR 5]0",  "calc": ["1235", "-1235", "0", "45001", "each"], "FormatString": "[COLOR5]0"}
{"code": "[COLOR5 ]0",  "calc": ["1235", "-1235", "0", "45001", "each"], "FormatString": "[COLOR5]0"}
{"code": "[COLOR05]0",  "calc": ["1235", "-1235", "0", "45001", "each"], "FormatString": "[COLOR05]0"}
{"code": "[COLOR\t5]0", "calc": [null, null, null, null, null], "FormatString": null}
{"code": "[color 5]0",  "calc": ["1235", "-1235", "0", "45001", "each"], "FormatString": "[COLOR5]0"}
{"code": "[RED ]0",     "calc": [null, null, null, null, null], "FormatString": null}
```
None of these codes is in the TSV, except `[RED ]0` (section-edge, REFUSE). The
TSV's only indexed spellings are `[COLOR1]0`, `[COLOR5]0.0E+0`, `[COLOR56]0`,
`[COLOR57]0` and `[COLOR64]0`.

What a formatter can get wrong and still pass the whole bar:
- **`[COLOR05]0`.** This is an indexed colour, so it is SUPPORT under `colour`. Calc shows `1235`. A formatter that requires a canonical integer shows `#FMT` and passes (plant X3 is green).
- **`[COLOR5 ]0` and `[COLOR 5]0`.** Calc shows `1235`. The bar's one trailing-blank colour row is `[RED ]0`, which is REJECTED and REFUSE (section-edge). The doc's line 41 states "`[RED ]0` is rejected", with no contrast. A builder who generalises that row shows `#FMT` here, and no row says otherwise. The owner is not even decidable from the prose: `colour` (SUPPORT, "indexed colours") or `section-edge` by analogy with `[RED ]0` (REFUSE).
- **`[COLOR65]0` and `[COLOR0]0`.** Calc rejects both. The range 1..64 is stated nowhere in the doc, and `bracket-error` covers only "an unknown word". A formatter that accepts any `COLORn` shows `1235` and passes (the 1..65 and 1..99 plants are green).

This is pass 2's Defect 3 ("reached is not checked") again, on arm `caller@912`. That arm is
counted as bound by `[BROWN]0` and `[RED ]0`, but its indexed sub-predicate has no observed
effect. The port itself is right: it agrees with Calc on every probe above.

## Defect 2: the doc's blank-deletion closure sentence is false

`docs/format-code-syntax.md`, under the number-scan table, says: "Only `cToken == ' '` (1698, 1449),
and `case ' ':` (1734, 1910), delete a blank." The builder's report adds: "Blank deletion: each of
the four sites compares exactly U+0020."

`[COLOR 5]0`, `[COLOR5 ]0` and `[COLOR  5  ]0` all register with FormatString `[COLOR5]0`, so the
buffer loses U+0020 at a fifth site: GetColor's strip plus the 1101-1104 rewrite. The raw-read
census excludes it by design, because 1101 is a write-only `remove`/`insert` and GetColor is
declared a "symbol consumer". The doc says that consumer is "accounted by the caller table", but
the caller table's effect check does not observe it (X4 is green). This is the same root as
Defect 1. I list it separately because it is a false docs claim.

## Probes between the classes (all live, one document per code; port compared on every probe)

I made 68 probe codes in all (13 in probe1, 42 in probe2, 13 in probe3). They cover:
- three blanks in every position;
- colour-only sections;
- colour plus terminal `\;`, `\;` and `\\;`;
- condition plus colour plus terminal `\;` / `*;`;
- a blank before a final `;`, and an escaped blank before `;`;
- a plain `;` after a fourth section;
- NBSP inside a condition number.

Results:
- Port and Calc agree on acceptance and text mode for all 68 codes.
- For 57 of the 60 codes the port accepts, the port's mutated buffer or its handoff equals Calc's FormatString. The other three are ScanFormat or IsNumberFormat normalisations that the doc declares as dependencies: `0\ ;` becomes `0 ;`, `0;-0;0\ ;` becomes `0;-0;0 ;`, and NBSP in a condition number gives a limit of 0.

Calc's answers are consistent with the stated prose rules. Examples:
- `0;-0;   ` hides text;
- `0;-0;0;   ` shows `each`;
- `0;-0;[RED]0\\;` (even run) gives zero `0\` and hides text;
- `0;-0;[RED]0\\\;` (odd run) gives zero `0\;` and hides text.

So apart from colour I found no counterexample to the terminal, combining or blank closures.

Notes:
- **Four sections plus a plain final `;` (a minor, second unpinned case).** `0;-0;0;;`, `0;-0;0;"t";` and `0;-0;0;0;` are accepted by Calc. Their text answers are `each`, `t` and `0`, and Calc's FormatString drops the final `;` (`0;-0;0;"t"`). No row has one.
  - These codes are covered only if `sections-extra`'s token column ("top-level `;` past the fourth section") governs. Then they are REFUSE, and `#FMT` is right.
  - If its Meaning column ("A code with five sections") governs instead, they are 4-section SUPPORT codes. The terminal closure then misses `0;-0;0;;` showing `each` where `0;-0;0;` hides text.
  - This is the same standard I apply to the colour-blank owner. It is smaller, because one reading of the doc does decide it.
- **NBSP in a condition number.** `[>1\u00a0000]0;0` registers as `[>0]0;0`, so the limit becomes 0. Condition codes are REFUSE, so this cannot change what the formatter must show.

## The six REFUSE disagreements

I read the effective per-code verdict from the checked map (`code_verdicts(class_rows(DOC))`) and the TSV:
```
''        section-edge   REJECTED x5  effective REFUSE
"0'e'"    bare           REJECTED x4  effective REFUSE
'0 (E)'   bare           REJECTED x4  effective REFUSE
'0.0E+0%' percent-repeat REJECTED x4  effective REFUSE
'SS,0'    time100        REJECTED x4  effective REFUSE
'SS.0#'   time100        REJECTED x4  effective REFUSE
0***;0, 0*\*;0, 0*_*;0   fill  REJECTED  effective OUT OF SCOPE
```
`diff_vs_format.py:403` grades a REFUSE code as `#FMT`, in the cell and in TEXT(), whatever Calc
does. So none of these exceptions changes what the formatter must show. Plants Y5 and Y6 show
that the waiver list can neither grow silently nor shrink silently.

## Largest gap

`[COLOR05]0` (and `[COLOR5 ]0`, `[COLOR 5]0`) displays `1235` in Calc, and `[COLOR65]0` / `[COLOR0]0`
are rejected. The SUPPORT `colour` row has no row on either side of GetColor's strip/integer/1..64
predicate, so a formatter that refuses `[COLOR05]0` or accepts `[COLOR65]0` passes every oracle
(port plants X2, X3, the 1..65 bound and X4 are green). The fix is to add these spellings, with their
Calc answers, to the colour population, and to name GetColor's U+0020 strip in the blank-deletion
closure.

## NOT CHECKED

- How a repaired `sheet.eigs` would behave; the formatter is unchanged.
- The 50 DEPENDENCY arms under other locales, conversion mode, NatNum12 parameters, or non-trivial IsNumberFormat input.
- The 3 UNREACHABLE arms; I did not exercise them.
- The other symbol consumers' internals (ScanFormat, IsNumberFormat, locale services) beyond the probes above. GetColor was read only because the colour row is SUPPORT.
- Pre-existing, outside this change: `0" each"` and `YYYY` are skipped by the differential as `locale-only` OUT OF SCOPE controls. The line was already present in `es103-format-diff-before-r4/r5.txt`.
- UTF-16 versus code-point offsets for astral characters (the builder states this as a caveat).
- `o3tl` / `rtl` / `comphelper` helper bodies, which are not vendored. Their behaviour on the probes was observed live only.
- The builder's own plants J, P, T, U, V and W. I read their transcript but did not re-run them.
- Probe text-mode agreement was compared on the text cell. Per-value section selection was not compared against the port for the probes; I checked it by inspection only.
- My probe and plant drivers are in the session scratchpad. They are not in `/tmp/es103-bc6`, which holds their inputs and outputs.
- Disclosure: my first plant batch (G..X3) ran while the live `--check` was running. Those plants are pure Python and `--check` came back SAME. I re-ran X1, X2, X3, O, both bounds and X4 alone afterwards, with the same results.

## LAYER

The gap is in a **plant's witness**, the population for a PORT arm's effect: indexed-colour spelling at `caller@912`. It is the same layer as pass 2's Defect 3, plant O (named colour spelling, now bound). The pass-2 lesson was applied to the named branch of that arm but not to its indexed branch.

## BLOCKING

Yes, for "SOUND". The SUPPORT `colour` row cannot hold a formatter to Calc for `[COLOR05]0`, `[COLOR5 ]0`, `[COLOR 5]0`, `[COLOR0]0` or `[COLOR65]0`. The doc's four-site blank closure is false.

## ACCEPTANCE

- **Final raw `\;` / `_;` / `*;` pinned in all four positions; 1252 reads the raw code:** VERIFIED. There are 21 terminal codes in the TSV, and plants Y4 and K go red. My probes `0;-0;[RED]0\\;` and `0;-0;[RED]0\\\;` match the stated rule.
- **"Only U+0020 is deleted at the four sites" (1698, 1449, 1734, 1910):** REFUTED. `[COLOR 5]0` and `[COLOR5 ]0` register as `[COLOR5]0` (GetColor `zforscan.cxx:610/624`, rewritten at `zformat.cxx:1101-1104`). For TAB/NBSP/U+200B at the four sites it holds: G, H, I and B go red.
- **Effects bound for every PORT arm (K, M, N, O, Q):** VERIFIED for those five plants and for my Y1-Y3. REFUTED for `caller@912`'s indexed branch: X2, X3, the 1..65 bound, the 1..99 bound and X4 are all green.
- **Six REFUSE disagreements change no formatter output:** VERIFIED. The effective verdict is REFUSE for all six, Calc REJECTED, and `diff_vs_format.py:403` expects `#FMT`. Y5 and Y6 go red.
- **2,180 and 2,940 old rows byte-preserved:** VERIFIED. Missing 0, subsequence True, for both.
- **18 plants red then restored:** PARTLY VERIFIED. I re-ran A, B, E, F, G, H, I, K, M, N, O and Q (all red). I did not re-run J, P, T, U, V or W.
- **Raw-read census of 39 is complete:** VERIFIED as a census of buffer reads. It excludes symbol consumers by design, and the colour gap enters through that exclusion.
- **`--check` SAME:** VERIFIED. `rows=4004 rejected=294 SAME`, `metadata codes=879 differ=0`. Bodies were spot-checked live: 90 cells, 0 differ.
- **Populations CLOSED by the source predicates:** REFUTED for `colour` (see above). No counterexample was found for the terminal, combining, blank-only or condition closures in 68 live probes.

— blind critic (Claude Opus 5.5)
