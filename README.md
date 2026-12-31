# eigen-sheet

A spreadsheet **recalc engine** written in [EigenScript](https://github.com/InauguralSystems/EigenScript):
A1-style cells, formulas (`=` arithmetic over numbers, cell references, parens,
`SUM(range)`, and text — string literals, the `&` concatenation operator, and
text functions), a dependency graph, a topological recalc, and cycle detection.
It runs standalone on the desktop and is designed for EigenOS's desktop to
import — the same `sheet.eigs`, not a private copy.

![eigen-sheet grid view](docs/screenshot.png)

A spreadsheet is the sharpest fit for EigenScript's observer niche: a cell's
value is a function of the cells it *observes*, a change propagates along the
dependency edges, and a cycle is an observation with no fixed point — reported
as `#CYCLE` instead of looping. Editing is a replayable event stream; the same
edits in the same order reconstruct the same grid.

## Run it standalone

```sh
git clone --depth 1 --branch v0.49.2 https://github.com/InauguralSystems/EigenScript.git
make -C EigenScript zlib
EigenScript/build/zlib/eigenscript main.eigs  # opens the grid (demo sheet); Escape quits
```

The EigenScript version is pinned to the runtime tested by CI. The source of
truth for that pin is `.github/workflows/test.yml`; update these commands when
the CI pin is bumped. The `zlib` build also includes gfx and is required by
`from_xlsx` to inflate the DEFLATE-compressed parts of real `.xlsx` files.

## Use the engine as a library

EigenScript **v0.48.0** is required. From your application's directory,
install the `sheet` package leaf (the leaf must match `import sheet`):

```sh
eigenscript --pkg add InauguralSystems/sheet https://github.com/InauguralSystems/eigen-sheet.git v0.2.0
```

If the application uses `from_xlsx`, build the runtime with `make zlib` and
use `build/zlib/eigenscript`; the plain build does not include the `inflate`
builtin needed for compressed XLSX parts.

```eigenscript
import sheet
s is sheet.new_sheet of null
sheet.set_cell of [s, "A1", "5"]
sheet.set_cell of [s, "A2", "3"]
sheet.set_cell of [s, "A3", "=A1+A2"]
sheet.set_cell of [s, "A4", "=SUM(A1:A3)"]
sheet.recalc of s
print of (sheet.get of [s, "A4"])           # -> 16
```

Importable surface: `new_sheet`, `set_cell`, `define_name`, `set_format`,
`register_udf`, `set_style`, `set_validation` / `is_valid`, `recalc`, `get`, `display`,
`save` / `load`, `save_as` / `to_pdf`, `to_csv` / `from_csv`, `to_xlsx` / `from_xlsx`, `sort_range`,
`find_cells` / `replace_cells`, `filter_rows`, `pivot`, `goal_seek`, `register_udf`, and
`draw_grid` (the gfx front-end;
`run` opens a window but is never called on import, so `import sheet` is
side-effect-free and headless-testable).

## The oracles

A byte-diff against my own expectations is a golden master — it pins
regressions but can't say what *right* looks like. So correctness rests on
several **independent** checks:

1. **Model** (`tests/test_smoke.sh`) — replays cell edits, recalcs, and
   byte-diffs displayed values. *Self-consistency:* dependency chains, SUM,
   precedence, cycle → `#CYCLE`, topological order. Headless, no display.
2. **Differential vs a real spreadsheet** (`tests/diff_vs_calc.py` for numbers,
   `tests/diff_vs_calc_str.py` for text) — writes the same formulas to an
   `.xlsx` and byte-diffs eigen-sheet's recalc against **headless LibreOffice
   Calc**. *External truth:* for the operations every spreadsheet agrees on —
   arithmetic, precedence, cell refs, `SUM`, and on the text side `&`
   concatenation, the text functions, number↔text coercion, and
   case-insensitive text comparison — what's right is what a real, used engine
   computes, not our say-so. LibreOffice's output is the reference. (Error
   tokens like `#CYCLE`, `#VALUE!`, and div-by-zero differ across engines, so
   they stay with the model oracle.) See the
   [measured evaluator error-handling differences](docs/evaluator-known-differences.md)
   from LibreOffice Calc 24.2.7.2.
