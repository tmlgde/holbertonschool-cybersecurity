#!/bin/bash
base="http://portal.otono.example"

# TRACE avec en-têtes (pour extraire le Server du proxy)
trace=$(curl -si -X TRACE --max-time 5 "$base/" 2>/dev/null)

# Corps seuls (sans -i) pour comparer la PROVENANCE des pages d'erreur
trace_body=$(curl -s -X TRACE --max-time 5 "$base/" 2>/dev/null)
notfound_body=$(curl -s --max-time 5 "$base/zzz-does-not-exist-404" 2>/dev/null)

# Sondes imposées -> stderr
opt=$(curl -s -o /dev/null -w '%{http_code}' -X OPTIONS --max-time 5 "$base/")
echo "options status: $opt" >&2
t=$(curl -s -o /dev/null -w '%{time_starttransfer}' --max-time 5 "$base/")
echo "timing ttfb: $t" >&2

# Ligne 1 : proxy, extrait de sa propre page d'erreur (TRACE)
proxy=$(echo "$trace" | grep -i '^server:' | grep -oE '[a-zA-Z]+/[0-9.]+' | head -1)

# Ligne 2 : provenance différente -> on compare les CORPS, pas les en-têtes
signal=""
if grep -qi "nginx" <<< "$trace_body" && ! grep -qi "nginx" <<< "$notfound_body"; then
    signal="error-page-provenance"
fi

echo "$proxy"
echo "$signal"
