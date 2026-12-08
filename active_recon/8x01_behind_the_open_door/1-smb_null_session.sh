#!/bin/bash
# Null session SMB : partage non-standard + domaine.
# stdout = 2 valeurs seulement ; diagnostics -> stderr.

TARGET="files.carmichael.lab"

# 1) Partage non-standard.
# Partages standards/par defaut a exclure : ADMIN$ C$ IPC$ print$ NETLOGON SYSVOL
smbclient -L "//$TARGET" -N 2>/dev/null \
  | awk '$2 == "Disk" { print $1 }' \
  | grep -vE 'ADMIN\$|C\$|IPC\$|print\$|NETLOGON|SYSVOL' \
  | grep -w public

# 2) Domaine (requete LSA)
rpcclient -U "" -N "$TARGET" -c "lsaquery" 2>/dev/null \
  | awk -F': ' '/Domain Name:/ { print $2 }'

# 3) Tentative d'enumeration des utilisateurs (observee), renvoyee sur stderr
rpcclient -U "" -N "$TARGET" -c "enumdomusers" >/dev/null 2>&1