3. **Render** (`tests/ui_oracle.py`) — because it's a UI, renders through the
   real `draw_grid`, screenshots the window, and **decodes each cell's pixels
   back into text**, asserting they equal the model. *Render fidelity:* a cell
   drawn in the wrong place, a dropped value, a wrong glyph. Exact decode via
   the deterministic bitmap-font atlas (12×14 px cells; forced via a
   nonexistent `EIGS_GFX_FONT`), self-validated by a planted fault (blank a
   cell — must be caught).
4. **Mouse** (`tests/mouse_oracle.py`) — the grid view has mouse-driven
   controls (click a cell to select; an "Insert" dropdown that edits the
   selected cell), and a dropdown isn't verified until a real click moved real
   pixels. This drives **real xdotool pointer input** through the whole flow —
   select A4 → open the dropdown → click `=A1*A2` — and decodes the grid to
   assert A4 became 15 **and** B1 recomputed 31→29 (the mouse edit propagated
   through the dependency graph). The menu item must win the click over the
   grid cell beneath it (the popup click-trap), and a no-op drive can't pass
   (the post-click grid must differ from the untouched baseline).
5. **Data-operation differentials vs Python** — deterministic data operations
   each get a canonical Python reference (like vim was for eigen-edit):
   `diff_vs_csv.py` (`to_csv`/`from_csv` vs the `csv` module + round-trip),
   `diff_vs_sort.py` (`sort_range` vs stable `sorted()`),
   `diff_vs_findreplace.py` (`find_cells`/`replace_cells` vs Python string ops),
   `diff_vs_pivot.py` (`pivot` vs a Python groupby), `diff_vs_filter.py`
   (`filter_rows` vs a Python predicate match), and `diff_vs_goalseek.py`
   (`goal_seek`'s secant vs an independent Python **bisection** — two different
   root-finders landing on the same root). *External truth:* what's right is what
   the standard library computes, not our say-so. Pure Python — no LibreOffice —
   so they run in the lightweight `test` job.

```sh
EIGENSCRIPT=… bash tests/test_smoke.sh                 # model
EIGENSCRIPT=… python3 tests/diff_vs_calc.py            # numeric diff: needs libreoffice-calc + openpyxl
EIGENSCRIPT=… python3 tests/diff_vs_calc_str.py        # string diff: same deps
EIGENSCRIPT=… python3 tests/diff_vs_csv.py             # CSV / sort / findreplace / pivot: pure Python
EIGENSCRIPT=… python3 tests/diff_vs_sort.py
EIGENSCRIPT=… python3 tests/diff_vs_findreplace.py
EIGENSCRIPT=… python3 tests/diff_vs_pivot.py
xvfb-run -a python3 tests/ui_oracle.py                 # render: needs gfx build + xvfb + xdotool + PIL
xvfb-run -a python3 tests/mouse_oracle.py              # mouse: same deps
```

CI runs `test` (model + the Python data-op differentials), `calc-oracle`
(numeric + string vs LibreOffice), and `ui-oracle` (render + mouse).

## Save As PDF

PDF is a Save As format rather than a printer path. `sheet.save_as` accepts
`"pdf"` plus `"Letter"` or `"A4"`; it paginates the used range down then
across, repeats row 1 on every page, clips text to cell columns, and adds page
numbers. `sheet.to_pdf` is the in-memory entry point and returns PDF bytes,
the deterministic page breaks, and the count of characters replaced because
Helvetica's WinAnsi encoding cannot represent them.

```eigenscript
made is sheet.save_as of [s, "report.pdf", "pdf", "A4"]
print of ("wrote " + (str of made.page_count) + " pages")
```

The renderer itself is the separate `pdf.eigs` pure-core module. It accepts
pages of positioned text, line, and rectangle primitives and returns bytes in
memory; it performs no filesystem, gfx, clock, random, or host calls, so the
same module can be consumed unchanged by eigen-edit, DeslanStudio, and
EigenOS. It uses the standard Helvetica font with embedded AFM widths and a
deterministic uncompressed-stream fallback on runtimes without `deflate`.

The page-image oracle deliberately does not use the host's Poppler or fonts:
`tools/render_golden.sh` renders inside a digest-pinned Ubuntu container with
Poppler and the URW standard-14 font substitutes. This avoids machine-specific
Helvetica substitution while retaining the decoded-pixel tolerance of 64 at
0.05% (small antialiasing changes pass, while the ~430-pixel missing-row plant
fails). Regenerate the reviewed PGM with the same environment as the test:

