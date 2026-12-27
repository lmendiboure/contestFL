# Installation and first run

## Prerequisites

- Ubuntu/Linux x86-64 and Bash, GNU Make, Python 3.10+.
- Docker Engine and Docker Compose v2, with permission to access the local daemon.
- Internet access on first setup for Besu images, Python dependencies, and Solidity compiler 0.8.24.
- Java 17+ for TLC model checking.
- For substantial campaigns, plan for at least 16 GiB RAM and 30 GiB free disk. Requirements depend on client count and dataset size.

All chain accounts are for an **isolated test network**. Do not expose RPC port 8545 to an untrusted network. Before starting Docker, check that the subnets in `.env.example` do not overlap with your LAN, VPN or Docker networks.

## Local checks (no Docker required)

For an offline check of the paper alone, follow the [evidence guide](reproducibility.md). For development, run the following from the repository root. The example uses Python 3.12. Keep the environment active when launching experiments. Install Git, unzip and flock on the host.

```bash
python3.12 -m venv ../contestfl-venv
source ../contestfl-venv/bin/activate
python -m pip install -r requirements.txt
make verify
make check
```

The repository check performs shell/Python validation, unit tests, reference-data integrity checks, and bounded auxiliary formal checks. Docker/Web3-dependent tests can be skipped if optional dependencies are unavailable. This check does not reproduce an on-chain measurement.

## Flower dependencies

The optional Flower image uses Python 3.11 and CPU builds of PyTorch and torchvision. It installs the core requirements plus `requirements-flower.txt`. Run `make flower-image` to rebuild it after dependency changes. The offline checks do not require these packages.

## Minimal blockchain run

Published ports bind to localhost. The December launcher (`make reproduce` and the recovery, cascade, network, stress, flower and scalability profiles) requires `.env` to match the distributed `.env.example` byte for byte, including comments. Keep any custom configuration in a separate checkout. If a subnet conflicts, use an isolated host or VM with both subnets available.

The commands below preserve an existing `.env`. If `cmp` reports a difference, stop before setup and use a fresh checkout for this campaign.

```bash
test -e .env || cp .env.example .env
cmp .env.example .env
make setup
make experiment NAME=recovery PROFILE=smoke
```

The run creates logs and stage status information under `review_outputs/`. Inspect the final status before using the results.

## Complete campaigns

```bash
# December suite with pilots
make reproduce

# Design and reference campaigns
SUITE=paper bash scripts/campaigns/reference.sh

# Additional dependent-correction, adversarial and multi-round stages
BASE_RUN_ID=contestfl_full bash scripts/campaigns/conformance.sh full
```

Choose one command. The full integrated campaign includes the reference benchmarks. These commands may recreate the isolated chain. Do not run concurrently. Preserve the generated run directory and environment metadata if results will be reported.

## Analysis and retained data

The `results/reference/` directory includes archived observations and summary files from the reference evaluation. `results/reference/paired_2026_11/` contains selected paired-policy and Flower multi-round results. To verify the source and data provenance, consult [Data and provenance](data-and-provenance.md).

A full re-run is not implied by the source checks alone. The GitHub ZIP includes no live Docker runtime state, secrets, or local `.env` file.
