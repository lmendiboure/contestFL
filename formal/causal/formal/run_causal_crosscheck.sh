#!/usr/bin/env bash
set -Eeuo pipefail
FORMAL="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="${OUT:-$FORMAL/../validation}"
mkdir -p "$OUT"
python3 "$FORMAL/causal_semantics_crosscheck.py" --budget 1 \
  --output "$OUT/causal_crosscheck_budget1.json" > "$OUT/budget1.log"
python3 "$FORMAL/causal_semantics_crosscheck.py" --budget 2 \
  --output "$OUT/causal_crosscheck_budget2.json" > "$OUT/budget2.log"
python3 "$FORMAL/causal_semantics_crosscheck.py" --budget 1 \
  --truth-admitted 0,1 --truth-included 0 \
  --output "$OUT/causal_crosscheck_all_admitted.json" > "$OUT/all_admitted.log"
echo "PASS: positive finite-state checks + expected failures in three Python configurations"
echo "NOTE: this cross-check is NOT a TLC execution. Run bash formal/causal/formal/run_causal_tlc.sh from the repository root."
