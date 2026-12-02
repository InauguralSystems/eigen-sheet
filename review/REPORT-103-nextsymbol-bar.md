# Blind BAR review: eigen-sheet PR #103, ImpNextSymbol round

**VERDICT: DEFECTIVE** at head `792d86e95c2ce23fdfc5a84d82469072c071482f`

## What I ran (output pasted)

`python3 tests/format_code_classes.py` (exit 0):
```
ImpNextSymbol table: examined=74 derived=74
ImpNextSymbol port: examined=74 derived=74
ImpNextSymbol reached by BAR codes: examined=74 derived=74
format_code_sections: caller buffers=4
format_code_sections: handoffs=15 failed=0
format_code_sections: TSV pairs=44 cells=220 failed=0
...
Calc answers (codes x values): examined=2655 derived=2655
format_code_classes: all sets examined
```

`TMPDIR=/tmp/es103-bc4/check1 python3 tests/format_code_calc.py --check` (exit 0, live LibreOffice, fresh profile):
```
format_code_calc: LibreOffice 24.2.7.2 420(Build:2)
format_code_calc: twins=8 cells=36 differ=0
format_code_calc: rows=2655 rejected=72 SAME
```

The oracles are green. The bar under them is not sound.

## Defect 1: the bar now demands two answers for the code `0 0` (the largest gap)

`git show <rev>:tests/format_code_calc.tsv`, listing codes owned by more than one row:
```
== 40bc0c20
... (pre-existing control overlaps only)
== 792d86e9
0 0	bare|sections|
```

- `bare` is **REFUSE**. Its row lists `0 0` explicitly, and its prose covers "a character ... inside a digit run".
- This round's `section_blank_pairs()` (pair `("0","0")`) puts `0 0` and `0  0` into `sections`, which is **SUPPORT**.
- `tests/diff_vs_format.py:391-401` grades each (key, code) row on its own: `expect.append(a if verdict[k] == "SUPPORT" else REFUSAL)`. So the same code must show `#FMT` (bare) and also `"123 5"` (sections).
- The saved differential shows both expectations live:
  - `class bare examined=104 differ=0` (eigen `#FMT` passes REFUSE);
  - `DIFF bar:sections | "0 0" | 1234.5 | cell-format | eigen="#FMT" | calc="123 5"`.

No formatter can pass both. Once the repair makes `0 0` render `123 5`, the `bare` row goes red.

The prose disagrees in the same way. `literal` (SUPPORT) now says "A bare U+0020 blank is retained inside a format body". `bare` (REFUSE) still claims interior characters, and gives `0 0` as an example. `format_code_classes.py` does not check that a code has one effective verdict, so it passes.

This is the true answer to "did any verdict on an existing row change". The row verdicts did not change: `diff` of the class table shows only `colour` and `currency` going from `num` to `num+text`, plus the new `section-edge` row. The 2,180 old TSV lines are unchanged: numstat `475 0`. But the effective verdict of an existing REFUSE code was overridden by a new SUPPORT generator.

This is also where the REPORT's "interior-space" caveat lands. The interior blank is not an uncovered hole. It is covered twice, with opposite verdicts.

## Defect 2: a blank-only section is missed, and the port's handoff equivalence is false for it

The brief asked for section-leading blanks "in every position". Every generated pair has a non-empty body after the blank. None covers a blank followed by `;` or by the end of the code.

The live Calc probe (`/tmp/es103-bc4/probe2`, one fresh document per code, values `1234.5, -1234.5, 0, 45000.75, "each"`) disagrees with the port:
```
'0;-0; '   calc= ['1235', '-1235', '', '45001', '']      port= ['0', '-0', '']
'0;-0;'    calc= ['1235', '-1235', '', '45001', 'each']  port= ['0', '-0', '']
'0;-0;0; ' calc= ['1235', '-1235', '0', '45001', 'each'] port= ['0', '-0', '0', '']
'0;-0;0;'  calc= ['1235', '-1235', '0', '45001', '']     port= ['0', '-0', '0', '']
'0;-0;[RED] ' calc= ['1235', '-1235', '', '45001', 'each'] port= ['0', '-0', '']
'  '       calc= ['', '', '', '', 'each']                port= ['']      ('' alone is REJECTED in the TSV)
```

- The cause is `zformat.cxx:1270-1275` (`#83510`). The caller hides text when the third section ends with the buffer's last character being `;`, after `SsStart` has deleted the blank.
- The port claims `:1250-1277` (`format_code_sections.py:371`) but models only the `index < 3 and endswith(";")` arm. It gives identical handoffs for codes that Calc displays differently. That falsifies the self-test's premise that the same handoff gives the same answers.
- No TSV row has a blank-only section. The `awk` over codes ending in a blank, or with a blank before `;`, finds only `0 `, `0  ` and `0\ `.
- The doc's builder rule ("`sections` owns the skip", "blanks disappear before the next scanner call") makes `0;-0; ` equal `0;-0;`. That rule is wrong for the text cell, and nothing in the bar would catch it.
- `0;-0;` and `0;-0;0;` themselves are not TSV codes either.

