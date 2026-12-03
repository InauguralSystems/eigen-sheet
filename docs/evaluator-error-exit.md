# Evaluator error exit: implementation bar for #112, revision 3

The acceptance rule is **sheet equals the executable Calc model on generated
trees, including a reviewer's fresh seed; the model equals Calc on the measured
sample within the explicit scope below**. Revision 2's fixed rows remain a
regression floor. This commit changes the bar, not `sheet.eigs`; current sheet
failures are the work that the future evaluator fix must close.

The former nine-pair operand-kind table is superseded. It classified spellings
without defining how a compound operand becomes a value or stays a reference.
The model carries explicit error tokens, references, and ranges, together with
the interpreter's error channel. It never imports the sheet or measured answers.

## Model rules and source

[`issue_112_calc_model.py`](../tests/issue_112_calc_model.py) accepts a JSON parse
tree, fixture dictionary, and formula position (`D1000` by default). The runner
supplies the actual `D_i` position. The tree serializer and grammar are in that
module; the runner/recorder is
[`issue_112_generated.py`](../tests/issue_112_generated.py).

Source pin: LibreOffice core
`d1b4743f59aa401b340bb1d2c7993af8f266e9e2`, branch `libreoffice-24-2`.
The excerpts in [`vendor/SOURCE`](../tests/vendor/libreoffice-d1b4743f/SOURCE)
were fetched using `curl -fsSL` from
`https://raw.githubusercontent.com/LibreOffice/core/<pin>/<path>`.
They retain the MPL/ASF headers, SHA256 entries, and `#line` directives giving
the original upstream line numbers. `tests/format_code_classes.py` checks those
hashes. Citations below use upstream line numbers, not excerpt offsets.

