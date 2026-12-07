# #119 slice 2 source and port checkpoint

Base: `15f0a9e` (#126); population checkpoint: `c3d4531`.
LibreOffice core pin: `d1b4743f59aa401b340bb1d2c7993af8f266e9e2`.

## Arithmetic and readers

AVERAGE/AVG use reverse argument order, column-major numeric range reads, deferred KahanSum, and numeric-only count, following ScAverage/IterateParameters. It uses the shared `_mean` with `_calc_sum_add/get`; it does not use SUM's optimized constant-block/column merge path (Calc limits that optimization to SUM). Empty input gives #DIV/0!. Pivot's `_aggregate` stays separate.

VAR/VARP/STDEV/STDEVP follow GetStVarParams: reverse argument order, column-major numeric reads, Kahan mean, ordinary sum of the squared `approxSub(value,mean)` residuals, and the source sample/population divisor and square root. Direct text is an argument error. n=0/n=1 boundaries are exercised.

SUMIF/AVERAGEIF and SUMIFS/AVERAGEIFS use the source's column-major selected numeric-result iteration, KahanSum and numeric-result count. SUMIF/AVERAGEIF apply the criteria dimensions to the result reference upper-left. `_stats_if_extent` defines this rectangle for both evaluation and dependency extraction, including single-cell and undersized result references. Extended formula cells supply soft ordering edges. After the original hard-graph cycle marking, `_order_soft` chooses column-major formula roots when soft edges reach formulas. An iterative demand stack computes hard prerequisites and the actual selected soft reads. Reading an active dependency yields `#CYCLE` through the existing evaluator, so IFERROR/ISERROR can finish that cell before its waiting caller resumes. Unselected extension cells and skipped IF branches do not raise a cycle. Explicit references retain their existing static cycle marking. Registered UDFs that shadow these builtins retain explicit-reference dependencies only. IFS requires matching dimensions and reads criteria pairs last first. An unmatched error is not read; a selected reference error stops at the first in column-major order. COUNTIF/COUNTIFS retain their existing readers/query implementation.

SUMPRODUCT multiplies matrices from last argument to first, requires equal shapes, skips positions with text, and Kahan-sums products in column-major order. Blank is numeric zero. Typed states stand for Calc's NaN error payloads. Direct single-reference errors are propagated before text suppression; an error embedded in a range matrix can be suppressed by text. `_parse_args2` now retains a `single` flag on descriptors so D1 and D1:D1 remain distinguishable; the metadata is otherwise unused by existing consumers.

MEDIAN uses GetMedian's even arithmetic (upper middle plus lower, divided by 2). PERCENTILE uses the inclusive `(n-1)*k` rank, approxFloor, nonpositive-fraction endpoint and raw interpolation expression. Alpha is read before the numeric sequence. Numeric sequences reject direct text, skip referenced text/physical blanks, include boolean numeric results, and keep the first range error.

## NOT DONE as plain transliterations — measured alternatives

The issue permits measurement in place of a plain port. These are explicit alternatives, not claims of complete LibreOffice implementation:

- IF(S) criteria: Calc uses SvNumberFormatter, document search settings and ICU collation/text search. The criteria reader is measured on the listed row paths; not claimed equal to Calc; equal to or better than main on the three reviews' populations. Operand-recognition residuals belong to #130; the SUMIF(S)/AVERAGEIF(S) entry in #119 stays unchecked until #130 closes. The row paths and known differences are listed in the criteria matrix disclosure below.
- MEDIAN/PERCENTILE selection: `_stats_select` models libstdc++ introselect (median-of-three partition, insertion finish, heap fallback) instead of calling C++ nth_element. GetMedian and GetPercentile then use the source's first lower-partition maximum / upper-partition minimum scans. This selection implementation is a measured alternative: sorting was refuted by signed-zero tie probes. The repaired reader retains zero signs. Independent 144-row and 880-row zero-tie populations match the local Calc stored bits; permanent coverage retains the independent source paths, all 124 independently generated scalar tie cases and all four-zero reference patterns.
- SUMPRODUCT matrix transport: typed cell states replace Calc's special error NaNs and ElementNaN. This is measured through numeric/text/blank/error cells, scalar/single/double references, reverse products and dimensions. It does not implement upstream external/reference-list arrays absent from this parser.

No worksheet function in the requested first group is silently deferred. These alternatives are held by a raw bit/error-category arm and display arms with test-only tiny formatting. Existing four-decimal/error-spelling display differences are retained as known differences, as in the financial model. No production formatter changed.

## Exact upstream excerpts

Headers are retained; all excerpt body lines are byte-for-byte upstream. Existing Kahan and approxSub/approxFloor excerpts are reused. `SOURCE` and format_code_classes.py check all 36 vendor hashes.

| Local file | Upstream file and inclusive lines | SHA256 |
|---|---|---|
| `interpr1-stats.cxx` | `sc/source/core/tool/interpr1.cxx`: 4000-4282, 5288-5721, 5932-6688, 10184-10210 | `7b268c3dd46c5b1a09e29c5151fd36ff3d4f6666ebf59b87fa5d8dd28811126c` |
| `interpr3-stats.cxx` | `sc/source/core/tool/interpr3.cxx`: 3366-3427, 3459-3480, 3960-4140 | `cb045282938c7cb6352dcc5c1f7f8816b543460f048b6109d7bc2ed4e90f45a4` |
| `interpr6-average.cxx` | `sc/source/core/tool/interpr6.cxx`: 439-972 | `5706fc4c7fce428ef3ab79395c1474e7643b7af6e6a86f1d75f3a890258840a8` |
| `interpr5-sumproduct.cxx` | `sc/source/core/tool/interpr5.cxx`: 302-599, 1676-1735 | `e8c67917d1989f5fb069f0a719b592de05995c803a9f81b77fd76ce697b9f05d` |
| `scmatrix-sumproduct.cxx` | `sc/source/core/tool/scmatrix.cxx`: 1919-2094, 2209-2227, 2636-2642 | `1b4a44f3824e9bfb6354ac931cfbd87e751325075026906fa350f98961645175` |
| `queryparam-stats.cxx` | `sc/source/core/tool/queryparam.cxx`: 204-298 | `2ae0234287b583fde15bf68e75305a78562ca21f97f2b22b8294a9c6e25d4213` |
| `queryevaluator-stats.cxx` | `sc/source/core/data/queryevaluator.cxx`: 55-68, 150-335, 350-590, 641-657, 780-825 | `a5c8a89c621a2133500c5bf59c1d5fadb9f10ae00692a138e8f11a12ca511e75` |
| `interpr4-stats-read.cxx` | `sc/source/core/tool/interpr4.cxx`: 179-283, 1804-1809 | `d1824d36550a6e82692f6d380cb1bb88de2f40fb2b36460747138acec6e1dbee` |
| `interpre-stats.hxx` | `sc/source/core/inc/interpre.hxx`: 62-68, 1016-1017, 1150-1166 | `aa78d091ffec6cc6914ca6ac60f7200e66a03c67fd3b4ea5b041fb1c494849c1` |
| `queryiter-stats.cxx` | `sc/source/core/data/queryiter.cxx`: 124-178, 872-904, 1321-1341 | `6cca0abdd69399c6e0d6364c82233faca273d5602efd2fdf1db7912b91682742` |
| `cellform-stats-input.cxx` | `sc/source/core/tool/cellform.cxx`: 129-183 | `0847c9185adca2954b21ac75cd49e03664da54daf8692fbc77ace38089c36243` |
| `zforlist-stats-input.cxx` | `svl/source/numbers/zforlist.cxx`: 1656-1720 | `683ae50fe98340de0f1495e502aea00ef1d4623580e4288b7bde7fb8f9e55fb3` |
| `zforfind-stats-input.cxx` | `svl/source/numbers/zforfind.cxx`: 535-569, 573-596, 905-934, 2380-2392, 2968-3050, 3400-3434, 3853-3881, 4100-4119 | `18da7c730ab289648dfcd03e08c02c0d5727bc1c96626d703aa5f3e3ad35ad49` |
| `textsearch-stats-input.cxx` | `i18npool/source/search/textsearch.cxx`: 1193-1218 | `8223125af1b55a19064ad1be18f58f95c516accb6fe3f008e1fb92d37038374b` |
| `cellvalue-stats.cxx` | `sc/source/core/data/cellvalue.cxx`: 161-185 | `f7c0c5b0753a2baa898acd6f4bd714faece8d4043106168f7983ac1946edd16f` |
| `formularesult-stats.cxx` | `sc/source/core/tool/formularesult.cxx`: 297-329 | `7736b98ce7fb7038887964c6caa366161ccd0fccc90be943ef941a0d1488e48b` |

## Criteria input rules

ScQueryEvaluator::isQueryByValue/compareByValue (`queryevaluator.cxx:150-298`) read a numeric formula result, including logical 1/0. For text equality/wildcards, getCellString (`:301-332`) instead calls ScCellFormat::GetInputString (`cellform.cxx:129-183`) with the cell format and filtering enabled. SvNumberFormatter::GetInputLineString (`zforlist.cxx:1656-1720`) retains that format; the logical output branch (`zformat.cxx:2482-2490`, already vendored) produces TRUE/FALSE. Thus numeric 1 and logical TRUE agree on numeric queries but differ on `T*` and `1*`. This does not change COUNTIF(S).

FillInExcelSyntax (`queryparam.cxx:204-298`) extracts the operator, retains the original criterion string, and calls IsNumberFormat to set a separate ByValue/mfVal. The scanner uppercases its input (`zforfind.cxx:3853-3881`), recognizes logical words after stripping spaces (`:573-596,3400-3434`) and produces 1/0 (`:4100-4119`). GetSign and ScanStartString/ScanEndString (`:905-934,2380-2392,2968-3050`) accept surrounding ASCII spaces, a single leading or trailing sign, and negative parentheses. The measured `suffix` rule is absent from GetThousandSep (`:535-569`) and differs from Calc for a comma group after '.' (#130). `_stats_query_number` retains the original string used for text-cell matching. It is not a transliteration of Calc's number input scanner.

TextSearch::WildcardSrchFrwrd (`textsearch.cxx:1193-1218`) consumes the character after an escape unconditionally when one exists. The matcher therefore drops `~` before an ordinary letter as well as before `*`, `?` and `~`; a final unpaired escape remains literal.

The permanent additions cross all four conditional functions with logical/numeric/text cells, each comparison operator and logical/numeric/string criteria; escape subjects and positions; and spaced/signed numeric forms. Separate numeric SUMPRODUCT rows distinguish forward products by stored bits. A 64-element median-of-three killer reaches rank 16 through the selection heap fallback (`PERCENTILE(BD1:BD64,16/63)`); a scratch mutation of that fallback is required to fail the live test.

The current measured forms, row paths and explicit unmeasured limits are
listed in [the criteria matrix disclosure](issue-119-criteria-matrix.md).
The full grouped cross product includes nonvacuous 1000/-1000 targets and
all six named error cells. The heap fallback's signed-zero ties are
unmeasured; no permanent row distinguishes a correct stable insertion
sort on that fallback. Partition/insertion tie rows still hold.

Known-differ row paths in `tests/issue_119_stats_calc.json`:

- Comma group after '.': `known-differ/pop8/*`, `known-differ/pop6b/H2281`, `H2253` (#130); the measured `suffix` rule is absent from the cited excerpt.
- Fractions: `known-differ/pop6b/H2365`, `known-differ/pop7/H37` (#130).
- Times: `known-differ/pop6b/H1037`, `H1021`, `known-differ/pop7/H73` (#130).
- En-US dates: `known-differ/pop6b/H2393` and `known-differ/pop6b/H2337` (`"<1/2"`; Calc reads `1/2` as a date) (#130).
- ±1E400 overflow: `known-differ/pop6b/H69`, `known-differ/pop7/H112` (#130).
- ICU ordering: `known-differ/pop6b/H97` (outside #130's scanner work; see #130).

every criterion operand string outside these rows is unmeasured

## Development measurements

The expanded 879-row source-path population was recorded from live Calc's getString/CSV/getValue/getError and starting main. Baseline raw differences=309. On the ported source, `expanded-fixed.log` reports `ROWS 879 raw-differ 0 display-differ 86`. All original 436 observations were retained when expanding the input population. This development probe is replaced by the permanent live test at the next checkpoint.

Final inventory after the order-statistic repair: 1387 examined/snapshot, 5928 support/alias statements, 149 owning functions, structural=1185 value=202; selftest 125/125. Digit-masked arithmetic identity comparison against starting main: removed=12 added=109 (`inventory-digit-masked-diff-final.json` in the external evidence directory); shared Kahan helper entrypoints expanded, `_calc_sum` corrected to SUM-only, legacy `_crit_reduce` now serves COUNTIF only. Classifications are reviewed; the checker itself is unchanged.

## OUT and CAVEATS

Other #119 groups, TIME/goal seek/pivot, #116/#122/#127 and shipped display remain outside this slice. Full arbitrary-input, matrix/external-reference grammar, locale/regexp and General formatting parity are not claimed. No push, PR, hosted CI, or approval is claimed.

## Selection review correction

The first 882-row permanent population was green but a blind 144-row probe found negative-zero regressions. Retaining signs alone left 166 differences in an 880-row tie population because sort and nth_element choose different equal signed zeros. The current selector models the local libstdc++ partition/insertion/heap selection mechanics, and Calc's first max/min scans retain their chosen zero signs. All 144 independent source probes and all 880 tie probes are now raw-equal; the permanent population grew to 1230 without changing the original 882 observations. It also pins the inherited PERCENTILE extra-argument error. The implementation of C++ library selection remains a measured alternative rather than a claim that nth_element's choice of equivalent values is portable across every standard-library build. The source expressions and reader order still follow the pinned LibreOffice excerpts.
