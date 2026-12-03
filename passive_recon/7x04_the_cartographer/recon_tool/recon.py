#!/usr/bin/python3
"""Point d'entrée de l'outil de reconnaissance The Cartographer."""
import argparse

from core.state import State
from core.scope import ScopeGuard
from core.orchestrator import Orchestrator
from modules.dns_module import DnsModule


def main():
    parser = argparse.ArgumentParser(description="The Cartographer recon tool")
    parser.add_argument("--domain", required=True)
    parser.add_argument("--module")
    args = parser.parse_args()

    scope = ScopeGuard(args.domain)
    state = State()
    state.target = args.domain

    orch = Orchestrator(scope=scope)
    orch.register(DnsModule())
    orch.run(state)

    if args.module == "dns":
        record = state.domains.get(args.domain, {})
    print(record.get("primary_ns", ""))
    for part in record.get("spf", "").split():
        if part.startswith("include:"):
            print(part)
    for srv in record.get("srv", []):
        print(srv)


if __name__ == "__main__":
    main()
