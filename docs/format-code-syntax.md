# Calc number-format code syntax inventory

This is the closed input-class inventory for eigen-sheet's next formatter test
population.  It is an inventory, not a claim that the present formatter
already implements every **SUPPORT** row.  **SUPPORT** is the target contract;
**REFUSE** means eigen-sheet should reject the whole code (rather than silently
interpret metacharacters as text).  For a refused row, the final column records
what Calc would display instead of rejecting it.  Examples assume the `en-US`
locale; numeric examples use `1234.5`, date/time examples use an appropriate
serial value, and text examples use `each`.

## Provenance and method

Read from LibreOffice branch `libreoffice-24-2`, commit
`d1b4743f59aa401b340bb1d2c7993af8f266e9e2` (2024-11-01):

* `include/svl/nfsymbol.hxx` — the `NfSymbolType` enumeration;
* `include/svl/nfkeytab.hxx` — the complete `NfKeywordIndex` enumeration;
* `svl/source/numbers/zforscan.cxx` and
  `svl/source/numbers/zforscan.hxx` — tokenization, keyword table, and
  context-sensitive reclassification; and
* `svl/source/numbers/zformat.cxx` — bracket parsing and the output meaning of
  fractions, calendars, currencies, dates, times, and numeral modifiers.

The brief calls the scanner files `zforscn.*`; that path does not exist at this
commit.  The files in the branch are named `zforscan.cxx` and `zforscan.hxx`.
The checkout was made with:

```sh
git clone --depth 1 --branch libreoffice-24-2 --filter=blob:none --sparse https://github.com/LibreOffice/core.git
git rev-parse HEAD
# d1b4743f59aa401b340bb1d2c7993af8f266e9e2
```

Calc's scanner first returns keywords as positive `NfKeywordIndex` values and
everything else as a negative `NfSymbolType`.  Later scanning passes give a
delimiter its contextual type.  Consequently rows below are semantic input
classes, and a row may own several internal types.

## Scanner's complete `NfSymbolType` enumeration

The following names are transcribed from `include/svl/nfsymbol.hxx` at the
commit above.  The check treats this fenced block as the source population.

<!-- scanner-types-begin -->
```text
NF_SYMBOLTYPE_STRING
NF_SYMBOLTYPE_DEL
NF_SYMBOLTYPE_BLANK
NF_SYMBOLTYPE_STAR
NF_SYMBOLTYPE_DIGIT
NF_SYMBOLTYPE_DECSEP
NF_SYMBOLTYPE_THSEP
NF_SYMBOLTYPE_EXP
NF_SYMBOLTYPE_FRAC
NF_SYMBOLTYPE_EMPTY
NF_SYMBOLTYPE_FRACBLANK
NF_SYMBOLTYPE_CURRENCY
NF_SYMBOLTYPE_CURRDEL
NF_SYMBOLTYPE_CURREXT
NF_SYMBOLTYPE_CALENDAR
NF_SYMBOLTYPE_CALDEL
NF_SYMBOLTYPE_DATESEP
NF_SYMBOLTYPE_TIMESEP
NF_SYMBOLTYPE_TIME100SECSEP
NF_SYMBOLTYPE_PERCENT
NF_SYMBOLTYPE_FRAC_FDIV
```
<!-- scanner-types-end -->

## Closed class list

The **Scanner tokens / keywords** cell is machine-read.  Every symbol type
above occurs in exactly one row.  “Calc shows” describes the non-rejecting Calc
result for REFUSE rows (or the supported meaning for SUPPORT rows).

