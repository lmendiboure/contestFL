import tempfile,unittest,zipfile
from types import SimpleNamespace as NS
from pathlib import Path
from unittest.mock import Mock
from review.cached_restart import build_source,reopen
from review.collect_recovery import collect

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
