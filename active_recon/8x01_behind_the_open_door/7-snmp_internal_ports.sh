#!/bin/bash
# Les tables TCP standard (TCP-MIB) ne montrent pas ce service : postgres ecoute
# sur 127.0.0.1 (loopback), donc invisible depuis un scan externe. Mais un script
# "extend" NET-SNMP nomme "listening" publie la liste des sockets internes -> la fuite est la.
TARGET="monitor.carmichael.lab"
COMMUNITY="private"

# On capture TOUT le MIB d'abord (evite l'auto-contamination par notre propre grep)
mib=$(snmpwalk -v2c -c "$COMMUNITY" "$TARGET" .1 2>/dev/null)

# On isole la ligne en ecoute (listening) sur le loopback, puis on recolle en service/port
printf '%s\n' "$mib" \
  | grep -oE 'tcp[[:space:]]+127\.0\.0\.1:[0-9]+[[:space:]]+LISTEN[[:space:]]+[a-z]+' \
  | head -n 1 \
  | awk '{ split($2, a, ":"); print $4 "/" a[2] }'
