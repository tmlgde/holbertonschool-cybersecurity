#!/usr/bin/python3
"""Point d'entrée de l'outil de reconnaissance The Cartographer."""
import argparse

from core.state import State
from core.scope import ScopeGuard
from core.orchestrator import Orchestrator
from modules.dns_module import DnsModule
from modules.subdomain_module import SubdomainModule


MODULES = {
    "dns": DnsModule,
    "subdomain": SubdomainModule,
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


if __name__ == "__main__":
    main()
