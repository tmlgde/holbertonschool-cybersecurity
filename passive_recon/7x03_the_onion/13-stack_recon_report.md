# Technical Stack Reconnaissance Report, Otono Systems
Prepared by: Junior Reconnaissance Specialist, Vanguard Security
For: Otono engineering and Series C technical due diligence
Date: 2026-12-02

## 1. Executive summary

Vanguard Security was mandated to fingerprint Otono's public and semi-public
infrastructure ahead of the Series C technical due diligence. After fifteen
years, three acquisitions and two migrations, the estate is stratified into
five layers: a modern honest facade, a half-modernised proxy tier over older
application servers, a tier that lies cosmetically in its headers, forgotten
legacy services declared nowhere, and the aggregate danger they create.

The single most dangerous finding is an Apache 2.2 web server, end-of-life
since 2017-07-11, hidden on legacy.otono.example behind a Server header that
falsely announces nginx/1.25.3. It is the top priority for the vulnerability
analysis team (apache-http-server/2.2.15:Layer3).

A second material risk is forgotten.otono.example, an undeclared Ruby on Rails
synchronisation service on MySQL, load-balanced and unmonitored, discovered
only through indirect traces.

Every finding below carries an honest confidence level: certain (confirmed
directly), probable (converging behavioural signals), or uncertain (a single
weak signal). One apparent PHP indicator was reviewed and excluded as a false
positive (see section 6).

## 2. Stack mapped by layer

### 2.1 Layer 1, the facade
- Corporate site otono.example: nginx/1.18.0 serving a static site (generator
  "Otono Static Site"). Confidence: certain.
- Customer portal portal.otono.example: nginx/1.18.0 fronting a Django/4.2.11
  application. Confidence: certain.
- Front-end dependencies: jQuery 3.4.1 and Vue 3.2.47 are actually loaded; Vue
  is declared 3.3.4 but loads 3.2.47 (version dissonance). Other declared libs:
  bootstrap, lodash, axios, chart.js, dompurify, moment. Confidence: certain
  for the loaded versions.

### 2.2 Layer 2, the half-modernised
- A two-year-old reverse proxy (nginx/1.18.0) sits in front of older
  application servers on the portal. Confidence: probable (error-page
  provenance: TRACE and 404 responses differ in origin).
- The portal backend application server is Werkzeug. Confidence: probable
  (default Werkzeug 405 error page).
- api.otono.example exposes a JSON API (service "otono-api") behind
  nginx/1.25.3, backed by a Flask/Werkzeug application. Confidence: probable.

### 2.3 Layer 3, the cosmetic lie
- legacy.otono.example advertises Server: nginx/1.25.3, but the technology is
  actually Apache. The spoof is caught by three converging signals: the 404
  ServerSignature naming Apache/2.2.15 (CentOS), an inode-size-mtime ETag, and
  an HTML 2.0 DOCTYPE error page. Confidence: certain.
- The announced Apache version 2.2.15 is itself false. The ByteRange / Apache
  Killer bug (CVE-2011-3192, fixed in 2.2.20) is absent, which places the true
  version at >= 2.2.20. Confidence: probable.

### 2.4 Layer 4, the forgotten
- forgotten.otono.example is an undeclared legacy synchronisation service,
  found only through indirect traces (old JS reference, DNS, live response).
  Confidence: probable.
- Its framework is Ruby on Rails, language Ruby, deduced from the _session_id
  cookie, the X-Runtime header and the Rails.root routing error.
  Confidence: certain.
- Its database engine is MySQL (Mysql2::Error ERROR 1054 (42S22)); the service
  is load-balanced across node-a / node-b (X-Served-By rotation).
  Confidence: probable.

### 2.5 Layer 5, the danger
- End-of-life inventory: the most dangerously outdated component is
  apache-http-server/2.2.15, end-of-life 2017-07-11. nginx 1.18 (EOL
  2021-04-20) and Django 4.2 (EOL 2026-04-01) are also past end-of-life.
- Prioritised attack surface: the single highest-priority target is
  apache-http-server/2.2.15:Layer3, by a composite of exposure, criticality,
  EOL status and true-version recency.

## 3. Spoofing and forgotten-service discoveries

The Layer 3 spoof (legacy.otono.example) is the clearest demonstration that a
declaration is a claim, not a fact. The Server header was rewritten to
nginx/1.25.3, but the operator left ServerSignature enabled, so the Apache
identity and the CentOS OS token leak in every error page; the ETag format and
the HTML 2.0 DOCTYPE error page corroborate it.

The Layer 4 discovery (forgotten.otono.example) shows the danger of shadow IT:
a comment in old portal JavaScript referenced a legacy /sync box; the subdomain
resolves but is linked from nothing; its live responses carry Rails signatures.
Three independent traces converge on a single undeclared, still-running service.

## 4. End-of-life and prioritised attack surface

Each discovered component was cross-referenced against endoflife.date (local
mirror). The ranking by EOL recency and criticality puts Apache 2.2 first: it
is exposed, server-critical, nine years past end-of-life, and its true version
contradicts its banner. It is the one target the vulnerability team should
verify first.

## 5. Methodology

The descent produced twelve task deliverables, each a verifiable step:
1-declared_stack.txt, 2-frontend.sh, 3-proxy.sh, 4-backend.sh, 5-spoofing.txt,
6-version.sh, 7-forgotten.txt, 8-framework.txt, 9-datalayer.txt, 10-eol.sh,
11-surface.sh, 12-validation.txt. The method throughout: never trust a
declaration, verify it by behaviour, and corroborate with at least three
converging signals before recording a finding. All probing stayed within the
rules of engagement (moderate-rate fingerprinting, bounded malformed requests,
no exploitation).

## 6. Limitations and uncertainty

Findings marked probable rest on behavioural inference, not direct confirmation,
and should be validated with internal access. Versions behind the proxies could
not always be read directly. One apparent technology was excluded: the corporate
site otono.example returns a stale X-Powered-By: PHP/7.4.3 header, but a .php
request returns 404, no PHPSESSID cookie is set, and the site is an nginx
static-server. The PHP indicator points to no actual PHP backend and is
therefore a false positive, excluded from this report.

## Appendix A: Findings index

| Task | Deliverable | Finding | Confidence |
| 1 | 1-declared_stack.txt | Corporate site + portal, nginx/1.18.0, Django/4.2.11 | certain |
| 2 | 2-frontend.sh | Front-end deps; Vue dissonance 3.3.4 vs 3.2.47; jQuery 3.4.1 | certain |
| 3 | 3-proxy.sh | Reverse proxy nginx/1.18.0 (error-page provenance) | probable |
| 4 | 4-backend.sh | Backend application server Werkzeug | probable |
| 5 | 5-spoofing.txt | Server nginx/1.25.3 spoofed; actual Apache/2.2.15 | certain |
| 6 | 6-version.sh | Apache true version >= 2.2.20 | probable |
| 7 | 7-forgotten.txt | Undeclared service forgotten.otono.example | probable |
| 8 | 8-framework.txt | Ruby on Rails / Ruby | certain |
| 9 | 9-datalayer.txt | MySQL; load-balanced (X-Served-By) | probable |
| 10 | 10-eol.sh | Most outdated: apache-http-server/2.2.15, EOL 2017-07-11 | certain |
| 11 | 11-surface.sh | Top priority: apache-http-server/2.2.15:Layer3 | probable |
| 12 | 12-validation.txt | False positive excluded: PHP (stale X-Powered-By) | certain |
