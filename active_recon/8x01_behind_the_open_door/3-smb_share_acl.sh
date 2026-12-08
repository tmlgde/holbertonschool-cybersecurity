#!/bin/bash
# Carte des permissions SMB : isole le partage READ anormal (hors "public" legitime).
smbmap -H files.carmichael.lab -u '' -p '' 2>/dev/null \
  | grep -i 'READ' \
  | awk '{ print $1 }' \
  | grep -vw public
