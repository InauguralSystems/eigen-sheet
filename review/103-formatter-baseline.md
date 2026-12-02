# Formatter baseline at e41868f

Runtime: /home/jon/src/wt/es-pc3/src/eigenscript (not rebuilt).
TMPDIR=/tmp/es103-fv; timeout 600 per command. Serial runs.
The first commit only copied the ruling; sheet.eigs and existing tests were unchanged.
New one-sided and SUPPORT sample checks did not exist at this head.

Gate | exit | seconds | last line
--- | --- | --- | ---
classes | 0 | 3.328 | `format_code_classes: all sets examined`
sections | 0 | 1.093 | `format_code_sections: failed=0`
smoke | 0 | 0.484 | `PASS: private helpers stay out of the import surface`
behaviour | 0 | 15.894 | `behaviour_table: rows=2694 same-as-main=2459 listed-changes=235 differ=0`
diff | 1 | 169.176 | `differ=9823`
calc | 0 | 191.904 | `format_code_calc: rows=4004 rejected=294 SAME`
issue_100_pdf_export | 1 | 0.124 | `FAIL: required oracle tool missing: qpdf`
issue_100_pdf_library | 0 | 0.138 | `PASS: negative fractions, negative zero, and large coordinates serialize exactly`
issue_101_nonfinite_recalc | 0 | 6.417 | `PASS: 28/28 derived numeric dispatcher errors agree with LibreOffice IFERROR`
issue_103_negative_zero | 0 | 0.200 | `issue_103_negative_zero: examined=23 failed=0`
issue_70_blank_lookups | 0 | 0.484 | `PASS: all issue #70 regressions`
issue_71_irr_no_root | 0 | 0.261 | `PASS: malformed IRR is a cell error -> #ERROR, recalc completed (sentinel C1=42)`
issue_72_readme_standalone | 1 | 0.372 | ``
issue_74_aggregate_args | 1 | 1.343 | ``
issue_75_bad_input_test | 0 | 1.040 | `PASS: legacy save loads with empty optional collections`
issue_76_malformed_formulas | 0 | 0.197 | `PASS: malformed formulas stopped with errors and recalc completed`
issue_78_error_paths_test | 0 | 0.198 | `PASS: recalc completed and every error-provoking function displayed an error token`
issue_88_truncated_xlsx_xml | 0 | 1.306 | `PASS: truncated-inline-string.xlsx rejected atomically with filename`
issue_89_scientific_notation | 1 | 0.467 | ``
issue_90_exact_blank_lookups | 0 | 0.479 | `PASS: all issue #90 regressions`
issue_98_malformed_args_recalc | 0 | 0.759 | `All issue #98 malformed-argument recalc checks passed`

The saved formatter differential is reproduced: examined=121348, differ=9823.
Calc: twins=8 cells=36 differ=0; metadata codes=879 differ=0; rows=4004 rejected=294 SAME.

Pre-existing failures: issue_100_pdf_export requires absent qpdf. issue_72_readme_standalone, issue_74_aggregate_args and issue_89_scientific_notation reach inflate, which the prescribed runtime compiled without zlib. No retries; no timeout.
