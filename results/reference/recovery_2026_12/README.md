# Recovery and network measurements · 22 December 2026

[Summary table](summary.csv) · [Input archive hashes and selection](sources.csv) · [Experiment commands](../../../docs/experiments.md)

Run these commands from the repository root with Python 3.10 or newer. Offline verification uses the standard library and reads ZIP members directly.

```bash
sha256sum --quiet -c SHA256SUMS
python3 tools/verify_recovery_results.py
python3 tools/verify_recovery_results.py --print > /tmp/contestfl-december.csv
diff -u results/reference/recovery_2026_12/summary.csv /tmp/contestfl-december.csv
```

The verifier checks the retained trials, pairs seeds within each setting, reconciles 160,650 transaction receipts with reported gas totals and counts, checks model continuity and compares the regenerated summary. Eager and Flower comparisons have summary gas fields only. Five on-chain termination cases are recorded separately in `cascade.zip` under `liveness/liveness_probe.json`.

## Experimental units

| Archive | Retained measurements | Interpretation |
|---|---|---|
| paired.zip | 225 recovery trials and 90 eager comparison trials | 15 paired seeds per configuration. Recovery compares three policies at 25, 100 and 500 clients with three staged faults, plus one and two faults at 100. Eager compares two policies at 100 clients across three scenarios. |
| cascade.zip | 120 trials across four settings | 15 pairs each at 25, 100 and 500 clients with three faults and at 100 clients without faults. An independent off-chain auditor rechecks all levels on the same ledger. |
| wan.zip | 200 trials in 20 cells | 100 clients with 4 or 7 validators at 0, 50, 100 and 150 ms RTT. Also 500 clients with 4 validators at 0 and 100 ms. |
| stress.zip | 40 trials in four cells | 4 validators and 100 clients. Per-direction delay, jitter and configured loss were 50 ms, 10 ms, 0.1% or 75 ms, 20 ms, 0.5%. Both 100-packet probes observed zero loss. |
| scale.zip | 20 trials in two cells | 1,000 logical clients with 4 local validators. Pilot rounds excluded. The probe file retains both calibration readings. |
| flower.zip | 5 paired seeds, 20 sequential rounds per policy and seed | Two training clients. Aggregate faults at rounds 6, 13 and 19. Each rate uses the whole trajectory. The table averages five rates per policy. |

In the summary, n counts repetitions per arm or complete trajectories for Flower. Empty fields denote metrics omitted from that comparison. Protocol times exclude model training. Verification CPU includes measured evidence processing and, for cascade, full-level audits. Continuous monitoring costs are outside this metric.

Recovery and cascade use 4,096 update elements, an 11-block challenge window and retry budget 3. Eager verifies before finalization without waiting for a challenge window. Network and scale trials use 1,024 elements, two blocks and budget 1, with ten repetitions per nominal or correction-laundering cell. WAN conditions are emulated between validators on a single host. Keep these series separate from each other and from November.

## Selection and reproduction

The first campaign retained WAN, stress, Flower and scale. Docker restarted during the paired run and the remaining network blocked cascade. A subsequent cascade attempt stopped at the NumPy import. Only the complete replacement campaigns contribute paired and cascade data. Each observation appears once. The input hashes refer to the original local exports, while the repository checksum file covers the curated archives.

The ZIPs keep measured CSVs, trial metadata and calibration evidence. Local host identifiers were removed from network metadata. Console logs, model binaries, runtime state and duplicate exports are omitted. The generated cached contract can be rebuilt with `experiments/cached_restart.py`. The comparison implementation is available at repository revision `438b08d10cc424ecf8155190d3e20f4c56ab68d8`.

For fresh measurements use an isolated Docker host, install `requirements.txt` in an active virtual environment, then run `bash scripts/campaigns/cascade.sh check` and `bash scripts/campaigns/recovery.sh overnight`. Fresh execution times will vary.
