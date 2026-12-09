#!/bin/bash
LDAP="ldap://directory.carmichael.lab"
BASE="DC=carmichael,DC=local"   # base DN recuperee a la tache 2

# Schema de cet annuaire OpenLDAP (recon du DIT complet) :
#   users     -> objectClass inetOrgPerson
#   groups    -> objectClass groupOfNames
#   OUs       -> objectClass organizationalUnit
#   computers -> objectClass device


# --- 1) Nombre de comptes utilisateurs -------------------------------------
# En OpenLDAP un vrai compte porte la classe inetOrgPerson.
ldapsearch -x -H "$LDAP" -b "$BASE" "(objectClass=inetOrgPerson)" dn 2>/dev/null \
  | grep -c '^dn:'

# --- 2) Groupe qui confere REELLEMENT le pouvoir ---------------------------
# Piege : un groupe peut avoir un titre prestigieux (Administrators) mais
# n'etre rempli que de user desactives (employeeType: disabled).
# On ne garde que les groupes "admin" dont AU MOINS un membre est "active".
for g in $(ldapsearch -x -H "$LDAP" -b "$BASE" \
           "(&(objectClass=groupOfNames)(cn=*dmin*))" cn 2>/dev/null \
           | awk '/^cn:/ { print $2 }'); do
  # pour chaque membre du groupe, on extrait son uid depuis son DN
  for m in $(ldapsearch -x -H "$LDAP" -b "$BASE" "(cn=$g)" member 2>/dev/null \
             | sed -nE 's/^member: uid=([^,]+),.*/\1/p'); do
    # statut de ce membre
    status=$(ldapsearch -x -H "$LDAP" -b "$BASE" "(uid=$m)" employeeType 2>/dev/null \
             | awk '/^employeeType:/ { print $2 }')
    if [ "$status" = "active" ]; then
      echo "$g"      # premier groupe admin avec un membre actif -> c'est lui
      exit 0
    fi
  done
done
