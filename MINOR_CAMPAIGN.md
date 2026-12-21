# ContestFL recovery and network experiments

Use a fresh clone on a dedicated Linux Docker host with Compose v2, Bash, Make, Python 3.11 or 3.12, NumPy, unzip, flock, sha256sum and tc/netem support. Initial builds require internet access. Leave .env at the stock settings. The scripts rebuild local test chains, clear their disposable runtime and use the repository's Docker network names. Do not run alongside another deployment. Use only disposable test keys.

```bash
bash minor.sh check
bash minor.sh smoke
bash minor.sh run
```

Check runs the offline tests. Smoke runs small end-to-end trials with separate seeds. Only start the full run after a successful smoke test. To run one group use e.g. `bash minor.sh run paired`. The available groups are paired, cascade, wan and flower. They run sequentially by default. Allow an overnight slot. First build, download, hardware and consensus timing can materially change the duration.

## Results

The launcher prints a path under review_outputs ending in _results.zip. This is the measurement bundle for one invocation. It includes a status file, raw and summary tables, structured metadata and a SHA-256 manifest. It excludes training payloads, private keys, Docker state and console logs. Keep the original local outputs for detailed debugging. Check for DONE and EXIT 0 before using results. A failed stage stops the run and normally leaves a partial bundle. Do not count reruns with repeated seeds as independent replicates. Do not check runtime data into Git.

## Protocol

* Paired runs use four validators, a 30 Mgas block limit, 11 challenge blocks where applicable, 120 response blocks, retry budget 3, update dimension 4096 and 15 trials per setting. Each 25/100/500-client trial randomizes the order of three arms on matched data. The faults are wrongful rejection, exclusion after admission and an incorrect aggregate. The final checkpoint must match the common oracle. A separate 100-client comparison with eager-full uses clean, admission and aggregate scenarios. Report paired differences and failed trials.
* The full restart arm resubmits updates on fresh rounds. The experimental cached_restart arm aborts after each dispute and reuses the initial immutable submission set. It opens a new decision round, republishes all compressed client decisions in batches and commits new roots. This controls for resubmission overhead. It is an internal baseline with a fixed fault sequence. It does not preserve the same cross-round liveness budget or provide general recovery guarantees. Only the initial round exercises the admission receipt adapter. The later faults use inclusion and aggregate evidence. The separate contract variant is generated from a pinned source by review/cached_restart.py, compiled with Solidity 0.8.24 and deployed before timing. Generated source and deployment metadata are retained. The other arms use the unmodified original contract. Deployment gas is separate.
* Cascade runs the existing full-level auditor on the common ledger against ContestFL, with 15 pairs at each of 25/100/500 clients and a clean control at 100. It measures extra off-chain auditing work. It does not implement a separate on-chain invalidation protocol.
* WAN measures nominal and correction_laundering paths with 4 and 7 co-located validators at 0/50/100/150 ms, 100 logical clients, plus 500 clients with 4 validators at 0/100 ms. Each cell has one warm-up and ten retained trials. The 200 observations are independent of the paired protocol campaign. Use unpaired summaries across RTT settings. This profile retains the original network smoke parameters of 2 challenge blocks, 8 response blocks, budget 1, dimension 1024 and permissive block gas limit. Only validator P2P traffic receives symmetric emulated delay. Calibration checks one node pair with a diagnostic tolerance of max(5 ms, 20% of target). This is not a geographic deployment.
* Flower uses five new paired trajectories of 20 sequential rounds per policy with faults at rounds 6, 13 and 19. Use trajectories as the statistical units. Retain all interrupted attempts and distinguish active runtime from restart delays.

No new performance claims follow from the offline checks. Validate live execution with the smoke test before interpreting larger runs.
