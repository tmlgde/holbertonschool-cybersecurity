#!/bin/bash
# Carte des permissions SMB : isole le partage READ anormal (hors "public" legitime).
# Partages administratifs par defaut a exclure : ADMIN$ C$ IPC$ print$ NETLOGON SYSVOL
smbmap -H files.carmichael.lab -u '' -p '' 2>/dev/null \
  | grep -i 'READ' \
  | awk '{ print $1 }' \
  | grep -vE 'ADMIN\$|C\$|IPC\$|print\$|NETLOGON|SYSVOL' \
  | grep -vw public \
  | head -n 1
