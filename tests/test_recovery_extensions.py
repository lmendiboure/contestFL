"""Small deterministic tests without Docker, network privileges or RPC."""
import csv
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments.causal_chain_plan import candidate, chain_plan
from experiments.check_wan_matrix import check_extra
from tools.netem_namespace import apply_delay, probe


class Extensions(unittest.TestCase):
    def test_depths(self):
        data = SimpleNamespace(checkpoint=lambda states: bytes(states))
        for depth in (1, 2, 3):
            plan = chain_plan(depth)
            self.assertEqual(len(plan), depth)
            for i, step in enumerate(plan):
                states, cp = candidate([3, 3], i, data)
                next_states, _ = candidate([3, 3], i+1 if i+1<depth else 3, data)
                self.assertEqual(i, step.prior_epoch)
                if step.kind == 'AGGREGATE':
                    self.assertNotEqual(data.checkpoint(states), cp)
                    self.assertEqual(next_states, states)
                else:
                    self.assertEqual((states[0], next_states[0]),
                                     (step.observed_state, step.corrected_state))
            self.assertEqual(next_states, [3, 3])
        for bad in (0, 4):
            with self.assertRaises(ValueError):
                chain_plan(bad)

    @patch('tools.netem_namespace.run')
    def test_impairments(self, run):
        apply_delay('eth1', 50000, 10000, 0.1)
        self.assertEqual(run.call_args.args[0][-8:],
                         ['delay','50000us','10000us','distribution','normal','loss','random','0.1%'])
        with self.assertRaises(ValueError):
            apply_delay('eth1', 50000, 10000, -1)
        run.return_value.stdout = ('100 packets transmitted, 98 received, 2% packet loss, time 20000ms\n'
                                   'rtt min/avg/max/mdev = 94.011/100.021/111.302/6.123 ms')
        p = probe('172.31.0.12', 100, 3)
        self.assertEqual((p['sent'],p['received'],p['rttMdevMs']), (100,98,6.123))

    def test_extra_matrices(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'raw').mkdir()
            for tag,n,t,reps in [('pilot',1000,0,1),('scale',1000,0,10),
                                 ('stress100',100,100,10),('stress150',100,150,10)]:
                if t:
                    (root/f'{tag}.probe.json').write_text(json.dumps(dict(
                        sent=100,received=100,rttMdevMs=12.1,averageRttMs=t)))
                    (root/f'{tag}.qdisc.txt').write_text(''.join(
                        f'node{i} netem delay loss\n' for i in range(1,5)))
                path = root/'raw'/f'rounds_{tag}_v4.csv'
                with path.open('w') as f:
                    writer=csv.writer(f)
                    writer.writerow('scenario repetition clients validators network_rtt_ms invariant_ok error total_ms gas_total block_span tx_count'.split())
                    for rep in range(reps):
                        for scenario in ('nominal','correction_laundering'):
                            writer.writerow([scenario,rep,n,4,t,True,'',1000,123,1,1])
                check_extra(root,reps,tag)
                with self.assertRaises(ValueError):
                    check_extra(root,reps+1,tag)


class Unattended(unittest.TestCase):
    def test_isolate_failed_group(self):
        import os
        import shutil
        import subprocess
        import zipfile
        base = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for path in ('scripts/campaigns/recovery.sh','experiments/collect_recovery.py',
                         'contracts/ContestFLExperiment.sol','.env.example'):
                (root/path).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(base/path,root/path)
            (root/'scripts/reference').mkdir()
            (root/'scripts/check_repository.sh').write_text('exit 0\n')
            for cmd in ('docker','make','flock','sleep'):
                fake=root/cmd
                fake.write_text('#!/bin/bash\nexit 0\n')
                fake.chmod(0o755)
            for script in ('experiments/analyze_causal_chain.py','experiments/analyze_policies.py',
                           'experiments/check_wan_matrix.py'):
                (root/script).write_text('pass\n')
            for name in ('cascade','flower'):
                (root/'scripts/campaigns'/f'{name}.sh').write_text('echo "$1" >> '+name+'.txt\n')
            (root/'scripts/reference/validator_delay.sh').write_text(
                'echo "$CONTESTFL_PROFILE $NETWORK_ROUNDS" >> calls.txt\n'
                'if [[ "$CONTESTFL_PROFILE" == stress ]]; then exit 31; fi\n'
                'mkdir -p "results/runs/$RUN_ID"\n'
                'echo ok > "results/runs/$RUN_ID/test.csv"\n')
            result=subprocess.run(['bash','scripts/campaigns/recovery.sh','overnight'],
                cwd=root,env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH']),
                capture_output=True,text=True,timeout=25)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual((root/'calls.txt').read_text().splitlines(),
                             ['recovery 1','recovery 10','stress 1','scale 10'])
            self.assertEqual((root/'flower.txt').read_text(),'smoke\nrun\n')
            bundles=list((root/'review_outputs').glob('*_results.zip'))
            self.assertEqual(len(bundles),1)
            with zipfile.ZipFile(bundles[0]) as z:
                status=z.read(next(x for x in z.namelist() if x.endswith('status.txt'))).decode()
                self.assertIn('FAILED stress rc=31',status)
                self.assertIn('PASS scale',status)
                self.assertIn('PARTIAL stress',status)
                self.assertEqual(sum(f.endswith('test.csv') for f in z.namelist()),2)
