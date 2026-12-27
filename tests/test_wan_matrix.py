import tempfile,unittest,csv
from pathlib import Path
from experiments.check_wan_matrix import check
class Matrix(unittest.TestCase):
    def test_calibration(self):
        for n in (1,10):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                (root/'raw').mkdir()
                probe=root/'network_probe.csv'
                data=root/'raw/rounds_rtt0_v4.csv'
                with probe.open('w') as fp,data.open('w') as fd:
                    p,w=csv.writer(fp),csv.writer(fd)
                    p.writerow(['validators','requested_rtt_ms','observed_rtt_ms'])
                    w.writerow(['validators','network_rtt_ms','clients','scenario','invariant_ok'])
                    for v in [4,7]:
                        for r in ([0,100] if n==1 else [0,50,100,150]):
                            p.writerow([v,r,r+0.1])
                            for c in ([100,500] if v==4 and r in (0,100) else [100]):
                                for s in ['nominal','correction_laundering']:
                                    for _ in range(n):
                                        w.writerow([v,r,c,s,True])
                check(root,n)
                probe.write_text(probe.read_text().replace('100.1','1.1'))
                with self.assertRaises(ValueError): check(root,n)
                data.unlink()
                with self.assertRaises(ValueError): check(root,n)
