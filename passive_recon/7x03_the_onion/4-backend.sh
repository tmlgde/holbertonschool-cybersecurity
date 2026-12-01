#!/bin/bash
# 4-backend.sh : fait parler le backend du portail, derriere le proxy nginx
base="http://portal.otono.example"
header=$(mktemp)        # fichier ou curl -D vide les en-tetes (header dump)
name=""
version=""

# 1) jeu de requetes malformees + 2) variantes de normalisation de chemin
probes=(
    "-X MEOW $base/"
    "-X DEBUG $base/"
    "-X PROPFIND $base/"
    "--path-as-is $base//"
    "--path-as-is $base/./"
    "--path-as-is $base/%2e%2e/"
    "--path-as-is $base/..%2f"
)

# 3) on vide les en-tetes avec -D, puis on inspecte les backend-only headers
#    (Server different de nginx, ou un en-tete X- : X-Powered-By, X-Frame-Options...)
for p in "${probes[@]}"; do
    curl -s -D "$header" -o /dev/null --path-as-is --max-time 5 $p 2>/dev/null
    leak=$(grep -iE '^(Server|X-[A-Za-z-]+):' "$header" \
        | grep -oiE '[a-z]+/[0-9.]+' | grep -vi '^nginx' | head -1)
    if [ -n "$leak" ]; then
        name=$(printf '%s' "$leak" | cut -d/ -f1)
        version=$(printf '%s' "$leak" | cut -d/ -f2)
        break
    fi
done

# 3b) differentiel de timing (backend plus lent que le proxy) -> stderr
ttfb=$(curl -s -o /dev/null -w '%{time_starttransfer}' --max-time 5 "$base/")
echo "timing ttfb: $ttfb" >&2

# 4) repli : identite laissee par le backend dans le corps (meta generator)
if [ -z "$name" ]; then
    gen=$(curl -s --max-time 5 "$base/" \
        | grep -oiE 'content="[a-z]+/[0-9.]+"' \
        | grep -oiE '[a-z]+/[0-9.]+' | head -1)
    name=$(printf '%s' "$gen" | cut -d/ -f1)
    version=$(printf '%s' "$gen" | cut -d/ -f2)
fi

rm -f "$header"
echo "$name"
echo "$version"
