# ContestFL: sustained on-chain flooding audit

**Status: PASS**; 96 main trials.

A strong claim about sustained saturation requires >=3 consecutive blocks at >=80% gas utilization. A single high-occupancy block does not qualify.

| Honest lead | Attack tx | Quota/address | On-time honest | Sustained / trials | Peak gas occupancy | p95 latency (ms, descriptive) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | 8/8 | 0/8 | 4.1% | 1052.6 |
| 1 | 0 | 1 | 8/8 | 0/8 | 4.5% | 1049.2 |
| 1 | 360 | 0 | 8/8 | 8/8 | 93.0% | 954.5 |
| 1 | 360 | 1 | 8/8 | 0/8 | 46.4% | 1047.4 |
| 1 | 720 | 0 | 0/8 | 8/8 | 93.0% | 3034.2 |
| 1 | 720 | 1 | 8/8 | 0/8 | 77.7% | 1047.9 |
| 3 | 0 | 0 | 8/8 | 0/8 | 4.1% | 1049.9 |
| 3 | 0 | 1 | 8/8 | 0/8 | 4.5% | 1047.7 |
| 3 | 360 | 0 | 8/8 | 8/8 | 93.0% | 1006.1 |
| 3 | 360 | 1 | 8/8 | 0/8 | 46.4% | 1045.9 |
| 3 | 720 | 0 | 0/8 | 8/8 | 93.0% | 5000.7 |
| 3 | 720 | 1 | 8/8 | 0/8 | 77.7% | 1046.0 |

## Critical distinctions

- Honest admission is distinct from resolver timeout abort. A missing challenge cannot trigger `expireChallenge`.
- Injected resolver outages are a separate intervention, not a naturally measured failure rate.
- Cleanup aborts are never attributed to the attack.
- Quota 1 is per funded address and is **not Sybil-resistant**. It may itself prevent saturation; this is not a failed load generator.
- p95/p99 with small samples are descriptive order statistics, **not robust extreme-tail estimates**.
- A local four-validator QBFT chain does not establish WAN or adversarial validator behavior.

## Injected resolver outages

4 records; see JSON for on-chain abort evidence.

## Warnings

- None
