# Independent critic — eigen-sheet #103 criterion 4b

PASS on the final artifact. No remaining blocking gap found. The independent own-seed reruns completed with zero status violations, refused-display violations, or live Calc display differences.

Artifact: `/tmp/es103-4b/critic-tree-final`, archived from commit `19ad7c8db68397dc78aefc45cbb9c1380ed3487e`.

- `sheet.eigs` sha256: `7ff313810f49312a4096be4cffb13c1fcd33a1124a81002f0aea22a941aab815`
- `tests/format_code_calc.tsv` sha256: `fbd297d31530289593b04420320b57c070ef2340e16544238ecfea0b5291b371`
- Both remained unchanged after the reruns. The formatter is byte-identical to the original static-review snapshot.

## Largest static gap, resolved before the final artifact

The original `tsv_codes()` ignored formula-tag rows. With seed 2718281828/count 500/hide=True/candidate, five sampled codes overlapped the pinned 4b sample files: `\u200b "x%"`, `\u200b"each"`, ` [RED] "each"`, ` "E"`, and `   "delta"`. Expected: future fresh samples exclude all measured TSV codes, apart from explicitly hidden recall witnesses. Actual in the initial snapshot: these five codes were already 4b measurements yet could count as fresh. Static reproducer: intersect `sample_codes(seed=2718281828,count=500,hide=True,generator="candidate")` with the codes from `tests/format_code_text_samples.json`.

The final artifact resolves this: `tsv_codes()` includes formula observations by default, and only the two original seed/count/generator tuples replay pre-4b exclusions to preserve their already-requested samples. My independent selection also asserted all 500 fresh codes were absent from the entire final TSV: overlap=0. The accepted recall witnesses were counted separately. This was a measurement concern, with no formatter display failure found.

## Obligation map

- **Direct TEXT answers:** `tests/format_code_calc.py` defines six `text-arg` and eight `number-arg` values; `calc_answers()` creates literal/reference TEXT formulas, reads Calc's displayed string, exports as-shown CSV, and requires the two byte strings to agree. It uses a fresh profile and a fresh document per code.
- **Every recorded SUPPORT/sample code:** `tests/format_code_text_args.py:population()` crosses all base-population SUPPORT codes and both pinned 750-code samples with those formula values. `recorded()` asserts exact TSV population identity. The final static census passed: 2,007 codes; 12,042 text-argument rows; 16,056 numeric-argument rows; 28,098 formula rows total.
- **Byte equality and count:** `format_code_text_args.py:compare()` invokes real eigen-sheet TEXT literal/reference paths, compares UTF-8 bytes to the direct Calc observations, and prints `text-arg examined=N differ=K`.
- **Shared formatter parse:** the `sheet.eigs` TEXT dispatcher passes the original value and evaluator state through `_apply_text_format()` to `_fc_format()`. `_fc_format()` parses before coercion; nonnumeric text uses `_fc_render_text()`, numeric strings use `_to_num()`. `format_status()`, formatted cells and TEXT all call this same entry point.
- **Refusal coverage:** `format_code_one_sided.py:check()` exercises each/empty/12 as formatted text cells and as literal/reference TEXT inputs, in addition to the original five values. `diff_vs_format.py:eigen_program()` uses `=""`/`="12"` formulas to preserve the source cells' text type. Status and exact refused `#FMT` output are checked against the independent Python verdict.
- **4b plant:** `format_code_plants.py` constructs `TEXT-coerces-text-first` by deleting the nonnumeric-string TEXT branch in a scratch formatter, then runs the actual recorded 4b comparison, requiring red and restored green. This critic did not independently repeat the full plant calibration.
- **Claim and CI:** README names each/empty/12 and both literal/reference positions, excludes other text arguments, and states both pinned seeds/sizes. `.github/workflows/test.yml` invokes the recorded 4b gate.

## Independent runtime evidence

Runtime: `/home/jon/src/wt/es-pc3/src/eigenscript`, unchanged and never rebuilt. Environment: `TMPDIR=/tmp/es103-4b`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`. Runs were serial, headless, and wrapped in `timeout`; no concurrent heavy job was launched by this critic.

Own seed: **2718281828**.

Criterion 3 command, working directory the final artifact:

```
timeout 3600 env EIGENSCRIPT=/home/jon/src/wt/es-pc3/src/eigenscript TMPDIR=/tmp/es103-4b PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 python3 -u tests/format_code_one_sided.py --seed 2718281828 --count 20000 --hide-tsv
```

Exit 0, literal output:

```
format_code_one_sided: seed=2718281828 codes=20000 sha256=9f55cb9c24b444096964608729671d5f83516a211ce0b060baabe1f9c96315d7 held-out=44
format_code_one_sided: cells=380000 checked=380000
format_code_one_sided: seconds=580.405
examined=20000 status-violations=0 refused-display-violations=0
```

Criteria 4/4b command, working directory the final artifact:

```
timeout 1800 env EIGENSCRIPT=/home/jon/src/wt/es-pc3/src/eigenscript TMPDIR=/tmp/es103-4b PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 python3 -u /tmp/es103-4b/critic-run-support.py
```

The driver filters all existing TSV codes independently, selects **500 fresh SUPPORT codes**, and adds **24 accepted held-out witnesses**. Each code receives its own Calc document. Exit 0, literal output:

```
support-generator=candidate seed=2718281828 proposals=1578 drawn-atoms=0 forced-held-out=24
critic SUPPORT seed=2718281828 fresh-codes=500 held-out-codes=24 total-codes=524 sha256=ae26725e4ad169d1f456c5b60069a244837dc5a6eed14e38a0776caa85d220e1
format_code_calc: documents=100/524
format_code_calc: documents=200/524
format_code_calc: documents=300/524
format_code_calc: documents=400/524
format_code_calc: documents=500/524
format_code_support_sample: codes=524 cells=2620 differ=0
text-arg examined=3144 differ=0
number-arg examined=4192 differ=0
critic support examined=524 fresh=500 held-out=24 differ=0 seconds=222.867
```

Direct Calc evidence is retained in `/tmp/es103-4b/critic-calc.tsv` and `/tmp/es103-4b/critic-calc-raw.jsonl`. Both contain 9,956 matching observations: 2,620 formatted-cell, 3,144 `text-arg` and 4,192 `number-arg` rows. The formula values in the TSV preserve the literal/reference tags and are live Calc answers, not inferred from formatted cells. Raw stdout logs: `/tmp/es103-4b/critic-one-sided.log`, `/tmp/es103-4b/critic-support.log`. Selected code list: `/tmp/es103-4b/critic-final-support-codes.json`.

The one-sided rerun includes all 44 held-out spellings without consulting TSV answers. All 24 accepted held-out witnesses were also measured against live Calc, including the literal `#FMT` witnesses. Refused witnesses retain exact `#FMT` output. No extra full run was performed.