| Class | Scanner tokens / keywords | Meaning | Three example codes | Decision; Calc shows |
|---|---|---|---|---|
| Literal text | `NF_SYMBOLTYPE_STRING` | Quoted text, a backslash plus the next character, unreserved literal characters, and literal prefixes/suffixes. Quotes prevent letters such as `e` from becoming keywords. | `0 "items"`; `0 "each"`; `\E0` | **SUPPORT**. Calc shows `1235 items`, `1235 each`, and `E1235`. |
| Raw delimiter / internal deletion | `NF_SYMBOLTYPE_DEL`, `NF_SYMBOLTYPE_EMPTY` | `DEL` is the scanner's provisional punctuation token (`# 0 ? % @ [ ] , . /` etc.); later passes reclassify it. `EMPTY` is an internal tombstone after that rewrite, not a source-code class. | `0-0`; `0'e'`; `0 (E)` | **REFUSE** delimiter arrangements not claimed by another row; Calc accepts valid arrangements and otherwise reports `Error 502` (invalid argument). `EMPTY` is **not reachable from a number format** because no spelling directly creates it. |
| Digit placeholders | `NF_SYMBOLTYPE_DIGIT` | `0` requires a digit/zero, `#` is optional, and `?` is optional but reserves the width of an absent digit. | `000.00`; `#.##" each"`; `??0.0E+0` | **SUPPORT** all three placeholder kinds. Calc aligns `?` with spaces. |
| Decimal separator | `NF_SYMBOLTYPE_DECSEP` | Locale decimal point separating integer and fractional placeholders. | `0.00`; `0.0"e"`; `#.###` | **SUPPORT**. Calc rounds to the requested places. |
| Grouping and scaling separator | `NF_SYMBOLTYPE_THSEP` | A comma between integer placeholders groups thousands; trailing commas divide the value by 1,000 per comma. | `#,##0`; `#,##0," EUR"`; `0.0,,"e"` | **SUPPORT** grouping and scaling. Calc shows `1,235`, `1 EUR` (for 1234.5), and scaled millions respectively. |
| Percent | `NF_SYMBOLTYPE_PERCENT` | Multiplies by 100 and emits `%`; repeated percent signs repeat both scaling and output. | `0%`; `0.0%" each"`; `0.0E+0%` | **SUPPORT** one `%`; **REFUSE** repeated `%` initially. Calc formats `0.5` as `5000%%` with `0%%`. |
| Scientific exponent | `NF_SYMBOLTYPE_EXP`, `NF_KEY_E` | `E`/`e`, optional `+` or `-`, then digit placeholders. `+` prints positive signs; `-` suppresses them. Case is part of a cell format's output. | `0.00E+00`; `##0.0e-0`; `0"each"E+000` | **SUPPORT** `E+`, `E-`, `e+`, and `e-`. Calc shows a scientific mantissa and exponent; quoted `e` remains text. |
| Fraction slash and separator | `NF_SYMBOLTYPE_FRAC`, `NF_SYMBOLTYPE_FRACBLANK` | `/` separates numerator and denominator; the intervening blank separates an optional integer part from the fraction. | `# ?/?`; `0 ?/8`; `# ?/?" each"` | **REFUSE**. Calc approximates the value, e.g. `1 1/4` for 1.25 with `# ?/?`. |
| Forced fraction denominator | `NF_SYMBOLTYPE_FRAC_FDIV` | Literal denominator digits after `/` force that divisor instead of using denominator placeholders. | `# ?/8`; `0 ??/16`; `# ?/8"e"` | **REFUSE**. Calc shows the rounded numerator over the fixed denominator (1.25 becomes `1 2/8`). |
| Blank-width `_x` | `NF_SYMBOLTYPE_BLANK` | Emits a blank with the display width of the following character. | `0_)`; `0_E`; `0_ "each"` | **REFUSE**. Calc displays padding, commonly used to align positives with parenthesized negatives. |
| Fill `*x` | `NF_SYMBOLTYPE_STAR` | Repeats the following character to fill the cell width. | `0*-`; `0*e`; `0* "each"` | **REFUSE**. Calc fills the remaining cell width (the exact count depends on column width/font). |
| Text placeholder | keyword/delimiter `@` | Inserts a text cell's value in a text section. | `0;0;0;@`; `0;0;0;"each "@`; `0;0;0;@" e"` | **REFUSE**. Calc shows the input text at `@` (for example `each`, `each each`, `each e`). |
| Sections | top-level `;` | One to four sections select positive; negative; zero; text. Missing sections suppress that class; conditions can change numeric selection. | `0;-0;"zero";@`; `0;[RED]0;0;"each "@`; `0E+0;0e+0;0;@` | **SUPPORT** up to four sections. Calc selects rather than prints the semicolons. |
| Named/indexed colours | bracket keywords `NF_KEY_COLOR`, `NF_KEY_BLACK`…`NF_KEY_WHITE`, `[COLORn]` | A leading section directive sets text colour. Named set: BLACK, BLUE, GREEN, CYAN, RED, MAGENTA, BROWN, GREY, YELLOW, WHITE; `COLOR1`…`COLOR64` indexes the palette. | `[RED]0`; `[COLOR5]0.0E+0`; `[BLUE]0" each"` | **SUPPORT** syntactically (display text ignores colour). Calc renders the same text in that colour. |
| Conditions | bracket comparison `[<n]`, `[<=n]`, `[=n]`, `[<>n]`, `[>=n]`, `[>n]` | A leading numeric condition selects a section; at most two conditional sections are meaningful. | `[<0]0;0`; `[>=1E3]0.0E+0;0`; `[=2]0" each";0` | **REFUSE**. Calc selects the first true condition/fallback (e.g. `[<0]0;0` shows a negative value with the first pattern). |
| Currency/locale bracket | `NF_SYMBOLTYPE_CURRENCY`, `NF_SYMBOLTYPE_CURRDEL`, `NF_SYMBOLTYPE_CURREXT` | `[$symbol-language]`: currency text, `[$`/`]` delimiters, and optional hexadecimal Microsoft language ID after `-`; a bare locale form such as `[$-409]` changes locale. | `[$$-409]#,##0.00`; `[$EUR]0.00E+0`; `[$-409]0" each"` | **REFUSE**. Calc emits the currency symbol and/or formats using that locale; for example the first is `$1,234.50`. |
| Calendar modifier | `NF_SYMBOLTYPE_CALENDAR`, `NF_SYMBOLTYPE_CALDEL` | `[~calendar-id]` selects a calendar; `CALDEL` represents its `[~`/`]` delimiters. | `[~buddhist]YYYY-MM-DD`; `[~gengou]EE"e"-MM-DD`; `[~hijri]D MMMM YYYY` | **REFUSE**. Calc renders the date in the named calendar rather than Gregorian (subject to locale/calendar availability). |
| Date separator | `NF_SYMBOLTYPE_DATESEP` | Locale date separator occurring between date fields. | `YYYY-MM-DD`; `D/M/YY" each"`; `DD.MM.YYYY" e"` | **SUPPORT** numeric Gregorian `Y/M/D` fields and separators; **REFUSE** names/locale substitution until implemented. Calc localizes a date separator where applicable. |
| Time separator | `NF_SYMBOLTYPE_TIMESEP` | Locale time separator between hour, minute, and second fields. | `HH:MM`; `HH:MM:SS" each"`; `HH:MM:SS" e"` | **REFUSE**. Calc shows the serial's time, such as `12:00:00` for `0.5`. |
| Fractional-second separator | `NF_SYMBOLTYPE_TIME100SECSEP` | Decimal separator following seconds; subsequent zeros are fractional-second precision. | `SS.00`; `HH:MM:SS.000`; `SS.00" e"` | **REFUSE**. Calc shows fractional seconds, e.g. `00.00` for an exact minute. |
| Calendar date keywords | `NF_KEY_M`, `NF_KEY_MM`, `NF_KEY_MMM`, `NF_KEY_MMMM`, `NF_KEY_MMMMM`, `NF_KEY_Q`, `NF_KEY_QQ`, `NF_KEY_D`, `NF_KEY_DD`, `NF_KEY_DDD`, `NF_KEY_DDDD`, `NF_KEY_YY`, `NF_KEY_YYYY`, `NF_KEY_NN`, `NF_KEY_NNN`, `NF_KEY_NNNN`, `NF_KEY_WW` | Numeric/named month, quarter, day/day-name, year, alternate day-name, and week-of-year fields. `M`/`MM` become minutes in time context. | `YYYY-MM-DD`; `DDD, MMMM D`; `YYYY" e"WW` | **SUPPORT** numeric `Y/M/D`; **REFUSE** names, quarters, weeks, and locale-dependent variants. Calc shows the corresponding localized date field. |
| Time and meridiem keywords | `NF_KEY_AMPM`, `NF_KEY_AP`, `NF_KEY_MI`, `NF_KEY_MMI`, `NF_KEY_H`, `NF_KEY_HH`, `NF_KEY_S`, `NF_KEY_SS` | Hours, context-resolved minutes, seconds, and long/short AM/PM. Bracketed `[H]`, `[M]`, `[S]` are elapsed units. | `HH:MM:SS`; `H:MM AM/PM`; `HH:MM:SS" each e"` | **REFUSE**. Calc shows the serial's clock/elapsed time and localized meridiem. |
| Alternate-calendar/era keywords | `NF_KEY_AAA`, `NF_KEY_AAAA`, `NF_KEY_EC`, `NF_KEY_EEC`, `NF_KEY_G`, `NF_KEY_GG`, `NF_KEY_GGG`, `NF_KEY_R`, `NF_KEY_RR` | Japanese-compatible day names, non-Gregorian years, era names, and combined era/year forms. | `GGG EE-MM-DD`; `AAA D MMM`; `RR" each e"` | **REFUSE**. Calc renders fields from the active non-Gregorian calendar/era. |
| Thai modifier | `NF_KEY_THAI_T` | Locale-specific `t` converted to `[NatNum1]` for Thai digits. | `t0`; `t0" each"`; `t0.0E+0` | **REFUSE**. In a Thai locale Calc transliterates digits to Thai numerals. |
| Legacy currency keyword | `NF_KEY_CCC` | Locale bank/currency abbreviation (the old currency syntax). | `CCC 0.00`; `CCC 0.0E+0`; `CCC 0" each"` | **REFUSE**. Calc emits the locale's bank symbol/abbreviation. |
| Boolean and General | `NF_KEY_BOOLEAN`, `NF_KEY_GENERAL`, reserved output `NF_KEY_TRUE`, `NF_KEY_FALSE` | `BOOLEAN` formats zero/nonzero as FALSE/TRUE; `GENERAL` uses standard numeric output. TRUE/FALSE are output/reserved words, not independently meaningful numeric fields. | `GENERAL`; `BOOLEAN`; `GENERAL" each e"` | **REFUSE** initially. Calc shows standard numeric text, or `TRUE`/`FALSE`; reserved TRUE/FALSE are **not reachable as scanner format keywords** because `NF_KEY_LASTKEYWORD` stops at GENERAL. |
| Numeral modifiers | bracket keywords `[NatNum0..19 ...]`, `[DBNum1..9]` | Locale-aware digit transliteration and, for NatNum12, spell-out parameters. These are bracket-parser types rather than `NfSymbolType` values. | `[NatNum1]0`; `[NatNum12 cardinal]0" each"`; `[DBNum1]0.0E+0` | **REFUSE**. Calc transliterates or spells out the formatted number according to locale. |

