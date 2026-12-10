#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Format brewbot sources, or check them without edits with --check.
set -euo pipefail

case "${1:-}" in
    ""|--check) ;;
    *) echo "Usage: scripts/format.sh [--check]" >&2; exit 2 ;;
esac
if (( $# > 1 )); then
    echo "Usage: scripts/format.sh [--check]" >&2
    exit 2
fi

root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
if ! command -v ruff >/dev/null 2>&1; then
    echo "ruff is missing; install it with: uv tool install ruff==0.17.6" >&2
    echo "Agents: record this check as NOT RUN." >&2
    exit 1
fi

sources=(scripts tests docs/mockups/src)
status=0
if [[ "${1:-}" == --check ]]; then
    ruff format --check "${sources[@]}" || status=1
    ruff check "${sources[@]}" || status=1
    mvn -B -q -f engine-spike/pom.xml spotless:check || status=1
    mvn -B -q spotless:check || status=1
else
    ruff format "${sources[@]}"
    ruff check --fix "${sources[@]}"
    mvn -B -q -f engine-spike/pom.xml spotless:apply
    mvn -B -q spotless:apply
fi
exit "$status"
