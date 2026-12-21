# Experimental evaluation

The repository provides the experiments used to evaluate ContestFL's design choices, recovery behavior, and execution costs. The commands below operate on an isolated Besu/QBFT test network. Their outputs are saved under `results/runs/` or `review_outputs/`; do not interpret a reduced smoke run as a reproduction of the reported sample sizes.

## 1. Design comparisons and scalability

To run the complete reference evaluation:

```bash
cp .env.example .env
SUITE=paper ./run_all_from_scratch.sh
```

Individual campaigns can be launched separately:

| Experiment | Command | Purpose |
|---|---|---|
| Core recovery and fault scenarios | `./run_campaign.sh stable` | Challenge and correction outcomes |
| Comparison designs | `./run_competitor_extension.sh` | Verification strategies on a common evaluation substrate |
| Scaling and recovery chains | `./run_targeted_extension.sh` | Client count, dependency and replay effects |
| Authenticated-state ablation | `./run_root_only_ablation.sh` | Root-only versus materialized state |
| Merkle depth | `./run_root_depth_sensitivity.sh` | Proof-size/depth sensitivity |
| Flower integration | `./run_flower_mnist_e2e.sh` | Training-to-checkpoint integration |
| Network-delay sensitivity | `./run_network_smoke.sh` | Controlled validator delay sensitivity |
| Off-chain authenticated-state costs | `./run_smt_offchain.sh` | State and proof operations |
| Watcher work | `./run_watcher_extension.sh` | Inspection time and challenge-window inputs |
| Bounded contention | `./run_bounded_gas_contention.sh` | Transaction capacity and challenge bursts |
| Auxiliary formal analysis | `./formal/run_auxiliary_checks.sh` | Bounded rule and dependency checks |
| TLC configurations | `./formal/run_tlc.sh` | Finite-state lifecycle checks |

Raw reference archives and readable summaries are in `results/reference/`. The comparison contracts implement controlled architectural design points. They should not be described as independent reimplementations of named external systems.

## 2. Causal recovery and multi-round evaluation

The additional workload drivers under `review/` cover dependent corrections, adversarial scheduling, sustained challenge traffic, termination behavior, and Flower multi-round execution.

```bash
# Source checks and a reduced experiment
./review/run_review_suite.sh check
./review/run_review_suite.sh smoke

# Full integrated campaign (substantial runtime and disk usage)
BASE_RUN_ID=contestfl_reproduction ./review/run_review_suite.sh full
```

Individual drivers can be used where a narrower reproduction is needed, including `review/run_causal_v4.sh`, `review/run_flower_multiround.sh`, `review/run_termination_liveness.sh`, and `review/run_final_assurance.sh`. These entry points may manage or restart the dedicated Besu network. **Do not run multiple blockchain campaigns concurrently against the same Docker environment.**

The full archived EVM receipts and Flower checkpoint files for the reported November campaign are distributed separately. The corresponding compact tables are included in `evidence/revision_2026_11/`. The original reference sweeps and the additional experiments have different configurations/instrumentation; use their respective records for comparisons rather than treating them as directly paired.

## 3. Formal checks

```bash
./formal/run_auxiliary_checks.sh
./formal/run_tlc.sh
```

TLC requires Java and downloads the pinned model-checker JAR if absent. See `formal/README.md` for the model's scope and the coverage/structural configurations.

## 4. Extended recovery and network experiments

Use a fresh clone on a dedicated Linux Docker host with Compose v2, Bash, Make, Python 3.11 or 3.12, NumPy, unzip, flock, sha256sum and tc/netem support. Initial builds require internet access. Leave .env at the stock settings. The scripts rebuild local test chains, clear their disposable runtime and use the repository's Docker network names. Do not run alongside another deployment. Use only disposable test keys.

```bash
bash review/run_recovery_suite.sh check
bash review/run_recovery_suite.sh smoke
bash review/run_recovery_suite.sh run
```

The overnight command runs offline checks, then tests each group with a small pilot before collecting its measurements. It runs paired, cascade, wan, stress, flower and scale sequentially. A failed group is flagged and the next group still runs. Keep Docker available throughout. For a single group, append its name, for example `bash review/run_recovery_suite.sh overnight stress`. The separate modes `check`, `smoke` and `run` remain available. Scale always tests feasibility first. Pilot data stay separate from the measurements.

