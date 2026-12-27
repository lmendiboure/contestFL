#!/usr/bin/env bash
# Standalone, fail-closed TLC runner; no published state counts are hard-coded.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="${OUT:-$(mktemp -d)}"
case "$(realpath -m "$OUT")/" in
    "$(realpath "$ROOT/../results/tlc_causal")/"*) echo "Select a fresh OUT directory for TLC." >&2; exit 2 ;;
esac
echo "TLC output: $OUT"
TLA2TOOLS_VERSION="1.7.4"
JAR="${TLA2TOOLS_JAR:-$ROOT/../.cache/tla2tools-${TLA2TOOLS_VERSION}.jar}"
SHA1="bee4a54f3ee3d4afc347c3240ec2d9e93b075104"
mkdir -p "$OUT" "$(dirname "$JAR")"
if [[ ! -s "$JAR" ]]; then
    echo "Retrieving pinned official TLC ${TLA2TOOLS_VERSION}" >&2
    curl --fail --location --retry 2 \
        "https://github.com/tlaplus/tlaplus/releases/download/v${TLA2TOOLS_VERSION}/tla2tools.jar" \
        --output "$JAR"
fi
printf '%s  %s\n' "$SHA1" "$JAR" | sha1sum -c -
java -version 2> "$OUT/java.txt"
(cd "$ROOT/.." && sha256sum formal/ContestFL_Causal.tla formal/MC_Causal_*.cfg) > "$OUT/SOURCE_SHA256.txt"

run() {
    local cfg="$1" expected="$2" status=0
    echo "=== $cfg ($expected) ==="
    ( cd "$ROOT" && java -XX:+UseParallelGC -jar "$JAR" -workers 1 \
        -config "$cfg" ContestFL_Causal.tla ) > "$OUT/${cfg%.cfg}.log" 2>&1 || status=$?
    python3 - "$OUT/${cfg%.cfg}.log" "$cfg" "$expected" "$status" <<'PY'
import pathlib, sys
logpath, cfg, expected, status = sys.argv[1:]
body = pathlib.Path(logpath).read_text(errors='replace')
if expected == 'pass':
    ok = ('Model checking completed' in body and not any(x in body for x in (
        'Error: Invariant', 'Error: Temporal', 'Error: Deadlock',
        'Parsing or semantic analysis failed', 'Semantic errors:', 'Error: The')))
else:
    expected_invariant = {
       'MC_Causal_ExpectedFailure.cfg': 'PolicySafety',
       'MC_Causal_BrokenRebinding.cfg': 'PublishedParentClosure',
       'MC_Causal_UncheckedRoots.cfg': 'NoStaleFinalization',
       'MC_Causal_Witness_Moot.cfg': 'NeverSawMoot',
       'MC_Causal_Witness_Activation.cfg': 'NeverSawActivation',
       'MC_Causal_NoReopen.cfg': 'PolicySafety'
    }[cfg]
    ok = ('Invariant ' + expected_invariant in body and 'violated' in body)
print(f'{cfg}: {"PASS" if ok else "FAIL"} (expected {expected}, java status {status})')
if not ok:
    print(body[-2400:]); sys.exit(1)
PY
}
run MC_Causal_Coverage.cfg pass
run MC_Causal_ContractBudget.cfg pass
run MC_Causal_NoCoverage.cfg pass
run MC_Causal_AllAdmitted.cfg pass
run MC_Causal_ExpectedFailure.cfg expected_violation
run MC_Causal_NoReopen.cfg expected_violation
run MC_Causal_BrokenRebinding.cfg expected_violation
run MC_Causal_UncheckedRoots.cfg expected_violation
run MC_Causal_Witness_Moot.cfg expected_violation
run MC_Causal_Witness_Activation.cfg expected_violation
printf 'PASS: 4 exhaustive positive configurations and 6 expected counterexamples\n'
