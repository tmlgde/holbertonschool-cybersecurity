#!/bin/bash
# 4-backend.sh — fait parler le backend du portail, derrière le proxy nginx
base="http://portal.otono.example"

name=""
version=""

# 1) jeu de requêtes malformées + 2) variantes de normalisation de chemin
probes=(
    "-X MEOW $base/"                 # méthode inconnue
    "-X DEBUG $base/"                # méthode non standard
    "-X PROPFIND $base/"             # méthode WebDAV
    "--path-as-is $base//"           # double slash
    "--path-as-is $base/./"          # répertoire courant
    "--path-as-is $base/%2e%2e/"     # remontée encodée
    "--path-as-is $base/..%2f"       # slash encodé
)

# 3a) inspection des en-têtes backend-only : un Server: qui n'est PAS nginx
for p in "${probes[@]}"; do
    resp=$(curl -si --path-as-is --max-time 5 $p 2>/dev/null)
    s=$(printf '%s' "$resp" | grep -i '^server:' \
        | grep -oiE '[a-z]+/[0-9.]+' | grep -vi '^nginx' | head -1)
    if [ -n "$s" ]; then
        name=$(printf '%s' "$s" | cut -d/ -f1)
        version=$(printf '%s' "$s" | cut -d/ -f2)
        break
    fi
done

# 3b) différentiel de timing (backend plus lent que le proxy) -> stderr
ttfb=$(curl -s -o /dev/null -w '%{time_starttransfer}' --max-time 5 "$base/")
echo "ttfb: $ttfb" >&2

# 4) repli : identité laissée par le backend dans le corps (meta generator)
if [ -z "$name" ]; then
    gen=$(curl -s --max-time 5 "$base/" \
        | grep -oiE 'content="[a-z]+/[0-9.]+"' \
        | grep -oiE '[a-z]+/[0-9.]+' | head -1)
    name=$(printf '%s' "$gen" | cut -d/ -f1)
    version=$(printf '%s' "$gen" | cut -d/ -f2)
fi

echo "$name"       # ligne 1 : nom
echo "$version"    # ligne 2 : version
