#!/bin/sh
# The still that covers the wait: the plate's own first frame, without words. Run after a change that alters the picture, then build again.
set -e; cd "$(dirname "$0")"; rm -f src/still-*.webp; node build.mjs; python shot.py "$1" '[["still-tall","phone",{"mute":1}],["still-wide","large",{"mute":1}]]'
python - "$1" <<'P'
import sys; from PIL import Image
for k, w in (('tall', 780), ('wide', 1440)): Image.open(f'{sys.argv[1]}/still-{k}.png').convert('RGB').resize((w, w * (844 if k == 'tall' else 900) // (390 if k == 'tall' else 1440)), Image.LANCZOS).save(f'src/still-{k}.webp', quality=56, method=6)
P
node build.mjs; ls -l src/still-*.webp
