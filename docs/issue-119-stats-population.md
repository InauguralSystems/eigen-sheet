# #119 slice 2: population checkpoint

Starting HEAD: `15f0a9e4a1651ba6b32bd56340b3a7acb81bcc92` (`calc-stats-119`). Runtime: `/home/jon/src/wt/es-pc4rt/build/zlib/eigenscript` (read only). Oracle: LibreOffice 24.2.7.2 420(Build:2).

This checkpoint changes documentation only. The copy at `docs/issue-119-stats-population.md` is committed because the requested external REPORT.md is outside this git worktree.

## Derivation

Read `tools/accumulation_inventory.py` and its checked snapshot. Starting inventory: examined=1290 snapshot=1290 aliases=5561 functions=140; structural=1094 value=196. The list below retains the gate's classification (including conservative structural sites), line, column, operation, and full source statement. Selection follows dispatch and helper calls in the code at the starting HEAD. It includes 113 sites. Multiple operators on one line remain separate sites.

Direct dispatch population: AVERAGE/AVG; SUMIF, SUMIFS, AVERAGEIF, AVERAGEIFS; SUMPRODUCT; VAR, VARP, STDEV, STDEVP; MEDIAN; PERCENTILE. SUM and COUNT variants below are shared readers, not additional port targets.

## Ownership and shared reach

- AVERAGE/AVG currently call `_aggregate`; its average and fallback sum branches are also used by `_pivot_agg` (PIVOT-SUM/AVERAGE/AVG); PRODUCT/MIN/MAX also dispatch through `_aggregate`. Move worksheet AVERAGE to Calc's sum path without changing pivot's reducer. `_calc_sum` and its `_calc_sum_step/add/merge/get/array/flush` helpers already serve SUM and are the intended shared arithmetic path; keep SUM's storage grouping. The current inventory prematurely labels `_calc_sum` as AVERAGE-owned although dispatch only reaches it for SUM; the report records actual dispatch as well.
- VAR/STDEV/VARP/STDEVP own `_mean` and `_ss`; no other callers. MEDIAN owns `_median`; no other callers. `_median`'s index subtraction is currently classified value by the gate, preserved below.
- SUMIF/AVERAGEIF share `_crit_reduce` with COUNTIF; `_crit_test` with COUNTIF and COUNTIFS; `_wild_match` serves `_crit_test`. IF(S) dispatch currently shares parsing/reference checks with COUNTIF/COUNTIFS, SUMPRODUCT, RANK and PERCENTILE. Any replacement must say whether count variants are affected.
- `_numor0` serves SUMIF/AVERAGEIF, SUMIFS/AVERAGEIFS and SUMPRODUCT. `_num_only` serves RANK and PERCENTILE. `_range_values` also serves UDF arguments, XLOOKUP and LOOKUP; `_ref_val`, `_mk_range`, `_parse_args2`, `_arg_scalar`, `_ref_arg`, `_cell_is_num` and numeric/error coercion are broader evaluator infrastructure. Prefer dedicated readers for the changed functions to avoid changing unrelated consumers.
- The aggregate argument reader is shared with SUM, MIN/MAX/PRODUCT, COUNT/COUNTA/COUNTBLANK and MODE; relevant range collection and dispatch sites are included below. It currently reads ranges row-major and overwrites earlier errors. Calc's function-specific order must be derived from source, not inherited from this reader.
- `_formula_number`, `_to_num`, `_cellval`, `_cell_addr`, `_compare` and the tokenizer/parser beneath these helpers are general infrastructure; no arithmetic port of those functions is planned. They remain explicit dependencies, guarded by the full applicable test plan.
- STATUS-SUM/AVERAGE (`range_stats`), pivot reducers, time, goal seek, #116/#122/#127 and production display are OUT. Shared code will be split rather than silently taking those reducers into this slice.

## Every selected arithmetic site

