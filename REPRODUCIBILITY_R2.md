# ContestFL second-round evidence

The causal specification used in Appendix B is formal/causal/formal/ContestFL_Causal.tla (SHA-256 prefix 8eb266b7). The ten matching configurations are in the same directory. The smaller model formal/ContestFL.tla has a separate scope. See formal/causal/VALIDATION_MANIFEST.json for the archived checksums and formal/causal/results/tlc_causal/ for the ten MC_Causal_*.log files. Four configurations complete without violations. Four mutations and two reachability witnesses deliberately trigger invariant violations.

To run the causal model with a fresh output directory, use `OUT="$(mktemp -d)" bash formal/causal/formal/run_causal_tlc.sh` with Java installed. The runner downloads the pinned TLC version if needed.

The two Table 11 data sets are results/reference/sustained_2026_11/*/lead_1/late_challenge_raw.csv and results/reference/sustained_2026_11/*/lead_3/late_challenge_raw.csv (48 trials each). The four forced_outage trials concern timeout after admission.

Run `sha256sum -c SHA256SUMS` to validate the original reference files and `sha256sum -c SHA256SUMS_R2` to validate the additions.
