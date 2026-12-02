import json,re,shutil,subprocess,sys
from pathlib import Path
root=Path('/home/jon/src/wt/es103'); tmp=Path('/tmp/es103-fr3')
assert 'calc-check' in json.loads((tmp/'acceptance-state.json').read_text())
assert 'new-failures=0' in (tmp/'issues.log').read_text()
out=root/'review/es103-fr3-evidence';out.mkdir(exist_ok=True)
for p in tmp.iterdir():
    if p.is_file() and p.suffix in ('.py','.log','.json','.jsonl','.tsv'):
        shutil.copyfile(p,out/p.name)
for p in tmp.glob('plants-*'):
    if p.is_dir():
        for log in p.glob('*.log'):
            shutil.copyfile(log,out/(p.name+'-'+log.name))
def summary(name,patterns):
    lines=(tmp/(name+'.log')).read_text().splitlines()
    return '\n'.join(l for l in lines if any(re.search(p,l) for p in patterns))
def block(text):return '\n```text\n'+text.strip()+'\n```\n\n'
def git(*a):return subprocess.check_output(['git','-C',str(root),*a]).decode().strip()
body='# Formatter repair 2 after blind rejection of ba065b2\n\n'
body+='Code head before this report/evidence commit: `'+git('rev-parse','HEAD')+'`. '
body+='Builder verification only; independent blind review remains pending. Runtime `/home/jon/src/wt/es-pc3/src/eigenscript` was not rebuilt. Commands ran serially under timeouts, with every new LibreOffice profile and temporary driver under `/tmp/es103-fr3/`. No push. The critic report and 46 evidence files were committed unchanged first in `1d21583`.\n\n'
body+='1. **Criterion 1 — local PASS.** Full TSV, cross and live comparison, including 4b:\n'
body+=block(summary('diff',[r'^bar-only',r'^text-arg',r'^number-arg',r'^cross ',r'^live ',r'^examined=',r'^differ=']))
body+='2. **Criterion 2 — PASS.** Live Calc remeasurement and old-row byte identity:\n'
body+=block(summary('calc-check',[r'^format_code_calc: twins',r'^format_code_calc: metadata',r'^format_code_calc: rows']))
body+=block((tmp/'immutability.log').read_text())
body+='3. **Criterion 3(a)/(b) — PASS.** Builder and critic sweep seeds, 20,000 codes each:\n'
for name in ('one-sided','critic-one-sided'):
    body+=block(summary(name,[r'^format_code_one_sided: seed',r'^format_code_one_sided: cells',r'^examined=']))
body+='`_fc_format` remains the single parser entry; status, numeric/text/Boolean cells, TEXT literals/references and display/export callers share it. Renderers receive parsed sections. The new split precedes token scanning; no alternate acceptor was added.\n\n'
body+='4. **Criteria 4 and 4b — PASS on all three generators.** Each has 750 distinct SUPPORT codes outside every TSV code, each recorded in its own fresh Calc document.\n'
for name in ('support-candidate','support-alphabet','support-structural-final'):
    body+=block(summary(name,[r'^support-generator',r'^structural pairs',r'^format_code_support_sample: seed',r'^format_code_support_sample: codes',r'^text-arg',r'^number-arg',r'^examined=']))
body+='Per-family code counts for each 750-code sample (selected / proposals):\n\n'
families=['dollar-no-placeholder','comma-before-E','escaped-NBSP','escaped-quote-then-semicolon']
body+='Generator | Bare dollar, no placeholder | Scaling comma before E | Escaped NBSP | Escaped quote then semicolon\n--- | --- | --- | --- | ---\n'
for name,label in [('support-candidate','candidate'),('support-alphabet','alphabet'),('support-structural-final','structural')]:
    lines=(tmp/(name+'.log')).read_text().splitlines()
    data={prefix:json.loads(next(l.split('=',1)[1] for l in lines if l.startswith(prefix+'='))) for prefix in ('proposal-families','selected-families')}
    body+=label+' | '+' | '.join('%d / %d'%(data['selected-families'][f],data['proposal-families'][f]) for f in families)+'\n'
