"""Check the matrix and node1-node2 calibration. No observation is dropped."""
from pathlib import Path
import math, csv, sys, json, statistics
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


def check_extra(root, repeats, tag, probe_only=False):
    rtt,jitter,loss,n = {
        "stress100":(100,10,0.1,100), "stress150":(150,20,0.5,100),
        "pilot":(0,0,0,1000), "scale":(0,0,0,1000)
    }[tag]
    cfg=dict(tag=tag,clients=n,validators=4,requested_rtt_ms=rtt,
             egress_jitter_ms=jitter,egress_loss_pct=loss,repetitions=repeats)
    if jitter:
        probe=json.loads((root/f"{tag}.probe.json").read_text())
        lines=(root/f"{tag}.qdisc.txt").read_text().splitlines()
        for i in range(1,5):
            if not any(line.startswith(f"node{i} ") and "netem" in line and "loss" in line
                       and "delay" in line for line in lines):
                raise ValueError(f"{tag}: missing netem configuration on validator {i}")
        avg=float(probe["averageRttMs"])
        if not (abs(avg-rtt)<=0.2*rtt and 0<probe["received"]<=probe["sent"]
                and probe["rttMdevMs"]>0):
            raise ValueError(f"{tag}: check RTT calibration")
        cfg.update(observed_rtt_ms=avg,rtt_mdev_ms=probe["rttMdevMs"],
                   probes_sent=probe["sent"],probes_received=probe["received"])
    if probe_only:
        return
    with (root/"raw"/f"rounds_{tag}_v4.csv").open() as f:
        rows=list(csv.DictReader(f))
    scenarios=["nominal","correction_laundering"]
    if Counter((r["scenario"],int(r["repetition"])) for r in rows)!=Counter(
            (case,rep) for case in scenarios for rep in range(repeats)):
        raise ValueError(f"{tag}: incomplete or duplicate trials")
    if any((int(r["clients"]),int(r["validators"]),int(r["network_rtt_ms"]))!=(n,4,rtt)
           or r["invariant_ok"].lower() not in ("true","1") or r["error"] for r in rows):
        raise ValueError(f"{tag}: wrong settings or failed trial")
    summary=[]
    for case in scenarios:
        trial=[r for r in rows if r["scenario"]==case]
        med={k+"_median":statistics.median(float(r[k]) for r in trial)
             for k in ("total_ms","gas_total","block_span","tx_count")}
        summary.append(dict(cfg,scenario=case,**med))
    with (root/f"{tag}_summary.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    print(tag,len(rows),"validated trials")

if __name__=="__main__":
    root,repeats=Path(sys.argv[1]),int(sys.argv[2])
    if len(sys.argv)>3:
        check_extra(root,repeats,sys.argv[3],sys.argv[4:]==["probe"])
    else:
        check(root,repeats)
