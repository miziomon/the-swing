#!/bin/bash
# Render definitivi che mancano, in due code (due Blender in tutto). Uso: bash render/riprendi.sh studio & bash render/riprendi.sh scene &
cd "$(dirname "$0")/.."; export DENTI=latte
if [ "$1" = studio ]; then
    bash render/prova.sh studio viste=fronte,tre risata scoperta gioia w=1000 spp=64
    bash render/prova.sh studio viste=tre felice w=1000 spp=64
    bash render/prova.sh studio viste=fronte scoperta-risata-0.5 w=1000 spp=64
    bash render/prova.sh studio viste=bocca0,bocca gioia w=1000 spp=64
    DENTI= bash render/prova.sh studio viste=fronte,tre,bocca0,bocca gioia w=1000 spp=64 suff=_prima
else
    bash render/prova.sh scena 7C risata
    bash render/prova.sh scena 6B felice scoperta
    DENTI= bash render/prova.sh scena 7C oggi suff=_dopo
fi
echo FINE
