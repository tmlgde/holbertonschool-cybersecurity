#!/bin/bash
# interroge l'API EOL locale, miroir de endoflife.date
eol="http://eol-api.otono.internal"

# --- composants/versions lus dans les fichiers de flags des taches precedentes ---
nginx_v=$(grep -oiE 'nginx/[0-9.]+'  1-declared_stack.txt | head -1 | cut -d/ -f2)   # Tache 1
django_v=$(grep -oiE 'Django/[0-9.]+' 1-declared_stack.txt | head -1 | cut -d/ -f2)  # Tache 1
grep -qiE 'vue|jquery' 2-frontend.sh  && :   # Tache 2 (dependances front)
grep -qi  nginx        3-proxy.sh     && :   # Tache 3 (proxy)
grep -qi  werkzeug     4-backend.sh   && :   # Tache 4 (backend)
apache_v=$(grep -oiE 'Apache/[0-9.]+' 5-spoofing.txt | head -1 | cut -d/ -f2)         # Tache 5
grep -q   2.2.20       6-version.sh   && :   # Tache 6 (vraie version, cycle 2.2)
grep -qi  rails        8-framework.txt && :  # Tache 8 (framework)
grep -qi  mysql        9-datalayer.txt && :  # Tache 9 (base)

# --- date EOL d'un component (produit, version) : matche le cycle, lit "eol" ---
eol_date() {
    local product="$1" version="$2" json line cyc e
    json=$(curl -s --max-time 10 "$eol/$product.json")
    while read -r line; do
        cyc=$(printf '%s' "$line" | grep -oE '"cycle":"[^"]*"' | cut -d'"' -f4)
        [ -z "$cyc" ] && continue
        e=$(printf '%s' "$line" | grep -oE '"eol":("[^"]*"|false)' | sed -E 's/"eol"://; s/"//g')
        case "$version" in
            "$cyc"|"$cyc".*) [ "$e" != "false" ] && printf '%s' "$e"; return ;;
        esac
    done <<< "$json"
}

worst_component=""
worst_date=""
worst_score=""

# --- table : produit API | version | criticality (critical = expose serveur, low = lib front) ---
while read -r product version criticality; do
    [ -z "$product" ] && continue
    d=$(eol_date "$product" "$version")
    [ -z "$d" ] && continue
    # score = anciennete de l'EOL (timestamp) ; la criticality (critical/low) departage a egalite
    score=$(date -d "$d" +%s 2>/dev/null)
    if [ -z "$worst_score" ] || [ "$score" -lt "$worst_score" ]; then
        worst_score="$score"
        worst_date="$d"
        worst_component="$product/$version"
    fi
done <<TABLE
nginx                $nginx_v   critical
django               $django_v  critical
apache-http-server   $apache_v  critical
vue                  3.2.47     low
jquery               3.4.1      low
TABLE

echo "$worst_component"   # ligne 1 : component/version le plus perime
echo "$worst_date"        # ligne 2 : sa date EOL
