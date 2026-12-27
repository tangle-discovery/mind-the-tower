#!/usr/bin/env bash
# Make a different machine. Example: ./another.sh rotor_diameter_m=120
#   ./another.sh rotor_diameter_m=120 hub_height_m=90 weibull_A_m_s=8.2     several dials at once
#   ./another.sh rotor_diameter_m=120 --quick                               model and page only, CAD later with ./rebuild.sh cad
#   ./another.sh --reference                                                back to the published machine
# Dials you leave out follow the rotor: power with its area, hub height so the tips keep their distance to the sea. The rest stays.
set -euo pipefail
cd "$(dirname "$0")"
command -v node >/dev/null || { echo "missing: node. Install Node.js 20 or newer from nodejs.org." >&2; exit 2; }
node tools/another.mjs "$@"
quick=0; for a in "$@"; do [ "$a" = --quick ] && quick=1; done
if [ $quick = 1 ]; then ./rebuild.sh model; ./rebuild.sh page; else ./rebuild.sh model; ./rebuild.sh cad; ./rebuild.sh page; fi
echo "What stops this machine first? About a minute."; node analysis/edge/limits.mjs > /dev/null || echo "The limits did not run: node analysis/edge/limits.mjs shows why." >&2
node tools/another.mjs --verdict
./check.sh --accept || { echo; echo "The new machine was built, but a check failed. Read the FAIL lines above: they name the file." >&2; exit 1; }
echo; echo "Open page/index.html. To go back: ./another.sh --reference"
