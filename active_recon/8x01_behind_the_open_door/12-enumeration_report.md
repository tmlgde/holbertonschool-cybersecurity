# Enumeration Report, Carmichael & West LLP
For: Ridgeline engagement team

## 1. Executive summary
Carmichael & West LLP exposes four network services (SMB, SNMP, LDAP, a web
app) that, taken together, let an unauthenticated attacker move from zero
access to an authenticated read of confidential client data. Anonymous probes
alone reveal the Windows domain (CARMICHAEL), the LDAP base DN, a weak SNMP
community, and a readable backup share. That share leaks the SNMP community,
SNMP leaks a service password, and LDAP leaks a second cleartext credential
tied to a privileged service account (svc_backup, member of IT-Admins).
Replaying that credential over SMB opens the `clientmatters` share that
anonymous access refused. A single under-managed service account plus careless
cleartext notes collapse the firm's perimeter.

## 2. Per-protocol findings (SMB, SNMP, LDAP)
SMB (files.carmichael.lab, 445):
- Null session allowed: shares enumerable with no credentials; `public`
  listable; domain name = CARMICHAEL.
- `backups` readable anonymously; its contents leak `SNMP_COMMUNITY="private"`.
- RID cycling exposes the service account `CARMICHAEL\svc_backup`; domain
  minimum password length = 8.

SNMP (monitor.carmichael.lab, 161/udp):
- Community string `private` recovered by brute force (onesixtyone).
- A NET-SNMP "extend" script leaks a process-argument password `Pr0d!Backup#9`.
- The "listening" extend discloses an internally-bound service invisible to an
  external scan: `postgresql/5432` on 127.0.0.1 (loopback).

LDAP (directory.carmichael.lab, 389):
- Anonymous bind allowed; base DN `DC=carmichael,DC=local`; 214 user objects.
- Privileged group is `IT-Admins`; the prestigious-looking `Administrators`
  holds only a disabled decoy (svc_oldadmin, employeeType: disabled).
- A user `description` field stores a live cleartext credential:
  `svc_backup:W1nter2023!`.

## 3. Consolidated organizational picture
Correlating the three protocols around one identity (see `10-correlate.py`):
**svc_backup holds IT-Admins membership and one cleartext password reused
across SMB, SNMP and LDAP.** No single protocol stated this; the join did.
svc_backup is the firm's weakest high-value pivot: a privileged, service-tier
account whose password is written where low-privilege enumeration can read it.

## 4. The enumeration chain
1. Anonymous SMB -> `backups` readable -> leaks `SNMP_COMMUNITY="private"`.
2. SNMP with `private` -> leaks `Pr0d!Backup#9` and the internal postgres:5432.
3. Anonymous LDAP -> `svc_backup:W1nter2023!` in a description + IT-Admins
   membership.
4. Correlation -> svc_backup is the same entity across all three protocols.
5. Authenticated SMB as svc_backup -> `clientmatters: READ granted` — the
   confidential share anonymous access had refused.
The leak (a cleartext note) became a key (a valid credential), and the key
bought access (client matters).

## 5. Methodology
Each script is self-contained and reproducible from the project directory:
- `1-smb_null_session.sh` — null-session share + domain enum (smbclient -N,
  rpcclient lsaquery).
- `2-snmp_ldap_unauth.sh` — SNMP community brute (onesixtyone) + LDAP base DN
  (ldapsearch RootDSE).
- `3-smb_share_acl.sh` — anonymous share ACL map (smbmap) -> readable
  non-public share.
- `4-smb_rid_cycle.sh` — SID + RID cycling (rpcclient lookupsids loop) ->
  svc_backup; getdompwinfo -> min password length.
- `5-smb_share_loot.sh` — recursive download of `backups` (smbclient mget) then
  grep for secrets.
- `6-snmp_mib_walk.sh` — full MIB walk (snmpwalk .1), capture-then-parse for a
  leaked --password argument.
- `7-snmp_internal_ports.sh` — same walk, parse the "listening" extend for the
  loopback-bound port.
- `8-ldap_dump.sh` — ldapsearch user count + privileged group chosen by member
  status (employeeType).
- `9-ldap_description_hunt.sh` — ldapsearch description across users, extract
  the user:password token.
- `10-correlate.py` — reads findings/, normalizes and joins the entity, prints
  the consolidated fact.
- `11-auth_pivot.sh` — authenticated smbmap minus anonymous smbmap -> the share
  the credential unlocks.

## 6. Limitations
What we listed but never opened, and why it matters:
- `clientmatters` and `legal-templates`: confirmed READ as svc_backup, but
  contents were not exfiltrated — review them for further secrets and client
  PII.
- PostgreSQL on 127.0.0.1:5432: identified via SNMP but not reached; bound to
  loopback, it needs on-host access or a pivot (likely a store of case data).
- Web app on 8080 and ports 199/3000/3001: seen listening, not assessed.
- LDAP `device` (computer) objects: counted, not fingerprinted.
Each is a reachable next step this phase scoped out; svc_backup may extend to
them, so credential rotation and removal of cleartext secrets should precede
any claim that the exposure is contained.
