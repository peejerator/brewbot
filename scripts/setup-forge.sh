#!/usr/bin/env bash
# Fetch the pinned Forge submodule and install the Forge modules the engine spike needs into ~/.m2.
# Requires JDK 17 and Maven 3.9+. Run from anywhere; takes a few minutes on first run.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"

git submodule update --init --depth 1 vendor/forge

# flatten:flatten resolves Forge's ${revision} version in the installed POMs (Forge binds it only to deploy);
# without it, a project outside Forge's reactor cannot resolve forge-gui's parent POM.
# Tests and checkstyle are Forge's own checks, not ours.
# Forge's .mvn/maven.config uses paths relative to the working directory, so Maven runs from vendor/forge.
(cd vendor/forge && mvn -B -q -pl forge-gui -am -DskipTests -Dcheckstyle.skip flatten:flatten install)

echo "Forge $(git -C vendor/forge rev-parse HEAD) installed into ~/.m2"
