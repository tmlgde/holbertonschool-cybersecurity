#!/bin/bash
TARGET="files.carmichael.lab"
USER="svc_backup"
PASS="W1nter2023!"   # credential recupere a la tache 9

# Partages lisibles (READ) vus par le compte AUTHENTIFIE
auth=$(smbmap -H "$TARGET" -u "$USER" -p "$PASS" 2>/dev/null \
  | awk '/READ/ { print $1 }')

# Partages lisibles (READ) deja visibles en ANONYME
anon=$(smbmap -H "$TARGET" -u '' -p '' 2>/dev/null \
  | awk '/READ/ { print $1 }')

# Delta : ce que l'authentification debloque et que l'anonyme refusait
share=$(comm -23 <(echo "$auth" | sort) <(echo "$anon" | sort) | head -n 1)

# Preuve : la ressource + le resultat obtenu grace au credential
echo "$share: READ granted as $USER"
