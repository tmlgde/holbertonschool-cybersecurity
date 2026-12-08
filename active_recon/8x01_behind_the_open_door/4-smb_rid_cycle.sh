#!/bin/bash
# Enumeration des comptes du domaine (RID) + politique de mot de passe.
TARGET="files.carmichael.lab"

# le compte de service (prefixe svc_)
svc=$(rpcclient -U "" -N "$TARGET" -c "enumdomusers" 2>/dev/null \
  | sed -nE 's/^user:\[([^]]+)\].*/\1/p' \
  | grep '^svc_' \
  | head -n 1)

# le domaine (via LSA)
DOMAIN=$(rpcclient -U "" -N "$TARGET" -c "lsaquery" 2>/dev/null \
  | awk -F': ' '/Domain Name:/ { print $2 }')

# ligne 1 : DOMAIN\compte
echo "${DOMAIN}\\${svc}"

# ligne 2 : longueur minimale du mot de passe
rpcclient -U "" -N "$TARGET" -c "getdompwinfo" 2>/dev/null \
  | awk -F': ' '/min_password_length/ { print $2 }'
