import tempfile,unittest,zipfile
from types import SimpleNamespace as NS
from pathlib import Path
from unittest.mock import Mock
from experiments.cached_restart import build_source,reopen
from experiments.collect_recovery import collect

class Recovery(unittest.TestCase):
    def test_variant(self):
        src=build_source()
        self.assertEqual(src.count('submissionHash[receiptSource(roundId)]'),2)
        for guard in ['p.phase != Phase.ABORTED','restarted[previous]','submissionRoot != rounds[sourceRound[roundId]].submissionRoot','!p.statePublished']:
            self.assertIn(guard,src)
    def test_republish(self):
        f=Mock()
        sender=Mock()
        data=NS(client_ids=list(range(101)),trees=lambda states:[NS(root=r) for r in range(3)])
        ctx=NS(keys={'coordinator':'key'},clients=101,batch_size=50,contract=NS(functions=f),
               data=data,sender=sender,round_id=2)
        prev=NS(submission_metrics={1:3},round_id=1)
        reopen(ctx,prev,[3]*101,b'cp')
        f.restartDecisions.assert_called_once_with(1,2)
        f.submit.assert_not_called()
        self.assertEqual([len(x.args[1]) for x in f.publishDecisions.call_args_list],[50,50,1])
        f.publishInitialState.assert_called_once_with(2,0,1,2,b'cp')
        self.assertEqual(sender.send_one.call_count,5)
    def test_collect(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            name='recovery_run_20261222T123456Z_12'
            folder=root/'review_outputs'/name
            folder.mkdir(parents=True)
            (folder/'status.txt').write_text('EXIT 1')
            (folder/'network.key').write_text('exclude')
            (folder/'a.csv').write_text('data')
            (folder/'b.json').symlink_to(folder/'network.key')
            with zipfile.ZipFile(collect(root,name)) as z:
                self.assertEqual({Path(p).name for p in z.namelist()},{'a.csv','status.txt','CONTENTS.json'})

    def test_one_fault_reopens_directly_at_finalization(self):
        import runpy
        import sys
        from unittest.mock import patch
        # Run the actual policy loop with a simulated ledger and no RPC.
        with patch.dict(sys.modules, {'web3': Mock(), 'bench.run_scenarios': Mock()}):
            run_case = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                          'experiments/causal_chain.py'))['run_case']
        data = NS(client_ids=[b'a', b'b'], checkpoint=bytes,
                  trees=lambda states: [NS(root=r) for r in range(3)])
        args = NS(faults=1, clients=2, challenge_blocks=11, response_blocks=120,
                  retry_budget=3, update_dim=4096)
        contexts = []
        for rid in (100,101):
            c = Mock(round_id=rid, clients=2, batch_size=50, data=data,
                     keys={'coordinator':'key'}, challenge_wait_ms=0, adapter_metrics=[])
            c.sender.metrics=[]
            contexts.append(c)
        old, new = contexts
        old.contract.functions.getRoundStatus.return_value.call.side_effect = [
            [2]+[0]*8+[bytes([1,3])], [6]]
        f = new.contract.functions
        f.getRoundStatus.return_value.call.return_value = [5]+[0]*8+[bytes([3,3])]
        f.decisionVersion.return_value.call.return_value = 1
        f.decisionState.return_value.call.return_value = 3
        evidence = NS(evidence_hash=b'x', evidence_generation_cpu_ms=0, verification_cpu_ms=0,
                      evidence_generation_ms=0, verification_ms=0, verdict='REVISED',
                      corrected_state=3, valid_evidence=True)
        old.admission_evidence.return_value = evidence
        with patch.dict(run_case.__globals__, context=Mock(side_effect=contexts)):
            row = run_case(None, (), {}, args, 0, 123, 100, 'cached_restart', data)
        self.assertTrue(row['correct_checkpoint_finalized'], row['error'])
        f.restartDecisions.assert_called_once_with(100,101)
        self.assertEqual(row['rounds_created'], 2)
