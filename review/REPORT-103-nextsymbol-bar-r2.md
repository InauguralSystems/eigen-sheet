# Blind BAR review, round 2: eigen-sheet PR #103 (ImpNextSymbol + caller loop)

**VERDICT: DEFECTIVE** at head `5365f52faff87c123ceb83d1a7bb6fd6d01b5815`

All four round-1 defects are repaired: each one's plant now goes red. The bar is
still defective, for two reasons:
- It leaves a Calc display unpinned on a SUPPORT-owned code. This is in the
  1250-1277 trailing-separator branch that this round claims to have closed.
- The "only U+0020" claim is pinned in one of the four states it names.

## Oracles, as run (output pasted)

`python3 tests/format_code_classes.py` (rc=0):
```
codes with exactly one verdict: examined=666 derived=666
ImpNextSymbol table: examined=74 derived=74
ImpNextSymbol port: examined=74 derived=74
ImpNextSymbol reached by BAR codes: examined=74 derived=74
section-scan conditions matched: examined=19 derived=19
caller loop table: examined=132 derived=132
caller loop executable arms: examined=80 derived=80
caller loop reached by BAR codes: examined=76 derived=76
caller loop accounted arms: examined=132 derived=132
caller loop scope: port=76 dependencies=53 unreachable=3
caller-scan conditions matched: examined=64 derived=64
format_code_sections: blank-only codes=22 failed=0
format_code_sections: retained whitespace codes=18 cells=90 failed=0
Calc answers (codes x values): examined=2940 derived=2940
format_code_classes: all sets examined
```

`TMPDIR=/tmp/es103-bc5/check1 python3 tests/format_code_calc.py --check` (rc=0, live LibreOffice, fresh profile):
```
format_code_calc: LibreOffice 24.2.7.2 420(Build:2)
format_code_calc: twins=8 cells=36 differ=0
format_code_calc: rows=2940 rejected=137 SAME
```

`tests/diff_vs_format.py` was re-run (rc=1, as expected while the formatter is unchanged):
- Tail: `examined=119748`, `differ=10510`.
- With timing lines removed, the output is line-identical to `review/es103-format-diff-before-r5.txt`.
- `sheet.eigs` has no diff from `792d86e9`.

Original answers, compared byte for byte:
- The 2,180 data lines of `40bc0c20:tests/format_code_calc.tsv`: `missing in new 0`, `subsequence True`.
- The 2,655 lines at `792d86e9`: none missing.

## Round-1 defects: each plant re-run by me (copy in `/tmp/es103-bc5/plant`, restored to rc=0)

| Round-1 defect | Plant | Result |
|---|---|---|
| 1: `0 0` has two verdicts | put `0 0` back into `bare` as a claim | `FAIL: codes with conflicting verdicts: {'0 0': ['REFUSE', 'SUPPORT']}` |
| 2: blank-only sections not ported | remove the #83510 arm | `FAIL: caller loop no BAR code reaches caller@1271:then` |
| 2: blank-only sections not ported | #83510 sets EMPTY | `FAIL blank-only '0;-0;0;': mode=passthrough calc="" expected="each"` |
| 3: A, swap labels 1682 and 1687 | swap | `FAIL: ImpNextSymbol port missing if@1682:then` |
| 3 and 4: B, SsStart skips TAB | `c in " \t"` | `FAIL: section-scan port condition differs at if@1698:then` and `FAIL retained whitespace '\t0;-0;0;"t"'` |
| 3: E, drop the duplicate-colour cancel | drop it | `FAIL caller cancel '[RED][BLUE]0': None expected 'color prefix'` |
| 3: F, drop the condition-position cancel | drop it | `FAIL: caller loop no BAR code reaches caller@839:else` |

Live TSV rows for the round-1 counterexamples:
- `0;-0; ` gives text `""`.
- `0;-0;` gives `"each"`.
- `0;-0;0;` gives `""`.
- `0;-0;0; ` gives `"each"`.

## Defect 1 (the largest gap): a final escaped or combined `;` still creates an empty section, and nothing in the bar pins it

