"""Verify retained evidence for Appendix B and Table 12. Python 3.10+ standard library."""
import csv, hashlib, json, re
from pathlib import Path
from collections import defaultdict
root = Path(__file__).resolve().parents[1]


def check(ok, msg):
    if not ok:
        raise SystemExit('Mismatch: ' + str(msg))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

c = root / 'formal/causal'
manifest = json.loads((c / 'VALIDATION_MANIFEST.json').read_text())
for path, sha in manifest['files'].items():
    check(digest(c / path) == sha, path)
check(digest(c / 'formal/ContestFL_Causal.tla').startswith('8eb266b7'), 'model')
counts = {'Coverage': 7463, 'ContractBudget': 3854, 'AllAdmitted': 53708, 'NoCoverage': 116220}
negative = {'BrokenRebinding': 'PublishedParentClosure', 'ExpectedFailure': 'PolicySafety', 'NoReopen': 'PolicySafety', 'UncheckedRoots': 'NoStaleFinalization', 'Witness_Activation': 'NeverSawActivation', 'Witness_Moot': 'NeverSawMoot'}
for k in [*counts, *negative]:
    name = 'MC_Causal_' + k
    check((c / 'formal' / (name + '.cfg')).exists(), name)
    log = (c / 'results/tlc_causal' / (name + '.log')).read_text()
    if k in counts:
        check(f'{counts[k]} distinct states found, 0 states left on queue' in log and 'No error has been found' in log, k)
    else:
        check('Error: Invariant ' + negative[k] + ' is violated' in log, k)
print('TLC logs verified', counts, 'and six expected counterexamples or witnesses')

groups = defaultdict(list)
for path in sorted((root / 'results/reference/sustained_2026_11').glob('*/lead_*/*raw.csv')):
    with path.open() as stream:
        for r in csv.DictReader(stream):
            groups[tuple((int(r[x]) for x in ('flood_count', 'quota_per_identity', 'lead_blocks')))].append(r)
check(set(groups) == {(load, cap, offset) for load in (0, 360, 720) for cap in (0, 1) for offset in (1, 3)}, 'trial grid')
for (load, cap, offset), rows in sorted(groups.items()):
    check(len(rows) == 8, 'sample size')
    ok = sum((r['honest_success'] == 'True' and r['honest_before_deadline'] == 'True' for r in rows))
    sat = sum((r['sustained_saturation_observed'] == 'True' for r in rows))
    check(ok == (0 if load == 720 and (not cap) else 8), 'admission')
    check(sat == (8 if load and (not cap) else 0), 'saturation')
    print(f'load={load} quota={cap} offset={offset} admission={ok}/8 saturated={sat}/8')
    if ok == 0:
        t = sorted((float(r['honest_inclusion_latency_ms']) for r in rows))
        p95 = (0.35 * t[6] + 0.65 * t[7]) / 1000
        check(round(p95, 2) == {1: 3.03, 3: 5.0}[offset], 'p95')
        print(f'  reverted receipt p95={p95:.2f} s')

with next((root / 'results/reference/sustained_2026_11').glob('*/forced_outage/*raw.csv')).open() as stream:
    rows = list(csv.DictReader(stream))
    check(len(rows) == 4 and all((r['resolver_timeout_abort'] == 'True' for r in rows)), 'timeout')
print('Verified 96 admission trials and four separate timeout cases')
