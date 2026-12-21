"""Check the matrix and node1-node2 calibration. No observation is dropped."""
from pathlib import Path
import math, csv, sys
from collections import Counter

def check(root, repeats):
    delays = [0,100] if repeats == 1 else [0,50,100,150]
    expected = {(v,d,c,s): repeats for v in (4,7) for d in delays
                for c in ([100,500] if v==4 and d in (0,100) else [100])
                for s in ('nominal','correction_laundering')}
    counts=Counter()
    for path in root.glob('raw/rounds_rtt*_v*.csv'):
        with path.open() as f:
            for r in csv.DictReader(f):
                key=tuple(int(r[k]) for k in ('validators','network_rtt_ms','clients'))+(r['scenario'],)
                counts[key]+=1
                if r['invariant_ok'].lower() not in ('1','true'):
                    raise ValueError(f'Failed invariant in {path}, {key}')
    if dict(counts)!=expected:
        raise ValueError(f'Check incomplete matrix: {counts}')
    with (root/'network_probe.csv').open() as f:
        probes=list(csv.DictReader(f))
    if Counter((int(r['validators']),int(r['requested_rtt_ms'])) for r in probes)!=Counter((v,d) for v in (4,7) for d in delays):
        raise ValueError('Missing or duplicated network probe')
    for row in probes:
        obs=float(row['observed_rtt_ms'])
        target=int(row['requested_rtt_ms'])
        if not math.isfinite(obs) or obs<0 or abs(obs-target)>max(5,target*.2):
            raise ValueError(f'Review calibration before interpreting results: {row}')
    print(f'{len(counts)} cells, {sum(counts.values())} rounds, {len(probes)} probes OK')

if __name__=='__main__':
    check(Path(sys.argv[1]), int(sys.argv[2]))
