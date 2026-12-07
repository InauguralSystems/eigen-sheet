# Evaluator error-handling differences from LibreOffice Calc

This record compares eigen-sheet with LibreOffice Calc 24.2.7.2 on the
formulas below. Matching results are retained alongside differences to show
where small changes to an expression change its error handling. The
observations are scoped to these formulas, fixtures and runtime.

## Measurements

Every row was measured on 2026-12-03, with the formula in D1 unless its row
states another cell, on a fresh sheet holding the fixture below.

- **Main**: eigen-sheet's [`sheet.eigs`](../sheet.eigs) at commit
  `9bd3e1ec26e4ffc986e432b739639e9668637c80`, on EigenScript 0.48.0 in the
  default arithmetic mode (`EIGS_STRICT` unset). SHA256 of `sheet.eigs`:
  `c9fc72f7da91f436460eee17dd03b7872f922fd9f4b97931f3e6ebcce07198be`; of the
  runtime binary: `fd35fd8a0188b782c15b28dd9213bb26b36a42b59d347537ec377a44806aabc9`.
- **Calc raw**: LibreOffice Calc 24.2.7.2. The fixture and formula were
  written to `.xlsx` with openpyxl, recalculated headless, and exported to CSV,
  with `IFNA`, `IFS` and `SWITCH` spelled `_xlfn.IFNA`, `_xlfn.IFS` and
  `_xlfn.SWITCH`. Error codes such as `Err:504`, `Err:508` and `Err:517` are
  kept as Calc printed them.

