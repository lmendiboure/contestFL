#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
export CONTESTFL_PROFILE=recovery
mode="${1:-check}"
part="${2:-all}"
case "$part" in all|paired|wan|flower|cascade) ;; *) exit 2;; esac
case "$mode" in
 check) bash scripts/check_repository.sh; exit 0;;
 smoke) reps=1; net=1; seed=90360101;;
 run) reps=15; net=10; seed=70360101;;
 *) echo "bash review/run_recovery_suite.sh [check|smoke|run] [all|paired|wan|flower|cascade]"; exit 2;;
esac
for cmd in docker make python3 flock sha256sum; do command -v "$cmd" >/dev/null || { echo "Missing $cmd"; exit 2; }; done
docker compose version
docker info >/dev/null
mkdir -p review_outputs
exec 8>review_outputs/.recovery.lock
flock -n 8 || { echo 'Another recovery campaign is active'; exit 2; }
test -e .env || cp .env.example .env
cmp -s .env .env.example || { echo 'Use a fresh extraction with stock .env'; exit 2; }
echo "a0f9c03ba39e3ce92ce505e3b3b17c7f6a3c7c7e42da18efa5ee8339d42f567b  contracts/ContestFLExperiment.sol" | sha256sum -c -
nets=$(docker network ls --format '{{.Name}}')
if grep -Eq '^contestfl-(control|p2p|eval)-net$' <<<"$nets"; then echo 'Existing ContestFL network. Use an isolated Docker host.'; exit 2; fi
export LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)"
export BASE_RUN_ID="recovery_${mode}_$(date -u +%Y%m%dT%H%M%SZ)_$$"
out="review_outputs/$BASE_RUN_ID"
mkdir "$out"
exec > >(tee "$out/campaign.log") 2>&1
mark() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$out/status.txt"; }
mark "START $part $mode $BASE_RUN_ID"
finish() {
 local rc=$?
 trap - EXIT
 mark "EXIT $rc"
 python3 review/collect_recovery.py "$BASE_RUN_ID" || { echo "Collection failed"; exit 1; }
 exit "$rc"
}
trap finish EXIT
paired() (
 set -Eeuo pipefail
 trap 'make down || true' EXIT
 make tools
 make network-clean
 make -o tools bootstrap VALIDATORS=4 BLOCK_GAS_LIMIT=30000000 TARGET_GAS_LIMIT=30000000 CHALLENGER_ACCOUNTS=16
 make up
 sleep 5
 make status VALIDATORS=4
 make deploy
 common=(--warmup 0 --challenge-blocks 11 --response-blocks 120 --retry-budget 3 --seed "$seed" --update-dim 4096 --rounds "$reps")
 tool() { docker compose --profile tools -f network/docker-compose.generated.yml run --rm tools python "$@"; }
 for n in 25 100 500; do
   mark "recovery $n"
   dest="$out/n$n"
   tool review/causal_chain.py "${common[@]}" --clients "$n" --designs contestfl,abort_restart,cached_restart --tag "${BASE_RUN_ID}_n$n" --output-dir "$dest"
   python3 review/analyze_causal_chain.py --input "$dest/causal_chain_raw.csv" --output-dir "$dest/analysis"
 done
 mark eager
 tool review/paired_policies.py "${common[@]}" --clients 100 --designs contestfl,eager_full --tag "${BASE_RUN_ID}_eager" --output-dir "$out/eager"
 python3 review/analyze_policies.py --input "$out/eager/paired_policies_raw.csv" --output-dir "$out/eager/analysis"
)
if [[ "$part" == all || "$part" == paired ]]; then paired; mark paired_OK; fi
if [[ "$part" == all || "$part" == cascade ]]; then
 mark cascade
 bash review/run_final_assurance.sh "$mode"
 mark cascade_OK
fi
if [[ "$part" == all || "$part" == wan ]]; then
 mark WAN
 NETWORK_ROUNDS="$net" RUN_ID="${BASE_RUN_ID}_wan" bash run_network_smoke.sh
 python3 review/check_wan_matrix.py "results/runs/${BASE_RUN_ID}_wan" "$net"
 mark WAN_OK
fi
if [[ "$part" == all || "$part" == flower ]]; then
 mark Flower
 bash review/run_flower_multiround.sh "$mode"
 mark Flower_OK
fi
mark DONE
