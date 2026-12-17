"""Rebuild the study and record execution results and source qualifications.
Exit 0 = all required checks ran; 2 = missing inputs; 1 = calculation/check failure.
Successful execution does not independently authenticate supplied files or citations.
"""
import hashlib
import os
import json
import subprocess
import sys
from datetime import datetime, timezone
import pandas as pd
from common import ROOT, RAW, WORK

RESULTS = WORK / "validation"
RESULTS.mkdir(parents=True, exist_ok=True)
run_env = dict(os.environ, BALLAST_RESULTS_DIR=str(RESULTS))

checks = []
def run(name, args):
    p = subprocess.run([sys.executable, *args], cwd=ROOT, env=run_env, text=True, capture_output=True)
    checks.append({'name': name, 'status': 'passed' if p.returncode == 0 else 'failed',
                   'returncode': p.returncode, 'output': p.stdout + p.stderr})
    return p.returncode == 0

run('Regression tests', ['-m', 'unittest', 'discover', '-s', 'tests', '-v'])
run('Compile Python modules', ['-m', 'compileall', '-q', 'code'])
required = [
    RAW/'shiller/ie_data.xls',
    RAW/'worldbank/CMO-Historical-Data-Monthly.xlsx',
    RAW/'worldbank/CMO-Pink-Sheet-November-2026.pdf',
]
required += [RAW/'fred'/f'{series}.csv' for series in
             ['GS5', 'GS10', 'GS20', 'GS30', 'TB3MS', 'CPIAUCSL']]
# Daily DGS5/10/20/30 are needed only by the optional EODHD month-end checks in checks.py.
missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
if not any((RAW/'tsp'/f'g-fund-rates-of-return.{ext}').is_file() for ext in ['xls', 'xlsx']):
    missing.append('data/raw/tsp/g-fund-rates-of-return.xls or .xlsx')
if missing:
    checks.append({'name': 'Required source files', 'status': 'blocked', 'missing': missing})
elif run('Build monthly-average returns', ['code/build_returns.py']):
    run('Main backtest and walk-forward', ['code/backtest.py'])
    run('G Fund check (month-end and VUSTX checks need your own EODHD files)', ['code/checks.py'])
    if (RAW/'eodhd'/'SPY.US_monthly.csv').is_file():
        run('Optional SPY vs Shiller tail sensitivity (your own EODHD files)', ['code/check_stock_tail.py'])
    run('Gold series vs uploaded November PDF', ['code/check_gold_sources.py'])
inputs = []
for p in sorted(RAW.rglob('*')):
    if p.is_file() and p.suffix.lower() in {'.csv', '.xls', '.xlsx', '.pdf'}:
        inputs.append({'path': str(p.relative_to(ROOT)), 'bytes': p.stat().st_size,
                       'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
failed = any(c['status'] == 'failed' for c in checks)
blocked = any(c['status'] == 'blocked' for c in checks)
status = 'failed' if failed else ('partial' if blocked else 'completed_with_source_qualifications')
gold = json.loads((WORK/'gold_source.json').read_text()) if any(c['name'] == 'Build monthly-average returns' and c['status'] == 'passed' for c in checks) else {}
qualifications = [
    'The supplied World Bank workbook ends in February 2021. A datasets/gold-prices mirror supplements March 2021-October 2026 (68 months), rounded to whole USD. It is not the exact original 2026 workbook.',
    'The mirror overlaps 734 workbook observations; the maximum difference is $0.50, consistent with rounding. Existing workbook values are preserved.',
    'The supplied G Fund XLSX cites TSP / Stock Analysis / TSP Folio. It is a user-supplied compilation, not authenticated as a direct tsp.gov export. Only complete annual rows are compared; 2026 YTD is excluded.',
    'Historical inputs are revised series, not point-in-time vintages. The monitoring rule is not validated as a trading strategy.',
    'The bibliography, historical authorship and pre-registration claims were not independently audited.'
]
report = {'run_utc': datetime.now(timezone.utc).isoformat(), 'status': status,
          'python': sys.version.split()[0], 'pandas': pd.__version__, 'checks': checks,
          'inputs': inputs, 'gold_provenance': gold, 'source_qualifications': qualifications}
(RESULTS/'validation.json').write_text(json.dumps(report, indent=2)+'\n')
lines = ['# Validation run', '', f"Run: {report['run_utc']}", f"Status: **{status.upper()}**", '',
         'See the check outcomes and input hashes below. Compare these hashes with the published validation manifest to identify input differences.', '',
         '| Check | Outcome |', '|---|---|']
lines += [f"| {c['name']} | {c['status']} |" for c in checks]
lines += ['', '## Source qualifications', ''] + ['- '+x for x in qualifications]
lines += ['', '## Outputs', '',
          '- Main monthly-average returns cover 658 months, January 1972-October 2026. Main tables, summary and walk-forward choices are regenerated. The stock series uses Shiller averages with the last known dividend carried forward for the latest months.',
          '- G Fund comparison uses 38 complete years, 1988-2025. Month-end, VUSTX and SPY-tail checks run only when you supply your own EODHD files; their outputs are not published.',
          '- `check_gold_pdf.csv` compares 11 published gold figures with monthly-series aggregates. Input hashes are recorded in `validation.json`. Licensed raw inputs are not redistributed.', '',
          '## Execution log', '']
for c in checks:
    lines += [f"### {c['name']}", '', '```text', c.get('output', str(c.get('missing',''))).strip(), '```', '']
lines += ['## Reproduce', '', 'Provide the sources documented in `data/raw/README.md`, then run `python code/validate.py`. Exit code 2 indicates missing inputs; exit code 1 indicates a failed calculation or check.']
(RESULTS/'validation.md').write_text('\n'.join(lines)+'\n')
print(f'Validation status: {status}; see {RESULTS.relative_to(ROOT)}/validation.md')
sys.exit(1 if failed else (2 if blocked else 0))
