#!/usr/bin/env bash
# Resolve a user-facing name to one workload. No network or files are touched in plan mode.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
name="${1:-}"
profile="${2:-smoke}"
action="${3:-run}"
usage() {
  echo "Usage: make experiment NAME=<name> PROFILE=smoke|full" >&2
  echo "Names: recovery cascade network stress flower scalability congestion monitoring baselines commitments" >&2
  exit 2
}
case "$profile" in smoke) mode=smoke ;; full) mode=run ;; *) usage ;; esac
case "$name" in
  recovery|cascade|network|stress|flower|scalability)
    case "$name" in
      recovery) group=paired ;;
      network) group=wan ;;
      scalability) group=scale ;;
      *) group="$name" ;;
    esac
    cmd=(bash scripts/campaigns/recovery.sh "$mode" "$group")
    ;;
  congestion)
    # Finite bursts (Table 11). Table 12 is a separate sustained-load dataset.
    cmd=(env BLOCK_GAS_LIMITS="5000000 10000000 30000000")
    if [[ $mode == smoke ]]; then
      cmd=(env BLOCK_GAS_LIMITS=5000000 FLOOD_COUNTS=0,8 CONTENTION_ROUNDS=1 CONTENTION_WARMUP=0)
    fi
    cmd+=(bash scripts/reference/burst.sh)
    ;;
  monitoring)
    cmd=(env)
    if [[ $mode == smoke ]]; then
      cmd+=(WATCHER_CLIENTS=10 WATCHER_UPDATE_BYTES=1048576 WATCHER_ROUNDS=2 WATCHER_WARMUP=0 WATCHER_RETAIN_DATASETS=0)
    fi
    cmd+=(bash scripts/reference/watcher.sh)
    ;;
  baselines)
    cmd=(env)
    if [[ $mode == smoke ]]; then
      cmd+=(COMPETITOR_CLIENTS=10 COMPETITOR_FAULT_CLIENTS=10 COMPETITOR_CLEAN_ROUNDS=1 COMPETITOR_FAULT_ROUNDS=1 COMPETITOR_WARMUP=0 RUN_REPLAY=0)
    fi
    cmd+=(bash scripts/reference/baselines.sh)
    ;;
  commitments)
    cmd=(env)
    if [[ $mode == smoke ]]; then
      cmd+=(ROOT_ONLY_CLIENTS=10 ROOT_ONLY_ROUNDS=1 ROOT_ONLY_WARMUP=0)
    fi
    cmd+=(bash scripts/reference/root_only.sh)
    ;;
  *) usage ;;
esac
case "$action" in
  plan) printf '%q ' "${cmd[@]}"; printf '\n' ;;
  run) exec "${cmd[@]}" ;;
  *) usage ;;
esac
