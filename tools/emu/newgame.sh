#!/bin/bash
# newgame.sh ROM : fresh start, new game (scenario 0, one player, first clan) up to the map, savestate 1. EMU=2 = second session, can run at the same time.
R=$(cd "$(dirname "$0")/../.." && pwd); $R/tools/emu/start.sh "$1" 9 > /dev/null
$R/.venv/bin/python $R/tools/emu/go.py $R/work/s/new$EMU w1 128,96 w1 128,96 w1 128,55 128,55 w1 128,30 w1 60,60 kA w1 kA w1.5 =clan kA w1 kA w0.6 kA w9 =map SAVE1