```sh
EIGENSCRIPT=/path/to/eigenscript tools/render_golden.sh
```

## Scope

Numbers, `+ - * /`, `^` (exponent, left-associative like Calc), parens and
precedence, comparisons (`> < >= <= = <>`, yielding first-class `TRUE`/`FALSE` that
display as such but coerce to `1`/`0` in arithmetic and `"1"`/`"0"` in
concatenation, like Calc), cell references (relative and `$`-anchored
absolute / mixed — `$A$1`, `$A1`, `A$1`), multi-letter
columns, aggregates `SUM` / `AVERAGE` (`AVG`) / `MIN` / `MAX` / `PRODUCT`
over comma-separated mixtures of ranges, cells, numbers, and expressions,
`IF(cond, then, else)` (nestable, short-circuiting — the untaken
branch is never evaluated), the logical functions `AND` / `OR` / `NOT` /
`XOR` / `TRUE` / `FALSE` / `IFS` / `SWITCH`, the scalar math functions
`ABS` / `INT` / `TRUNC` / `ROUND` / `ROUNDUP` / `ROUNDDOWN` / `SIGN` / `SQRT`
/ `MOD` / `POWER` / `CEILING` / `FLOOR`, the statistical functions `COUNT` /
`COUNTA` / `COUNTBLANK` / `MEDIAN` / `MODE` / `STDEV` / `STDEVP` / `VAR` /
`VARP`, the financial functions `PMT` / `FV` / `PV` / `NPER` / `NPV` / `IPMT` /
`PPMT` / `RATE` / `IRR` (annuity math; `RATE`/`IRR` solve iteratively via
Newton's method), the criterion & mixed-arg functions `SUMIF` / `COUNTIF` / `AVERAGEIF`
(+ the `…IFS` multi-criteria variants, with a `>`/`<`/`<>`/`=` criterion
mini-language and `*`/`?` wildcards) / `SUMPRODUCT` / `RANK` / `PERCENTILE`,
the lookup & reference functions `VLOOKUP` / `HLOOKUP` / `LOOKUP` /
`XLOOKUP` / `INDEX` / `MATCH` / `ROW` / `COLUMN` / `ROWS` / `COLUMNS`, the
date & time functions `DATE` / `YEAR` / `MONTH` / `DAY` / `WEEKDAY` /
`EDATE` / `EOMONTH` / `DATEVALUE` / `DATEDIF` / `TIME` / `HOUR` / `MINUTE` /
`SECOND` / `TODAY` / `NOW` (a serial-date model on LibreOffice's epoch; the
`TODAY`/`NOW` clock read is snapshotted once per recalc and flows through
EigenScript's trace tape, so a recorded recalc replays identically),
the information / type predicates `ISBLANK` / `ISNUMBER` / `ISTEXT` /
`ISLOGICAL` / `ISERROR` / `ISERR` / `ISNA` / `N` / `T` / `TYPE` / `CELL` /
`ISEVEN` / `ISODD` / `NA` (introspect a cell's kind — a natural fit for the
observer framing, a predicate over an observed cell),
named ranges / expressions (`define_name` — `=SUM(revenue)`, `=taxrate*100`;
alpha names, resolved before recalc so dependencies are captured),
dependency-ordered recalc (an O(V+E) in-degree topological pass; a reused
evaluator state keeps a large sheet from thrashing the allocator), cycle
detection, and a sparse cell store so the full Calc addressing extent
(`XFD1048576` = 16384 × 1,048,576) costs nothing until used. **Errors** (`#DIV/0!`, `#VALUE!`,
`#NAME?`, `#REF!`, `#N/A`, `#NUM!`, `#CYCLE`, and `#ERROR` for a formula that
could not be parsed) propagate through cell
references and ranges — a formula reading an errored cell yields that error,
not a silent `0` — and `IFERROR` / `IFNA` / `NA()` catch or raise them.
**XLOOKUP** returns one cell. Use two single columns of equal height or
two single rows of equal width. A scalar counts as one cell. Mismatched
dimensions and two-dimensional ranges give `#VALUE!`, even with a
fallback for missing keys. For example, `=XLOOKUP(2,A1:A3,B1:C3)` gives
`#VALUE!` because the sheet cannot spill a result across two columns.
Use `B1:B3` for the first result column or `C1:C3` for the second.

**Text:** string literals
(`"..."`, `""` escapes a quote), the `&` concatenation operator (looser than
arithmetic, tighter than comparison, coercing numbers to text so `=5&"x"` is
`5x`), the text functions `LEN` / `UPPER` / `LOWER` / `TRIM` / `LEFT` /
`RIGHT` / `MID` / `CONCATENATE` / `FIND` / `SEARCH` / `SUBSTITUTE` /
`REPLACE` / `REPT` / `PROPER` / `EXACT` / `TEXTJOIN` / `CHAR` / `CODE` /
`VALUE` / `TEXT` (number/date formatting), case-insensitive text comparison (`="a"="A"`
is true), and number↔text coercion (non-numeric text in arithmetic is
`#VALUE!`). Text left-aligns, numbers right-align. **I/O:** `save` / `load` (the native
format — the whole sheet, incl. named ranges and number formats, as JSON; the
raw cell contents *are* the replayable edit stream, so loading replays them and
recalc rebuilds the grid), `to_csv` / `from_csv`
(RFC-4180, with quoting and round-trip), `to_xlsx` (writes a real
`.xlsx` — a stored-ZIP of OOXML built by hand with a hand-rolled CRC32, since
EigenScript has byte I/O and bitwise ops but no zip library; opens in Excel
and LibreOffice) and `from_xlsx` (reads a real `.xlsx` back — walks the ZIP
central directory, `inflate`s DEFLATE-compressed parts via EigenScript's zlib
builtin, resolves the shared-string table, and imports formula cells as live
formulas so the sheet stays a sheet). **Data:** `sort_range` (stable sort
of a range by a key column, ascending/descending, numbers before text),
`find_cells` / `replace_cells` (literal, case-sensitive or not, over raw
cell content), `filter_rows` (select the data rows of a range matching
per-column criteria — `= <> > < >= <=` or `contains`, ANDed), `set_validation`
/ `is_valid` (per-cell input rules — list, whole/decimal range, text length,
comparison), `pivot` (group a source range by a row field and aggregate a
data field — SUM/COUNT/AVERAGE/MIN/MAX — with a grand total). **What-if:**
`goal_seek` (find the input that drives a formula cell to a target — the
observer model run backward, by the secant method). **User functions:**
`register_udf` — call any EigenScript function from a formula
(`=MYFN(A1, B1:B3)`; a single cell arrives as a scalar, a range as a value
list). The host language *is* EigenScript, so this needs no separate macro
layer, and a UDF's argument cells are captured as dependencies, so it recalcs
in order and updates when its inputs change.
**Number formats:** `set_format` / `TEXT`. For codes that
[`verdict()`](tests/format_code_verdict.py) marks SUPPORT, eigen-sheet shows
Calc's displayed text byte for byte. This was measured on the TSV population
plus three samples of 750 codes each (seeds 10320261213, 10320261214 and
10320261215) against LibreOffice 24.2.7.2, en-US: in a formatted cell, with
1234.5, -1234.5, 0, 45000.75 and the text `each`; and in `TEXT()`, with those
numbers and the text arguments `each`, the empty text and `12`, both as a
literal and from a cell. Other text arguments to `TEXT()` are not claimed.
Every code that `verdict()` does
not mark SUPPORT is refused: `format_status` reports it as refused, and the
formatted cell and TEXT() show `#FMT`. `#FMT` can also be the correct display
of a SUPPORT code, for example the literal `"#FMT"`. `format_status`, not the
displayed text, says whether a code was refused.
See the [known differences](docs/format-known-differences.md).
**Cell styling:** `set_style` — background fill,
text color, alignment (left/right/center), bold; applied in `draw_grid` and
saved with the sheet. **Conditional formatting:** `set_conditional` — rules
(`= <> > < >= <=`, `between`, `contains`) whose style applies when the cell's
*value* matches; `effective_style` merges base + the first matching rule. A
cell's appearance becomes a function of its value — the observer model applied
to formatting. Interactive: in-cell editing
with a formula bar, click-drag range selection with a live Sum/Average/Count
status bar, copy/paste with relative-reference adjustment — anchored `$` parts stay
fixed (`Ctrl+C`/`V`),
undo/redo (`Ctrl+Z`/`Y`), and delete-to-clear. Not yet: menus/toolbar,
scrollbars, sheet tabs.

## License

MIT — see [LICENSE](LICENSE).
