#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/../.."
export CONTESTFL_PROFILE=recovery
mode="${1:-check}"
part="${2:-all}"
case "$part" in all|paired|wan|flower|cascade|stress|scale) ;; *) exit 2;; esac
overnight=0
if [[ "$mode" == overnight ]]; then
 bash scripts/check_repository.sh
 overnight=1
 mode=run
fi
case "$mode" in
 check) bash scripts/check_repository.sh; exit 0;;
 smoke) reps=1; net=1; seed=90360101;;
 run) reps=15; net=10; seed=70360101;;
 *) echo "bash scripts/campaigns/recovery.sh [check|smoke|run|overnight] [all|paired|wan|flower|cascade|stress|scale]"; exit 2;;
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
 python3 experiments/collect_recovery.py "$BASE_RUN_ID" || { echo "Collection failed"; exit 1; }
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
 for spec in 25:3 100:1 100:2 100:3 500:3; do
   n="${spec%:*}"
   depth="${spec#*:}"
   mark "recovery $n faults=$depth"
   dest="$out/n$n/faults_$depth"
   tool experiments/causal_chain.py "${common[@]}" --clients "$n" --faults "$depth" --designs contestfl,abort_restart,cached_restart --tag "${BASE_RUN_ID}_n${n}_d${depth}" --output-dir "$dest"
   python3 experiments/analyze_causal_chain.py --input "$dest/causal_chain_raw.csv" --output-dir "$dest/analysis"
 done
 mark eager
 tool experiments/paired_policies.py "${common[@]}" --clients 100 --designs contestfl,eager_full --tag "${BASE_RUN_ID}_eager" --output-dir "$out/eager"
 python3 experiments/analyze_policies.py --input "$out/eager/paired_policies_raw.csv" --output-dir "$out/eager/analysis"
)
run_group() {
 case "$1" in
  paired) paired ;;
  cascade) bash scripts/campaigns/cascade.sh "$mode" ;;
  flower) bash scripts/campaigns/flower.sh "$mode" ;;
  wan)
    NETWORK_ROUNDS="$net" RUN_ID="${BASE_RUN_ID}_wan" bash scripts/reference/validator_delay.sh
    python3 experiments/check_wan_matrix.py "results/runs/${BASE_RUN_ID}_wan" "$net" ;;
  stress|scale)
    CONTESTFL_PROFILE="$1" NETWORK_ROUNDS="$net" RUN_ID="${BASE_RUN_ID}_$1" bash scripts/reference/validator_delay.sh ;;
 esac
}
# A failed independent group must not cancel the rest of an unattended run.
# Run each in a subshell with errexit, outside an if/|| conditional.
failed=()
for group in paired cascade wan stress flower scale; do
 if [[ "$part" != all && "$part" != "$group" ]]; then continue; fi
 mark "START $group"
 set +e
 (
   trap - EXIT
   set -Eeuo pipefail
   if ((overnight)) && [[ "$group" != scale ]]; then
     mark "PILOT $group"
     (
       mode=smoke; reps=1; net=1; seed=90360101
       export BASE_RUN_ID="${BASE_RUN_ID}_pilot"
       out="review_outputs/$BASE_RUN_ID"
       mkdir -p "$out"
       run_group "$group"
     )
     mark "PILOT_OK $group"
   fi
   run_group "$group"
 )
 rc=$?
 set -e
 if ((rc)); then
   mark "FAILED $group rc=$rc"
   failed+=("$group")
   if [[ "$part" == all && "$group" == scale ]]; then
     mark "Scale extension incomplete. Inspect the pilot and raw files."
   fi
 else
   mark "PASS $group"
 fi
done
if ((${#failed[@]})); then
 mark "PARTIAL ${failed[*]}"
 exit 1
fi
mark DONE
