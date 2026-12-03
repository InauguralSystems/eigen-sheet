# Referee ruling on eigen-sheet #103 (2026-12-02): option (4)

The bar answers one question: does `sheet.eigs` ever show text different from Calc's? It no longer asks whether its population covers every code a user can type.

## The bar the formatter round is held to

**A.** The 2,180, 2,940 and 4,004 Calc rows stay byte-identical, and `format_code_calc.py --check` prints SAME.

**B.** `verdict(code)` is a total function: it returns exactly one of SUPPORT, REFUSE or OUT OF SCOPE for any string.
- It returns SUPPORT only through a positive grammar of the SUPPORT rows: literal, digits, decsep, thsep, percent, exponent, sections, colour, date-numeric. Everything else is REFUSE.
- `code_verdicts()` on the 879 listed codes equals `verdict()`.
- The formatter uses the same acceptor, so every code that is not SUPPORT shows `#FMT`.

**C. Colours.**
- SUPPORT: exactly `[COLORn]` with n a canonical decimal in 1..64. All 64 are measured in the TSV with num+text.
- REFUSE, with Calc's text recorded as a known difference: `[COLOR05]0`, `[COLOR 5]0`, `[COLOR5 ]0`, `[color 5]0`, and any leading zero or blank inside the brackets.
- REFUSE, where Calc also rejects: `[COLOR0]0`, `[COLOR65]0`, `[COLOR\t5]0`.

**D.** `0;-0;0;;`, `0;-0;0;"t";` and `0;-0;0;0;` are REFUSE under the token column of `sections-extra`. The doc says so, and Calc's text for them (`each`, `t`, `0`) is listed as a known difference.

**E.** In the doc, remove or correct the four-site blank sentence, naming `GetColor`'s strip and the rewrite at 1101-1104. Drop the word "closed" from every population claim.

**README may claim only:**
- For codes that `verdict()` marks SUPPORT, eigen-sheet shows Calc's displayed text byte for byte. This was measured on the TSV population plus a seeded sample (seed and size stated) against LibreOffice 24.2.7.2, en-US, with the values 1234.5, -1234.5, 0, 45000.75 and the text `each`.
- Every other code shows `#FMT`, including codes that Calc displays.
- A link to the known-difference list.

**README must not claim:** "closed", "complete", "reads codes the way Calc reads them", or "refuses what Calc refuses". It must not mention currency except as the literal `$` affix (the current README says "currency" while the currency row is REFUSE: fix that). It makes no claims about locales other than en-US, or about fill widths.

## Acceptance criteria (checkable blind)

1. `tests/diff_vs_format.py` exits 0 with `differ=0` in every part: bar SUPPORT, bar REFUSE, cross and live.
2. `format_code_calc.py --check` prints SAME, and the older rows are a byte-identical subsequence at `40bc0c20`, `5365f52f` and `e41868f`.
3. **One-sided sweep, no Calc.**
   - A sampler with a seed fixed in the file draws at least 20,000 codes. For each one, the formatter shows `#FMT` exactly when `verdict(code) != SUPPORT`. It prints `examined=N violations=0`.
   - The alphabet is derived from the vendored character groups and keyword tables. It also includes TAB, NBSP, U+200B, runs of U+0020, `\;`, `_;`, `*;`, `[COLOR` followed by 0..99 with leading zeros, blanks inside brackets, and a fifth `;`.
   - A test asserts that every one of these atoms is present.
4. **SUPPORT sample against Calc.**
   - At most 1,000 codes are drawn under a fixed seed, from codes where `verdict()` returns SUPPORT that are not in the TSV. Each goes into a fresh Calc document with num+text.
   - The result is `differ=0`. Any mismatch either becomes a TSV row with the formatter fixed, or narrows the grammar, in which case the code becomes REFUSE and is named in the known-difference list.
   - It prints its runtime.
5. **Held-out recall.** Hide the TSV rows for the past findings: `0 0`, blank-only sections, a terminal `\;`, `_;` or `*;`, TAB in brackets, the five colour spellings, and `0;-0;0;;`. Criteria 3 and 4 must still hold on them.
6. **Plants.** Each goes red, then passes when restored:
   - the formatter accepts `[COLOR65]0`;
   - the formatter accepts `[COLOR05]0`;
   - `verdict()` loosened to admit TAB inside brackets;
   - the round-3 colour plants X2, X3 and X4, and the bounds 1..65 and 1..99;
   - a plant that weakens the one-sided sweep (for example, it skips `#FMT` codes).
7. The critic reruns criteria 3 and 4 with its own seed and at least 500 SUPPORT codes, held to the same zero.
8. The README and the change note match section B through E and the claim rules above.

## What stops it

**Next stop:**
- On the critic's own seed, a SUPPORT code's formatter text differs from live Calc.
- A code that is not SUPPORT shows anything other than `#FMT`.
- A code gets zero verdicts, or two.
- A plant stays green.
- Held-out recall fails.
- An old row changes.

Three failed reviews of that kind stop the round. The fallback then is a lookup: SUPPORT becomes the exact TSV list, and the README claim shrinks to that list.

**Not a stop:** a code where eigen-sheet shows `#FMT` and Calc shows text. That is a known difference: it goes on an issue with a Done-when, and it does not block.

**Also a stop:** three sessions merge nothing from this PR.

