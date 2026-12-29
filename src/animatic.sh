#!/bin/bash
# Pose dell'animatic, una scena alla volta, INSIEME=2 per due (tre saturano la scheda): bash src/animatic.sh [w=1280 spp=24 passo=4 riprendi=1] [scene]. Vedi animatic.py.
cd "$(dirname "$0")/.."
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
opz=() nomi=()
for a in "$@"; do [[ $a == *=* ]] && opz+=("$a") || nomi+=("$a"); done
[ ${#nomi[@]} = 0 ] && nomi=(4 5a 8 1 3 0a 0b 7 5b 6 2c 2a)
for k in "${nomi[@]}"; do
    while [ "$(jobs -rp | wc -l)" -ge "${INSIEME:-1}" ]; do sleep .5; done
    "$B" -b --factory-startup -P src/animatic.py -- "${opz[@]}" "$k" 2>&1 | grep --line-buffered -E "^RENDER|Error|File \"" | grep --line-buffered -v HIPEW | sed -u "s/^/$k: /" &
done
wait