body+='\nCounts use the independent section port plus lexical token origins, excluding quoted/escaped dollars and grouping commas from the two refused families. The candidate generator still draws none of these four families; the structural generator supplies their proposal coverage. All 121 pairs and 1,331 triples appear in every structural proposal deck before filtering. Refused families correctly have zero selected codes on the restored tree. The joint comma plant below proves their re-admission is caught by sampling.\n\n'
body+='The structural sample deals eligible regression-family strata before its general draw, rather than relying on their frequency. It also crosses the atom sequences with fresh dollar-containing literal contexts and deals the newly found quoted automatic-dollar family. Its selected/proposed count is '
lines=(tmp/'support-structural-final.log').read_text().splitlines()
data={prefix:json.loads(next(l.split('=',1)[1] for l in lines if l.startswith(prefix+'='))) for prefix in ('proposal-families','selected-families')}
body+='%d / %d.\n\n'%(data['selected-families'].get('quoted-auto-dollar',0),data['proposal-families'].get('quoted-auto-dollar',0))
body+='5. **Criterion 5 — PASS.** TSV exclusions hidden for the past findings; all 24 accepted held-out findings forced into a separate 750-code structural sample. Both 20,000-code sweeps independently include the 44 held-out spellings/literal witnesses.\n'
body+=block(summary('heldout-structural',[r'^format_code_support_sample: seed',r'^format_code_support_sample: codes',r'^text-arg',r'^number-arg',r'^examined=']))
body+='6. **Criterion 6 — PASS.** All plants red, then restored. The COLOR05 refusal remains a green negative control. The two joint-parser faults use 200 freshly drawn structural SUPPORT codes each, rather than a fixed witness list.\n'
body+=block(summary('plants',[r'^NEGATIVE',r'^CONTROL',r'^PLANT',r'^RESTORED',r'^format_code_plants:']))
body+='7. **Criterion 7 — critic seed replay PASS; new blind review pending.** Exact preserved 600-code list from seed 73310977, all still SUPPORT, with 3(a)/(b), cells, and both formula groups. The separate critic-seed 20,000-code sweep is shown above.\n'
body+=block(summary('critic-exact',[r'^critic exact',r'^format_code_one_sided: cells',r'^examined=',r'^format_code_support_sample: codes',r'^text-arg',r'^number-arg']))
body+='A fresh 750-code draw from the current alphabet generator on the same critic seed also passes, with every TSV code excluded:\n'
body+=block(summary('critic-fresh',[r'^format_code_support_sample: seed',r'^format_code_support_sample: codes',r'^text-arg',r'^number-arg',r'^examined=']))
body+='8. **Criterion 8 — PASS locally.** README and change note state all three seeds and sizes, retain the amendment status/refusal sentence and the 4b scope, and link known differences. The source-change note explains the independent section split, EOF handling, fourth-body scanner states and refusal controls.\n'
body+=block((tmp/'claims.log').read_text())
body+='## Quote/backslash handling sites\n\n'
body+='[The full site audit](REPORT-103-quote-backslash-audit.md) gives each Python/EigenScript source line, the corresponding vendored source line, and whether the behavior was fixed or refused. It covers section quoting/parity; closed and unclosed quoted tokens; backslash characters/EOF/UTF-8; literal semicolons; raw-space origin; interior literals; brackets; dollar detection; fourth-body normalization/validation; terminal-semicolon reads; unsupported underscore/star controls; and the scientific built-in lookup. The implementations are independent.\n\n'
body+='## Known differences\n\n'
body+='[The measured list](../docs/format-known-differences.md) links 425 Calc-displayed spellings: the earlier 422, minus the now-matching `0-0` and quote-only code, plus five fourth-position quote spellings whose correct split overflows the ruling’s four-section grammar. There is no blanket escaped-quote refusal. All measured one-to-four-section quote-family codes match Calc. The four bracket-containing quote variants and the sampled fourth-body divisor failure are rejected by Calc too and are explicitly named refusal controls.\n\n'
body+='## Regressions\n'
for name,patterns in [('classes',[r'^Calc answers',r'^format_code_classes:']),('sections',[r'^format_code_bindings: arm',r'^format_code_sections: failed']),('status',[r'^format_code_status']),('smoke',[r'^PASS']),('behaviour',[r'^behaviour_table:']),('sweep',[r'^format_code_sweep:'])]:
    body+=block(summary(name,patterns))
