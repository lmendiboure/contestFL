# ContestFL

This repository contains the reference implementation, formal models, experiment scripts and data for the following manuscript.

> **ContestFL: Accountable post-dispute recovery for cross-organization federated learning**  
> Yannis Formery, Léo Mendiboure, Jonathan Villain, Virginie Deniau, Christophe Gransart, Frédéric Chatrie-Roudier and Ahmed Didouh  
> Under review at the *Journal of Information Security and Applications* (JISA).

**Version 1.0.0** preserves the code and measurements from [`f32394a`](https://github.com/lmendiboure/contestFL/tree/f32394ac0e2320319b3ab7debbde62f3cb1c6b8d), the snapshot cited in the manuscript. See [Citation](#citation) for reuse.

ContestFL repairs a published federated learning decision after a successful challenge. For example, when a client was wrongly rejected, admitting it creates a new inclusion decision. The aggregate must then reflect the corrected input set. ContestFL tracks these dependencies so that unaffected updates can be reused.

[Paper-to-data guide](REPRODUCIBILITY_R2.md) · [December measurements](results/reference/recovery_2026_12/) · [Experiment commands](docs/experiments.md)

## Check the reported results offline

From the repository root, use Python 3.10+ and GNU Coreutils. No package installation or blockchain is required.

```bash
sha256sum --quiet -c SHA256SUMS
sha256sum --quiet -c SHA256SUMS_R2
python3 tools/verify_paper_evidence.py
python3 tools/verify_recovery_results.py
```

The first script verifies ten TLC logs and checks 96 admission trials plus four timeouts. The second checks the December measurements against the [summary CSV](results/reference/recovery_2026_12/summary.csv). To regenerate the paired recovery plot, follow the [Figure 4 instructions](REPRODUCIBILITY_R2.md#figure-4).

## Run a new experiment

Follow the [setup guide](docs/reproduce.md) to install the Python dependencies and run the local tests. Use an isolated Linux host with Docker Compose v2 and the stock configuration. The first run downloads images and the Solidity compiler.

```bash
bash scripts/preflight.sh
bash review/run_recovery_suite.sh smoke paired
```

This runs one repetition per paired setting. Check `review_outputs/<run-id>/campaign.log` for failed stages before interpreting the data. For the full recovery campaign, including pilot checks, use `bash review/run_recovery_suite.sh overnight`. Run only one campaign at a time. See [Experiments](docs/experiments.md) for individual workloads and [Results](docs/results.md) for interpretation.

## Where to look

| Topic | Location |
|---|---|
| Protocol and experimental contract | [`contracts/`](contracts/) · [architecture](docs/architecture.md) |
| Blockchain workloads, policies, and analysis | [`bench/`](bench/) and [`review/`](review/) |
| Flower multi-round workloads | [`ml/`](ml/) and [`review/`](review/) |
| Formal model and TLC configurations | [`formal/`](formal/) |
| Experiment commands | [Experiments](docs/experiments.md) |
| Installation and execution | [Reproduction guide](docs/reproduce.md) |
| Reference results and result interpretation | [Results](docs/results.md) |
| Dataset provenance and checksums | [Data and provenance](docs/data-and-provenance.md) |

The `review/` path is retained because the experiment launchers and imports use it. It contains executable research code, not reviewer correspondence.

## Data and reproducibility

The repository includes reference experiment archives under `results/reference/` and small result tables under `evidence/revision_2026_11/`. The larger multi-round Flower traces, EVM receipts, and related evidence are distributed as Supplement S2; see [Data and provenance](docs/data-and-provenance.md). Results from distinct experimental setups are described separately in the guide, rather than combined into a single benchmark.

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
