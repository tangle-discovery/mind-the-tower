#!/usr/bin/env bash
# One command from a clean clone: ./rebuild.sh
# Change machine.json first if you want a different machine. Parts: ./rebuild.sh model | cad | machine | page
# Needs: node 20 or newer and python 3.10 or newer. Everything else lands in .venv and node_modules here.
set -euo pipefail
cd "$(dirname "$0")"; ROOT=$PWD; what=${1:-all}
say() { printf '\n== %s\n' "$*"; }
need() { command -v "$1" >/dev/null || { echo "missing: $1. $2" >&2; exit 2; }; }
need node "Install Node.js 20 or newer from nodejs.org."; need python3 "Install Python 3.10 or newer."
if [ -z "${PYTHON:-}" ]; then
  if python3 -c 'import build123d, openpyxl, yaml, trimesh, ezdxf, manifold3d' 2>/dev/null; then PYTHON=python3
  else
    if [ ! -x .venv/bin/python ]; then say "python packages into .venv (about 2 minutes, once)"; if command -v uv >/dev/null; then uv venv -q .venv; uv pip install -q --python .venv/bin/python -r requirements.txt; else python3 -m venv .venv; .venv/bin/pip install -q -r requirements.txt; fi; fi
    PYTHON=$ROOT/.venv/bin/python
  fi
fi
export PYTHON
[ -d .venv/xlib ] && export LD_LIBRARY_PATH="$ROOT/.venv/xlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if [ "$what" != model ] && [ "$what" != page ] && [ "$what" != machine ] && { kernel=$("$PYTHON" -c 'import OCP' 2>&1) || true; [[ $kernel == *libGL* || $kernel == *libX11* || $kernel == *libexpat* ]]; }; then
  say "bare Linux without graphics libraries: eight small files into .venv/xlib"; "$PYTHON" tools/bare_linux.py .venv/xlib; export LD_LIBRARY_PATH="$ROOT/.venv/xlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
if [ "$what" = all ] || [ "$what" = model ]; then
  if [ -f reference/iea15/IEA-15-240-RWT_tabular.xlsx ]; then say "published data"; "$PYTHON" reference/extract.py; else say "published data: reference/iea15.json as stored (reference/README.md says how to fetch the workbook it was read from)"; fi
  say "one consistent machine from machine.json"; node model/derive.mjs
  say "headline numbers from the running model"; node model/headlines.mjs
fi
[ -f build/derived.json ] || node model/derive.mjs
if [ "$what" = all ] || [ "$what" = cad ]; then
  mkdir -p build/log
  areas() {  # side by side; the first that fails is shown with its last lines
    local pids=() bad=0 a p
    for a in "$@"; do say "CAD: $a"; "$PYTHON" "cad/$a/build.py" > "build/log/cad-$a.log" 2>&1 & pids+=("$!:$a"); done
    for p in "${pids[@]}"; do wait "${p%%:*}" || { echo "CAD ${p##*:} failed, see build/log/cad-${p##*:}.log" >&2; tail -20 "build/log/cad-${p##*:}.log" >&2; bad=1; }; done; [ $bad = 0 ]
  }
  areas rotor nacelle
  say "weight of what was drawn: the tower is sized for it"; "$PYTHON" tools/weigh.py
  areas support
  say "assembly and parts list"; "$PYTHON" cad/assemble.py
fi
if [ "$what" = all ] || [ "$what" = machine ] || { [ "$what" = page ] && [ ! -f build/machine/report.json ]; }; then
  say "the whole machine, every piece of it: fourteen subsystems joined into build/machine, clashes and loose parts looked for"; "$PYTHON" machine/assemble.py --jobs "$(( $(getconf _NPROCESSORS_ONLN) > 4 ? 4 : $(getconf _NPROCESSORS_ONLN) ))"
fi
if [ "$what" = all ] || [ "$what" = page ]; then
  [ -f build/headlines.json ] || node model/headlines.mjs
  say "the record on the back of the plate, from the files"; "$PYTHON" tools/pagedata.py
  say "CAD packed small for the page"; (cd page/pack && { [ -d node_modules ] || npm ci --silent --no-audit --no-fund; } && node pack.mjs)
  say "page"; (cd page && { [ -d node_modules ] || npm ci --silent --no-audit --no-fund; } && node build.mjs)
fi
if [ "$what" = all ]; then say "checks"; ./check.sh; fi