## Complete keyword accounting

For clarity, the scanner keyword enumeration is accounted for as follows:

* exponent: `NF_KEY_E`;
* meridiem/time: `NF_KEY_AMPM`, `NF_KEY_AP`, `NF_KEY_MI`, `NF_KEY_MMI`,
  `NF_KEY_H`, `NF_KEY_HH`, `NF_KEY_S`, `NF_KEY_SS`;
* Gregorian/calendar fields: `NF_KEY_M` through `NF_KEY_MMMMM`,
  `NF_KEY_Q`, `NF_KEY_QQ`, `NF_KEY_D` through `NF_KEY_DDDD`, `NF_KEY_YY`,
  `NF_KEY_YYYY`, `NF_KEY_NN`, `NF_KEY_NNN`, `NF_KEY_NNNN`, and `NF_KEY_WW`;
* alternate calendars: `NF_KEY_AAA`, `NF_KEY_AAAA`, `NF_KEY_EC`,
  `NF_KEY_EEC`, `NF_KEY_G`, `NF_KEY_GG`, `NF_KEY_GGG`, `NF_KEY_R`,
  `NF_KEY_RR`;
* special fields: `NF_KEY_THAI_T`, `NF_KEY_CCC`, `NF_KEY_BOOLEAN`, and
  `NF_KEY_GENERAL`;
* bracket colours: `NF_KEY_COLOR`, `NF_KEY_BLACK`, `NF_KEY_BLUE`,
  `NF_KEY_GREEN`, `NF_KEY_CYAN`, `NF_KEY_RED`, `NF_KEY_MAGENTA`,
  `NF_KEY_BROWN`, `NF_KEY_GREY`, `NF_KEY_YELLOW`, `NF_KEY_WHITE`; and
* `NF_KEY_NONE` is the no-keyword sentinel, `NF_KEY_LASTKEYWORD` and
  `NF_KEY_LASTCOLOR` are aliases/bounds, `NF_KEY_FIRSTCOLOR` is an alias for
  BLACK, and `NF_KEYWORD_ENTRIES_COUNT` is a size sentinel.  These four kinds
  are not reachable as distinct tokens from a number-format string.
