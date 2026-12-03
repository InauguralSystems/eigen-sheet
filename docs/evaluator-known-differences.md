# Evaluator error-handling differences from LibreOffice Calc

This record compares eigen-sheet with LibreOffice Calc 24.2.7.2 on the
formulas below. Matching results are retained alongside differences to show
where small changes to an expression change its error handling. The
observations are scoped to these formulas, fixtures and runtime.

## Measurements

Calc's answers were recorded on 2026-12-03 during the
[evaluator comparison work](https://github.com/InauguralSystems/eigen-sheet/pull/114)
and follow-up measurements on
[#112](https://github.com/InauguralSystems/eigen-sheet/issues/112).
Formulas and fixtures were written to `.xlsx` with openpyxl, recalculated
with headless LibreOffice Calc 24.2.7.2, and exported to CSV. The XLSX
formulas used `_xlfn.IFNA`, `_xlfn.IFS` and `_xlfn.SWITCH` for those functions.
The **Calc raw** column preserves the recorded CSV answers, including
`Err:504`, `Err:508` and `Err:517`, without translating error codes.
The rows of "Implicit intersection of a scalar range", and the VLOOKUP rows
with an exact numeric key or an approximate text key, were measured again for
this document on 2026-12-03, by the same method and Calc version, with the
formula in the cell each row states. The other Calc answers are as first
recorded.

The **Main** column was rechecked on 2026-12-03 against
[`sheet.eigs`](../sheet.eigs) at commit
`9bd3e1ec26e4ffc986e432b739639e9668637c80` (the checked `origin/main`).
The runtime reports EigenScript 0.48.0; arithmetic used the default mode
with `EIGS_STRICT` unset. For reproducibility, the SHA256 hashes are:

- `sheet.eigs`: `c9fc72f7da91f436460eee17dd03b7872f922fd9f4b97931f3e6ebcce07198be`
- Runtime binary: `fd35fd8a0188b782c15b28dd9213bb26b36a42b59d347537ec377a44806aabc9`

The recheck ran each formula below on a fresh sheet with its fixture, in D1
unless its row states another cell. It corrected **0** previously recorded
Main answers and supplied the six previously unrecorded Main entries.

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

These expressions leave a small nonzero denominator in eigen-sheet;
Calc's approximate addition/subtraction produces a division-by-zero error.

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