| Executable rule | Pinned source |
|---|---|
| `SetError` preserves a pending error; computed pushes substitute an error token when the channel is set. Raw literal/reference pushes do not dereference. | `sc/source/core/inc/interpre.hxx:1016-1017,299-307`; `interpr4.cxx:587-693,1804-1859,1930-1934` |
| Popping an explicit error token assigns its error, replacing the channel. Reading a cell saves and restores a preexisting error. This distinction, rather than operand spelling, determines precedence. | `interpr4.cxx:757-844,179-217` |
| Arithmetic, concatenation, and comparison consume right operand before left. Numeric/string reads dereference at consumption time. | `interpr5.cxx:1212-1675`; `interpr1.cxx:886-978`; `interpr4.cxx:2100-2186,2360-2438` |
| An error can stop interpretation early. When a later error function remains, an individual error-token result clears the global channel to permit continuation. The count includes error functions in untaken paths. | `interpr4.cxx:3964-3994,4026-4035,4617-4647` |
| Parentheses add no consuming operation. IF/CHOOSE jump to a selected branch; the branch can return a reference. INDEX pops column/row, checks their errors and bounds, then returns a selected reference. | `interpr1.cxx:200-230,500-519,8774-8816,8939-9017` |
| IFERROR/IFNA inspect a token or referenced error and clear qualifying errors before jumping to fallback. An uncaught IFNA reference is preserved; it is not converted to a computed error token. | `interpr1.cxx:250-310,400-414` |
| ISERROR/ISERR/ISNA, ISNUMBER/ISTEXT inspect and clear errors. TYPE distinguishes direct values and references: a successful formula-backed reference is 8, an error is 16, a direct numeric/logical expression is 1. | `interpr1.cxx:2033-2112,2153-2237,2686-2755,2904-3086` |
| SUM/AVERAGE consume argument descriptors right to left. Explicit error tokens overwrite; cell errors preserve. SUM's fast range scan returns at its first range error. A direct string discards remaining descriptors with PopError before setting NoValue. MIN/MAX continue through their arguments. | `interpr6.cxx:460-545,613-665,717-820,860-924,958-971`; `interpr1.cxx:3686-3999` |
| VLOOKUP consumes sorted flag and column before table and lookup. A table/lookup error token can be rejected as IllegalParameter without being popped, explaining the IFNA/VLOOKUP Err:504 case. COUNTIF consumes criteria before its required range. | `interpr1.cxx:7406-7510,7661-7733,5723-5931` |
| SUMPRODUCT converts descriptors to matrices right to left, checks dimensions as it goes, then sums products in element order. Explicit scalar errors are encoded and clear the channel; referenced scalar errors can leave it set. | `interpr5.cxx:464-577,1676-1735`; `scmatrix.cxx:2012-2095,2217-2226` |
| A nonsingleton reference used as a scalar intersects with the formula position by the compiler's same-sheet row/column rules; failure gives NoValue. | `interpr4.cxx:1345-1365,2018-2065`; `compiler.cxx:6344-6401` |
| Unary minus retains logical display formatting. Power recognizes odd reciprocal roots and maps floating domain/pole/range faults to 503 (#NUM!). SQRT's negative-domain error is instead 502. | `interpr1.cxx:1568-1602,1971-1979`; `math.cxx:30-66`; `interpre.hxx:1150-1166` |
| The generated YEAR/DATEDIF/EDATE/INDEX boundary inputs exercise date/integer-domain rejection in Calc and integer-runtime raises in the sheet. The model's date calls are restricted to these generated boundary inputs. | `interpr2.cxx:123-129,765-800`; `interpr4.cxx:2195-2253,2770-2848`; `analysis.cxx:394-400` |
| The syntax algebra models one diagnostic at a time: adjacency 509, an operand missing before a delimiter 511, and an empty inspector 511. Compiler/import repairs and competing diagnostics below are excluded. | `FormulaCompiler.cxx:2745-2756,2021-2028,1628-1632,1975-2014`; `interpre.hxx:1056-1096`; `errorcodes.hxx:29-121` |

Thus two references commonly select the right error, while two computed error
tokens commonly select the left. This is a consequence of the rules, not a side
rule. A chain consumes its accumulated token; `(C1)`, `IF(1,C1)` and an INDEX
selection retain their reference identity until consumed.

## Generated population and measurements

The recursive grammar draws 12 binary operators, unary minus, explicit
parentheses, 3-5 operand chains, IF/INDEX/CHOOSE, SUM/MIN/MAX/AVERAGE,
VLOOKUP/COUNTIF/SUMPRODUCT, the six inspectors and two wrappers named above,
computed and native error references, text, boundary raisers, and malformed
nodes. Calls can occur below other calls or operators. Argument trees are
independent draws; several arguments may contain errors. The first 384 root
draws cycle the finite production list, with random descendants. Later roots
are random too. This is a grammar, not selection from fixed formula shapes.

Recursion budget is 4, with up to 160 AST nodes enforced by deterministic
subtree budgeting. Leaf error/raiser expansions add syntax depth beyond the
recursion budget. Native error inputs occupy E1:E5; computed errors occupy
C1:C5; A1:A3=1,2,3 and B1:B3=10,20,30. The fixture is defined in the model and
rendered independently into XLSX for Calc. Model and sheet use the same D_i
addresses as Calc, even when an excluded row is omitted from a plant replay.

Recorded sample: **12288 trees**, **2,048 per seed**,
`112031,112032,112033,112034,112035,112036`.
Seeds 112031-112033 were development measurements. Seeds 112034-112035 found
two model defects (INDEX bounds and 0^negative), which were corrected; they
are consequently development data too. Seed 112036 was measured after those
corrections: 0 in-scope disagreements. Subsequent source and independent
review corrected scalar-intersection context and power handling; the full
sample was then re-recorded. There is no claim of untouched holdout validation
for a model changed after seeing a holdout. The blind critic separately chose
8675309 and measured 2,048 trees; its report records that evidence.

Method: XLSX written with openpyxl, fullCalcOnLoad, IFNA spelled `_xlfn.IFNA`,
one headless LibreOffice 24.2.7.2 420(Build:2) session at a time, private profile,
CSV read with Python csv. The shared recorder prints `uptime`, waits while
1-minute load is above 3 or soffice.bin exists, rejects subprocess failure,
timeout and missing rows/columns, and asserts the Calc version. The frozen
recording log and the independent critic's log accompany the report.

Evidence: [`issue_112_generated.json`](../tests/issue_112_generated.json),
[`manifest`](../tests/issue_112_generated_manifest.json).
Dataset SHA256: `64afee03d7b260b43b0182b52407d7baafc77f4ce451c764cb1ea77e500ffc04`.
On this sample **11750 in-scope rows have 0 raw model/Calc disagreements**.
Raw comparison is before the sheet's error-token mapping.

The explicit exclusions apply by AST class on any seed, not by measured row
identity. They also apply to matching rows in those classes:

| Excluded class | Measured rows | Raw disagreements | Reason |
|---|---:|---:|---|
| `missing_wrapper_argument` | 240 | 183 | A missing first IFERROR argument has context-dependent import/interpreter handling; it is not a normal evaluated argument. |
| `multiple_compiler_diagnostics` | 46 | 3 | More than one malformed node competes for the compiler diagnostic; diagnostic priority is outside this algebra. |
| `xlsx_unclosed_repair` | 252 | 230 | XLSX import can close or rearrange missing delimiters; the syntax algebra does not model those repairs. |

`--out DIR` writes `model_calc_disagreements.json`, listing the formula, tree,
position, model result, Calc result and excluded class for each raw difference.
The report includes that file. A disagreement outside these classes exits 1.

The grammar cannot produce array constants, array-entered formulas, external,
3D, multi-area or named references, sheet names, cycles, volatile functions,
UDFs, wildcard/regex criteria, locale variants, arbitrary date calls, arbitrary
function arities, percent/postfix operators, or an arbitrary Calc syntax error.
Its malformed nodes cover six named productions; three compiler/import classes
are excluded above. It is not an implementation of Calc's general compiler,
numeric formatter, or complete function library. Unmeasured seeds are useful
falsifiers, not proof that the model matches Calc on an unbounded grammar.

## Acceptance commands and plants

```sh
# Offline CI: no Calc, openpyxl, or EigenScript needed.
python3 -B tests/issue_112_generated.py --integrity-selftest

# Reviewer-chosen trees; sheet must equal model for in-scope rows.
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript python3 -B tests/issue_112_generated.py --sample 8675309 --size 2048 --sheet --accept --out /tmp/es112-fresh

# Add --record to the sample command to obtain live Calc validation as well.
# Reproduce the committed recording (writes dataset and manifest):
python3 -B tests/issue_112_generated.py --record --out /tmp/es112-record

# Scratch mutations, never edits production sheet.eigs:
EIGENSCRIPT=/home/jon/src/wt/es2642/build/release/eigenscript python3 -B tests/issue_112_generated.py --sheet --plants --out /tmp/es112-plants

# The fixed revision-2 floor must also match Calc on a candidate:
python3 -B tests/issue_112_error_exit_bar.py --accept
python3 -B tests/issue_112_error_exit_bar.py --positions
```

The default generated checker verifies the dataset hash, seed-derived
membership/order/formulas/positions, and raw model/Calc equality in scope.
Its integrity plants alter an answer and drop a row; both must fail the real
loader. `--sheet` reports disagreement counts; `--accept` makes disagreement
fail. A plain replay green is not acceptance of the currently failing sheet.
Sample runs without --record explicitly print UNMEASURED for Calc.

`--plants` compares against model answers. The left/right plants change the
model's binary operand selection across all 12 operators; argument-list plants
stop at the first returned error token or let the last explicit argument error
win. These are model discrimination experiments, not production parser patches.
The early-stop model plant preserves the first error token; it does not invent
a replacement error. Because current sheet already stops argument parsing
early, a model mutation supplies a green reference arm for that experiment.

The other three are actual scratch sheet mutations: the round-2 reviewer's
`kind_fixed` logic in +/-; predicate cursor moved to end of formula; and a
value-error catch that rewinds and scans to a delimiter. The checker reports
previously matching rows lost for sheet mutations, and changed model rows for
model mutations. It requires a positive loss for each. The rewind tripwire is
**behavioural**: a malformed formula with a syntax-error expectation becomes
a displayed value. It does not inspect scanner names or replace a named helper.
Renaming the scanner cannot avoid the formula comparison.

`plants.json` records counts and witnesses; `sheet.json` records rowwise sheet
answers. The production sheet is replayed after mutations to check restoration.
Current counts are recorded in the report, not claimed as a candidate pass.

## Program-fault acceptance (future test, not verified here)

The future `tests/issue_112_error_exit.py --fault-plants` must use the actual
runtime and `sheet.register_udf` to run this matrix:

1. Separate zero-argument UDFs trigger an undefined name, an invalid index, a
   type fault, a catchable runtime limit, and a thrown non-dict payload. First
   invoke each UDF directly and save the actual payload, kind and message.
   Run each inside `=IFERROR(BROKEN(),7)`, `=ISERROR(BROKEN())`, and a bare
   `=BROKEN()`. Also inject a named program-fault payload into an internal
   evaluator helper reached by `=IFERROR(ABS(1),7)` and `=ISERROR(ABS(1))`.
2. Place recalc in an outer try/catch. Set a `returned` flag immediately after
   recalc; outside that catch, require `returned == false`, exactly one caught
   fault, and preservation of the saved payload/kind/message. Assertions only
   inside catch are insufficient: a swallowed fault would never run them.
   Require a subsequent independent clean sheet to recalc to its expected
   value. Run the limit case in a bounded subprocess if it cannot be caught.
3. A separate `kind == "value"` integer-overflow UDF must become a sheet error
   and be caught by IFERROR/ISERROR at the argument boundary. A counted UDF
   in `=IFERROR(1,BROKEN())`, `=IFNA(1,BROKEN())`, and an untaken IF branch
   must have invocation count zero.
4. Plant catch-all conversion separately at the new argument catch and at
   recalc: remove the program-fault rethrow/type-kind discrimination. Each
   reachable plant must fail the outside-catch `returned == false` assertion
   (or the subprocess fault contract). Separately plant a rethrow with a new
   payload to fail payload preservation. Name witnesses, require nonzero
   invocation counts on taken paths, then restore and rerun green.

These checks use a local runtime fault oracle, not Calc. This bar defers them
explicitly because there is no candidate argument-boundary implementation yet;
the generated formula comparison makes no claim to exercise program faults.
The runtime limit subprocess must distinguish the saved genuine limit exit
from timeout/crash; a timeout is test failure, not a successful rethrow.

## Fixed revision-2 regression floor

The fixed TSV, token export, depth and independently derived spans are retained.
The old default replay still pins current sheet answers; --accept instead
requires Calc parity on its 31,034 required rows. MOD rounding (issue 110),
tiny literals (109), and nesting rejected by Calc retain their former observe
roles. General parser depth is not inferred from this grammar's bounded depth.

Error-token policy remains explicit: raw Err:502 maps to sheet #NUM!; raw
504 to #VALUE!; 508/509/511/514/518 to #ERROR. Other raw codes stay distinct.
This is a sheet parity policy, not a statement that Calc's XLSX export maps
502 that way: the retained token-export measurement shows #VALUE! there.
All raw model/Calc checks above compare the actual Calc strings instead.

The previous column label "Distinct raw-error pairs" was wrong: it counted
rows with unequal raw errors (pairs times 12 operators). That shape table is
removed from the rule. The generated counts are labelled rows, with the
overlapping feature census distinguished from the disjoint root classes.

Calc column SHA256: 306f5e6d6bd528d2b1cb3975119a7438835fbb532db441e2a85f850faf9df524

Historical current-sheet counts, checked verbatim by the fixed replay:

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

The two earlier population failures and their scratch evidence were read for
this revision. The response is a source model plus a recursive generator;
there is no claim of exhaustive Calc coverage. A third confirmed population
failure in blind review remains a written STOP, as requested. A model-rule
correction on trees already generated is recorded as such, not disguised as
additional population coverage.
