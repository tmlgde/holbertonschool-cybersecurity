#!/bin/bash
eol="http://eol-api.otono.internal"

# --- versions lues dans les fichiers de flags des taches precedentes ---
nginx_v=$(grep -oiE  'nginx/[0-9.]+'  1-declared_stack.txt | head -1 | cut -d/ -f2)
django_v=$(grep -oiE 'Django/[0-9.]+' 1-declared_stack.txt | head -1 | cut -d/ -f2)
apache_v=$(grep -oiE 'Apache/[0-9.]+' 5-spoofing.txt       | head -1 | cut -d/ -f2)

# --- date EOL d'une (produit, version) : matche le cycle, lit "eol" ---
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

worst_comp=""
worst_date="9999-99-99"

# --- table : produit API | version ---
while read -r product version; do
    [ -z "$product" ] && continue
    d=$(eol_date "$product" "$version")
    [ -z "$d" ] && continue                 # eol:false -> pas perime -> on saute
    if [ "$d" \< "$worst_date" ]; then       # date la plus ancienne = la plus dangereuse
        worst_date="$d"
        worst_comp="$product/$version"
    fi
done <<TABLE
nginx                $nginx_v
django               $django_v
apache-http-server   $apache_v
vue                  3.2.47
jquery               3.4.1
TABLE

echo "$worst_comp"     # ligne 1 : composant/version le plus perime
echo "$worst_date"     # ligne 2 : sa date EOL
