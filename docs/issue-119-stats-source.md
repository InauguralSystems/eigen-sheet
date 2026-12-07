# #119 slice 2 source and port checkpoint

Base: `15f0a9e` (#126); population checkpoint: `c3d4531`.
LibreOffice core pin: `d1b4743f59aa401b340bb1d2c7993af8f266e9e2`.

## Arithmetic and readers

AVERAGE/AVG use reverse argument order, column-major numeric range reads, deferred KahanSum, and numeric-only count, following ScAverage/IterateParameters. It uses the shared `_mean` with `_calc_sum_add/get`; it does not use SUM's optimized constant-block/column merge path (Calc limits that optimization to SUM). Empty input gives #DIV/0!. Pivot's `_aggregate` stays separate.

VAR/VARP/STDEV/STDEVP follow GetStVarParams: reverse argument order, column-major numeric reads, Kahan mean, ordinary sum of the squared `approxSub(value,mean)` residuals, and the source sample/population divisor and square root. Direct text is an argument error. n=0/n=1 boundaries are exercised.

SUMIF/AVERAGEIF and SUMIFS/AVERAGEIFS use the source's column-major selected numeric-result iteration, KahanSum and numeric-result count. SUMIF applies the first range dimensions to the third argument upper-left. IFS requires matching dimensions and reads criteria pairs last first. An unmatched error is not read; a selected reference error stops at the first in column-major order. COUNTIF/COUNTIFS retain their existing readers/query implementation.

SUMPRODUCT multiplies matrices from last argument to first, requires equal shapes, skips positions with text, and Kahan-sums products in column-major order. Blank is numeric zero. Typed states stand for Calc's NaN error payloads. Direct single-reference errors are propagated before text suppression; an error embedded in a range matrix can be suppressed by text. `_parse_args2` now retains a `single` flag on descriptors so D1 and D1:D1 remain distinguishable; the metadata is otherwise unused by existing consumers.

MEDIAN uses GetMedian's even arithmetic (upper middle plus lower, divided by 2). PERCENTILE uses the inclusive `(n-1)*k` rank, approxFloor, nonpositive-fraction endpoint and raw interpolation expression. Alpha is read before the numeric sequence. Numeric sequences reject direct text, skip referenced text/physical blanks, include boolean numeric results, and keep the first range error.

## NOT DONE as plain transliterations — measured alternatives

The issue permits measurement in place of a plain port. These are explicit alternatives, not claims of complete LibreOffice implementation:

- IF(S) criteria: Calc uses SvNumberFormatter, document search settings and ICU collation/text search. `_stats_query`/`_stats_wild_match` implement the measured number/text/blank/error, approxEqual, ASCII case and wildcard forms for this application's fixed worksheet model. Locale/date/percent criterion parsing and alternate regexp/document settings are not transliterated. The permanent population measures each of the four functions separately.
- MEDIAN/PERCENTILE selection: `_stats_select` models libstdc++ introselect (median-of-three partition, insertion finish, heap fallback) instead of calling C++ nth_element. GetMedian and GetPercentile then use the source's first lower-partition maximum / upper-partition minimum scans. This selection implementation is a measured alternative: sorting was refuted by signed-zero tie probes. The repaired reader retains zero signs. Independent 144-row and 880-row zero-tie populations match the local Calc stored bits; permanent coverage retains the independent source paths, all 124 independently generated scalar tie cases and all four-zero reference patterns.
- SUMPRODUCT matrix transport: typed cell states replace Calc's special error NaNs and ElementNaN. This is measured through numeric/text/blank/error cells, scalar/single/double references, reverse products and dimensions. It does not implement upstream external/reference-list arrays absent from this parser.

No worksheet function in the requested first group is silently deferred. These alternatives are held by a raw bit/error-category arm and display arms with test-only tiny formatting. Existing four-decimal/error-spelling display differences are retained as known differences, as in the financial model. No production formatter changed.

## Exact upstream excerpts

Headers are retained; all excerpt body lines are byte-for-byte upstream. Existing Kahan and approxSub/approxFloor excerpts are reused. `SOURCE` and format_code_classes.py check all 30 vendor hashes.

| Local file | Upstream file and inclusive lines | SHA256 |
|---|---|---|
| `interpr1-stats.cxx` | `sc/source/core/tool/interpr1.cxx`: 4000-4282, 5288-5721, 5932-6688, 10184-10210 | `7b268c3dd46c5b1a09e29c5151fd36ff3d4f6666ebf59b87fa5d8dd28811126c` |
| `interpr3-stats.cxx` | `sc/source/core/tool/interpr3.cxx`: 3366-3427, 3459-3480, 3960-4140 | `cb045282938c7cb6352dcc5c1f7f8816b543460f048b6109d7bc2ed4e90f45a4` |
| `interpr6-average.cxx` | `sc/source/core/tool/interpr6.cxx`: 439-972 | `5706fc4c7fce428ef3ab79395c1474e7643b7af6e6a86f1d75f3a890258840a8` |
| `interpr5-sumproduct.cxx` | `sc/source/core/tool/interpr5.cxx`: 302-599, 1676-1735 | `e8c67917d1989f5fb069f0a719b592de05995c803a9f81b77fd76ce697b9f05d` |
| `scmatrix-sumproduct.cxx` | `sc/source/core/tool/scmatrix.cxx`: 1919-2094, 2209-2227, 2636-2642 | `1b4a44f3824e9bfb6354ac931cfbd87e751325075026906fa350f98961645175` |
| `queryparam-stats.cxx` | `sc/source/core/tool/queryparam.cxx`: 204-298 | `2ae0234287b583fde15bf68e75305a78562ca21f97f2b22b8294a9c6e25d4213` |
| `queryevaluator-stats.cxx` | `sc/source/core/data/queryevaluator.cxx`: 154-335, 350-590, 641-657, 780-826 | `6be14d77622a626258a9b402492c2112dadb160a35a6a9e2a6b5b604781983fa` |
| `interpr4-stats-read.cxx` | `sc/source/core/tool/interpr4.cxx`: 179-283, 1804-1809 | `d1824d36550a6e82692f6d380cb1bb88de2f40fb2b36460747138acec6e1dbee` |
| `interpre-stats.hxx` | `sc/source/core/inc/interpre.hxx`: 62-68, 1016-1017, 1150-1166 | `aa78d091ffec6cc6914ca6ac60f7200e66a03c67fd3b4ea5b041fb1c494849c1` |
| `queryiter-stats.cxx` | `sc/source/core/data/queryiter.cxx`: 124-178, 872-904, 1321-1341 | `6cca0abdd69399c6e0d6364c82233faca273d5602efd2fdf1db7912b91682742` |

## Development measurements

The expanded 879-row source-path population was recorded from live Calc's getString/CSV/getValue/getError and starting main. Baseline raw differences=309. On the ported source, `expanded-fixed.log` reports `ROWS 879 raw-differ 0 display-differ 86`. All original 436 observations were retained when expanding the input population. This development probe is replaced by the permanent live test at the next checkpoint.

Final inventory after the order-statistic repair: 1387 examined/snapshot, 5928 support/alias statements, 149 owning functions, structural=1185 value=202; selftest 125/125. Digit-masked arithmetic identity comparison against starting main: removed=12 added=109 (`inventory-digit-masked-diff-final.json` in the external evidence directory); shared Kahan helper entrypoints expanded, `_calc_sum` corrected to SUM-only, legacy `_crit_reduce` now serves COUNTIF only. Classifications are reviewed; the checker itself is unchanged.

## OUT and CAVEATS

Other #119 groups, TIME/goal seek/pivot, #116/#122/#127 and shipped display remain outside this slice. Full arbitrary-input, matrix/external-reference grammar, locale/regexp and General formatting parity are not claimed. No push, PR, hosted CI, or approval is claimed.

## Selection review correction

The first 882-row permanent population was green but a blind 144-row probe found negative-zero regressions. Retaining signs alone left 166 differences in an 880-row tie population because sort and nth_element choose different equal signed zeros. The current selector models the local libstdc++ partition/insertion/heap selection mechanics, and Calc's first max/min scans retain their chosen zero signs. All 144 independent source probes and all 880 tie probes are now raw-equal; the permanent population grew to 1230 without changing the original 882 observations. It also pins the inherited PERCENTILE extra-argument error. The implementation of C++ library selection remains a measured alternative rather than a claim that nth_element's choice of equivalent values is portable across every standard-library build. The source expressions and reader order still follow the pinned LibreOffice excerpts.
