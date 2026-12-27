#!/bin/sh
# Lift one part out of the machine: ./lift.sh tower.joint_stud     ./lift.sh tower lists the parts, ./lift.sh lists the subsystems
# Writes lifted/<subsystem>.<part>/ with STEP, STL, 3MF, a drawing (SVG and DXF), a picture and a page of words
cd "$(dirname "$0")" || exit 1
for py in "$PY" python3 python .venv/bin/python "$HOME/.venv/bin/python"; do
  [ -n "$py" ] && "$py" -c 'import numpy, scipy, manifold3d, ezdxf' 2>/dev/null && exec "$py" machine/lift.py "$@"
done
echo "lift.sh needs Python with four packages: python3 -m pip install numpy scipy manifold3d ezdxf   (or PY=/path/to/python ./lift.sh ...)" >&2; exit 1