## Defect 3: the caller loop has no derived population

The brief asked to port `ImpNextSymbol` "and its calling loop" under "the same completeness check". `section_source_sites()` derives only from inside `ImpNextSymbol`'s body. Plants in a copy (`/tmp/es103-bc4/plant`, restored after each):

| Plant | Oracle result |
|---|---|
| C: delete table row `if@1698:then` | `rc=1  FAIL: ImpNextSymbol table missing if@1698:then` |
| D: blank skip only in first section | `rc=1  FAIL handoff '0;[RED] -0': ['0', ' -0'] expected ['0', '-0']` (and 5 more) |
| fake every `exit:` trace as `exit:SsStop` | `FAIL: ImpNextSymbol no BAR code reaches exit:SsGetBracketed` ... |
| A: swap port labels 1682 and 1687 | `rc=0  format_code_classes: all sets examined` |
| B: `SsStart` also skips TAB (`c in " \t"`) | `rc=0  format_code_classes: all sets examined` |
| E: drop the duplicate-colour cancel (`if color or not valid` to `if not valid`) | `rc=0  format_code_classes: all sets examined` |
| F: drop the condition-position cancel (`elif False:`) | `rc=0  format_code_classes: all sets examined` |

What this shows:
- The derived set comes from the C++, so it is not circular, and removing a table row or a port branch does go red.
- The port side matches hand-typed line-number literals, not the conditions they sit on (A).
- Caller-loop transitions (E, F, and the missing 1270 arm of Defect 2) have no population at all.

## Defect 4: "Only U+0020 is skipped" is not pinned by any row

- Calc keeps leading TAB, NBSP and U+200B: `"\t0"` gives `"\t1235"`, `" 0"` gives `" 1235"`, `"​0"` gives `"​1235"`.
- The TSV has no code containing non-U+0020 whitespace (scan printed nothing), and `render()` asserts no tab in a code.
- So a formatter that strips all leading whitespace passes the bar.
- The NBSP probe sits only in `review/es103-section-extra-calc.jsonl`, outside the population.

## Port fidelity (checked line by line, no counterexample found in these)

I compared these against `zformat.cxx`, and they match:
- `SsStart` 1677/1682/1687/1693/1698;
- the `SsGetBracketed` `<>=` group 1714 with 1723/1726/1729, blank 1734, `$` 1740 (`nPos < nLen` lookahead);
- NatNum and DBNum 1767/1777: the `nPos + len < size` guard, and the cursor arithmetic `--nPos`, `+7`/`+6`;
- H/M/S 1790;
- `SsGetString` 1815, with `IsCombiningSymbol` parity over `*\_`;
- `SsGetQuoted` 1825;
- `SsGetTime` 1836/1845/1849 (case-sensitive repeat, kind left FORMAT);
- `SsGetCon` 1873/1878/1892/1898/1910/1915;
- `SsGetPrefix` 1922;
- `ImpGetNumber` 1434-1461;
- `ImpGetLocaleType` 1607-1640 (8-digit bound).

Positions the brief named, compared live with the drop-applied buffer (`drop_agrees: true` for all):
- blanks after `[$-409]`, `[>100]`/`[<=100]`, `[NatNum1]`, `[RED]` (including before `;`), and after an empty `;`;
- inside `[...]`: `[ >0]`, `[> 0]`, `[>0 ]`, `[> 1 00]`, `[ $-409]`, `[ NatNum1]`.

These are retained, as the port says:
- blanks after `_)` and `*`, and before `;` (`0 ;-0` gives `1235 `);
- `0\; 0`, `\;0`, and `;` inside quotes.

Bracket-space caveat:
- `[ RED]`, `[  RED]` (colour) and `[< 0]` (condition) are in the TSV.
- `[$ EUR]0` (Calc `" EUR1235"`) and `[RED ]0` (REJECTED) are not.

Escaped-semicolon caveat: `0\;0` and `0\\;0` are in `sections` with Calc answers. That one is covered.

## Can a builder be held to the rows

- The `sections` SUPPORT prose states the actions: delete U+0020 in `SsStart`, keep it in the body and the suffix.
- It is wrong for blank-only sections (Defect 2).
- It is contradicted for interior blanks (Defect 1).

## Largest gap

The code `0 0` is graded REFUSE (`bare`, expect `#FMT`) and also SUPPORT (`sections`, expect Calc `123 5`). The bar cannot be met by any formatter, and `format_code_classes.py` does not check that a code has one effective verdict.

## NOT CHECKED

- The differential `tests/diff_vs_format.py` was not re-run. I read the saved `review/es103-format-diff-before-r4.txt` and the grading code only.
- Locale-installed behaviour, extended-LCID calendar insertion, non-trivial `IsNumberFormat` condition numbers, and conversion mode (all declared dependencies).
- `o3tl::toInt32` and `rtl` whitespace semantics: they are cited from files that are not vendored, so they were not read.
- Whether `sheet.eigs` passes anything. It is unchanged, and the brief says it is not yet repaired.
- Codes with more than two leading blanks, and combinations of prefixes beyond those probed.

— blind critic (Claude Opus 5.5)