`zformat.cxx:1252` tests `rString[rString.getLength()-1] == ';'`. That is the raw code, not the separator the scanner saw. So:
- `\;`, `_;` and `*;` at the end of a code still create an empty next section.
- At index 2, that empty section hides text through #83510.

The port copies this exactly (`self.code.endswith(";")`). The bar population, however, has no code whose final `;` is escaped or combined. Its only such codes are `0\;0` and `0\;0`:
```
$ awk -F'\t' 'NR>1 && $2 ~ /[\\_*];$/' tests/format_code_calc.tsv     -> (nothing)
```

Live Calc (fresh profile `/tmp/es103-bc5/probe1`, one document per code; values `1234.5, -1234.5, 0, 45000.75, 1234567.891, "each"`):
```
"0\;"        ["1235;", "", "0;", "45001;", "1234568;", "each"]   port sections ['0\;', ''] types SCAN, EMPTY
"0;-0;0\;"   ["1235", "-1235", "0;", "45001", "1234568", ""]     port text_mode hidden
"0;-0;0\";\"" ["1235", "-1235", "0;", "45001", "1234568", "each"] port text_mode passthrough
"0;\;"       ["1235", ";", "", "45001", "1234568", "each"]       zero section EMPTY
"0_;"         ["1235 ", "", "0 ", "45001 ", "1234568 ", "each"]
"0*;"         ["1235", "", "0", "45001", "1234568", "each"]
"0;0\;"      ["1235", "1235;", "", "45001", "1234568", "each"]
```

Why a builder cannot be held to this:
- **The prose points the wrong way.** `literal` (SUPPORT) says that "a backslash plus the next character" is literal text. `sections` (SUPPORT) says that "a trailing separator creates an empty section". Neither says that an escaped trailing `;` is still a separator for 1252.
- **The wrong answer passes.** Take a formatter that follows the prose and shows `-1235;` for `0\;` at -1234.5, or `each` for `0;-0;0\;`. It passes every oracle, because the code is in no row's population.
- **The arm looks covered but is not.** `caller@1252:then` and `caller@1271:then` are counted as "reached by BAR codes". But no witness separates raw-string-ends-with-`;` from scanner-saw-a-separator, which is the one thing that predicate exists to decide.

## Defect 2: "Only U+0020 is skipped by these states" is pinned only for SsStart; the `case ' ':` arms and ImpGetNumber are bound by label only

`source_decisions()` only collects `if (` statements in `ImpNextSymbol` and the caller loop. As a result:
- The `switch` arms (`case ' ':` at 1734 and 1910, and `case '<' '>' '='` at 1714, 1873, 1877 and 1891) are matched by the `self.case(N)` label, not by their Python condition.
- `ImpGetNumber`'s `if (cToken == ' ')` is in a function neither census reads: examined=0 for that decision.
- No TSV code has TAB, NBSP or U+200B inside a bracket. A scan of every parsed code found `codes with non-U+0020 whitespace inside brackets: 0`.

Plants (each restored afterwards):
```
G  SsGetBracketed 1734 `c in " \t"`   PLANT ... rc=0  format_code_classes: all sets examined
H  SsGetCon 1910 `c in " \t"`         PLANT ... rc=0  format_code_classes: all sets examined
I  ImpGetNumber `in " \t"`            PLANT ... rc=0  format_code_classes: all sets examined
```

Calc tells each mutant apart from the source:
```
"[\tRED]0"              [null x6]  (REJECTED)        vs TSV "[ RED]0" accepted   -> G is observable; colour is SUPPORT
"[RED\t]0", "[\t>0]0;0", "[$-409\t]0"   REJECTED
"[<\t>5]\"a\";\"b\""    ["b","a","b","b","b","each"]  vs "[< >5]..." ["a","a","a","a","a","each"]  -> H
"[>5\t000]\"a\";\"b\""  ["a","b","a","a","a","each"]  vs "[>5 000]..." ["b","b","b","a","a","each"] -> I
```

What this means for the formatter:
- **G matters directly.** A formatter that strips whitespace inside `[...]` accepts `[\tRED]0`, which Calc rejects, and the bar cannot see it. This is round-1 Defect 4, repaired for one state of four.
- **H and I are on the REFUSE `condition` row.** They matter for the port's claim, not for the formatter.

