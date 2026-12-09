#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Fetch the pinned Forge submodule, apply brewbot's Forge patches (patches/forge/*.patch, D-003), and install the
# Forge modules the engine spike needs into ~/.m2.
# Requires JDK 17 and Maven 3.9+. Run from anywhere; takes a few minutes. Safe to rerun: patches already applied are
# skipped.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"

git submodule update --init --depth 1 vendor/forge

forge=vendor/forge
pinned=$(git ls-tree HEAD "$forge" | awk '{print $3}')
actual=$(git -C "$forge" rev-parse HEAD)
if [ "$actual" != "$pinned" ]; then
    echo "error: $forge is at $actual, but the superproject pins $pinned; run: git submodule update vendor/forge" >&2
    exit 1
fi

# Apply each patch in name order, in place (not committed in the submodule, so vendor/forge shows as
# "modified content" in git status). A patch that reverse-applies cleanly is already applied and is skipped.
shopt -s nullglob
patches=("$root"/patches/forge/*.patch)
for p in "${patches[@]}"; do
    name=patches/forge/$(basename "$p")
    if git -C "$forge" apply --reverse --check "$p" 2>/dev/null; then
        echo "patch: $name already applied"
    elif git -C "$forge" apply --check "$p" 2>/dev/null; then
        git -C "$forge" apply "$p"
        echo "patch: $name applied"
    else
        echo "error: patch $name does not apply to $forge at $actual:" >&2
        git -C "$forge" apply --check "$p" >&2 || true
        exit 1
    fi
done

# The submodule's changes must be exactly the patches: build the expected tree in a scratch index (pinned commit plus
# every patch) and compare it with the working tree. Untracked files that Forge's .gitignore does not cover also fail.
tmpindex=$(mktemp)
trap 'rm -f "$tmpindex"' EXIT
rm -f "$tmpindex"
GIT_INDEX_FILE=$tmpindex git -C "$forge" read-tree HEAD
for p in "${patches[@]}"; do
    GIT_INDEX_FILE=$tmpindex git -C "$forge" apply --cached "$p"
done
expected=$(GIT_INDEX_FILE=$tmpindex git -C "$forge" diff --cached --full-index HEAD)
git -C "$forge" update-index -q --refresh || true
got=$(git -C "$forge" diff --full-index HEAD)
untracked=$(git -C "$forge" ls-files --others --exclude-standard)
if [ "$expected" != "$got" ] || [ -n "$untracked" ]; then
    echo "error: $forge has changes other than patches/forge/*.patch:" >&2
    diff <(echo "$expected") <(echo "$got") | head -40 >&2 || true
    [ -z "$untracked" ] || { echo "untracked files:" >&2; echo "$untracked" | head -20 >&2; }
    echo "Revert them (git -C $forge checkout -- . ; git -C $forge clean -n to list untracked files), then rerun." >&2
    exit 1
fi
echo "patches: ${#patches[@]} applied; $forge differs from $pinned by exactly these patches"

# flatten:flatten resolves Forge's ${revision} version in the installed POMs (Forge binds it only to deploy);
# without it, a project outside Forge's reactor cannot resolve forge-gui's parent POM.
# Tests and checkstyle are Forge's own checks, not ours.
# Forge's .mvn/maven.config uses paths relative to the working directory, so Maven runs from vendor/forge.
(cd "$forge" && mvn -B -q -pl forge-gui -am -DskipTests -Dcheckstyle.skip flatten:flatten install)

echo "Forge $actual with ${#patches[@]} patch(es) installed into ~/.m2"
