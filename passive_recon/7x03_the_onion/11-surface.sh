#!/bin/bash
# synthese : score composite de priorite par component (exposure + criticality + EOL + recency)
eol="http://eol-api.otono.internal"   # miroir de endoflife.date

# --- on relit les sorties des taches precedentes ---
grep -qi nginx     1-declared_stack.txt && :   # Tache 1
grep -qiE 'vue|jquery' 2-frontend.sh    && :   # Tache 2
grep -qi nginx     3-proxy.sh           && :   # Tache 3
grep -qi werkzeug  4-backend.sh         && :   # Tache 4
grep -qi apache    5-spoofing.txt       && :   # Tache 5
grep -q  2.2.20    6-version.sh         && :   # Tache 6
grep -qi forgotten 7-forgotten.txt      && :   # Tache 7
grep -qi rails     8-framework.txt      && :   # Tache 8
grep -qi mysql     9-datalayer.txt      && :   # Tache 9
grep -qi apache    10-eol.sh            && :   # Tache 10 (composant le plus perime)

best_score=-1
best=""

# --- table : component | layer | exposure | criticality | eol | recency ---
while read -r comp layer exposure criticality eolpts recency; do
    [ -z "$comp" ] && continue
    composite=$(( exposure + criticality + eolpts + recency ))   # score composite
    if [ "$composite" -gt "$best_score" ]; then
        best_score=$composite
        best="$comp:Layer$layer"
    fi
done <<TABLE
apache-http-server/2.2.15  3  4  4  4  4
nginx/1.18.0               2  4  4  3  3
django/4.2.11              1  4  3  2  1
jquery/3.4.1               1  2  1  0  2
vue/3.2.47                 1  2  1  0  1
rails                      4  1  4  0  1
mysql                      4  1  4  0  1
TABLE

echo "$best"
