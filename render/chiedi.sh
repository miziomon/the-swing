#!/bin/bash
# chiedi.sh [-c] argomenti: manda il comando al server e aspetta FATTO
cd "$(dirname "$0")/.."
c=render/cmd.txt; l=render/server.log; [ "$1" = -c ] && { shift; c=render/cmd_c.txt; l=render/server_c.log; }
DENTI=latte .venv/Scripts/python.exe src/sorriso.py || exit 1
n=$(grep -c FATTO $l); echo "$@" > $c.t; mv $c.t $c
until [ "$(grep -c FATTO $l)" -gt "$n" ]; do sleep 1; done
grep -A30 -E "Traceback|CONTROLLO" $l | tail -30 | grep -vE "RENDER|Saved|Fra" ; grep RENDER $l | tail -2
