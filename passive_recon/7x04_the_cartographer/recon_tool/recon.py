#!/usr/bin/python3
"""Point d'entree de l'outil de reconnaissance The Cartographer."""
import argparse
import re
import sys

import dns.resolver

from core.state import State
from core.scope import ScopeGuard
from core.orchestrator import Orchestrator
from modules.dns_module import DnsModule
from modules.subdomain_module import SubdomainModule
from modules.portscan_module import PortscanModule
from modules.http_fingerprint import HttpFingerprintModule
from modules.tls_module import TlsModule
from output.attack_surface import write_map
from core.correlation import correlate


MODULES = {
    "dns": DnsModule,
    "subdomain": SubdomainModule,
    "portscan": PortscanModule,
    "http": HttpFingerprintModule,
    "tls": TlsModule,
}


def collect(name, chosen):
    """Ajoute le module et ses dependances a l'ensemble 'chosen'."""
    if name in chosen:
        return
    for dep in MODULES[name].dependencies:
        collect(dep, chosen)
    chosen.add(name)


def print_dns_flags(state, domain):
    """Affiche les 3 flags du module DNS."""
    record = state.domains.get(domain, {})
    print(record.get("primary_ns", ""))
    for part in record.get("spf", "").split():
        if part.startswith("include:"):
            print(part)
    for srv in record.get("srv", []):
        print(srv)


def print_subdomain_flags(state, domain):
    """Affiche les 2 flags du module sous-domaines."""
    record = state.domains.get(domain, {})
    print(record.get("internal_subdomain", ""))
    print(record.get("wildcard_ip", "no-wildcard"))


def print_portscan_flags(state, domain):
    """Affiche les 2 flags du scan de ports."""
    PORTS_COURANTS = {"80", "443", "22", "25", "53"}
    for (host, port), svc in state.services.items():
        if port not in PORTS_COURANTS:
            print(host + ":" + port)
            break
    portail = "portal." + domain
    for (host, port), svc in state.services.items():
        if host == portail:
            print(svc.get("service", "") + "/" + svc.get("version", ""))
            break


def print_http_flags(state, domain):
    """Affiche les 2 flags du module HTTP."""
    portail = "portal." + domain
    server = state.technologies.get((portail, "server"), {}).get("version", "")
    framework = state.technologies.get((portail, "framework"), {}).get("version", "")
    print(server)
    print(framework)


def print_tls_flags(state, domain):
    """Affiche les 2 flags du module TLS."""
    portail = "portal." + domain
    for cle, cert in state.certificates.items():
        if cert.get("hostname") != portail:
            continue
        for san in cert.get("san", []):
            if any(m in san for m in TlsModule.INTERNAL_MARKERS):
                print(san)
                break
        break
    trouve = "no-self-signed"
    for cle, cert in state.certificates.items():
        if cert.get("self_signed"):
            trouve = cle
            break
    print(trouve)


def _top_endpoint(record):
    """L'asset prioritaire sous forme host:port (ou host si pas de port)."""
    ports = sorted(svc.split("/")[0] for svc in record["open_services"])
    if not ports:
        return record["asset"]
    for p in ports:
        if p not in ("80", "443", "22", "25", "53"):
            return record["asset"] + ":" + p
    return record["asset"] + ":" + ports[0]


def _most_outdated(records):
    """La techno la plus obsolete (plus petite version) : technology/version."""
    tokens = []
    for r in records:
        for v in r.get("versions", []):
            tokens.append(v)
        for tech, ver in r.get("technologies", {}).items():
            if ver:
                tokens.append(tech + "/" + ver)
    tokens = [t for t in tokens if re.search(r"\d", t)]
    if not tokens:
        return ""

    def version_key(token):
        version = token.rsplit("/", 1)[-1]
        return [int(n) for n in re.findall(r"\d+", version)]

    return min(tokens, key=version_key)


def print_full_run_flags(state):
    """Genere la carte et affiche les 3 flags du run complet."""
    # Etape de correlation explicite (fusion des trouvailles en assets)
    assets = correlate(state)
    data, markdown = write_map(state)
    records = data["assets"]
    # Ligne 1 : l'asset le plus prioritaire (highest priority target)
    if records:
        print(_top_endpoint(records[0]))
    else:
        print("")
    # Ligne 2 : la techno la plus obsolete surfacee par les modules
    print(_most_outdated(records))
    # Ligne 3 : nombre d'assets correles (in-scope) dans la carte
    print(len(assets))


def _domain_resolves(domain):
    """Verifie que le domaine resout (A ou AAAA)."""
    for rdtype in ("A", "AAAA"):
        try:
            if dns.resolver.resolve(domain, rdtype):
                return True
        except Exception:
            continue
    return False


def main():
    parser = argparse.ArgumentParser(description="The Cartographer recon tool")
    parser.add_argument("--domain", required=True)
    parser.add_argument("--module")
    args = parser.parse_args()

    # Edge case: non-resolving domain -> clear handled error message, clean exit (no stack trace)
    if not _domain_resolves(args.domain):
        print("Erreur : le domaine '" + args.domain + "' ne resout pas.",
              file=sys.stderr)
        sys.exit(1)

    scope = ScopeGuard(args.domain)
    state = State()
    state.target = args.domain

    chosen = set()
    if args.module:
        collect(args.module, chosen)
    else:
        chosen = set(MODULES)

    orch = Orchestrator(scope=scope)
    for name in chosen:
        orch.register(MODULES[name]())
    orch.run(state)

    if args.module == "dns":
        print_dns_flags(state, args.domain)
    elif args.module == "subdomain":
        print_subdomain_flags(state, args.domain)
    elif args.module == "portscan":
        print_portscan_flags(state, args.domain)
    elif args.module == "http":
        print_http_flags(state, args.domain)
    elif args.module == "tls":
        print_tls_flags(state, args.domain)
    else:
        print_full_run_flags(state)


if __name__ == "__main__":
    main()
