# Changelog

## Unreleased

- Consolidate verification into one checksum list and group archived data by campaign. Preserve the paper snapshot and document the normalized TLC paths.
- Bind the local test network to loopback and install optional Flower dependencies from their pinned requirements.

- Move Python workloads to experiments and retire the old shell entry points. See the [migration table](docs/migration.md) for updated commands.

- Add Make targets for evidence checks, command previews and ten experiment profiles.
- Group launchers under scripts/campaigns, scripts/reference and scripts/historical. Preserve the measured data, contracts, seeds and original output conventions.
- Run shell dependencies through Bash even on filesystems without executable mode bits.

## 1.0.0 — 26 December 2026

- Bundle the causal TLA+ model and logs, sustained-load trials and December recovery measurements with offline verification scripts.
- Document the associated JISA manuscript and provide software citation metadata.
- Preserve the implementation, configurations and experimental results from `f32394a`. Only documentation, citation metadata and file manifests changed since that snapshot.

## November 2026

- Added causal-recovery, timeout/termination, challenge-flood, and multi-round Flower workloads and the corresponding checks.
- Added paired-policy analysis and formal-model verification utilities.
- Preserved the comparison contracts and original evaluation workflows, reference results, and figures.
- Published compact experiment-result extracts alongside the retained reference data.
- Reorganized public documentation around protocol architecture, experiments, results, and reproducibility. No experimental contracts or recorded measurements were changed as part of this documentation cleanup.
