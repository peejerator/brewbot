#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# For each of 10 seeds, play one game in two separate JVMs and compare them: the game= line (winner, turns,
# final life totals) and the full per-turn event streams, timings excluded (scripts/runevents.py compare).
# Both runs of every seed write their events into one run directory, runs/determinism-<time>/seed<N>-run<K>.jsonl,
# and this script's output is copied to determinism.log there (shown by scripts/serve.py).
# Usage: scripts/determinism-check.sh [--runner] [first-seed]   (run from the repository root after building)
#   default: the engine spike (engine-spike/target/engine-spike.jar)
#   --runner: the adapter runner (runner/target/runner.jar), run directory runs/determinism-runner-<time>/
set -euo pipefail
jar=engine-spike/target/engine-spike.jar
kind=determinism
if [[ "${1:-}" == --runner ]]; then
  jar=runner/target/runner.jar
  kind=determinism-runner
  shift
fi
first=${1:-1}
deck_a=decks/modern/mono-red-burn.dck
deck_b=decks/modern/mono-green-stompy.dck
run_dir=runs/$kind-$(date +%Y%m%d-%H%M%S)
mkdir -p "$run_dir"
log=$run_dir/determinism.log
say() { printf '%s\n' "$*" | tee -a "$log"; }
say "events: $run_dir ($jar)"
fail=0
for seed in $(seq "$first" $((first + 9))); do
  out=()
  for run in 1 2; do
    line=$(java -XX:+DisableExplicitGC -XX:-UsePerfData -jar "$jar" --deck-a "$deck_a" --deck-b "$deck_b" --seed "$seed" --games 1 \
        --events "$run_dir" --label "seed$seed-run$run" 2>/dev/null \
      | grep '^game=' | sed -E 's/ ms=[0-9]+//') || true
    out+=("$line")
  done
  cmp=$(python3 scripts/runevents.py compare "$run_dir/seed$seed-run1.jsonl" "$run_dir/seed$seed-run2.jsonl" 2>&1) || true
  if [[ -n "${out[0]}" && "${out[0]}" == "${out[1]}" && "$cmp" == "same" ]]; then
    say "SAME  ${out[0]}"
  else
    say "DIFF  seed=$seed events: $cmp"
    say "      run1: ${out[0]}"
    say "      run2: ${out[1]}"
    fail=1
  fi
done
if [[ $fail -eq 0 ]]; then say "determinism: PASS (10 seeds)"; else say "determinism: FAIL"; fi
exit $fail
