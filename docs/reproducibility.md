# Reproducing the ContestFL results

Run the commands below from the repository root or from `S1/reference/` in Supplement S1. Keep hidden files when extracting archives. The cited snapshot and S1 have a second checksum list. In those copies also run `sha256sum --quiet -c SHA256SUMS_R2`.

## Check the archived measurements

The checks use Python 3.10+ and GNU Coreutils. They run offline without Docker, Java or third-party Python packages.

```bash
sha256sum --quiet -c SHA256SUMS
python3 tools/verify_paper_evidence.py
python3 tools/verify_recovery_results.py
```

Successful checksum checks produce no output. The first Python script checks the archived TLC outcomes and reconstructs admission counts and tail latencies. The second pairs runs by seed, reconciles the recorded receipts and checks the [December summary](../results/reference/recovery_2026_12/summary.csv). These commands inspect recorded evidence. See [Experiments](experiments.md) to collect new measurements.

## From the paper to the data

| Paper | Evidence | What to compare |
| --- | --- | --- |
| Table 8 and Figure 4 | [Paired recovery](../results/reference/recovery_2026_12/paired.zip) | Match each restart to ContestFL by client count, fault count and seed. Figure 4 uses three faults. |
| Table 9 | [Termination probes](../results/reference/recovery_2026_12/cascade.zip) | Check the five cases in `liveness/liveness_probe.json`. |
| Table 11 | [Burst summaries](../results/reference/summaries/bounded_gas_contention/) and [raw archive](../results/reference/archives/bounded_gas_contention.zip) | A single burst of 100 challenges measures block contention. |
| Table 12 | [Sustained load](../results/reference/sustained_2026_11/) | Measure whether an honest challenge arrives before expiry, separately for each submission offset. |
| Table 14 | [December Flower runs](../results/reference/recovery_2026_12/flower.zip) and Supplement S2 | Keep the November and December trajectories separate. |
| Table 15 | [Network runs](../results/reference/recovery_2026_12/wan.zip) | Select 100 clients and compare nominal and correction-laundering medians for each RTT and validator count. |

### Table 12 sampling

Under `results/reference/sustained_2026_11/*/`, each of `lead_1/late_challenge_raw.csv` and `lead_3/late_challenge_raw.csv` contains 48 trials. Group by load, quota and lead time to obtain 12 groups of eight. At load 720 without a quota, both offsets yield 0/8 timely admissions. The p95 receipt times for reverted transactions are 3.03 s and 5.00 s respectively. Each estimate interpolates between the seventh and eighth ordered times with weights 0.35 and 0.65. The four `forced_outage/` trials test resolver timeout after admission and are excluded from these groups.

### Figure 4

In a separate plotting environment with Python 3.12, run the following commands. The plotting version is independent of the benchmark environment in `requirements.txt`.

```bash
python3.12 -m venv ../contestfl-plot
../contestfl-plot/bin/python -m pip install matplotlib==3.10.8
../contestfl-plot/bin/python tools/plot_figure4.py
```

The script writes `fig_paired_recovery_time.pdf` in the current directory. Each point is the restart time minus the ContestFL time for one paired seed. Horizontal lines mark the medians.

## Appendix B

The [causal specification](../formal/causal/formal/ContestFL_Causal.tla) has SHA-256 prefix `8eb266b7`. Its [ten configurations](../formal/causal/formal/) correspond by name to the [TLC logs](../formal/causal/results/tlc_causal/). Four checks finish without violations. Four deliberate mutations produce counterexamples and two reachability tests use invariant violations as witnesses. The [validation manifest](../formal/causal/VALIDATION_MANIFEST.json) records the digests. The smaller [recovery-loop model](../formal/ContestFL.tla) is a separate abstraction.

To rerun the causal checks with Java 17+ and curl, write to a fresh directory. The runner downloads the pinned TLC version if needed.

```bash
out=$(mktemp -d)
echo "$out"
OUT="$out" bash formal/causal/formal/run_causal_tlc.sh
```

Supplement S1 also provides standalone copies under `causal/` and `flood/` and the Python dynamic-key results under `python_check/`. Supplement S2 contains the original November source, traces and checkpoints. See [provenance](data-and-provenance.md) for the archive digest.
