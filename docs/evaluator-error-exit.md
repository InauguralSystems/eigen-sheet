# Evaluator error exit: implementation bar for #112

This is a pre-implementation bar, with measurements of unmodified main
`9bd3e1ec26e4ffc986e432b739639e9668637c80`. It does not implement the fix.
Read [#112](https://github.com/InauguralSystems/eigen-sheet/issues/112),
[#111](https://github.com/InauguralSystems/eigen-sheet/issues/111),
[#110](https://github.com/InauguralSystems/eigen-sheet/issues/110), and
[#109](https://github.com/InauguralSystems/eigen-sheet/issues/109), including
#112's two comments. The requested `gh issue view N --comments` failed on the
retired Projects field; `gh issue view N --repo InauguralSystems/eigen-sheet
--comments --json number,title,body,comments,url` returned their contents.

## Scope and limits of the claim

The change must preserve the syntax boundary of an argument independently of
its evaluation outcome. Its scope includes IFERROR, IFNA, ISERROR, ISERR,
ISNA, ISBLANK, ISNUMBER, ISTEXT, ISLOGICAL, ISEVEN, ISODD, TYPE, and the N/T
reader shared with the predicates. Parity predicates propagate argument
errors; the other predicates inspect them. This is not a prescription to
make ISEVEN/ISODD swallow errors.

The same requirement applies to argument lists read by `_parse_args2`,
scalar lists read by `_collect_args`, the text dispatcher's inline reader,
and scalar expressions given a range. SUM/MIN/VLOOKUP/INDEX positions, plus
MAX/AVERAGE/COUNTIF/SUMPRODUCT siblings, are measured below. The scope is the
argument-reader mechanism, not a promise that these examples enumerate its
possible consumers. Operand error precedence is included for `+ - * / ^ &
= <> < <= > >=`, in both operand orders.

Runtime `value` raises during argument evaluation are in scope in the
runtime's **default mode**. This includes int64 overflow around positive and
negative 2^63, independently of double overflow. The population probes date,
string, and INDEX arithmetic as well as double overflow, NaN-producing
POWER, normal tiny numbers, and subnormal literals/results. The rule below
is based on the runtime error kind, rather than a list of raising functions.
These probes do not establish an exhaustive census of reachable raises.

`EIGS_STRICT=1` is outside this bar. The runner removes EIGS_STRICT from the
child environment. In runtime revision `39297843251841ed6da8b78e2fad2dd010ed8463`,
`src/state.c:60` initializes `strict_arithmetic` with default 0; strict mode
adds IEEE arithmetic traps and changes where evaluation unwinds. A separate
strict-mode measurement and acceptance contract is needed before claiming
strict parity. Default-mode integer overflow is not a strict-mode exemption.

Not claimed: a fix in this commit; Calc parity for the complete function
library, arbitrary UDF semantics, arbitrary formula grammar, strict mode,
GUI rendering, format codes, or the full int64/double input space. Finite MOD
rounding (#110) and standalone tiny-number rows (#109) are measured context,
separately marked in the data. Finite MOD rounding and tiny-number display
are not prerequisites for this error-exit change. The `1E-308` input-refusal
slice in required compound rows is a prerequisite, overlapping #109's
literal policy: an input refusal must not become a caught evaluation error.
MOD's **overflowing quotient error token** is also a prerequisite.
Unsupported IS* names are not added by this bar.

## Reproducible measurements

Data: [`tests/issue_112_error_exit_calc.tsv`](../tests/issue_112_error_exit_calc.tsv).
Generator/recorder/checker:
[`tests/issue_112_error_exit_bar.py`](../tests/issue_112_error_exit_bar.py).
The TSV holds formula, class, source, position, wrapper, acceptance role, raw
Calc display, and current sheet display. `wrapper=none` records the unwrapped
Calc error token; Err:502, Err:504, Err:509 and Err:514 remain distinct in the
raw data. Do not infer a wrapped result from its unwrapped partner: compare
the actual wrapped formula's measurement.

The recorded population is 8,764 rows:

- 18 sources × 7 wrappers at the direct position (126).
- Those sources × 14 list positions × 7 wrappers (1,764): first/middle/last
  in SUM, MIN, VLOOKUP, INDEX, plus single-argument SUM and MIN.
- Those sources × 12 operators × 2 sides × 7 wrappers (3,024).
- Those sources × 2 malformed tails (`X"x"`, `X 5`) × 7 wrappers (252).
- Those sources × 8 sibling consumers × direct/SUM-contained (288).
- 6 error sources × 6 error sources × 12 operators × 7 wrappers (3,024).
- Four scalar-range formulas × 7 wrappers (28); four reader siblings × 7
  wrappers (28); five continuation/coercion controls (5); eight taken/untaken
  fallback controls (8).
- Eight finite MOD formulas × 7 wrappers (56); eight tiny-number formulas ×
  7 wrappers (56); IFERROR nesting depths 1 through 105 (105).

The seven wrappers are none, IFERROR, IFNA, ISERROR, ISERR, ISNA, TYPE. The
source expressions and operator list are literal inputs to `population()`;
the list is a declared test population, not a language-wide closure claim.
The sibling consumers are ISBLANK, ISNUMBER, ISTEXT, ISLOGICAL, ISEVEN, ISODD,
N and T. Fixture: A1:A3 = 1,2,3; B1:B3 = 10,20,30; Z1:Z2 = 5000000000.
Formula row i is D_i, both in Calc and the sheet. Sheet batches retain the
full row index when resetting the sheet after 128 rows.

Exact command producing the TSV, from the repository root:

```sh
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript python3 tests/issue_112_error_exit_bar.py --record
```

This uses openpyxl → xlsx → headless Calc → CSV, as in the external half of
`tests/issue_101_nonfinite_recalc.py`. IFNA is written `_xlfn.IFNA` in xlsx,
and `IFNA` in the sheet. `fullCalcOnLoad=True`; default General format; CSV
is read with Python's CSV parser. Calc was `LibreOffice 24.2.7.2 420(Build:2)`
(`soffice --version`). The last recording began at uptime 01:02:15, load
2.37, 1.70, 1.28. The runner prints uptime and waits in 15-second intervals
when the 1-minute load exceeds 3 or soffice.bin is running. It launches Calc
synchronously, with a private profile, before running sheet batches.

The actual Calc argv for that recording was:

```sh
soffice --headless --norestore --nolockcheck -env:UserInstallation=file:///tmp/es112-calc-70_y80c2/profile --convert-to csv --outdir /tmp/es112-calc-70_y80c2 /tmp/es112-calc-70_y80c2/error_exit.xlsx
```

Temporary paths are recreated on replay. The recorder refuses missing CSV,
lost rows/columns, subprocess failure, timeout, and an unmapped Err: token.
Sheet batches use the real imported module and `sheet.recalc`/`sheet.display`.
The runtime reports version `0.48.0`; its revision/hash distinguish this
build from older binaries with that version string. The runtime checkout
was clean, and the binary's mtime followed the inspected source mtimes.

```text
sheet SHA256: c9fc72f7da91f436460eee17dd03b7872f922fd9f4b97931f3e6ebcce07198be
runtime SHA256: fd35fd8a0188b782c15b28dd9213bb26b36a42b59d347537ec377a44806aabc9
```

Canonical comparison maps the error codes below, then compares exact Decimal
values for numeric displays, or exact strings otherwise. There is no numeric
tolerance, no boolean-to-number conversion, and no merging of different raw
Err: codes in the TSV. Case/exponent spelling (`1E-020` versus `1e-20`) is not
a value difference. Tiny values displayed as 0 are differences.

The default checker recomputes current sheet answers, checks TSV membership
against the generator in order, and requires the following recomputed text
to appear verbatim in this document:

```text
argument_list	rows=1764	differ=1354
fallback_phase	rows=8	differ=4
malformed_tail	rows=252	differ=132
mod_rounding	rows=56	differ=9
nesting	rows=105	differ=7
operator	rows=3024	differ=936
other_predicate	rows=288	differ=116
precedence	rows=3024	differ=592
precedence_control	rows=5	differ=2
reader_sibling	rows=28	differ=20
scalar_range	rows=28	differ=24
source	rows=126	differ=39
tiny_literal	rows=56	differ=36
TOTAL	rows=8764	differ=3271
```

These are measured disagreements, not a count of distinct implementation
bugs. The seven rejected nesting cases are extra acceptance by the sheet;
9 finite-MOD and 36 tiny-number disagreements belong to the observation
classes. The required subset defined below is 8,645 rows with 3,219 current
disagreements.

## Findings that constrain the design

| Formula | Calc raw display | Current sheet |
|---|---|---|
| `=IFERROR(DATEDIF(-9E18,9E18,"d"),7)` | 7 | #NUM! |
| `=IFERROR(EDATE(1,9E18),7)` | 7 | #NUM! |
| `=IFERROR(YEAR(-9.223372036854775808E18),7)` | 7 | #NUM! |
| `=IFERROR(LEN(MID(REPT("a",2000),1500,9.2233720368547748E18)),7)` | 7 | #NUM! |
| `=IFERROR(INDEX(A1:A3,-9.223372036854775808E18),7)` | 7 | #NUM! |
| `=IFERROR(SUM(1/0,2),7)+1` | 8 | #ERROR |
| `=IFERROR(POWER(2,Z1:Z2),7)` | 7 | #ERROR |
| `=MOD(1E308,1E-300)` | #VALUE! | #NUM! |
| `=IFNA(MOD(1E308,1E-300),7)` | #VALUE! | #NUM! |
| `=POWER(10,400)+MOD(1E308,1E-300)` (same parenthesized operands in TSV) | #NUM! | #NUM! |
| `=1/0+"a"` | #DIV/0! | #VALUE! |
| `=IFERROR(YEAR(-9.223372036854775808E18)"x",7)` | Err:509 | #NUM! |
| `=IFERROR(CEILING(1E308,1E-308),7)` | Err:502 | 7 |
| `=IFERROR(CEILING(1E308,1E-300),7)` | 7 | 7 |
| `=MOD(1E17,0.3)` | 0 | -16 |
| `=1E-300` | 1E-300 | 0 |
| `=1E-308` | Err:502 | 0 |
| `=1E-300*1E-20` | 1E-320 | 0 |

Observed precedence: the 432 unwrapped bilateral rows (6×6×12) returned the
left source's raw token in this run. In particular, changing MOD's token
without changing precedence can break compound formulas that currently
agree by accident. Text coercion needs its own controls: `1/0+"a"` is
#DIV/0! in this Calc run, despite the current sheet test pinning #VALUE!.

An input-phase error is different from an evaluation error. The literal
`1E-308` is refused even inside IFERROR and TYPE. With that literal as the
CEILING/FLOOR significance, the wrapper remains Err:502; with `1E-300`, the
quotient still overflows and IFERROR returns 7. Thus the issue-comment
CEILING example does not demonstrate catchability through this xlsx import.
The product `1E-300*1E-20` is accepted and displays 1E-320 in Calc: literal
acceptance and result underflow are separate observations.

Another measured wrinkle: `_xlfn.IFNA(VLOOKUP(1/0,A1:B3,2),7)` gives Err:504,
where the unwrapped VLOOKUP gives #DIV/0!. Analogous first/middle-position
VLOOKUP rows account for 32 Err:504 results. This bar pins the wrapped
measurements too, rather than assuming IFNA is a transparent pass-through
for that nested shape. The reason inside Calc is not established here.

The malformed-tail population gave 224 Err:509 and 28 Err:502 results; the
latter contain the refused `1E-308` literal. A malformed formula must remain
an error, even when a runtime raise occurs before its tail is reached.
Err:509 rows specifically require the sheet's syntax error token #ERROR,
not a numeric error token that happens to be displayed as an error.

## Machine-decidable implementation rule

Use `required(r) = r.role == "required" and not (r.class == "nesting" and
r.calc starts with "Err:")`. For the 8,645 required rows, require
`canonical(candidate_display(r)) == canonical(r.calc)`, with successful
recalc and the row count/identity unchanged. A missing answer, hang, abort,
or skipped row fails. `observe-110` and `observe-109` remain measurements
and must not be reported as fixed by this change. Depths Calc rejects do
not require introducing a sheet rejection or preserving 583 as a promise.

| Raw Calc result | Required sheet result |
|---|---|
| #DIV/0!, #N/A, #NUM!, #VALUE! | same token |
| Err:502 | #NUM! |
| Err:504 | #VALUE! |
| Err:509 | #ERROR |
| Err:514 | #ERROR if comparing a rejection; outside the required depth subset |
| numeric, boolean or text result | `canonical` equality as above |

An observed Err: code is not an arbitrary synonym for #ERROR. A new raw
code in a live sample must stop the oracle for classification; extend the
mapping with a measured witness and review, not a default mapping.

The structural condition is independent of display equality. The formula
parser must establish syntax validity and argument spans without depending
on evaluation succeeding. For a valid call with argument span `[a,b)`, b
points at its grammar-derived comma or matching right parenthesis. A value
error or runtime `value` raise cannot change b. On return from an argument
reader, its cursor must equal b; on return from a list reader, it must equal
the position immediately after that list's matching right parenthesis.
The enclosing parser then consumes its own delimiters. The whole-formula
success condition is cursor == token count with valid syntax.

A validated syntax tree, parser-owned spans, or a grammar-parsing mode can
satisfy this rule. A rewind followed by `_skip_arg`/delimiter scanning cannot:
parenthesis counting does not validate the grammar. Validation must still
recognize missing operands, adjacent literals, dangling ranges and malformed
tails, including in an untaken branch. Semantic short-circuiting must not
evaluate an untaken branch just to find its end. Syntax failure takes
precedence over an argument's recoverable evaluation error; IFERROR and the
predicates must not convert malformed syntax to a value. For inputs Calc
refuses before evaluation (as measured with subnormal literals), error
wrappers must not turn that refusal into a fallback value.

For evaluation-time failures, an ordinary sheet error travels with its
argument result and completed parser position. A structured runtime error
whose `kind == "value"` is converted to a sheet error at the argument's
semantic boundary and reaches the surrounding function. The default token
for this conversion is #NUM!, pinned with a deliberately raising UDF and
the integer-overflow rows. Function-specific Calc semantics still apply:
MOD's overflowing quotient must produce #VALUE!, not #NUM!. The mapped
Calc answer, including an error in a fallback, decides the row's result.

A program fault must be rethrown with its kind/message intact: undefined
name, bad index, type mismatch, `limit`, and non-dict thrown payloads are
not numeric cell errors. Exercise these through registered UDFs inside
IFERROR and inside an ISERROR argument; additionally inject a fault into
an internal argument-evaluation helper in a scratch module. A top-level
try/catch must assert the expected payload/kind and include a failing
assertion immediately after `recalc` for the non-raising path. A catch-only
assertion is vacuous if a catch-all swallows the fault. A sibling normal
sheet must still recalc after the test catches the program fault.

## Depth and parser-position oracle

`tests/issue_112_error_exit_depth.tsv` records isolated main probes of
`F(n) = "=" + "IFERROR("*n + "1" + ",7)"*n` using the specified runtime:
**583 completes with 1; 584 aborts with `limit: call stack overflow`**.
The search measured 512,768,640,576,608,592,584,580,582,583, in that order;
it is a binary-search boundary for this family, not an exhaustive depth
claim for other formula shapes. Reproduce it with:

```sh
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript python3 tests/issue_112_error_exit_bar.py --depth
```

Calc's measured accepted depths in F(1)..F(105) were 1..98; 99..105 returned
Err:514. #112 describes Calc's depth limit as 100; the exact xlsx-imported
IFERROR-call-count boundary measured here is 98/99. Do not conflate the two
counting conventions. The implementation must be no worse than main on
formulas Calc accepts. For this finite depth population that means F(1)..
F(98) return 1 without abort; a lower maximum beyond those accepted rows is
not itself a failure. The live-sample channel below extends the comparison
to other accepted shapes and records main versus candidate on identical
formula/fixture/address inputs. This is evidence, not a proof about the
unbounded formula language.

## Acceptance oracle and self-test required before implementation approval

The implementation PR must provide `tests/issue_112_error_exit.py`. It must
consume this TSV, use the `required` predicate and token mapping above, and
run the 8,645 required rows through the candidate. It must report identities
and expected/actual values for failures, plus examined/required/compared
counts. The measurement checker in this commit pins main; it is not this
future acceptance gate and a green replay does not mean #112 is fixed.

The acceptance gate must also run parser-position assertions on the valid
argument-list/scalar-range/operator rows: obtain expected argument and list
ends from the formula parser's validated spans, and assert the reader's
returned cursor against those ends. Include `IFERROR(SUM(1/0,2),7)+1`, nested
SUM/MIN, and a nested error followed by another call and a trailing operator.
Run syntax-invalid cases with an assertion that validation fails before a
wrapper can return success. Run the program-fault and raising-UDF checks
above, followed by a clean recalc. Add counted, faulting UDFs as untaken
fallbacks: `IFERROR(1,FAULT_UDF())` and `IFNA(1,FAULT_UDF())` must return 1
with invocation count zero. The `fallback_phase` measured rows pin taken
fallback errors (`IFERROR(1/0,NA())` → #N/A and `IFNA(NA(),1/0)` → #DIV/0!),
untaken arithmetic faults, and malformed syntax in taken/untaken fallbacks.
These assertions distinguish semantic laziness from syntax validation. UDF tests have a local language/runtime
oracle; Calc is not claimed as their implementation.

On a green candidate, plant the following in a disposable module copy,
one at a time; run this same acceptance command, require nonzero exit and
named witness rows, restore, then require green again. Verify the plant
reached the imported scratch module. A syntax error, failed import or
unrelated baseline disagreement does not count as a killed plant.

| Plant | Required red witness |
|---|---|
| #112 history: `_eval_caught` catches `value`, rewinds the argument start, calls `_skip_arg`, sets #NUM!; route IFERROR and `_arg_ref_or_val` through it | Recovery-skip tripwire below must fail on a valid raising argument; YEAR/DATEDIF malformed-tail and accepted-depth checks must also run |
| Catch-all: remove the `kind == "value"` restriction at a new argument catch and, separately, recalc's catch | undefined-name/index/type/limit or thrown-payload witness must return normally and fail the post-call assertion; the unplanted control must actually raise |
| Right-wins operand precedence in place of the measured left-wins rule | `POWER(10,400)+MOD(1E308,1E-300)` expects #NUM!, reverse order expects #VALUE!; `NA()+1/0` expects #N/A; compare ISNA/IFNA witnesses too |
| `_parse_args2` returns as soon as an arg errors without consuming the list | `IFERROR(SUM(1/0,2),7)+1` expects 8, `ISERROR(SUM(1/0,2))` expects TRUE; cursor assertions must fail at the unread list end |

For the historical rewind-and-skip plant, an upfront syntax validator can
reject malformed tails before the planted catch is reachable. In that design,
a surviving malformed-tail witness alone does not show that the forbidden
recovery mechanism is absent. Add a structural witness: in a scratch module,
replace the production `_skip_arg` body with a tripwire that raises a named
program fault. Evaluate exactly `=IFERROR(DATEDIF(-9E18,9E18,"d"),7)`. The
unplanted candidate must return 7 with the tripwire armed: this formula has
no untaken branch requiring traversal after the argument error is caught.
The rewind-and-skip plant must hit the tripwire on that valid formula and
turn this same gate red. Report that named failure, not an unrelated syntax
failure. If a redesign removes `_skip_arg`, instrument the corresponding
legacy recovery-scan entry when transplanting the historical plant; prove
the plant executes it. This is a check of the forbidden recovery mechanism,
not a claim that it defeats an already-complete syntax validator.

For the catch-all, test both the new catch and the outer net: broadening one
must not be masked by the other rethrowing. For precedence, establish the
correct MOD token before planting right-wins; current main's wrong #NUM!
MOD token masks the POWER+MOD distinction. For the early-return plant,
include first/middle/last and single-argument lists. For rewind-and-skip,
keep the syntax-invalid probes; passing catchability probes alone is not
an acceptance result.

A second channel must generate structural samples, with seeds chosen by the
blind reviewer after the implementation is frozen. This commit supplies a
measurement channel (128 fresh formulas per seed):

```sh
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript python3 tests/issue_112_error_exit_bar.py --sample 112
```

Replace 112 with a reviewer-chosen integer. The sample composes sources,
SUM/MIN, bilateral operators, IFERROR/IFNA with error-producing fallbacks,
and malformed tails, then selects an
outer wrapper; xlsx IFNA retains its `_xlfn.` spelling. It obtains fresh
Calc answers, rather than sampling the stored expected-answer column.
It saves the sampled formulas and raw answers as a TSV (printed temporary
path, or `--tsv /tmp/reviewer-sample.tsv`) and prints disagreement counts.
Its exit 0 means measurement
completed, not parity. The future acceptance test must use the same live
channel to compare candidate results, fail on a mismatch or missing
measurement, and save formulas/seed/fixture/address/raw answers. Preserve
formula addresses between Calc, main, and candidate; report how often source,
wrapper and shape atoms were drawn. No claim of grammar-wide sample coverage
is made. A failing live sample adds a measured regression row; it is not
silently dropped to achieve green.

## Claims discipline and search evidence

Claims about a closed population in this document are restricted to the
named TSV, generator, measured family or search below. A claim closing an
implementation class in the future PR needs its own quoted search command
and count, or wording restricted to its executed observations. A 1E308-only
probe does not establish absence of int64-overflow escapes. Inspect separate
int64, double, NaN and subnormal limits before making such a claim.

Searches run against main's sheet.eigs:

```sh
rg -n '_parse_args2 of st|_collect_args of st|_arg_ref_or_val of st|_skip_arg of st|catch ' sheet.eigs
# 16 lines: 5 _parse_args2, 3 _collect_args, 1 _arg_ref_or_val,
# 6 _skip_arg, 1 catch. Text args are also parsed inline (around line 2030).
rg -n 'if fname == "(ISBLANK|ISEVEN)" or' sheet.eigs
# 2 dispatcher condition lines; 9 distinct IS* names after extracting fname
# comparisons: ISBLANK ISERR ISERROR ISEVEN ISLOGICAL ISNA ISNUMBER ISODD ISTEXT.
rg -n 'fname == "([A-Z][A-Z0-9_.]*)"' sheet.eigs
# Python re.findall of that pattern: 236 occurrences, 115 distinct names.
rg -n 'st\.err is' sheet.eigs
# 114 lines. This is a search population, not 114 equivalent semantic exits.
```

These textual searches locate sites to inspect; they do not prove an
exception cannot leave through another call. Relevant paths read in full:
`_eval_st`, `_eval_cmp`, `_eval_expr`, `_eval_term`, `_eval_factor_raw`,
`_parse_args2`, `_arg_ref_or_val`, `_skip_arg`, the IFERROR/IFNA and IS*
branches, and recalc's catch. A future change must inspect its resulting
call graph rather than inherit a closure claim from these counts.

## Validation record and UNVERIFIED

The replay command is:

```sh
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript python3 tests/issue_112_error_exit_bar.py
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript bash tests/test_smoke.sh
```

Validation completed with exit 0 for the replay and smoke commands above.
The replay printed the class-count block above, the two SHA256 lines, and:

```text
PASS: generated membership, current sheet answers, and doc counts agree
```

The smoke command printed:

```text
PASS: recalc model (chain, SUM, precedence, cycle, topo order) byte-exact
PASS: private helpers stay out of the import surface
```

The measurement checker's own calibration used scratch copies: remove the
first TSV data row (`--tsv` override), then change `differ=1354` to
`differ=1355` in a document copy (`--doc` override). The production TSV, doc,
and evaluator were not planted. Results:

```text
drop-row rc=1: FAIL: TSV membership/order/formulas differ from generator
wrong-doc-count rc=1: FAIL: doc does not contain recomputed summary verbatim
PASS: 2/2 measurement-checker fault controls rejected
```

The blind reader chose seed 78234109 without inspecting its formulas or
answers. The live channel completed 128/128 measurements and found 81
current-main disagreements. These sampled observations are separate from
the 8,764-row fixed table. The sampled TSV and logs are included with the
external report under `es112-bar/`. The read-only review found the need for
a reachable skip tripwire, fallback witnesses, and explicit input-refusal
scope; those requirements are incorporated above.

The four evaluator plants above, candidate parser-position
assertions, program-fault propagation and candidate depth preservation are
**UNVERIFIED**: no evaluator implementation is changed in this commit.
This document specifies their pass/fail bar; it does not claim they ran.
