# Enumeration Report, Driftwood
For: Ridgeline web testing team

## 1. Executive summary
Driftwood's public front end gives away enough to walk an unauthenticated
attacker from a forgotten host name to a confirmed access-control flaw. A
Host-header catch-all hides internal virtual hosts; the admin single-page app
ships its back end in its own JavaScript, including a hardcoded AWS key; the
internal REST API exposes undocumented routes and a privilege-relevant
parameter with no authorization check; and the marketing blog runs a CMS whose
exact plugin version carries a known-vulnerable history. Each finding is small
alone. Chained, they prove one surface: a single under-segmented application
whose own assets map its most sensitive back end.

## 2. Mapped surface
Virtual hosts (Host-header differential vs the catch-all):
- `admin-dev.driftwood.example` - admin/dev surface (SPA).
- `internal-api.driftwood.example` - live internal API host.
- `blog.driftwood.example` - CMS marketing site.

Content (soft-404 baseline + recursion):
- `/partner-portal/` - directory the root scan would have hidden.
- `/partner-portal/uploads/config.bak` - backup file left exposed.

API (from JS + API mapping), under `admin-dev`:
- `/api/v2/internal/exports` - GET, POST (documented, write-capable).
- `/api/v2/internal/users` - GET, undocumented (never named in the JS).
- Decoy siblings `/api/v2/internal/audit` and `/.../jobs` (empty, ignored).
- Hidden parameter `role` on `/users`: changes the response, no auth check.

Secrets / references in JS:
- Hardcoded AWS key `AKIA7DRIFTWOOD9TESTX` in lazy chunk 7.
- Fossil `/api/v1/legacy-bookings` (410 Gone) - dead, not a finding.

CMS (`blog`):
- WordPress 6.4.2; user `editor.jdoe`; plugin `booking-widget 2.3.1`
  (cross-referenced as a known-vulnerable version, auth-bypass class).

## 3. Tooling
Each script is self-contained, driven by an HTTP library, re-runnable from the
project directory:
- `1-discovery_engine.py <url>` - content discovery; baselines the soft-404 and
  keeps only responses that break its signature.
- `2-recursive_discovery.py <url>` - recurses into confirmed directories and
  infers file extensions from the observed technology.
- `3-vhost_finder.py <domain> <ip>` - finds virtual hosts by Host-header
  response differential against the catch-all.
- `4-js_recon.py <url>` - mines bundles and lazy chunks for endpoints (multiple
  patterns) and hardcoded keys.
- `5-js_triage.py <url>` - classifies internal vs external references and probes
  liveness; drops fossils (410).
- `6-api_mapper.py <api_base>` - enumerates sibling routes, their methods, and
  undocumented endpoints from response structure.
- `7-param_finder.py <endpoint>` - detects a hidden parameter by the behavioral
  change it causes.
- `8-cms_enum.py <url>` - enumerates CMS users and pins the exact plugin version,
  orchestrating a local vulnerability database.
- `9-chain.py` - walks the whole pivot end to end and confirms the flaw.

## 4. The chain
1. Discover the admin host by name: `admin-dev.driftwood.example` (vhost).
2. Mine its JavaScript for the internal API endpoint: `/api/v2/internal/users`.
3. Apply the hidden parameter `role` to that endpoint.
4. The parameter changes the response with no authorization in place ->
   CONFIRMED: missing authorization on `role` (present, not exploited).
A forgotten host name becomes a confirmed misconfiguration without a single
exploit - each link uses the output of the one before it.

## 5. Methodology and limitations
Method: baseline-and-differential throughout (soft-404, catch-all, parameter
behavior), independent logic over an HTTP library rather than wrapping a
scanner, and liveness triage to separate signal from noise. All findings were
mapped and confirmed only.

Confirmed: the virtual hosts, the undocumented `/users` endpoint, the honored
`role` parameter (behavior change), the exposed backup file, the hardcoded key,
and the vulnerable plugin version.

Identified but left unexploited (next phase): the `role` parameter looks
authorization-relevant and injectable; `config.bak` and the AWS key were not
used; the vulnerable `booking-widget 2.3.1` was not attacked.

Could still hide: routes not referenced in any JavaScript or wordlist, deeper
CMS users and plugins, and write methods (POST on `exports`) whose effects were
not exercised. The testing team should start from the confirmed chain and widen
from there.
