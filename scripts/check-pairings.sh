#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Runs one of the runner's checks on every pairing of the decks in decks/modern/ and decks/checks/ (mirrors included).
# The decks in decks/checks/ are not meant to win: each collects mechanics that stress listing, replay and clones.
# Usage: scripts/check-pairings.sh OUT_DIR RUNNER-OPTIONS...   (from the repository root, after building)
#   scripts/check-pairings.sh runs/pairs-listing --seed 101 --games 40 --check-listing --quiet
# Writes OUT_DIR/<deck-a>_<deck-b>.{txt,err} and one line per pairing to OUT_DIR/summary.log; exits 1 if any pairing
# failed (a difference, a crash, or over 30 minutes). JAR overrides the runner's jar, THREADS the 4 worker threads.
set -uo pipefail
if (($# < 2)); then
  sed -n '3,9s/^# \{0,1\}//p' "$0"
  exit 2
fi
out=$1
shift
jar=${JAR:-runner/target/runner.jar}
mkdir -p "$out"
decks=(decks/modern/*.dck decks/checks/*.dck)
failed=0
for ((i = 0; i < ${#decks[@]}; i++)); do
  for ((j = i; j < ${#decks[@]}; j++)); do
    name=$(basename "${decks[i]}" .dck)_$(basename "${decks[j]}" .dck)
    timeout 1800 java -XX:+DisableExplicitGC -XX:-UsePerfData -jar "$jar" --deck-a "${decks[i]}" --deck-b "${decks[j]}" \
      --threads "${THREADS:-4}" "$@" >"$out/$name.txt" 2>"$out/$name.err"
    status=$?
    ((status == 0)) || failed=1
    echo "$name exit=$status $(grep -hE '^(check-|summary:)' "$out/$name.txt" | tr '\n' ' ')" | tee -a "$out/summary.log"
  done
done
exit "$failed"
