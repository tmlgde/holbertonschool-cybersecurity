# NSE Assessment Report, Talvi Systems
For: Ridgeline engagement team

## 1. Executive summary

Talvi exposes three management surfaces: a web console (8080/tcp), an HTTPS
backport gateway (8443/tcp), and a bespoke line-oriented management service
(9700/tcp). The decisive findings came from 9700, which does not speak HTTP and
is therefore invisible to Nmap's built-in `http-*` and generic banner scripts.
Custom NSE tooling spoke the protocol directly, confirmed **behaviourally** an
unauthenticated command interface on 9700, and audited two valid credential
pairs against it. A post-scan consolidation script then tied these pieces into a
single conclusion no individual script would surface: a confirmed command
interface plus valid credentials equals a full management-access path.

The built-in scripts would, at best, have reported open ports and a TLS banner
on 8443. They would have missed the 9700 protocol entirely, produced no
behavioural confirmation of the command interface, and could have raised a
version-only false positive on 8443 that our behavioural probe shows is likely
already patched.

## 2. The scripts

| # | File | Library / pattern | How to re-run |
|---|------|-------------------|---------------|
| 1 | `1-modify_detect.nse` | `shortport` + `http` header read; `string.find`/`match`; `stdnse.output_table` | `nmap -sT -Pn --script ./1-modify_detect.nse -p 8080 talvi.example` |
| 2 | `2-svc_discovery.nse` | raw socket (`new_socket`/`connect`/`send`/`receive_lines`) | `nmap -sT -Pn --script ./2-svc_discovery.nse -p 9700 talvi.example` |
| 3 | `3-talvi_version.nse` | raw socket + `nmap.set_port_version`; writes `nmap.registry.talvi.version` | `nmap -sT -Pn --script ./3-talvi_version.nse -p 9700 talvi.example` |
| 4 | `4-talvi_vuln.nse` | `vulns` library + behavioural probe; writes `nmap.registry.talvi.vuln` | `nmap -sT -Pn --script ./4-talvi_vuln.nse -p 9700 talvi.example` |
| 5 | `5-vuln_state.nse` | `vulns` + `http.get` + raw SSL socket probe | `nmap -sT -Pn --script ./5-vuln_state.nse -p 8443 talvi.example` |
| 6 | `6-brute_driver.nse` | `brute` Driver + `creds`/`unpwdb`; writes `nmap.registry.talvi.cred` | `nmap -sT -Pn --script ./6-brute_driver.nse --script-args userdb=wordlists/task6-users.txt,passdb=wordlists/task6-passwords.txt -p 9700 talvi.example` |
| 7 | `7-brute_lockout.nse` | `brute` Driver, lockout-aware back-off (reads server `remaining`) | `nmap -sT -Pn --script ./7-brute_lockout.nse --script-args userdb=wordlists/task7-users.txt,passdb=wordlists/task7-passwords.txt -p 9700 talvi.example` |
| 8 | `8-consolidate.nse` | `postrule` reading `nmap.registry.talvi` | run 3, 4, 6 and 8 together (see §3) |

## 3. Findings

**Services fingerprinted**
- 8080/tcp — web management console, build tag `TALVI-MGMT-1.4` (`X-Talvi-Build` header).
- 8443/tcp — HTTPS backport gateway, `Server: Talvi-Gateway/4.2.0`.
- 9700/tcp — bespoke line-oriented management protocol, `Talvi Management Service 2.1.7`.

**Vulnerability confirmed**
- 9700/tcp — unauthenticated command interface. `VULN-CHECK` returns
  `PRIVILEGED-PROBE accepted-without-auth` while executing nothing
  (`NO-COMMAND-EXECUTED`). State: **VULN**.

**Credentials audited** (recovered, not used beyond authentication)
- `svc-monitor:Spring2023!` — via `6-brute_driver.nse`.
- `backup-admin:Tallinn#2022` — via `7-brute_lockout.nse`, recovered without
  tripping the 5-attempt / 60-second lockout.

**Consolidated result** (post-scan, scripts 3 + 4 + 6 + 8 run together):
