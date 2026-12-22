"""Recompute the December tables offline using Python's standard library."""
import csv
import io
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / 'results/reference/recovery_2026_12'


def require(condition, context):
    if not condition:
        raise ValueError(f'Inconsistent reference data: {context}')


def rows(z, name):
    with z.open(name) as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8', newline=''))


def groups(records, *keys):
    result = defaultdict(list)
    for r in records:
        result[tuple(r[k] for k in keys)].append(r)
    return result


def receipts(z, path, records, *keys):
    totals = defaultdict(int)
    counts = defaultdict(int)
    hashes = set()
    for r in rows(z, path):
        require(r['status'] == '1' and r['tx_hash'] not in hashes, path)
        hashes.add(r['tx_hash'])
        key = tuple(r[k] for k in keys)
        totals[key] += int(r['gas_used'])
        counts[key] += 1
    for r in records:
        key = tuple(r[k] for k in keys)
        require(totals.pop(key) == int(r['gas_total']) and
                counts.pop(key) == int(r['tx_count']), (path, key))
    require(not totals, path)
    return len(hashes)


def verify():
    table = []
    tx_count = 0
    for suite in ('paired', 'cascade', 'wan', 'stress', 'scale'):
        network = suite in ('wan', 'stress', 'scale')
        total = 0
        with ZipFile(ROOT / (suite + '.zip')) as z:
            require(z.testzip() is None, suite)
            for path in sorted(z.namelist()):
                if network and path.startswith('raw/rounds_'):
                    tx = path.replace('rounds_', 'transactions_')
                    keys = ('round_id',)
                    fields = ('clients', 'scenario')
                    metric = 'total_ms'
                elif path.endswith('_raw.csv'):
                    tx = path.replace('cascade_compare', 'cascade').replace('_raw.', '_transactions.')
                    keys = ('seed', 'design')
                    fields = ('client_count', 'workload')
                    metric = 'wall_ms'
                else:
                    continue
                data = list(rows(z, path))
                total += len(data)
                if not path.startswith('eager/'):
                    tx_count += receipts(z, tx, data, *keys)
                for r in data:
                    valid = (r['invariant_ok'] == 'True' and
                             r['actual_terminal'] == r['expected_terminal'] == 'FINALIZED'
                             if network else r['correct_checkpoint_finalized'] == 'True')
                    require(valid and not r['error'], path)
                for (n, case), block in groups(data, *fields).items():
                    arms = groups(block, 'campaign_tag' if network else 'design')
                    expected = 10 if network else 15
                    if not network:
                        names = ({'contestfl', 'independent_level_cascade'} if suite == 'cascade'
                                 else {'contestfl', 'eager_full'} if path.startswith('eager/')
                                 else {'contestfl', 'cached_restart', 'abort_restart'})
                        require(set(arms) == {(x,) for x in names}, path)
                        pairs = groups(block, 'seed')
                        require(len(pairs) == expected, path)
                        for pair in pairs.values():
                            require(len(pair) == len(names) and {r['design'] for r in pair} == names
                                    and len(groups(pair, 'repetition')) == 1, path)
                            if 'faults_' in path:
                                require(len(groups(pair, 'published_checkpoints')) == 1 and
                                        all('faults_' + r['verified_fault_count'] + '/' in path
                                            for r in pair), path)
                    for (arm,), runs in sorted(arms.items()):
                        require(sorted(int(r['repetition']) for r in runs) == list(range(expected)), path)
                        gas = median(int(r['gas_total']) for r in runs)
                        wall = median(float(r[metric]) for r in runs)
                        cpu = '' if network else round(mean(float(r['verification_cpu_ms']) for r in runs), 4)
                        table.append([suite, n, case, arm, expected, gas, round(wall, 4), cpu, ''])
            if suite == 'cascade':
                probe = json.loads(z.read('liveness/liveness_probe.json'))
                cases = probe['liveness_cases']
                require(len(cases) == 5 and all(c['status'] == 'PASS' for c in cases.values()), suite)
        require(total == dict(paired=315, cascade=120, wan=200, stress=40, scale=20)[suite], suite)
    with ZipFile(ROOT / 'flower.zip') as z:
        rates = defaultdict(list)
        pairs = list(rows(z, 'MULTIROUND_PAIRED.csv'))
        require(len(pairs) == len(groups(pairs, 'seed')) == 5, 'Flower seeds')
        for pair in pairs:
            trajectories = []
            for policy in ('contestfl', 'eager_full'):
                path = f"trajectories/s{pair['seed']}_{policy}/rounds.csv"
                data = list(rows(z, path))
                require([int(r['round']) for r in data] == list(range(1, 21)), path)
                require(all(r['policy'] == policy and r['trajectory_seed'] == pair['seed']
                            and not r['error'] and r['correct_checkpoint_finalized'] == 'True'
                            for r in data), path)
                require(all(a['next_model_digest'] == b['input_model_digest']
                            for a, b in zip(data, data[1:])), path)
                require(all(r['flower_clients'] == '2' and r['workload'] ==
                            ('bad_aggregate' if int(r['round']) in (6, 13, 19) else 'clean')
                            for r in data), path)
                trajectories.append([(r['round_seed'], r['input_model_digest'],
                                      r['next_model_digest'], r['finalized_checkpoint']) for r in data])
                speed = 72000000 / sum(float(r['full_round_wall_ms']) for r in data)
                require(math.isclose(speed, float(pair[policy.replace('_full', '') + '_rounds_per_hour'])), path)
                rates[policy].append(speed)
            require(trajectories[0] == trajectories[1], pair['seed'])
        for arm, values in rates.items():
            table.append(['flower', 2, 'aggregate_faults_6_13_19', arm, 5, '', '', '', round(mean(values), 4)])
    require(tx_count == 160650, tx_count)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['suite', 'clients', 'scenario', 'arm_or_profile', 'n', 'median_gas',
                     'median_wall_ms', 'mean_verification_cpu_ms', 'mean_rounds_per_hour'])
    writer.writerows(table)
    return output.getvalue()


if __name__ == '__main__':
    summary = verify()
    if sys.argv[1:] == ['--print']:
        sys.stdout.write(summary)
    else:
        require(not sys.argv[1:], 'usage: verify_recovery_results.py [--print]')
        require(summary == (ROOT / 'summary.csv').read_text(encoding='utf-8'), 'summary.csv')
        print('December recovery checks passed: 695 protocol trials, 5 Flower pairs, 5 liveness cases.')
