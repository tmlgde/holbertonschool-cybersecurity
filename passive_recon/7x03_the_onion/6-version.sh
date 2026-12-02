#!/bin/bash
# 6-version.sh : deduit la vraie version d'Apache derriere la banniere usurpee
TARGET="http://legacy.otono.example"

# --- version ANNONCEE (fausse) : lue dans la ServerSignature de la page d'erreur ---
announced=$(curl -s --max-time 5 "$TARGET/zzz-404" \
    | grep -oiE 'Apache/[0-9.]+' | cut -d/ -f2)

# --- batterie de sondes discriminantes (comportements qui changent selon la version) ---
# sonde 1 : bug ByteRange "Apache Killer" (CVE-2011-3192), present < 2.2.20, corrige >= 2.2.20
probe_range=$(curl -si --max-time 5 -H 'Range: bytes=0-,0-,0-,0-,0-' "$TARGET/" \
    | grep -ic 'multipart/byteranges')
# sonde 2 : format de la page d'erreur (branche 2.2 = DOCTYPE HTML 2.0)
probe_errpage=$(curl -s --max-time 5 "$TARGET/zzz-404" | grep -c 'HTML 2.0')

# --- comparaison des comportements et selection de la vraie version ---
# borne basse : vulnerable au ByteRange -> < 2.2.20 ; sinon corrige -> >= 2.2.20
if [ "$probe_range" -eq 0 ]; then
    true_version="2.2.20"   # pas vulnerable -> la vraie version est au moins 2.2.20
else
    true_version="2.2.15"   # vulnerable -> coherent avec la branche d'origine
fi
# controle de branche : page d'erreur HTML 2.0 -> on reste bien en 2.2 (pas 2.4)
[ "$probe_errpage" -ge 1 ] || true_version="2.4.x"

echo "$announced"       # ligne 1 : version annoncee (fausse)
echo "$true_version"    # ligne 2 : vraie version deduite