This ruling supersedes the 12-09 fallback once the build starts. If no build has started by 12-09, the fallback in comment 7344666462 applies.

## AMENDMENT (2026-12-02, after the builder's stop `f7e8047`): this replaces criteria 3, 5 and 6

The stop came from a referee wording error, so it is NOT a failed review. Nothing in the bar is narrowed or relaxed.

**README sentence.** Replace "every other code shows #FMT" with:

> Every code that `verdict()` does not mark SUPPORT is refused: `format_status` reports it as refused, and the formatted cell and TEXT() show `#FMT`. `#FMT` can also be the correct display of a SUPPORT code, for example the literal `"#FMT"`. `format_status`, not the displayed text, says whether a code was refused.

**3. One-sided sweep, no Calc needed.**
- `sheet.eigs` exposes `format_status of code`, which returns `"refused"` or `"accepted"`.
- It is computed by the same parse that `set_format` and `TEXT` use: the formatter's single entry point returns the status together with the display. It never re-scans the code on its own. A reviewer checks this by reading the code: every display path takes the status from that one entry point.
- The sweep uses a seed fixed in the file and draws at least 20,000 codes, over the original criterion 3 alphabet. A test asserts every atom.
- For every code, it checks:
  - (a) `format_status(code) == "refused"` exactly when `verdict(code) != SUPPORT`;
  - (b) when the code is refused, the cell and TEXT() show exactly `#FMT` on every sweep value.
- It prints `examined=N status-violations=0 refused-display-violations=0`.
- Display text is not compared for accepted codes; criterion 4 covers those.
- The literal witnesses `"#FMT"`, `"#FMT"""`, `"#F""MT"` and `"#FMT";"#FMT";"#FMT";"#FMT"` become permanent TSV rows under `literal`, measured in Calc. Their status must be `accepted`, and their display must equal Calc's.

**5. Held-out recall.** With the TSV rows of the past findings hidden:
- 3(a) and 3(b) hold on each of them and on the literal witnesses;
- criterion 4's display equality with live Calc holds on each of them that is `accepted`.

The past findings are: `0 0`, blank-only sections, terminal `\;` `_;` `*;`, TAB in brackets, the five colour spellings, and `0;-0;0;;`.

**6. Plants.** Each goes red, then restored:
- status accepts `[COLOR65]0`;
- status refuses `[COLOR05]0`;
- status accepts `[COLOR05]0`;
- `verdict()` admits TAB inside brackets;
- X2, X3 and X4, plus bounds 1..65 and 1..99;
- divergence 1: status says `accepted` while the display shows `#FMT` for a SUPPORT code whose Calc text is not `#FMT`;
- divergence 2: status says `refused` while the cell shows text other than `#FMT`;
- a sweep that infers refusal from the display text instead of reading `format_status`. This must go red on the literal witnesses;
- the empty-fourth-separator port regression the builder found.

Criteria 1, 2, 4, 7 and 8 stand. Criterion 7's critic rerun covers 3(a) and 3(b).


## CLARIFICATION (referee, 2026-12-02 07:35 CST): criterion 6

The plant "status refuses `[COLOR05]0`" is REMOVED: refusing that code is correct behaviour (section C). It was the referee's writing error. Two plants replace it:
- status accepts `[COLOR05]0`: red by 3(a), because `verdict` returns REFUSE;
- status refuses `[COLOR5]0`: red by 3(a), because `verdict` returns SUPPORT.

The old `status-refuses-COLOR05` run is kept as a negative control. It is not a plant.

## ADDITION (referee, 2026-12-02 08:09 CST): criterion 4b, TEXT() with a text argument

This finding is NOT a failed review, because no criterion covered it. From the next review on, a TEXT()-on-text difference on a SUPPORT code is a SUPPORT display failure.

**4b. TEXT() with a text argument.**
- **What is evaluated.** For every SUPPORT code in the TSV, and every code in the criterion-4 samples, evaluate these in live Calc, in the code's own fresh document:
  - `=TEXT("each";code)`, `=TEXT("";code)` and `=TEXT("12";code)`;
  - the same three texts placed in cells, then referenced as `=TEXT(A1;code)`.
- **Where the answers go.** Calc's answers are recorded in the TSV under a `text-arg` value tag. They are not inferred from the cell answers.
- **What must hold.** eigen-sheet's `TEXT()` equals them byte for byte, and the run prints `text-arg examined=N differ=0`.
- **Refused codes.** Criterion 3(b) also covers the three texts: a refused code shows `#FMT`.
- **The critic's rerun.** The criterion-7 rerun includes 4b on the critic's own seed.

**Plant for criterion 6.** Revert `TEXT()` to coerce its argument to a number first for SUPPORT codes. 4b must go red, then come back when restored.

**README.** Replace the measurement sentence with:

> This was measured on the TSV population plus N codes sampled with seed S against LibreOffice 24.2.7.2, en-US: in a formatted cell, with 1234.5, -1234.5, 0, 45000.75 and the text `each`; and in `TEXT()`, with those numbers and the text arguments `each`, the empty text and `12`, both as a literal and from a cell. Other text arguments to `TEXT()` are not claimed.

**If Calc differs.** If Calc's TEXT() on text differs from its cell display for some code, the TSV records what Calc shows and the formatter follows it.