| Line:column | Owner | Operation | Gate kind / entrypoints | Statement |
|---|---|---|---|---|
| 346:28 | `_calc_sum_step` | `+` | value / IRR, NPV, SUM | `local t is state.total + value` |
| 348:36 | `_calc_sum_step` | `+` | value / IRR, NPV, SUM | `state.error is state.error + ((state.total - t) + value)` |
| 348:52 | `_calc_sum_step` | `-` | value / IRR, NPV, SUM | `state.error is state.error + ((state.total - t) + value)` |
| 348:57 | `_calc_sum_step` | `+` | value / IRR, NPV, SUM | `state.error is state.error + ((state.total - t) + value)` |
| 350:36 | `_calc_sum_step` | `+` | value / IRR, NPV, SUM | `state.error is state.error + ((value - t) + state.total)` |
| 350:46 | `_calc_sum_step` | `-` | value / IRR, NPV, SUM | `state.error is state.error + ((value - t) + state.total)` |
| 350:51 | `_calc_sum_step` | `+` | value / IRR, NPV, SUM | `state.error is state.error + ((value - t) + state.total)` |
| 358:9 | `_calc_sum_add` | `_calc_sum_step` | value / IRR, NPV, SUM | `_calc_sum_step of [state, state.mem]` |
| 364:5 | `_calc_sum_merge` | `_calc_sum_add` | value / SUM | `_calc_sum_add of [state, part.total + part.error]` |
| 364:41 | `_calc_sum_merge` | `+` | value / SUM | `_calc_sum_add of [state, part.total + part.error]` |
| 365:5 | `_calc_sum_merge` | `_calc_sum_add` | value / SUM | `_calc_sum_add of [state, part.mem]` |
| 369:32 | `_calc_sum_get` | `+` | value / IRR, NPV, SUM | `local total is state.total + state.error` |
| 372:116 | `_calc_sum_get` | `-` | value / IRR, NPV, SUM | `if ((state.mem < 0 and total > 0) or (total < 0 and state.mem > 0)) and (_calc_approx_equal of [state.mem, 0.0 - total]):` |
| 374:5 | `_calc_sum_get` | `_calc_sum_add` | value / IRR, NPV, SUM | `_calc_sum_add of [state, state.mem]` |
| 376:24 | `_calc_sum_get` | `+` | value / IRR, NPV, SUM | `return state.total + state.error` |
| 386:18 | `_calc_sum_array` | `+` | structural / — | `loop while i + 7 < n:` |
| 388:13 | `_calc_sum_array` | `_calc_sum_step` | value / SUM | `_calc_sum_step of [lanes[lane], values[i + lane]]` |
| 388:54 | `_calc_sum_array` | `+` | structural / — | `_calc_sum_step of [lanes[lane], values[i + lane]]` |
| 389:16 | `_calc_sum_array` | `+` | structural / — | `i is i + 8` |
| 396:17 | `_calc_sum_array` | `_calc_sum_step` | value / SUM | `_calc_sum_step of [lanes[pair[0] + lane], lanes[pair[1] + lane].total]` |
| 396:50 | `_calc_sum_array` | `+` | structural / — | `_calc_sum_step of [lanes[pair[0] + lane], lanes[pair[1] + lane].total]` |
| 396:73 | `_calc_sum_array` | `+` | structural / — | `_calc_sum_step of [lanes[pair[0] + lane], lanes[pair[1] + lane].total]` |
| 397:17 | `_calc_sum_array` | `_calc_sum_step` | value / SUM | `_calc_sum_step of [lanes[pair[0] + lane], lanes[pair[1] + lane].error]` |
| 397:50 | `_calc_sum_array` | `+` | structural / — | `_calc_sum_step of [lanes[pair[0] + lane], lanes[pair[1] + lane].error]` |
| 397:73 | `_calc_sum_array` | `+` | structural / — | `_calc_sum_step of [lanes[pair[0] + lane], lanes[pair[1] + lane].error]` |
| 398:9 | `_calc_sum_array` | `_calc_sum_step` | value / SUM | `_calc_sum_step of [lanes[0], lanes[1].total]` |
| 399:9 | `_calc_sum_array` | `_calc_sum_step` | value / SUM | `_calc_sum_step of [lanes[0], lanes[1].error]` |
| 405:9 | `_calc_sum_array` | `_calc_sum_add` | value / SUM | `_calc_sum_add of [part, values[i]]` |
| 406:16 | `_calc_sum_array` | `+` | structural / — | `i is i + 1` |
| 407:5 | `_calc_sum_array` | `_calc_sum_get` | value / SUM | `_calc_sum_get of part` |
| 412:9 | `_calc_sum_flush` | `_calc_sum_merge` | value / SUM | `_calc_sum_merge of [column, _calc_sum_array of column.constants]` |
| 412:37 | `_calc_sum_flush` | `_calc_sum_array` | value / SUM | `_calc_sum_merge of [column, _calc_sum_array of column.constants]` |
| 419:32 | `_calc_sum` | `-` | value / SUM, AVERAGE, AVG | `local g is (len of starts) - 1` |
| 422:14 | `_calc_sum` | `+` | value / SUM, AVERAGE, AVG | `if g + 1 < (len of starts):` |
| 423:28 | `_calc_sum` | `+` | value / SUM, AVERAGE, AVG | `hi is starts[g + 1]` |
| 427:17 | `_calc_sum` | `_calc_sum_add` | value / SUM, AVERAGE, AVG | `_calc_sum_add of [state, vals[j] + 0.0]` |
| 427:50 | `_calc_sum` | `+` | value / SUM, AVERAGE, AVG | `_calc_sum_add of [state, vals[j] + 0.0]` |
| 428:24 | `_calc_sum` | `+` | value / SUM, AVERAGE, AVG | `j is j + 1` |
| 434:17 | `_calc_sum` | `_calc_sum_flush` | value / SUM | `_calc_sum_flush of column` |
| 435:17 | `_calc_sum` | `_calc_sum_merge` | value / SUM, AVERAGE, AVG | `_calc_sum_merge of [part, column]` |
| 436:13 | `_calc_sum` | `_calc_sum_merge` | value / SUM, AVERAGE, AVG | `_calc_sum_merge of [state, part]` |
| 437:16 | `_calc_sum` | `-` | value / SUM, AVERAGE, AVG | `g is g - 1` |
| 438:12 | `_calc_sum` | `_calc_sum_get` | value / SUM | `return _calc_sum_get of state` |
| 448:20 | `_aggregate` | `+` | value / PIVOT-SUM, PIVOT-AVERAGE, PIVOT-AVG | `t is t + (vals[j] + 0.0)` |
| 448:31 | `_aggregate` | `+` | value / PIVOT-SUM, PIVOT-AVERAGE, PIVOT-AVG | `t is t + (vals[j] + 0.0)` |
| 465:31 | `_aggregate` | `+` | value / PIVOT-SUM, PIVOT-AVERAGE, PIVOT-AVG | `p is p * (vals[j] + 0.0)` |
| 470:24 | `_aggregate` | `+` | value / PIVOT-SUM, PIVOT-AVERAGE, PIVOT-AVG | `total is total + (vals[j] + 0.0)` |
| 470:35 | `_aggregate` | `+` | value / PIVOT-SUM, PIVOT-AVERAGE, PIVOT-AVG | `total is total + (vals[j] + 0.0)` |
| 794:16 | `_mean` | `+` | value / VAR, STDEV, VARP, STDEVP | `t is t + vals[j]` |
| 802:28 | `_ss` | `-` | value / VAR, STDEV, VARP, STDEVP | `local d is vals[j] - m` |
| 803:16 | `_ss` | `+` | value / VAR, STDEV, VARP, STDEVP | `s is s + d * d` |
| 815:19 | `_median` | `-` | value / MEDIAN | `return (s[mid - 1] + s[mid]) / 2` |
| 815:24 | `_median` | `+` | value / MEDIAN | `return (s[mid - 1] + s[mid]) / 2` |
| 954:20 | `_range_values` | `+` | structural / — | `c is c + 1` |
| 955:16 | `_range_values` | `+` | structural / — | `r is r + 1` |
| 998:26 | `_parse_args2` | `+` | structural / — | `st.i is st.i + 1` |
| 1000:79 | `_parse_args2` | `+` | structural / — | `if (_peek of st) != null and (_peek of st).t == "colon" and (st.i + 1) < (len of st.toks) and st.toks[st.i + 1].t == "cell":` |
| 1000:120 | `_parse_args2` | `+` | structural / — | `if (_peek of st) != null and (_peek of st).t == "colon" and (st.i + 1) < (len of st.toks) and st.toks[st.i + 1].t == "cell":` |
| 1001:30 | `_parse_args2` | `+` | structural / — | `st.i is st.i + 1` |
| 1003:30 | `_parse_args2` | `+` | structural / — | `st.i is st.i + 1` |
| 1018:26 | `_parse_args2` | `+` | structural / — | `st.i is st.i + 1` |
| 1027:22 | `_parse_args2` | `+` | structural / — | `st.i is st.i + 1` |
| 1076:21 | `_wild_match` | `-` | structural / — | `local star is 0 - 1` |
| 1080:22 | `_wild_match` | `+` | structural / — | `si is si + 1` |
| 1081:22 | `_wild_match` | `+` | structural / — | `pi is pi + 1` |
| 1085:22 | `_wild_match` | `+` | structural / — | `pi is pi + 1` |
| 1087:24 | `_wild_match` | `+` | structural / — | `pi is star + 1` |
| 1088:22 | `_wild_match` | `+` | structural / — | `ss is ss + 1` |
| 1093:18 | `_wild_match` | `+` | structural / — | `pi is pi + 1` |
| 1130:39 | `_crit_test` | `-` | structural / — | `rest is substr of [crit, 2, n - 2]` |
| 1133:39 | `_crit_test` | `-` | structural / — | `rest is substr of [crit, 2, n - 2]` |
| 1136:39 | `_crit_test` | `-` | structural / — | `rest is substr of [crit, 2, n - 2]` |
| 1139:39 | `_crit_test` | `-` | structural / — | `rest is substr of [crit, 1, n - 1]` |
| 1142:39 | `_crit_test` | `-` | structural / — | `rest is substr of [crit, 1, n - 1]` |
| 1145:39 | `_crit_test` | `-` | structural / — | `rest is substr of [crit, 1, n - 1]` |
| 1160:18 | `_crit_test` | `-` | structural / — | `return 1 - m` |
| 1170:28 | `_crit_reduce` | `+` | value / SUMIF, AVERAGEIF | `count is count + 1` |
| 1172:32 | `_crit_reduce` | `+` | value / SUMIF, AVERAGEIF | `total is total + (_numor0 of [st, vals[i]])` |
| 2045:40 | `_eval_factor_raw` | `-` | structural / — | `needs_ref is 1 - (rfi % 2)` |
| 2050:32 | `_eval_factor_raw` | `+` | structural / — | `rfi is rfi + 1` |
| 2080:31 | `_eval_factor_raw` | `+` | structural / — | `loop while pi + 1 < nca:` |
| 2082:65 | `_eval_factor_raw` | `+` | structural / — | `append of [krits, _arg_scalar of [st, ca[pi + 1]]]` |
| 2083:30 | `_eval_factor_raw` | `+` | structural / — | `pi is pi + 2` |
| 2095:36 | `_eval_factor_raw` | `+` | structural / — | `cnt is cnt + 1` |
| 2097:40 | `_eval_factor_raw` | `+` | value / SUMIFS, AVERAGEIFS | `tot is tot + (_numor0 of [st, vvals[ix]])` |
| 2121:32 | `_eval_factor_raw` | `+` | value / SUMPRODUCT | `acc is acc + prod` |
| 2135:42 | `_eval_factor_raw` | `+` | structural / — | `better is better + 1` |
| 2137:42 | `_eval_factor_raw` | `+` | structural / — | `better is better + 1` |
| 2141:31 | `_eval_factor_raw` | `+` | structural / — | `return better + 1` |
| 2152:34 | `_eval_factor_raw` | `-` | value / PERCENTILE | `local pos is k * (pn - 1)` |
| 2154:31 | `_eval_factor_raw` | `-` | value / PERCENTILE | `local frac is pos - lo` |
| 2155:19 | `_eval_factor_raw` | `+` | structural / — | `if lo + 1 >= pn:` |
| 2156:33 | `_eval_factor_raw` | `-` | structural / — | `return pvals[pn - 1]` |
| 2157:30 | `_eval_factor_raw` | `+` | value / PERCENTILE | `return pvals[lo] + frac * (pvals[lo + 1] - pvals[lo])` |
| 2157:49 | `_eval_factor_raw` | `+` | value / PERCENTILE | `return pvals[lo] + frac * (pvals[lo + 1] - pvals[lo])` |
| 2157:54 | `_eval_factor_raw` | `-` | value / PERCENTILE | `return pvals[lo] + frac * (pvals[lo + 1] - pvals[lo])` |
| 2530:30 | `_eval_factor_raw` | `+` | structural / — | `sc is sc + 1` |
| 2533:42 | `_eval_factor_raw` | `+` | structural / — | `n_nonempty is n_nonempty + 1` |
| 2547:68 | `_eval_factor_raw` | `+` | structural / — | `local text_num is (num of aggregate_arg.v) + 0.0` |
| 2561:54 | `_eval_factor_raw` | `+` | structural / — | `n_nonempty is n_nonempty + 1` |
| 2563:48 | `_eval_factor_raw` | `+` | structural / — | `n_empty is n_empty + 1` |
| 2571:33 | `_eval_factor_raw` | `_calc_sum_flush` | value / SUM | `_calc_sum_flush of sum_columns[ac - aggregate_arg.c1]` |
| 2571:67 | `_eval_factor_raw` | `-` | structural / — | `_calc_sum_flush of sum_columns[ac - aggregate_arg.c1]` |
| 2577:67 | `_eval_factor_raw` | `-` | structural / — | `append of [sum_columns[ac - aggregate_arg.c1].constants, cv + 0.0]` |
| 2577:101 | `_eval_factor_raw` | `+` | structural / — | `append of [sum_columns[ac - aggregate_arg.c1].constants, cv + 0.0]` |
| 2579:41 | `_eval_factor_raw` | `_calc_sum_add` | value / SUM | `_calc_sum_add of [sum_columns[ac - aggregate_arg.c1], cv + 0.0]` |
| 2579:74 | `_eval_factor_raw` | `-` | structural / — | `_calc_sum_add of [sum_columns[ac - aggregate_arg.c1], cv + 0.0]` |
| 2579:98 | `_eval_factor_raw` | `+` | structural / — | `_calc_sum_add of [sum_columns[ac - aggregate_arg.c1], cv + 0.0]` |
| 2585:57 | `_eval_factor_raw` | `+` | structural / — | `append of [vals, cv + 0.0]` |
| 2586:34 | `_eval_factor_raw` | `+` | structural / — | `ac is ac + 1` |
| 2587:30 | `_eval_factor_raw` | `+` | structural / — | `ar is ar + 1` |
| 2591:20 | `_eval_factor_raw` | `_calc_sum` | value / SUM | `return _calc_sum of [vals, starts, sum_ranges]` |
| 2615:56 | `_eval_factor_raw` | `-` | structural / — | `local v2 is (_ss of vals) / ((len of vals) - 1)` |
