# Evaluator error exit: implementation bar for #112, revision 2

This is a measured pre-implementation bar. `sheet.eigs` remains byte-identical
(SHA256 `c9fc72f7da91f436460eee17dd03b7872f922fd9f4b97931f3e6ebcce07198be`)
to the evaluator measured in revision 1. The bar addresses
[#112](https://github.com/InauguralSystems/eigen-sheet/issues/112),
[#111](https://github.com/InauguralSystems/eigen-sheet/issues/111), and the
MOD error-token part of [#110](https://github.com/InauguralSystems/eigen-sheet/issues/110).
It includes observation rows for finite MOD rounding and
[#109](https://github.com/InauguralSystems/eigen-sheet/issues/109).
Issues and comments were read with `gh issue view N --repo
InauguralSystems/eigen-sheet --comments --json number,title,body,comments,url`
for N=112,111,110,109; these four commands succeeded in this revision.

## Scope

Error exit must preserve the parser boundary for IFERROR, IFNA, ISERROR,
ISERR, ISNA, ISBLANK, ISNUMBER, ISTEXT, ISLOGICAL, ISEVEN, ISODD, TYPE, N, T,
and the argument readers `_parse_args2`, `_collect_args`, and text dispatch.
Parity predicates propagate errors; this bar does not require them to
swallow errors. The operator population is the declared list
`+ - * / ^ & = <> < <= > >=`, with both operand orders.

Runtime `value` raises in default arithmetic mode are included. The
population probes integer overflow near 2^63, double overflow, NaN sources,
normal tiny numbers, subnormal input refusal, and scalar-range arguments.
This is a finite population, not an exhaustive census of reachable raises.
`EIGS_STRICT=1` is excluded: the recorder removes it from child environments.
The specified runtime's default and strict modes have different arithmetic
trap points; strict parity needs a separate measurement contract.

The bar does not claim a fix, complete function-library or formula-grammar
parity, GUI/format parity, arbitrary UDF parity, or coverage of the complete
int64/double space. Finite MOD rounding and standalone tiny-number display
are observations, not prerequisites. MOD's overflowing-quotient token and
the required compound formulas containing Calc-refused `1E-308` are
prerequisites: an input refusal cannot become a fallback value.

## Recorder and population

Run from the repository root, with the specified runtime:

```sh
export EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript
python3 -B tests/issue_112_error_exit_bar.py --record
python3 -B tests/issue_112_error_exit_bar.py --token-export
python3 -B tests/issue_112_error_exit_bar.py
python3 -B tests/issue_112_error_exit_bar.py --integrity-selftest
python3 -B tests/issue_112_error_exit_bar.py --plants
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript bash tests/test_smoke.sh
```

The recorder follows the xlsx → headless Calc → CSV method in
`tests/issue_101_nonfinite_recalc.py`, with openpyxl, `fullCalcOnLoad=True`,
General format, Python CSV parsing, and `_xlfn.IFNA` in XLSX. Sheet formulas
use `IFNA`. It prints uptime before a Calc invocation, waits 15 seconds
while 1-minute load exceeds 3 or `soffice.bin` exists, and runs sessions
synchronously with private profiles. This run used LibreOffice 24.2.7.2
420(Build:2); recording began at uptime 01:27:24, loads 0.10, 0.41, 0.77.
The actual conversion argv was:

```sh
soffice --headless --norestore --nolockcheck -env:UserInstallation=file:///tmp/es112-calc-21vxpqbq/profile --convert-to csv --outdir /tmp/es112-calc-21vxpqbq /tmp/es112-calc-21vxpqbq/error_exit.xlsx
```

The temporary directory varies by run. The recorder refuses missing
measurements, row/column loss, subprocess failure and timeout. An unlisted
Err: code remains a distinct required token; `canonical()` does not raise
on it or merge it into an arbitrary error class.

Data: [`issue_112_error_exit_calc.tsv`](../tests/issue_112_error_exit_calc.tsv).
Fields are identity, class, source, position, wrapper, role, formula, raw
Calc display, current sheet display. Results are measured for the complete
wrapped formula, rather than inferred from an unwrapped result. Formula i
is D_i in both arms; sheet batches of 128 retain the original address.
Fixture A1:A3=1,2,3; B1:B3=10,20,30; Z1:Z2=5000000000.
C1:C5 contain `=1/0`, `=NA()`, `="a"+1`, `=POWER(10,400)`, `=SQRT(-1)`.
C6 has `=YEAR(-9.223372036854775808E18)"x"`, a syntax error owned by the
referenced cell. E1:E5 are native XLSX error cells (openpyxl data_type `e`):
#DIV/0!, #N/A, #VALUE!, #NUM!, #NUM!. They are distinct from formula-backed
C cells; in particular E5's native #NUM! differs from C5's raw Err:502.
The current sheet's string-input API treats E inputs as text. Its recorded
wrapper differences expose that input limitation; direct display equality
alone is not evidence that an E cell has error kind. Required candidate
results include the measured error-cell wrapper behavior.

The 31,153-row population retains revision 1's 8,764 rows and adds:

- 5×5 error pairs × 3×3 operand kinds × 12 operators × 7 wrappers = 18,900.
  Kinds are inline computation, formula-backed reference, native-error
  reference. Mixed orders are separate rows.
- 11 fixture cells × 7 wrappers = 77 direct reference/error-cell rows.
- 5 errors × 3 kinds × 12 operators × 2 text sides × 7 wrappers = 2,520.
- 14 inspectors/wrappers × 4 sources × direct/SUM-contained arguments ×
  6 continuing contexts = 672 parse-position rows. Contexts are IF,
  arithmetic, SUM first/middle/last, and a following IFERROR call.
- 9 review witnesses; 29 syntax expressions × 7 wrappers = 203; 8
  taken/untaken syntax-branch controls.

The declared 14 functions are the 12 `PREDICATES` entries in the generator
plus IFERROR and IFNA; the declared 7 outer wrappers are none, IFERROR,
IFNA, ISERROR, ISERR, ISNA, TYPE. These are finite input lists, not claims
about unlisted dispatchers.

Default replay checks generated membership/order/formulas, the raw Calc
column digest, regenerated independent spans, current sheet answers and the
summary below. Digest payload is compact UTF-8 JSON `[[id,calc],...]`, in
TSV order, with `ensure_ascii=False` and separators `(',', ':')`.

Calc column SHA256: 306f5e6d6bd528d2b1cb3975119a7438835fbb532db441e2a85f850faf9df524

```text
argument_list	rows=1764	differ=1354
error_cell	rows=77	differ=23
fallback_phase	rows=8	differ=4
malformed_tail	rows=252	differ=132
mod_rounding	rows=56	differ=9
nesting	rows=105	differ=7
operator	rows=3024	differ=936
other_predicate	rows=288	differ=116
parse_position	rows=672	differ=354
precedence	rows=3024	differ=592
precedence_control	rows=5	differ=2
precedence_kind	rows=18900	differ=3298
reader_sibling	rows=28	differ=20
review_witness	rows=9	differ=7
scalar_range	rows=28	differ=24
source	rows=126	differ=39
syntax	rows=203	differ=119
syntax_branch	rows=8	differ=5
text_operand	rows=2520	differ=526
tiny_literal	rows=56	differ=36
TOTAL	rows=31153	differ=7603
```

The required subset has 31,034 rows and 7,551 current disagreements.
The other 119 are finite MOD/tiny-number observations and seven Calc-rejected
nesting depths. Numeric displays compare exact Decimal values; strings and
booleans compare exactly, without boolean-to-number conversion or tolerance.
Disagreement counts are not counts of distinct bugs.

## Measured precedence by operand kind

For the 2,700 unwrapped `precedence_kind` rows (nine ordered kind pairs,
300 rows each), Calc selected:

| Left kind | Right kind | Winning operand | Rows agreeing with that rule | Distinct raw-error pairs |
|---|---|---|---:|---:|
| inline | inline | left | 300/300 | 240 |
| inline | formula reference | left | 300/300 | 240 |
| inline | native-error reference | left | 300/300 | 240 |
| formula reference | inline | right | 300/300 | 240 |
| formula reference | formula reference | right | 300/300 | 240 |
| formula reference | native-error reference | right | 300/300 | 240 |
| native-error reference | inline | right | 300/300 | 240 |
| native-error reference | formula reference | right | 300/300 | 240 |
| native-error reference | native-error reference | right | 300/300 | 216 |

In this population, inline errors beat referenced errors; two inline
errors choose left, and two references choose right. A tied token is not
a discriminating witness, hence the separate distinct-pair counts. Each
300-row block includes the 12 operators from `OPS`. The additional 16,200
wrapped rows are measured individually and remain required, including
ISNA/IFNA distinctions. The mechanism inside Calc is not established.
Revision 1's 432 inline-only rows support an inline rule, not a side rule
for references. MOD token correction must precede using POWER/MOD rows as
precedence witnesses; their old accidental agreement is not a waiver.

For example, C1=1/0 and C2=NA(): `=C1+C2` is #N/A and `=C2+C1`
is #DIV/0!. `=C1+(NA())` is #N/A; `=(NA())+C1` is #N/A.
The text-operand population includes `="a"^(1/0)` and `=(1/0)-"a"`,
both #DIV/0! in Calc. Text/error interaction is measured across the
12-operator list, both sides and the three declared error kinds.

## Syntax acceptance and error-token policy

“Valid syntax” in this finite bar means Calc accepts the submitted formula
for evaluation, including its import-time repairs and empty-argument rules.
It is not defined by the current sheet parser. The `syntax` and
`syntax_branch` rows measure these distinctions, including nested wrappers:

| Submitted formula | Calc raw | Current sheet |
|---|---|---|
| `=IFERROR(DATEDIF(-9E18,9E18,"d")+,7)` | Err:511 | #NUM! |
| `=IFERROR(A1:,7)` | Err:511 | #ERROR |
| `=ISERROR()` | Err:511 | TRUE |
| `=IFERROR(,7)` | Err:518 | 7 |
| `=IFERROR(SUM(1/0,2,),7)` | 7 | #ERROR |
| `=IFERROR(SUM(1/0,,2),7)` | 7 | #ERROR |
| `=IFERROR(1/0,)` | 0 | #ERROR |
| `=SUM(1,,2)` | 3 | #ERROR |
| `=SUM()` | 0 | #ERROR |
| `=SUM(1,2` | 3 | 3 |
| `=SUM(1,2))` | Err:508 | #ERROR |
| `=IF(1,1,1"x")` | Err:509 | 1 |
| `=IF(0,1"x",2)` | Err:509 | 2 |
| `=IF(1,1,1+)` | Err:511 | 1 |
| `=1+` | Err:520 | #ERROR |
| `=T(1/0)+IFERROR(1/0,1)` | Err:517 | #DIV/0! |

Missing final parentheses in the listed examples are accepted by this
Calc import; a missing operand before a delimiter returns Err:511, while
some standalone incomplete formulas return Err:520. Accepted empty
arguments cannot be rejected merely for being empty. The raw Err: counts
in the fixed run are: 502=2311, 504=55, 508=21, 509=277, 511=48,
514=7, 517=8, 518=3, 520=3.

[`issue_112_error_exit_tokens.tsv`](../tests/issue_112_error_exit_tokens.tsv)
records a second live conversion of representatives of these nine codes,
plus discriminating controls, to CSV and to Calc's own cached XLSX export.
It measures 502/504/508/509/511 → #VALUE!, and
514/517/518/520 → #N/A. Thus the XLSX export itself merges distinct raw
codes and is not adopted wholesale. The comparison contract is:

| Raw Calc result | Required sheet result | Measured reason / explicit choice |
|---|---|---|
| #DIV/0!, #N/A, #NUM!, #VALUE!, #NAME? | same token | CSV/XLSX controls and direct source measurements |
| Err:502 | #NUM! | Existing numeric-error display contract: `=SQRT(-1)` measures sheet #NUM!, Calc Err:502. Deliberately differs from Calc XLSX's #VALUE!. Input-refusal rows retain that token even through wrappers. |
| Err:504 | #VALUE! | Calc XLSX export measured #VALUE! on the IFNA/VLOOKUP witness. |
| Err:508, Err:509, Err:511 | #ERROR | Sheet syntax-error display contract, measured with excess `)`, adjacent literals, and `=IFERROR(A1:,7)` respectively. Calc's XLSX export measures #VALUE!; #ERROR is an explicit sheet display policy. |
| Err:518 | #ERROR | Missing required first argument is an input/syntax failure, under the same sheet syntax display contract. `=IFERROR(,7)` measures Err:518; a fallback value is forbidden. Calc's XLSX #N/A is deliberately not used. |
| Err:514 | #ERROR | Sheet rejection contract if compared; measured F(99)..F(105) are excluded from required depth parity. XLSX measures #N/A. |
| Err:517, Err:520 | raw distinct token | Keep measured compiler diagnostics distinct; XLSX's #N/A would conflate them with semantic NA(). No numeric/syntax remapping is asserted for these codes. |
| An unlisted Err: code | raw distinct token | Total fallback policy: preserve the measured diagnostic; no exception or silent remapping. |
| number, boolean, text | canonical equality | Exact Decimal or exact string comparison as above. |

The raw Calc digest pins the diagnostic before mapping. E cells contain
native error tokens, not Calc diagnostic strings. Error syntax in C6 is
owned by C6: `=IFERROR(C6,7)` is catchable, whereas malformed syntax in the
D formula itself must not become a fallback. Wrapped source measurements
also pin the IFNA/VLOOKUP Err:504 behavior without claiming its cause.

## Implementation and independent cursor rule

Executable membership is `required(r)`: role is `required`, excluding a
`nesting` row whose Calc result starts with `Err:`. Acceptance requires
`canonical(candidate_display) == canonical(calc)` on that subset, with
successful recalc and preserved row identities/counts. An abort, missing
answer, skipped row or timeout fails. `--accept` implements that display
comparison and currently exits 1; default replay deliberately pins current
main rather than claiming an evaluator fix.

The parser must validate syntax independently of evaluation and preserve
its grammar boundary through an ordinary error or runtime `value` raise.
An argument reader returns at its comma/matching right parenthesis; a list
reader returns immediately after its matching right parenthesis. The
outer parser consumes its own delimiters. Success consumes the formula.
A validated syntax tree, validated spans or grammar-parsing mode can meet
this condition. Rewinding and scanning tokens to recover from a raise
cannot substitute for parsing. Untaken branches remain semantically lazy
while still satisfying the measured syntax checks.

Expected ends do **not** come from the parser under test.
`independent_spans()` lexes formula text in Python and matches delimiters
with its own stack. For the 680 balanced, Calc-accepted position/review
formulas it records 3,493 argument spans in
[`issue_112_error_exit_spans.tsv`](../tests/issue_112_error_exit_spans.tsv).
Indices are zero-based tokens after stripping the initial `=`. It records
call start, argument start, argument end (delimiter index), and list end
(after `)`). Strings with doubled quotes and scientific exponents are
single tokens. This delimiter matcher is not a Calc syntax validator;
accepted/rejected behavior comes from the separate live Calc measurements.

`--positions` instruments a disposable module to observe actual function
return cursors and compares 793 executed inspector/wrapper call ends with
these independent indices. A missing return is a failed assertion. The
implementation gate must additionally assert argument-reader cursors at
`argument_end` and list-reader cursors at `list_end`, using this independent
fixture; deriving expected positions from candidate spans is forbidden.
Current main has 595 failing call-end assertions, so this is a red baseline.

The 672 continuing rows nest the declared inspectors/wrappers inside IF,
arithmetic and lists, with ordinary errors, raises and early-error lists.
Named review rows include `=IF(ISERROR(DATEDIF(-9E18,9E18,"d")),1,2)`
(Calc 1, main #NUM!), `=TYPE(SUM(1/0,2))*2` (32, #ERROR), and
`=IF(ISERROR(1/0),1,2)` (1, 1). The sibling/continuation rows prevent
end-of-formula from masquerading as end-of-call.

Runtime errors with `kind == "value"` become sheet errors at an argument's
semantic boundary; default #NUM! is pinned by the raising-source rows.
Function-specific tokens still apply, including MOD overflow → #VALUE!.
Program faults must rethrow their payload/kind/message. The future
implementation gate must exercise undefined-name, bad-index, type,
limit and non-dict thrown payloads through UDFs in IFERROR and ISERROR,
and an internal helper fault. Put a failing assertion immediately after
recalc inside `try`, and assert the caught payload in `catch`; a catch-only
assertion is vacuous if the call returns. A sibling clean recalc must work.
A counted faulting UDF in an untaken fallback must have invocation count 0.
These UDF checks use a local runtime oracle, not Calc.

## Plants, depth and validation

`--plants` uses source overrides in disposable module directories. The
production sheet is not edited. Its verdict is baseline-aware: it reports
required mismatches and rows that matched Calc before the plant and cease
to match. The run measured:

| Actual scratch mutation | Required rows exercised | Required disagreements | Previously matching rows lost |
|---|---:|---:|---:|
| Left-wins on two references in + and - | 350 | 104 | 104 |
| Reference wins on ref-left / inline-right in + and - | 350 | 104 | 104 |
| Review's predicate `st.i = len(st.toks)` | 681 | 443 | 82 |

The first two violate different measured kind rules and include ISNA/IFNA
witnesses. They replace the unqualified “right-wins is a fault” plant.
The read-to-end plant also moves cursor failures from 595 to 737 out of
793 expected calls. Replaying original production answers after the scratch
plants restores the nine review-witness displays exactly.

The historical `_r2_caught` scratch helper catches `value`, rewinds and
calls `_skip_arg`. The tripwire replaces `_skip_arg` with a named thrown
payload `R2_RECOVERY_SKIP`. It loses six required rows: IFERROR, ISERROR,
ISERR, ISNA, ISNUMBER, TYPE around DATEDIF. Those exact formulas are in the
fixed TSV. Seven no-skip positive controls (also IFNA) first match Calc;
six armed no-skip controls still match; six rewind-and-skip controls hit
the tripwire and abort. IFNA is excluded from the armed comparison because
its uncaught numeric error legitimately skips its fallback. These positive
controls use independently computed argument ends for single witnesses;
they are synthetic calibration controls, not an evaluator implementation.
The tripwire proves recovery-scan reach in predicates as well as IFERROR.
Malformed-tail rows remain required even if a future upfront validator
blocks the historical plant before its catch runs.

On a green candidate, the future `tests/issue_112_error_exit.py` must run
these mutations, plus a catch-all at the new argument catch and separately
at recalc, and early-return `_parse_args2` without consuming its list. It
must report named witnesses and restore green after each mutation. For the
catch-all, the rethrow witnesses above must fail the post-call assertion.
For early return, `=IFERROR(SUM(1/0,2),7)+1` expects 8 and the nested
predicate rows must retain their independent cursor ends. Current main
already has the early-return behavior; a default replay green is not a
candidate acceptance result.

[`issue_112_error_exit_depth.tsv`](../tests/issue_112_error_exit_depth.tsv)
retains the independently reviewed main depth measurement:
F(n) = `"=" + "IFERROR("*n + "1" + ",7)"*n` completes at 583 and aborts
with `limit: call stack overflow` at 584. `--depth` reproduces its isolated
binary search. The fresh fixed recording again measures F(1)..F(98)=1 in
Calc and F(99)..F(105)=Err:514. Candidate depth must preserve accepted
F(1)..F(98); the 583 boundary is a family-specific observation beyond
Calc's accepted depths, not a language-wide depth guarantee.

`--integrity-selftest` changes r00049's Calc answer from 16 to #N/A while
it remains different from main #ERROR. Its differ summary remains identical;
replay nevertheless exits 1 on the Calc-column digest. Removing a row exits
1 on membership; changing a doc count exits 1 on summary. The three controls
are followed by the unmodified green replay and smoke test.

## Fresh sampled channel and claims limits

Seed **9120317** was stated before generation. Command:

```sh
python3 -B tests/issue_112_error_exit_bar.py --sample 9120317 --tsv /home/jon/src/wt/briefs/out/es112-bar-r2/sample9120317.tsv
```

This is a structural live-Calc sample, not a selection from cached answers.
It composes sources, fixture references, predicates nested in IF/arithmetic/
lists, bilateral operators, wrappers, empty arguments and malformed tails.
The 128 new formulas measured 59 current differences: composition 55/22,
predicate 27/13, reference 26/14, syntax 20/10 (rows/differ). Classes use
priority predicate, then reference, then syntax, then composition; the
`position` column records the full sequence of shape atoms. Sample exit 0
means measurement completed, not parity. A reviewer may choose a new integer
seed after a candidate freezes; candidate acceptance must compare against
fresh Calc and preserve/save formulas, raw answers, fixture and addresses.
No grammar-wide coverage claim is made for this sample.

Search claims are restricted to the stated file and population. Against
unchanged `sheet.eigs`, the original inspection/search commands remain:

```sh
rg -n '_parse_args2 of st|_collect_args of st|_arg_ref_or_val of st|_skip_arg of st|catch ' sheet.eigs
# 16 lines: 5 parse_args2, 3 collect_args, 1 arg_ref_or_val, 6 skip_arg, 1 catch
rg -n 'if fname == "(ISBLANK|ISEVEN)" or' sheet.eigs
# 2 dispatcher lines, 9 distinct IS* names
rg -n 'fname == "([A-Z][A-Z0-9_.]*)"' sheet.eigs
# Python re.findall: 236 comparisons, 115 distinct names
rg -n 'st\.err is' sheet.eigs
# 114 lines; these are textual sites, not equivalent semantic exits
```

The searches locate inspection sites rather than proving exception absence.
The measured precedence table closes the nine declared kind pairs; the
syntax table closes its listed submissions. Neither closes Calc's grammar.

## UNVERIFIED

No evaluator candidate exists here. Candidate-wide Calc parity, argument/
list cursor assertions, rethrow/catch-all plants at future catch sites,
untaken-UDF laziness and candidate depth preservation remain UNVERIFIED.
The scratch controls do not establish those properties for a candidate.
The runtime provenance/clean checkout/mtime claims from revision 1 were not
re-established; this revision pins its observed binary SHA256
`fd35fd8a0188b782c15b28dd9213bb26b36a42b59d347537ec377a44806aabc9`.
The isolated 583/584 depth search is retained from the reviewed measurement;
the fresh full recording re-ran depths 1..105, not that isolated search.
