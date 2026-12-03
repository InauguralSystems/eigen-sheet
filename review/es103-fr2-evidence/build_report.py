import json, pathlib, re, shutil, subprocess
root = pathlib.Path('/home/jon/src/wt/es103')
tmp = pathlib.Path('/tmp/es103-fr2')
records = [json.loads(s) for s in (tmp/'runs.jsonl').read_text().splitlines()]
runs = {r['name']:r for r in records}
required = ['support-alphabet-restored','support-candidate','critic-replay','classes','sections','status','smoke','behaviour','one-sided','critic-sweep','diff','calc','old-rows','plants','fresh-candidate','fresh-alphabet','baseline-failures','claims']
assert all(runs[n]['rc'] == 0 for n in required)
issues = [p.stem for p in sorted((root/'tests').glob('issue_*.py'))]
assert {n for n in issues if runs[n]['rc']} == {'issue_100_pdf_export','issue_72_readme_standalone','issue_74_aggregate_args','issue_89_scientific_notation'}
def log(name):
    return pathlib.Path(runs[name]['log']).read_text()
def tail(name,n=1):
    return '\n'.join(log(name).splitlines()[-n:])
def block(s):
    return '\n```text\n'+'\n'.join(line.rstrip() for line in s.splitlines())+'\n```\n'
evidence = root/'review/es103-fr2-evidence'
evidence.mkdir(exist_ok=True)
for path in tmp.iterdir():
    if path.is_file() and path.suffix in ('.log','.jsonl','.py') and path.name != 'broad_before.py':
        shutil.copyfile(path,evidence/path.name)
for path in tmp.glob('plants-*'):
    if path.is_dir():
        dest = evidence/path.name
        dest.mkdir(exist_ok=True)
        for child in path.glob('*.log'):
            shutil.copyfile(child,dest/child.name)
