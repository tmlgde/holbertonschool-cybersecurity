#!/bin/bash
LDAP="ldap://directory.carmichael.lab"
BASE="DC=carmichael,DC=local"   # base DN recuperee a la tache 2

# Schema de cet annuaire OpenLDAP (recon du DIT complet) :
#   users     -> objectClass inetOrgPerson
#   groups    -> objectClass groupOfNames
#   OUs       -> objectClass organizationalUnit
#   computers -> objectClass device
#
# Marqueurs de privilege selon le type d'annuaire :
#   - Active Directory : attributs memberOf, groupType, adminCount=1,
#     et groupes sensibles comme "Domain Admins".
#   - Ici (OpenLDAP) : pas de groupType / adminCount / memberOf ; on lit
#     l'attribut employeeType (active vs disabled) pour demasquer le leurre.
#   Resultat : le vrai groupe privilegie est "IT-Admins", pas le groupe-leurre
#   (type Domain Admins / Administrators) rempli de comptes disabled.

# --- 1) Count user objects (comptage des comptes utilisateurs) -------------
# En OpenLDAP un vrai compte porte la classe inetOrgPerson.
count=$(ldapsearch -x -H "$LDAP" -b "$BASE" "(objectClass=inetOrgPerson)" dn 2>/dev/null \
        | grep '^dn:' | wc -l)
printf '%s\n' "$count"

# --- 2) Groupe qui confere REELLEMENT le pouvoir ---------------------------
# Piege : un groupe peut avoir un titre prestigieux (Administrators) mais
# n'etre rempli que de comptes desactives (employeeType: disabled).
# On ne garde que les groupes "admin" dont AU MOINS un membre est "active".
for g in $(ldapsearch -x -H "$LDAP" -b "$BASE" \
           "(&(objectClass=groupOfNames)(cn=*dmin*))" cn 2>/dev/null \
           | awk '/^cn:/ { print $2 }'); do
  for m in $(ldapsearch -x -H "$LDAP" -b "$BASE" "(cn=$g)" member 2>/dev/null \
             | sed -nE 's/^member: uid=([^,]+),.*/\1/p'); do
    status=$(ldapsearch -x -H "$LDAP" -b "$BASE" "(uid=$m)" employeeType 2>/dev/null \
             | awk '/^employeeType:/ { print $2 }')
    if [ "$status" = "active" ]; then
      echo "$g"
      exit 0
    fi
  done
done
