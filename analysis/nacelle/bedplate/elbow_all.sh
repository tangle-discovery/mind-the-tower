#!/bin/sh
# every run of the published elbow behind analysis/nacelle/bedplate_mass.md, about four minutes; needs python with ccx
cd "$(dirname "$0")/../../.." ; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; J=analysis/nacelle/bedplate/elbow_runs.jsonl; rm -f $J; P="python analysis/nacelle/bedplate/elbow.py --save"
$P --case check --nt 32 --ns 18 & $P --case check --nt 64 --ns 48 & $P --case published --nt 48 --ns 36 & wait
$P --case round & $P --case disc_nose & $P --case discs1 & wait
$P --case rings3 & $P --case discs3 & $P --case rings7 & wait
$P --case published --nt 72 --ns 54 & $P --case published --nt 96 --ns 72 & wait