Most rows were first measured during the
[evaluator comparison work](https://github.com/InauguralSystems/eigen-sheet/pull/114)
and on [#112](https://github.com/InauguralSystems/eigen-sheet/issues/112).
All 74 rows, both columns, were measured again at their stated cells before
this document was merged, and every answer matched.

For the first table, C1 is `=1/0`, C2 is `=SQRT(-1)`, C4 is `=NA()`,
and C6 is `=MOD(1E308,1E-300)`.

For the remaining tables, the fixture is:

- A1:A3 contain 1, 2, 3; B1:B3 contain 10, 20, 30.
- C1 is `=1/0`, C2 is `=NA()`, C3 is `="a"+1`, C4 is `=POWER(10,400)`,
  and C5 is `=SQRT(-1)`.
- E1:E5 contain the native error texts `#DIV/0!`, `#N/A`, `#VALUE!`,
  `#NUM!`, `#NUM!`.
- Z1 and Z2 both contain 5000000000.

## Operand and argument error precedence

These rows use the first fixture. Reference errors and errors computed
inside an expression can produce different precedence results.

| Formula | Main | Calc raw |
|---|---|---|
| `=C1+C4` | #N/A | #N/A |
| `=C4+C1` | #DIV/0! | #DIV/0! |
| `=(NA())+C1` | #DIV/0! | #N/A |
| `=(1/0)+C4` | #N/A | #DIV/0! |
| `=C2+C6` | #NUM! | #VALUE! |
| `=IFNA(C1+C4,7)` | 7 | 7 |

The next rows use the fixture for the remaining tables. Parentheses,
reference-returning functions, arithmetic chains and range readers are
represented separately.

| Formula | Main | Calc raw |
|---|---|---|
| `=(C1)+(C2)` | #N/A | #N/A |
| `=IF(1,C1)+C2` | #N/A | #N/A |
| `=INDEX(C1:C5,1)+C2` | #N/A | #N/A |
| `=C1*1+C2` | #N/A | #DIV/0! |
| `=C1+C2+C3` | #VALUE! | #N/A |
| `=IFNA(C1+C2+1/0,7)` | #DIV/0! | 7 |
| `=IFNA(SUM(C1:C2),7)` | 7 | #DIV/0! |
| `=IFNA(SUMPRODUCT(C1:C2),7)` | 7 | #DIV/0! |
| `=AVERAGE(C1:C2)` | #N/A | #DIV/0! |

Argument readers also differ in which error reaches IFNA:

| Formula | Main | Calc raw |
|---|---|---|
| `=IFNA(MOD(1/0,NA()),7)` | 7 | 7 |
| `=IFNA(MOD(NA(),1/0),7)` | 7 | #DIV/0! |
| `=IFNA(ROUND(1/0,NA()),7)` | 7 | #DIV/0! |
| `=IFNA(SUM(NA(),1/0),7)` | #DIV/0! | 7 |
| `=IFNA(SUM(1/0,NA()),7)` | #DIV/0! | #DIV/0! |

## Calc Err:504 continuation and Err:517

In these measurements, adding certain functions or an untaken branch
changes Calc's raw error. The division by 3 is a control.

| Formula | Main | Calc raw |
|---|---|---|
| `=VLOOKUP(C1+1,A1:B3,2,0)+ISTEXT(A1)` | #DIV/0! | Err:504 |
| `=VLOOKUP(C1+1,A1:B3,2,0)+ISBLANK(A1)` | #DIV/0! | Err:504 |
| `=VLOOKUP(C1+1,A1:B3,2,0)*N(1)` | #DIV/0! | Err:504 |
| `=VLOOKUP(C1+1,A1:B3,2,0)+ISLOGICAL(1)` | #DIV/0! | Err:504 |
| `=VLOOKUP(C1+1,A1:B3,2,0)/COUNT(A1:A3)` | #DIV/0! | Err:504 |
| `=VLOOKUP(C1+1,A1:B3,2,0)/COUNTA(A1:A3)` | #DIV/0! | Err:504 |
| `=IF(A1=1,VLOOKUP(C1+1,A1:B3,2,0),COUNT(A1:A3))` | #DIV/0! | Err:504 |
| `=IFS(1,VLOOKUP(C1+1,A1:B3,2,0))` | #DIV/0! | Err:504 |
| `=SWITCH(1,1,VLOOKUP(C1+1,A1:B3,2,0),0)` | #ERROR | Err:504 |
| `=VLOOKUP(C1+1,A1:B3,2,0)/3` (control) | #DIV/0! | #DIV/0! |

Further recorded comparisons include the `ISEVEN(1/0)+1` control:

| Formula | Main | Calc raw |
|---|---|---|
| `=IFNA(VLOOKUP(NA(),A1:B3,2),7)` | #ERROR | Err:504 |
| `=ISEVEN(1/0)+IFERROR(1,1)` | #DIV/0! | Err:504 |
| `=ISEVEN(1/0)+1` (control) | #DIV/0! | #DIV/0! |
| `=T(1/0)&IFERROR(1/0,1)` | #DIV/0! | Err:517 |

## MOD beyond the double range

MOD with a quotient beyond the double range has a different error token.
The compound row also illustrates its interaction with operand precedence.

| Formula | Main | Calc raw |
|---|---|---|
| `=MOD(1E308,1E-300)` | #NUM! | #VALUE! |
| `=MOD(1E300,1E-10)` | #NUM! | #VALUE! |
| `=POWER(10,400)+MOD(1E308,1E-300)` | #NUM! | #NUM! |

## VLOOKUP text versus number

The key's type is what differs. With an exact match, a numeric key gives the
same answer in both, and a text key that looks like a number finds the number in
Calc but not in eigen-sheet. With an approximate match, the text key differs in
the other direction.

| Formula | Main | Calc raw |
|---|---|---|
| `=VLOOKUP(2,A1:B3,2,0)` | 20 | 20 |
| `=VLOOKUP("2",A1:B3,2,0)` | #N/A | 20 |
| `=VLOOKUP("2",A1:B3,2,1)` | 30 | #N/A |
| `=VLOOKUP(7,A1:B3,2,1)` | 30 | 30 |
| `=VLOOKUP(7,A1:B3,2)` | 30 | 30 |

## Approximate addition and subtraction

The historical Main source recorded above leaves a small nonzero
denominator in these expressions. Binary `+` and `-` now use Calc's
approximate cancellation, so both expressions produce Calc's `#DIV/0!`.
They are covered by `tests/issue_118_arith_cancellation.py`.

| Formula | Main | Calc raw |
|---|---|---|
| `=1/(((1/3)*7)-(7/3))` | -2251799813685248 | #DIV/0! |
| `=1/((0.1+0.2)-0.3)` | 18014398509481984 | #DIV/0! |

## Implicit intersection of a scalar range

Calc intersects a range in a scalar position with the formula's own row or
column, so its answer depends on the cell the formula is in. eigen-sheet gives
#ERROR at every address measured (D1, D2, D3, D4, D5, M1 and M50). The fixture is A1:A3 =
1, 2, 3 and B1:B3 = 10, 20, 30. The Calc answers below were measured at the
address in the second column, in LibreOffice 24.2.7.2 on 2026-12-03.

| Formula | Formula cell | Main | Calc raw |
|---|---|---|---|
| `=A1:A3+1` | D1 | #ERROR | 2 |
| `=A1:A3+1` | M1 | #ERROR | 2 |
| `=SUM(A1:A3+1)` | D1 | #ERROR | 2 |
| `=SUM(A1:A3+1)` | D3 | #ERROR | 4 |
| `=IFERROR(ABS(B1:B3),7)` | D1 | #ERROR | 10 |
| `=IFERROR(ABS(B1:B3),7)` | D2 | #ERROR | 20 |
| `=IFERROR(ABS(B1:B3),7)` | D3 | #ERROR | 30 |
| `=IFERROR(ABS(B1:B3),7)` | D4 | #ERROR | 7 |
| `=IFERROR(ABS(B1:B3),7)` | M50 | #ERROR | 7 |

From row 4 down there is no cell of the range on the formula's row, the
intersection fails, and IFERROR gives its fallback.

## Extra arguments to fixed-argument functions

Calc reports Err:508 for these calls, while eigen-sheet returns the fallback.

| Formula | Main | Calc raw |
|---|---|---|
| `=IFERROR(LEN(1/0,NA()),7)` | 7 | Err:508 |
| `=IFNA(LEN(1/0,NA()),7)` | 7 | Err:508 |
| `=IFNA(YEAR(1/0,NA()),7)` | 7 | Err:508 |

## Argument errors that become #ERROR

An argument error can leave eigen-sheet's parser part-way through a function
call, so an enclosing error handler or inspector produces `#ERROR`. These
rows include the range arguments using Z1:Z2 described above.

| Formula | Main | Calc raw |
|---|---|---|
| `=IFERROR(SUM(POWER(10,400)),7)` | #ERROR | 7 |
| `=IFERROR(SUM(1/0),7)` | #ERROR | 7 |
| `=ISERROR(SUM(1/0,2))` | #ERROR | TRUE |
| `=IFERROR(SUM(1/0,2),7)+1` | #ERROR | 8 |
| `=IFERROR(MIN(1/0,2),7)` | #ERROR | 7 |
| `=IFERROR(MAX(1/0,2),7)` | #ERROR | 7 |
| `=IFERROR(AVERAGE(1/0,2),7)` | #ERROR | 7 |
| `=IFERROR(VLOOKUP(1/0,A1:B3,2,0),7)` | #ERROR | 7 |
| `=IFERROR(INDEX(A1:B3,1/0,1),7)` | #ERROR | 7 |
| `=IFERROR(COUNTIF(A1:A3,1/0),7)` | #ERROR | 7 |
| `=IFERROR(SUMPRODUCT(1/0,2),7)` | #ERROR | 7 |
| `=IFERROR(POWER(2,Z1:Z2),7)` | #ERROR | 7 |
| `=IFERROR(FIND("a",Z1:Z2),7)` | #ERROR | 7 |
| `=IFERROR(ROUND(1,Z1:Z2),7)` | #ERROR | 7 |
| `=IFERROR(REPT("a",Z1:Z2),7)` | #ERROR | 7 |
| `=ISERROR(SUM(1/0,2))+1` | #ERROR | 2 |
| `=TYPE(SUM(1/0,2))*2` | #ERROR | 32 |
| `=IF(ISERROR(SUM(1/0,2)),1,2)+1` | #ERROR | 2 |

## Open work

Argument-reader position and scalar-argument ranges
([#111](https://github.com/InauguralSystems/eigen-sheet/issues/111)), and
runtime arithmetic errors escaping IFERROR/IFNA/IS*/TYPE
([#112](https://github.com/InauguralSystems/eigen-sheet/issues/112)), are parked
after a third scope conflict exposed their coupling to computed-operand
precedence and MOD's error token, as the
[parking comment](https://github.com/InauguralSystems/eigen-sheet/issues/111#issuecomment-7377494317)
explains.
MOD precision ([#110](https://github.com/InauguralSystems/eigen-sheet/issues/110))
and General-format display of tiny numbers
([#109](https://github.com/InauguralSystems/eigen-sheet/issues/109)) remain
separate open work.

## SUM storage paths and remaining arithmetic work

`SUM` follows Calc's deferred-last-term `KahanSum`, reverse argument order,
and compensated per-column range merges for formula cells. The source is
vendored at `tests/vendor/libreoffice-d1b4743f/kahan-sum.hxx` (upstream
`sc/inc/kahan.hxx:35-118,242-274`) and `interpr6-sum.cxx` (upstream
`sc/source/core/tool/interpr6.cxx:206-263,332-374,438-480,529-542,745-773,940-961`).

Contiguous numeric constant runs now use Calc's x86-64 `sc::op::sumArray`
path. Runs of at least eight values accumulate into four two-lane Neumaier
vectors, reduce in Calc's pairwise order, and add the remaining zero to seven
values through deferred-term Kahan addition. Shorter runs use only that tail
path. The intermediate `get()` call and the subsequent block, column, range
and reverse-argument merges retain Calc's ordering. Formulas, text and blank
cells end a numeric storage run; range endpoints clip runs before summation.
The pinned source excerpts and hashes are in `tests/vendor/libreoffice-d1b4743f/SOURCE`:
`arraysumSSE2.cxx:11-118`, `arraysumfunctor.hxx:10-103`,
`mtvfunctions.hxx:37-73`, and `columnspanset.cxx:350-369`.

The #118 differential retains the original 816 rows and adds the reviewer's
206 constant-block rows, 765 seeded/boundary rows, and four order controls.
The seeded inputs cover lengths 1-20, zero and nonzero decimal-money totals,
mixed constant/formula blocks and two-column ranges. Against Calc 24.2.7.2's
displayed text, these 1,791 rows have zero new mismatches versus pinned main;
all fixed rows are required by the test. This is a measured population, not
a claim of arbitrary-block parity. General display still hides small
nonzero sums and renders many reciprocals differently (#109); the test
prints and records every remaining difference without normalizing text.

Statistical accumulations are covered by the slice 2 section below. The
remaining time/goal-seek and pivot/status accumulations belong to
[#119](https://github.com/InauguralSystems/eigen-sheet/issues/119). The #118
test prints every difference from Calc, including reciprocal and equality
witnesses that expose their arithmetic under the existing display. Tiny
General display remains stopped under
[#109](https://github.com/InauguralSystems/eigen-sheet/issues/109); this port
does not enable it.

## Financial arithmetic paths (#119, slice 1)

PMT, FV, PV, NPER, IPMT and PPMT now follow the pinned Calc `interpr2.cxx`
helpers. PMT uses `log1p` and `expm1`; PV retains Calc's negative powers;
NPER tests `pv+fv==0` before the zero-rate case; advance IPMT/PPMT use
`FV(per-2)-pmt`. Any nonzero payment type means advance. NPV and IRR use
deferred compensated sums, skip empty/text referenced cells and retain
Calc's row-major NPV versus column-major IRR order. IRR uses Calc's 20-step
Newton iteration; RATE uses its analytic derivative, separate integer and
fractional paths, and default-guess retries.

The exact source is `tests/vendor/libreoffice-d1b4743f/interpr2-financial.cxx`;
the inclusive ranges and hash are in its `SOURCE` file. The source-derived
`tools/accumulation_inventory.py --check` gate covers every `+`/`-` token
and compensated helper reference in `sheet.eigs`, with owning functions,
reviewed dispositions and independently checked dispatch aliases. Builtin
`add`, `subtract` and `sum` references are included. `--selftest` runs live
in-memory mutation witnesses beside the census check in CI.
The dispatch census labels direct `fname` statements separately and retains
all other logical source statements as conservative dispatch support. These
supporting literals and expressions are not claimed to be callable alias
names. Source-token or layout edits therefore require census review even
when they occur outside dispatch; arbitrary runtime values are not evaluated.

`tests/issue_119_financial_calc.py` generates its population from these
source predicates and boundary classes. Its committed JSON records Calc's
displayed text, stored binary64 bits, original error codes and pinned-main
display measurements for every row. Calc result cells
are explicitly set to General after recalculation, and each shown-text CSV
field must equal the cell's displayed String. The test requires no new
mismatch on a row where main matched Calc and retains every measured fixed
row. It prints every remaining mismatch without normalizing numbers or
errors. Display checks retain the recorded main results and fixed-row list;
where live Calc's displayed text drifts from the recording, that row uses the
live display instead. Rows where main matches live Calc are also protected;
CI re-measures the recorded main column from its pinned base source. A separate arm compares every numeric row bit-for-bit
with live Calc's `getValue()` on the same machine, including both signs of zero,
and compares worksheet error
categories through explicit code/token mappings. Original Calc codes remain
in the fixture: numeric codes 503/523 map to `#NUM!`, argument codes
502/504/519 map to `#VALUE!`, and division code 532 maps to `#DIV/0!`.
Unknown codes or native error tokens produce counted `RAW-FAIL` rows.
Recorded raw values remain provenance: a difference from live Calc prints a
`CALC-DRIFT` row and count without itself failing the test. It does not replace
the strict head-versus-live comparison with a tolerance.
These categories do not preserve every distinction in Calc's internal error
codes. The 417-row population retains 42 displayed-text fixed rows, including text-guess
precedence over IRR range errors and a successful
RATE default-guess retry with explicit-guess controls. The two PMT
cancellation examples also run with the #109 tiny display
in a temporary test module; both show `0` as Calc does.

Full displayed-text parity is still incomplete. The shipped General display
rounds most nonintegral results to four places, hides tiny residues, and
differs from Calc's large scientific output. Explicit General renders logical
control results as `1`/`0` in Calc while eigen-sheet prints `TRUE`/`FALSE`.
NPV and IRR stop at the first referenced error in Calc's row-major and
column-major traversal orders, respectively. NPV preserves the first error
across its scalar/reference arguments. RATE rejects a
nonpositive period count as an argument error. Financial domain and
convergence errors retain eigen-sheet tokens such as
`#NUM!` or `#VALUE!` where Calc displays `Err:502` or `Err:523`.
The measured remaining differences are printed individually by the test;
this slice does not assert arbitrary-input or unsupported matrix parity.

## Statistical arithmetic paths (#119, slice 2)

AVERAGE/AVG use a deferred Kahan mean, with reverse argument and column-major
range order. VAR/VARP/STDEV/STDEVP use that mean and an ordinary sum of squared
`approxSub` residuals, following `GetStVarParams`. MEDIAN retains the upper plus
lower midpoint arithmetic. PERCENTILE retains the inclusive `(n-1)*k` rank,
`approxFloor` and interpolation. SUMIF(S)/AVERAGEIF(S) select numeric results
before counting and compensated summation; selected reference errors keep the
first in column-major order. SUMPRODUCT uses reverse argument products,
column-major Kahan summation, matching dimensions and typed text/error handling.

The exact pinned source ranges, hashes, shared reach and measured alternatives
are in [the statistical source report](issue-119-stats-source.md). Query parsing
and text search use the measured fixed worksheet model, rather than Calc's
locale/ICU/document search infrastructure. Partition selection models the local
Calc nth_element tie order, including signed zero; full sorting was refuted by
the independent probes. Typed matrix states replace Calc's NaN error payload
transport.
External references/reference-list arrays and alternate locale/regexp settings
are outside the measured population. These are explicit measurement alternatives
under #119, not unrestricted Calc parity. COUNTIF(S), pivot and status reducers
keep their separate existing paths.

`tests/issue_119_stats_calc.py` records and checks 4382 source-path rows, with
3556 numeric stored values compared bit-for-bit to live Calc and 826 error
results compared by the same categories as the financial test. A recording
change prints CALC-DRIFT; head-versus-live raw inequality still fails. Both
ordinary and test-only tiny display arms preserve main-match coverage and
every recorded fix. CI fetches the recorded main commit and re-measures both
display columns with `--baseline`. Twelve tiny witnesses cover the function
groups, including the exact AVERAGE(0.1,0.2,-0.3) cancellation. The production
display and shared test-only tiny formatter are unchanged.

In the original 1230-row population, 102 ordinary display differences remain: 23 error-spelling
rows, 10 hidden tiny numeric results, and 69 other numeric precision/notation
rows. The tiny arm leaves 92 display differences. Every one is printed by the
test and retained in the receipt; raw-differ=0. Ordinary fixed rows=273,
tiny fixed rows=289. The examples below use the cell fixture recorded in
`tests/issue_119_stats_calc.json`, under shipped display:

| Formula | Sheet | Calc General |
|---|---|---|
| `=AVERAGE(C1:C6)` | 1.6667 | 1.66666666666667 |
| `=AVERAGE(I1:J2)` | 0 | 2.5E-16 |
| `=VAR("2",4)` | #VALUE! | Err:504 |

AVG is an application alias of AVERAGE; Calc 24.2.7.2 returns #NAME? (code
525) for the four AVG probes, so they are outside the shared-formula oracle.
The alias is retained. Direct numerical text in AVERAGE is #VALUE!;
MEDIAN/VAR/STDEV direct text returns the sheet's #VALUE! argument category
where Calc prints Err:504. Unmatched IF(S) value-range errors do not propagate.
The historical error-precedence tables above remain measurements of their
stated old Main source; the corresponding statistical first-range-error cases
are now covered by the live test.

The fix-round population adds logical cells and words, every comparison operator,
ASCII spaces/signs on numeric criteria, and wildcard escapes before ordinary
letters and special characters. Logical cells retain 1/0 for numeric queries and
TRUE/FALSE for text queries, following Calc's separate value and input-string
paths. COUNTIF(S) keep their existing behavior. Numeric SUMPRODUCT argument-order
rows and an adversarial selection input hold the formerly unreached heap path.

The criteria reader is measured on the listed row paths; not claimed equal
to Calc; equal to or better than main on the three reviews' populations.
The [criteria matrix disclosure](issue-119-criteria-matrix.md) names the paths.
Its measured `suffix` rule is absent from zforfind :535-569 and differs from
Calc for a comma group after '.'. Frozen known-differ rows are in
`tests/issue_119_stats_calc.json`:

- Comma group after '.': `known-differ/pop8/*`, `known-differ/pop6b/H2281`, `H2253` (#130).
- Fractions: `known-differ/pop6b/H2365`, `known-differ/pop7/H37` (#130).
- Times: `known-differ/pop6b/H1037`, `H1021`, `known-differ/pop7/H73` (#130).
- En-US dates: `known-differ/pop6b/H2393` and `known-differ/pop6b/H2337` (`"<1/2"`; Calc reads `1/2` as a date) (#130).
- ±1E400 overflow: `known-differ/pop6b/H69`, `known-differ/pop7/H112` (#130).
- ICU ordering: `known-differ/pop6b/H97` (outside #130's scanner work; see #130).

every criterion operand string outside these rows is unmeasured
The heap fallback's signed-zero ties, non-ASCII and tab criteria remain
unmeasured. COUNTIF(S) remains outside this slice (#129). The #119
SUMIF(S)/AVERAGEIF(S) entry stays unchecked until #130 closes.

## SUMIF/AVERAGEIF extended result range in recalc order (#131)

SUMIF and AVERAGEIF read their result range extended to the criteria range's
shape, as Calc does, but recalc does not register the extended cells as
dependencies:

- an extension formula not yet evaluated reads as 0 (and AVERAGEIF counts it);
- a cycle through the extension is not reported (Calc gives Err:522);
- results can depend on insertion order.

The rows that pin each case, and the work to make them follow Calc, are in
[#131](https://github.com/InauguralSystems/eigen-sheet/issues/131).

