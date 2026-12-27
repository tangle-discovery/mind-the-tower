#!/usr/bin/env bash
# Recomputes the headline numbers from source and fails when one has drifted. Under ten minutes.
cd "$(dirname "$0")"; P=${PYTHON:-}; [ -z "$P" ] && { [ -x .venv/bin/python ] && P=.venv/bin/python || P=python3; }
PYTHON=$P exec "$P" tools/check.py "$@"