## Defect 3: "reached" is not "checked"; several PORT arms and a doc-pinned helper have effects no check reads

These plants stayed green (rc=0, `format_code_classes: all sets examined`):

| Plant | Change |
|---|---|
| M | default `op1` at 1123 set to `"LT"` |
| N | the 1259 and 1263 default-operator assignments deleted |
| Q | `limit1` and `limit2` swapped at 877 |
| O | `"BROWN"` removed from the colour list |

- `sections()` does not return `op1`/`op2`.
- No check compares the limits.
- Port acceptance is never compared to Calc across the population.

O contradicts the doc's sentence "The source-local caller checks also pin ... colour spelling". With O planted, the port rejects `[BROWN]0`, while the TSV has `[BROWN]0` accepted (`"1235"`, `"-1235"`, `"0"`, `"45001"`, `"each"`). The bar still passes.

Two other green plants are not defects:
- R was an equivalent mutant.
- K changed an arm the port never takes.

## Verdict decision and exclusions

**Interior blanks are SUPPORT.**
- In every probe, the bare-blank code matches its quoted-blank control byte for byte (live): `# ##0`/`#" "##0` `["1 235","-1 235"," 0","45 001","1234 568","each"]`, `0 000`/`0" "000`, `0 .0`/`0" ".0`, `0. 0`/`0." "0`.
- `0.0 0`, `0 E+0`, `0E+0 0`, `0 0 0`, `#,##0 0`, `0 ,000` and `?? ?` were all accepted, with literal-blank answers.
- `0E +0` is REJECTED, but so is `0E" "+0`. The `exponent` prose (E followed by `+ - 0 #`) sends that `E` to `bare` (REFUSE), so this is not a counterexample.
- `bare`'s only blank example, `0 (E)`, is REJECTED by Calc.
- I found no blank code that `bare`'s prose refuses and Calc accepts.

**Exclusions.**
- I swept the port over all 666 TSV codes (examined=666):
  - accept/reject disagreements with Calc: `{'REFUSE': 6}`, none on a SUPPORT code;
  - text-hidden disagreements: `{}`.
- The 3 UNREACHABLE arms (1227:else, 1232:then/else) agree with `lcl_SvNumberformat_IsBracketedPrefix` (conditions count as prefixes) and with `ImpNextSymbol`'s possible returns. I read this from the source; no run exercised it.
- `caller@1268:then` is declared DEPENDENCY, but Calc reaches it with the plainest code, `0;`. `:1176-1182` drops the `;`, and 1268 puts it back.
  - The port's trace for `0;` is `['caller@1252:then', 'caller@1268:else']`.
  - The display is the same because the port never removes the `;`. That equivalence is argued, not tested: plant K (deleting the 1268 insert) stays green.
- The ScanFormat dependencies (for example 1190, text relocation for `0;@`) are reachable and change the display. They are pinned only through Calc rows, which is what the doc states.

## Largest gap

`0\;` (and `0;-0;0\;`, `0_;`, `0*;`, `0;\;`) is SUPPORT-owned by prose, but Calc displays an empty section for it:
- `0\;` at -1234.5 shows `""`;
- `0;-0;0\;` shows `""` for text.

No TSV row holds such a code. A formatter that treats `\;` as a literal suffix shows `-1235;` and passes the whole bar. The fix is to add final escaped and combined semicolons in each section position to the `sections` population, and to state the raw-string rule of 1252 in the prose.

## NOT CHECKED

- How a repaired `sheet.eigs` behaves; the formatter is unchanged.
- The 53 DEPENDENCY arms against non-en-US locales, conversion mode, extended-LCID calendar insertion, or non-trivial `IsNumberFormat` inputs.
- The UNREACHABLE claim by any run (source reading only).
- Which REFUSE codes make up the 6 port/Calc accept-reject disagreements; I did not enumerate them.
- NBSP or U+200B inside brackets in Calc. Only TAB was probed there; NBSP was probed in a condition number (accepted).
- Codes with three or more leading blanks, and prefix combinations beyond those probed.
- `o3tl` and `rtl` whitespace semantics, which come from files that are not vendored.

— blind critic (Claude Opus 5.5)