shutil.copyfile(tmp/'source-identity.json',evidence/'source-identity.json')
sha = subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
commits = subprocess.check_output(['git','-C',str(root),'log','--oneline','e41868f..HEAD'],text=True).strip()
parts = [f'# Formatter repair 1 after c25507ec\n\nCode head at report creation: `{sha}`. Runtime `/home/jon/src/wt/es-pc3/src/eigenscript` was not rebuilt. Commands ran serially under timeouts with `TMPDIR=/tmp/es103-fr2`; Calc used fresh headless profiles and one document per code. No push. The critic report and all 11 evidence files were committed unchanged first, in `de7d454`. The ruling, amendment and clarification are the bar.\n']
parts += ['1. **Criterion 1 — PASS.** Full bar SUPPORT/REFUSE, cross and live differential:',block(log('diff'))]
parts += ['2. **Criterion 2 — PASS.** Calc remeasurement and byte-identical in-order subsequences (including all 4,419 rows at the rejected head):',block(tail('calc',3)),block(log('old-rows'))]
parts += ['3. **Criterion 3(a)/(b) — PASS.** Builder seed 10320261202, 20,000 codes; critic sweep seed 4242424, 25,000 codes. Both include every asserted source/adversarial atom and all 44 independently spelled held-out findings. Status and both cell/TEXT refusal output are checked on all five values:',block(tail('one-sided',4)),block(tail('critic-sweep',4)), 'Reading: `_fc_format` remains the only caller of `_fc_parse`; it returns status and display together. Numeric, text, Boolean, TEXT and `format_status` paths share this entry. Rendering does not rescan. The dollar-origin check occurs inside that parse, including section four.\n']
parts += ['4. **Criterion 4 — PASS on both generators.** Each final sample contains 750 distinct SUPPORT codes with zero TSV overlap, each measured in its own fresh Calc document on the five ruling values:',block(log('fresh-candidate')),block(log('fresh-alphabet')), 'The candidate population is the existing seven body productions with numeric/literal affixes, dates, colours and up to four sections. The second population is all finite concatenations of the sweep\'s full 691-atom alphabet, filtered only by SUPPORT and TSV membership. Half its proposals use all atoms uniformly; half use single-character atoms uniformly to counter the many indexed-colour atoms. Geometric length has no fixed cap. Every finite atom sequence therefore has positive probability in the full arm; quote/escape/semicolon/dollar/comma/exponent combinations have no syntactic exclusion. Each alphabet run asserts that all 691 atoms were drawn.\n\nThis answers systematic unsampling, not exhaustive coverage: a finite sample cannot measure every shape/combination of an infinite population. The first broad run actually went red (`750 codes, 3,750 cells, differ=40`): eight escaped NBSP/U+200B codes were refused because the EigenScript lexer consumed one byte after a backslash. All eight remain SUPPORT, have 40 new Calc TSV rows, and are fixed using `zforscan.cxx:828-832,933-936`. Their direct live replay is `codes=8 cells=40 differ=0`.\n']
parts += ['5. **Criterion 5 — PASS.** With held-out TSV membership hidden, both generators force all 24 accepted past findings into their 750-code samples; both display comparisons are zero. The 44 findings/literal witnesses are included independently in both one-sided sweeps:',block(tail('support-candidate',3)),block(tail('support-alphabet-restored',3))]
parts += ['6. **Criterion 6 — PASS.** Sixteen actual mutants went red and passed after restoration. COLOR05 refusal is the clarification\'s green negative control, excluded from the plant count. The new dollar/comma plants remove the real refusal guard, preserving the original wrong formatter output; the additional UTF-8 plant restores one-byte consumption. Full red/restored output:',block(log('plants'))]
parts += ['7. **Criterion 7 — exact critic replay PASS.** The preserved sample from seeds 777001/777002 is checked byte-for-byte by its original SHA-256 `0a20bbc9d18768869fd3e18ddbc6a18db0f75971ab8a24e7a7082ce3361e9ed6`. All 782 codes run through 3(a)/(b). The 749 still marked SUPPORT are remeasured against live Calc; 33 are now refused (32 dollar-family spellings and `?,,E+0`):',block(tail('critic-replay',5)), 'The independent repair review found no defect in the new guards, sampler or UTF-8 advance. It performed static/lightweight Python probes only; a new full blind acceptance review on this head is pending.\n']
parts += ['8. **Criterion 8 — PASS.** README and the actual existing change note state both seeds and sizes, retain the amendment\'s explicit-status wording, and link the known differences. The source note names the refusal and escape rules. The audit also verifies that all old metadata/body answers and critic files are unchanged:',block(log('claims'))]
parts += ['## Commits\n\n`git -C /home/jon/src/wt/es103 log --oneline e41868f..HEAD` before this evidence/report commit:',block(commits)]
parts += ['## Known differences\n\n[The list](../docs/format-known-differences.md) links to all 422 recorded codes: the unchanged 390 plus all 32 critic dollar spellings, including six intentional over-refusal controls. The rule refuses any section with an unquoted/unescaped `$` and no placeholder, including fourth sections. Examples: `$`, `-$`, `[COLOR9]#;$`, and `"each"$`. Quoted/escaped dollars and numeric `$` affixes remain eligible. Calc\'s quote-position-sensitive automatic-format detection is at `zforscan.cxx:1024-1046,1631-1635`; this repair deliberately refuses that path.\n\nScaling-comma/exponent codes such as `0,E+0`, `#,,E+0`, and `?,,E+0` are refusal controls because Calc also rejects them. The rejection follows the divisor counter at `zforscan.cxx:2137-2147` and the digit check at `1964-1969`, which still applies after E. Grouping and quoted/escaped comma affixes remain distinct. The indexed-colour and three fifth-section differences remain listed with their measured text and Done-when.\n']
parts += ['## Gate times and retries\n\nFinal main checks and every `issue_*.py` ran once; times are wall seconds from the command wrapper. The original e41868f baseline remains in [103-formatter-baseline.md](103-formatter-baseline.md). Raw commands, outputs and all calibration attempts are in [the evidence directory](es103-fr2-evidence/).\n\nGate | rc | seconds\n--- | --- | ---\n']
names = required + [p.stem for p in sorted((root/'tests').glob('issue_*.py'))]
timing_rows = []
for name in names:
    r = runs[name]
    timing_rows.append(f"{name} | {r['rc']} | {r['seconds']:.3f}")
parts[-1] += '\n'.join(timing_rows)+'\n'
parts += ['\nRetries/corrections: the first full-alphabet sample had 40 real differences, repaired with measured rows. Its fresh and hidden-TSV reruns are zero. The first expanded classes check reported 20 missing selected-body observations; `--extend-bodies` measured 17 additional body/value cells from Calc, then classes passed. One grouping expectation and one unsupported interior-comma fixture were corrected; the replacement controls were measured in a three-code live Calc probe (`15 cells, differ=0`). No timeout, runtime rebuild or text normalization occurred. The planted-fault red runs are intentional and each has its own restored green.\n']
parts += ['## CAVEATS\n\nThe four existing environment failures reproduce at c25507ec with the prescribed runtime: `issue_100_pdf_export.py` lacks qpdf; `issue_72_readme_standalone.py`, `issue_74_aggregate_args.py` and `issue_89_scientific_notation.py` require inflate/zlib support absent from that runtime. They were run and failed, not skipped or counted green. Every other issue regression passed. No hosted CI was run on these unpushed commits. Sampling is finite, en-US only; other locales and fill widths are outside the claim. `TEXT("each","0")` is unchanged and remains with the referee.\n\n## OUT\n\nThe requested local repair checks and exact critic replay are zero; all 16 plants are red/restored. The source and sampler changes are committed locally. Nothing was pushed.\n']
report = root/'review/REPORT-103-formatter-repair-1.md'
report.write_text('\n'.join(parts))
print('wrote ' + str(report))