body+=block((tmp/'issues.log').read_text())
body+='## Commits\n\n`git -C /home/jon/src/wt/es103 log --oneline e41868f..HEAD`, before this report/evidence commit:\n'
body+=block(git('log','--oneline','e41868f..HEAD'))
body+='## Gate times and retries\n\nFull commands, outputs and every attempt are in [the evidence](es103-fr3-evidence/) and its `timings.jsonl`. Final wall times:\n\nGate | rc | seconds\n--- | --- | ---\n'
times=[json.loads(l) for l in (tmp/'timings.jsonl').read_text().splitlines()]
latest={r['name']:r for r in times}
for name in ('classes','sections','status','bar-only','smoke','behaviour','support-candidate','support-alphabet','support-structural-final','critic-exact','critic-fresh','heldout-structural','plants','sweep','one-sided','critic-one-sided','diff','calc-check'):
    r=latest[name];body+='%s | %d | %.3f\n'%(name,r['rc'],r['seconds'])
body+='\nRetries: the first structural run found 45 differences in nine fourth-body grouping codes; the next fixed seed found 19 differences at `0;-0;0;#,,,#`. Both led to source-rule repairs and permanent Calc observations, not a quote-family blacklist. A 24-code sibling probe caught the raw-space versus escaped-space origin distinction. The audit of the separate automatic-dollar quote helper found 132 differences in 12 codes; all remain SUPPORT and are fixed by matching its optional integer prefix. Its expanded 65-code probe and 2,192-observation wide probe are zero. The structural draw was strengthened after a uniform cohort selected zero fresh escaped-quote/semicolon codes. All three acceptance samples and the long gates were restarted on the final scanner and sampler code. The census/handoff helpers were corrected to use the source section-boundary rule. Diagnostic recording/order failures were repaired while preserving all old row bytes. Intentional plant reds are separate from acceptance results.\n\n'
body+='## Durable lessons\n\nThe quote/backslash audit records the repository fact that section splitting, token scanning and automatic-dollar detection use three distinct quote rules. Regression enforcement lives in `format_code_support_sample.py` and `format_code_plants.py`: proposals alone do not guarantee a rare family reaches a finite selected sample, so eligible family strata are dealt before the general draw. Both recognizers are jointly mutated to prove that their agreement cannot hide wrong Calc text. The split and comma plants each went red in the live sampler and green when restored. Project state remains in this report; no external memory or skill file was edited.\n\n'
body+='## CAVEATS\n\nThe prescribed runtime still lacks inflate/zlib for three existing issue scripts; qpdf is absent for `issue_100_pdf_export.py`. All four failures were rerun at both this tree and ba065b2, and are not counted as passes. The remaining issue regressions passed. No hosted CI or new independent blind verdict exists for these unpushed commits. Sampling is finite, en-US only, with other locales/fill widths and other TEXT text arguments outside the claim.\n\n'
body+='## OUT\n\nThe requested local repairs, exact critic replay, samples, sweeps, Calc remeasurement and red/restored plants are recorded. Commits remain local on `runtime-next`; nothing was pushed.\n'
(root/'review/REPORT-103-formatter-repair-2.md').write_text(body)
print('REPORT-WRITTEN',len(body.splitlines()))
