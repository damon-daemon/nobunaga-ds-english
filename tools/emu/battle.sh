#!/bin/bash
# battle.sh ROM : newgame.sh, then the Nanbu attack Kozukata Castle: savestate 4 = placing units, 6 = first turn of the siege (savestates fit one build only). EMU=2 = second session.
R=$(cd "$(dirname "$0")/../.." && pwd); $R/tools/emu/newgame.sh "$1"; G="$R/.venv/bin/python $R/tools/emu/go.py $R/work/s/bt$EMU"
$G LOAD1 w0.6 152,99 152,99 w0.8 152,99 w0.6 236,28 w0.5 236,28 w0.8 kSelect w0.3 120,164 w0.6 120,164 w0.8 kA w0.8 220,72 w1 =sortie 42,157 w0.8 kA w1 =target kA w2 =sent kB w0.6 kB w0.6 kX w0.8 kA w9 =turn kA w1 kA w1 kB w0.5 kB w0.5 kB w0.5 SAVE2 kX w1 kA w6 =war kA w1 kB w0.6 kB w0.6 kB w0.6 kX w1 kA w5 kA w1.2 kA w1.2 kA w2.5 kA w2 =place SAVE4
