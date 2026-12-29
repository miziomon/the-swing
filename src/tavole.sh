#!/bin/bash
# Tavole dello storyboard: quattro Blender in parallelo, vedi storyboard.py.
cd "$(dirname "$0")/.."
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
opz=() nomi=()
for a in "$@"; do [[ $a == *=* ]] && opz+=("$a") || nomi+=("$a"); done
[ ${#nomi[@]} = 0 ] && nomi=(1A 1B 1C 2A 2B 2C 3A 3B 3D 4B 4C 5A 5B 5C 5D 6A 6B 7A 7B)
for k in 0 1 2 3; do
    g=(); for ((i = k; i < ${#nomi[@]}; i += 4)); do g+=("${nomi[i]}"); done
    [ ${#g[@]} = 0 ] || "$B" -b --factory-startup -P src/storyboard.py -- "${opz[@]}" "${g[@]}" 2>&1 | grep -E "^RENDER|Error|error|File \"|tolti" &
done
wait
