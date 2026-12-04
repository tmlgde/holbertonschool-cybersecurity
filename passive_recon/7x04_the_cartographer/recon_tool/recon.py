#!/usr/bin/python3
"""Point d'entrée de l'outil de reconnaissance The Cartographer."""
import argparse

from core.state import State
from core.scope import ScopeGuard
from core.orchestrator import Orchestrator
from modules.dns_module import DnsModule
from modules.subdomain_module import SubdomainModule
from modules.portscan_module import PortscanModule
from modules.http_fingerprint import HttpFingerprintModule
from modules.tls_module import TlsModule


MODULES = {
    "dns": DnsModule,
    "subdomain": SubdomainModule,
    "portscan": PortscanModule,
    "http": HttpFingerprintModule,
    "tls": TlsModule,
}


def collect(name, chosen):
    """Ajoute le module et ses dépendances à l'ensemble 'chosen'."""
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


def main():
    parser = argparse.ArgumentParser(description="The Cartographer recon tool")
    parser.add_argument("--domain", required=True)
    parser.add_argument("--module")
    args = parser.parse_args()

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


def print_portscan_flags(state, domain):
    """Affiche les 2 flags du scan de ports."""
    # Ports « classiques » attendus sur un serveur web normal.
    # Tout ce qui sort de là = interface de gestion sur port non-standard.
    PORTS_COURANTS = {"80", "443", "22", "25", "53"}

    # --- Flag 1 : une interface d'admin sur un port non-standard ---
    for (host, port), svc in state.services.items():
        if port not in PORTS_COURANTS:
            print(host + ":" + port)
            break

    # --- Flag 2 : service/version du portail client ---
    portail = "portal." + domain
    for (host, port), svc in state.services.items():
        if host == portail:
            service = svc.get("service", "")
            version = svc.get("version", "")
            print(service + "/" + version)
            break

def print_http_flags(state, domain):
    """Affiche les 2 flags du module HTTP."""
    portail = "portal." + domain
    tech = state.technologies.get(portail, {})
    print(tech.get("server", ""))       # flag 1 : serveur/version
    print(tech.get("framework", ""))    # flag 2 : frameworkdef print_tls_flags(state, domain):
    """Affiche les 2 flags du module TLS."""
    portail = "portal." + domain

    # --- Flag 1 : un SAN interne du certificat du portail ---
    for cle, cert in state.certificates.items():
        if cert.get("host") != portail:
            continue
        for san in cert.get("san", []):
            if any(m in san for m in TlsModule.INTERNAL_MARKERS):
                print(san)
                break
        break

    # --- Flag 2 : un host:port avec certif auto-signé (ou no-self-signed) ---
    trouve = "no-self-signed"
    for cle, cert in state.certificates.items():
        if cert.get("self_signed"):
            trouve = cle
            break
    print(trouve)

if __name__ == "__main__":
    main()
