# ContestFL

This repository contains the reference implementation, formal models, experiment scripts and data for the following manuscript.

> **ContestFL: Accountable post-dispute recovery for cross-organization federated learning**  
> Yannis Formery, Léo Mendiboure, Jonathan Villain, Virginie Deniau, Christophe Gransart, Frédéric Chatrie-Roudier and Ahmed Didouh  
> Under review at the *Journal of Information Security and Applications* (JISA).

For the exact implementation and data used in the paper, see [`f32394a`](https://github.com/lmendiboure/contestFL/tree/f32394ac0e2320319b3ab7debbde62f3cb1c6b8d). See [Citation](#citation) for reuse.

ContestFL repairs a published federated learning decision after a successful challenge. For example, when a client was wrongly rejected, admitting it creates a new inclusion decision. The aggregate must then reflect the corrected input set. ContestFL tracks these dependencies so that unaffected updates can be reused.

[Paper-to-data guide](docs/reproducibility.md) · [December measurements](results/reference/recovery_2026_12/) · [Experiment commands](docs/experiments.md)

## Check the reported results offline

Run the following command at the repository root with GNU Make, GNU Coreutils and Python 3.10+.

```bash
make verify
```

This checks the distribution checksums, ten TLC logs, 96 challenge-admission trials, four resolver timeouts and the [December measurements](results/reference/recovery_2026_12/summary.csv). It needs no Docker daemon or Python packages. The [evidence guide](docs/reproducibility.md) gives the underlying commands and explains how to regenerate Figure 4.

## Run a new experiment

Start with `make help`. You can preview a command before installing any dependencies.

```bash
make plan NAME=recovery
```

For measurements, follow the [installation guide](docs/installation.md) and use a dedicated Linux host with Docker Compose v2. The launchers may recreate the test network. Run one campaign at a time.

```bash
make check
make setup
make experiment NAME=recovery PROFILE=smoke
```

The smoke profile runs one repetition per paired setting. Inspect `review_outputs/<run-id>/campaign.log` for failures. Use `PROFILE=full` for the measured repetition counts or `make reproduce` for the six December groups with pilot checks. See the [experiment guide](docs/experiments.md) for workload names, reference campaigns and output paths.

## Where to look

| Topic | Location |
|---|---|
| Protocol and experimental contract | [`contracts/`](contracts/) · [architecture](docs/architecture.md) |
| Blockchain workloads, policies, and analysis | [`bench/`](bench/) and [`experiments/`](experiments/) |
| Flower multi-round workloads | [`ml/`](ml/) and [`experiments/`](experiments/) |
| Formal model and TLC configurations | [`formal/`](formal/) |
| Campaign orchestration | [Campaigns](scripts/campaigns/) · [Reference benchmarks](scripts/reference/) · [Historical profiles](scripts/historical/) |
| Experiment commands | [Experiments](docs/experiments.md) |
| Installation and execution | [Reproduction guide](docs/installation.md) |
| Reference results and result interpretation | [Results](docs/results.md) |
| Dataset provenance and checksums | [Data and provenance](docs/data-and-provenance.md) |

The Make targets above are the preferred entry points. Output directories retain their original names so that the analysis and resume tools can read existing runs.

## Data and reproducibility

The repository includes reference experiment archives under `results/reference/` and small result tables under `results/reference/paired_2026_11/`. The larger multi-round Flower traces, EVM receipts, and related evidence are distributed as Supplement S2; see [Data and provenance](docs/data-and-provenance.md). Results from distinct experimental setups are described separately in the guide, rather than combined into a single benchmark.

**Security:** the Docker/Besu network is an isolated evaluation environment with test accounts. Never connect it to public networks or use it with real assets or production credentials.

## Citation

If you use the software or archived data, cite the version you used. [CITATION.cff](CITATION.cff) provides machine-readable metadata for the software. To cite the manuscript, use the following BibTeX entry.

```bibtex
@unpublished{formery2026contestfl,
  author = {Formery, Yannis and Mendiboure, Léo and Villain, Jonathan and
            Deniau, Virginie and Gransart, Christophe and
            Chatrie-Roudier, Frédéric and Didouh, Ahmed},
  title  = {{ContestFL}: Accountable post-dispute recovery for
            cross-organization federated learning},
  year   = {2026},
  note   = {Under review at the Journal of Information Security and Applications}
}
```

## Acknowledgements

This work was supported by the Resilient Trust project, funded by the Key Digital Technologies Joint Undertaking (now the Chips Joint Undertaking) under the European Union's Horizon Europe programme, grant agreement No. 101112282.

## License

See [LICENSE](LICENSE).
