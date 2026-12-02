#!/usr/bin/env bash
# AC-5: for each of 10 seeds, play one game in two separate JVMs and compare winner, turns, and final life totals.
# Usage: scripts/determinism-check.sh [first-seed]   (run from the repository root after building)
set -euo pipefail
first=${1:-1}
jar=engine-spike/target/engine-spike.jar
deck_a=decks/modern/mono-red-burn.dck
deck_b=decks/modern/mono-green-stompy.dck
fail=0
for seed in $(seq "$first" $((first + 9))); do
  out=()
  for run in 1 2; do
    line=$(java -XX:+DisableExplicitGC -jar "$jar" --deck-a "$deck_a" --deck-b "$deck_b" --seed "$seed" --games 1 2>/dev/null \
      | grep '^game=' | sed -E 's/ ms=[0-9]+//')
    out+=("$line")
  done
  if [[ -n "${out[0]}" && "${out[0]}" == "${out[1]}" ]]; then
    echo "SAME  ${out[0]}"
  else
    echo "DIFF  run1: ${out[0]}"
    echo "      run2: ${out[1]}"
    fail=1
  fi
done
if [[ $fail -eq 0 ]]; then echo "determinism: PASS (10 seeds)"; else echo "determinism: FAIL"; fi
exit $fail
