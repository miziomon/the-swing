export GPU_LOCK=C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/.gpu
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P "$1" -- "${@:2}" 2>&1 | grep --line-buffered -vE "^(Fra:|Saved|Blender |$)" | grep --line-buffered -vE "HIPEW|cycles +\| WARN"
