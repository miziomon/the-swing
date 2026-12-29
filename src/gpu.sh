#!/bin/bash
# Lancia uno script Blender in esclusiva sulla GPU e misura il picco di VRAM e la potenza sotto carico (da cui dipendono i tempi).
# Uso: bash src/gpu.sh src/script.py [argomenti dopo --]
# Dalle copie di lavoro (git worktree) GPU_LOCK indica il lock della cartella principale: la GPU e' una sola.
cd "$(dirname "$0")/.."
L="${GPU_LOCK:-render/.gpu}"
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
# Un lock il cui proprietario non esiste piu' (render interrotto a forza) bloccherebbe tutti: chi aspetta lo toglie.
# Il mkdir su .gpu_morto fa si' che a toglierlo sia uno solo.
until mkdir "$L" 2>/dev/null; do
    p=$(cat "$L/pid" 2>/dev/null)
    [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null && mkdir "${L}_morto_$p" 2>/dev/null && { kill $(cat "$L/smi") 2>/dev/null; rm -rf "$L"; }
    sleep 1
done
echo $$ > "$L/pid"
V=render/.vram_$$      # fuori dal lock: un nvidia-smi rimasto appeso non deve impedirne la rimozione
trap 'kill $M 2>/dev/null; rm -rf "$L" "$L"_morto_* $V' EXIT
nvidia-smi --query-gpu=memory.used,power.draw,utilization.gpu --format=csv,noheader,nounits -lms 300 > $V & M=$!
echo $M > "$L/smi"
s="$1"; shift
"$B" -b --factory-startup -P "$s" -- "$@" 2>&1 | grep -vE "^(Fra:|Saved|Blender |$)" | grep -vE "HIPEW|cycles +\| WARN"
R=${PIPESTATUS[0]}
echo "VRAM picco $(sort -n $V | tail -1 | cut -d, -f1) MiB (sistema compreso)"
echo "GPU potenza mediana $(awk -F', ' '$3 > 80 {print $2}' $V | sort -n | awk '{v[NR] = $1} END {print NR ? v[int((NR + 1) / 2)] : "n.d."}') W sotto carico"
exit $R