### Result bundles

The launcher prints a path under review_outputs ending in _results.zip. This is the measurement bundle for one invocation. It includes a status file, raw and summary tables, structured metadata and a SHA-256 manifest. It excludes training payloads, private keys, Docker state and console logs. Keep the original local outputs for detailed debugging. Check for DONE and EXIT 0 before using results. On partial completion inspect the FAILED lines and rerun only the affected groups. The final archive includes the scale pilot under a distinct tag. Other overnight pilot files stay locally under the corresponding pilot IDs. Do not count reruns with repeated seeds as independent replicates. Do not check runtime data into Git.

### Experiment profiles

* Paired runs use four validators, a 30 Mgas block limit, 11 challenge blocks where applicable, 120 response blocks, retry budget 3, update dimension 4096 and 15 trials per setting. Each 25/100/500-client trial randomizes the order of three arms on matched data. The full sequence consists of wrongful rejection, exclusion after admission and an incorrect aggregate. At 100 clients the same seeds also cover one fault (direct correction from state 1 to 3) and two faults (1 to 2 to 3, with a correct aggregate). Depth changes both fault count and fault type. Interpret this as a sensitivity study of these particular sequences. The final checkpoint must match the common oracle. A separate 100-client comparison with eager-full uses clean, admission and aggregate scenarios. Report paired differences and failed trials.
* The full restart arm resubmits updates on fresh rounds. The experimental cached_restart arm aborts after each dispute and reuses the initial immutable submission set. It opens a new decision round, republishes all compressed client decisions in batches and commits new roots. This controls for resubmission overhead. It is an internal baseline with a fixed fault sequence. It does not preserve the same cross-round liveness budget or provide general recovery guarantees. Only the initial round exercises the admission receipt adapter. The later faults use inclusion and aggregate evidence. The separate contract variant is generated from a pinned source by review/cached_restart.py, compiled with Solidity 0.8.24 and deployed before timing. Generated source and deployment metadata are retained. The other arms use the unmodified original contract. Deployment gas is separate.
* Cascade runs the existing full-level auditor on the common ledger against ContestFL, with 15 pairs at each of 25/100/500 clients and a clean control at 100. It measures extra off-chain auditing work. It does not implement a separate on-chain invalidation protocol.
* WAN measures nominal and correction_laundering paths with 4 and 7 co-located validators at 0/50/100/150 ms, 100 logical clients, plus 500 clients with 4 validators at 0/100 ms. Each cell has one warm-up and ten retained trials. The 200 observations use a separate network configuration. Use unpaired summaries across RTT settings. This profile retains the original network smoke parameters of 2 challenge blocks, 8 response blocks, budget 1, dimension 1024 and permissive block gas limit. Only validator P2P traffic receives symmetric emulated delay. Calibration checks one node pair with a diagnostic tolerance of max(5 ms, 20% of target). This is not a geographic deployment.
* Stress adds two synthetic profiles for 100 clients with four validators. The nominal RTTs are 100 and 150 ms. Each outgoing validator P2P interface has normally distributed delay with mean half the nominal RTT, jitter of 10 or 20 ms, and independent loss of 0.1% or 0.5%, respectively. Compare each profile to its fixed-delay control in wan. Each profile covers both scenarios with ten retained trials each. The two impairments vary together. Probe data include the measured RTT mean, spread and ICMP counts. A short probe cannot precisely estimate rare loss rates. The configured values apply per direction.
* Scale runs a local pilot of both scenarios at 1,000 logical clients on four co-located validators before attempting ten retained trials per scenario. The pilot and warm-ups are excluded. Both stress and scale use the network profile window and gas settings.
* Flower uses five new paired trajectories of 20 sequential rounds per policy with faults at rounds 6, 13 and 19. Use trajectories as the statistical units. Retain all interrupted attempts and distinguish active runtime from restart delays.

No new performance claims follow from the offline checks. Validate live execution with the smoke test before interpreting larger runs.

## Results and interpretation

See [Results](results.md) for selected measured values and [Data and provenance](data-and-provenance.md) for source hashes and the full evidence archive.
