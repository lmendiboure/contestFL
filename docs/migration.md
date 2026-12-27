# Migrating existing experiment commands

Use [Make](experiments.md) for new runs. To replay a previous command, replace the path as shown below, keeping the arguments, working directory and environment variables unchanged. Run from the repository root with Bash.

The Python package moved from `review` to `experiments`. For example, `python3 -m review.analyze_causal_chain` becomes `python3 -m experiments.analyze_causal_chain`. The output directory `review_outputs/` and historical identifiers stay unchanged for resume and analysis. File names inside archived manifests describe the original runs.

For a byte-for-byte reference to the paper's code, use [the cited snapshot](https://github.com/lmendiboure/contestFL/tree/f32394ac0e2320319b3ab7debbde62f3cb1c6b8d) or Supplement S1.

| Previous entry point | Current entry point |
| --- | --- |
| `review/run_final_assurance.sh` | `scripts/campaigns/cascade.sh` |
| `review/run_review_suite.sh` | `scripts/campaigns/conformance.sh` |
| `review/run_termination_liveness.sh` | `scripts/campaigns/expiry.sh` |
| `review/run_flower_multiround.sh` | `scripts/campaigns/flower.sh` |
| `review/run_recovery_suite.sh` | `scripts/campaigns/recovery.sh` |
| `run_all_from_scratch.sh` | `scripts/campaigns/reference.sh` |
| `review/run_causal_v4.sh` | `scripts/historical/causal_v4.sh` |
| `review/run_v4_extended.sh` | `scripts/historical/extended_v4.sh` |
| `review/run_focused_v3.sh` | `scripts/historical/focused_v3.sh` |
| `review/resume_v4_extended_flower.sh` | `scripts/historical/resume_flower_v4.sh` |
| `review/resume_v4_extended_netem.sh` | `scripts/historical/resume_network_v4.sh` |
| `run_competitor_extension.sh` | `scripts/reference/baselines.sh` |
| `run_bounded_gas_contention.sh` | `scripts/reference/burst.sh` |
| `run_final_extension.sh` | `scripts/reference/committee_replay.sh` |
| `run_campaign.sh` | `scripts/reference/core.sh` |
| `run_flower_mnist_e2e.sh` | `scripts/reference/flower_round.sh` |
| `run_realism_extensions.sh` | `scripts/reference/integration.sh` |
| `run_root_depth_sensitivity.sh` | `scripts/reference/merkle_depth.sh` |
| `run_root_only_ablation.sh` | `scripts/reference/root_only.sh` |
| `run_network_extension.sh` | `scripts/reference/rtt.sh` |
| `run_targeted_extension.sh` | `scripts/reference/scaling.sh` |
| `run_smt_offchain.sh` | `scripts/reference/sparse_tree.sh` |
| `run_network_smoke.sh` | `scripts/reference/validator_delay.sh` |
| `run_watcher_extension.sh` | `scripts/reference/watcher.sh` |

## Archived campaigns and guides

The November paired tables now live in `results/reference/paired_2026_11/`. Historical analysis and resume modules use `experiments.historical`. See [Installation](installation.md) for setup and [Reproducibility](reproducibility.md) for the paper tables. Current checkouts use a single checksum list via `make verify`.
