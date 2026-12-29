#!/bin/bash
# render/ e' ignorata da git: scorciatoia di lavoro
cd "$(dirname "$0")/.."
export GPU_LOCK="C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/.gpu"
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P src/prove_sorriso.py -- "$@" 2>&1 | grep --line-buffered -E "RENDER|Error|error|File|CONTROLLO|COSTR|tolti|CONTROLLO|Traceback" | grep --line-buffered -v HIPEW
