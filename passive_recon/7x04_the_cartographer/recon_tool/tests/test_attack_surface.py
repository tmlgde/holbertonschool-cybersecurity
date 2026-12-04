"""Test du générateur de carte : état corrélé fabriqué -> JSON + résumé bien formés."""
import json

from core.state import State
from output.attack_surface import build_map


def main():
    state = State()

    # --- Asset 1 : le portail, riche (plusieurs dimensions) -> prioritaire ---
    state.add_host("10.0.0.9", hostname="portal.cartograph.example")
    state.add_service("10.0.0.9", "443", service="https", version="nginx/1.24")
    state.add_service("10.0.0.9", "8443", service="https", version="nginx/1.24")
    state.add_certificate(
        "portal.cartograph.example:443",
        hostname="portal.cartograph.example",
        san=["portal.cartograph.example", "internal-mgmt.cartograph.example"],
    )

    # --- Asset 2 : un hôte simple, peu exposé ---
    state.add_host("10.0.0.20", hostname="www.cartograph.example")
    state.add_service("10.0.0.20", "80", service="http")

    data, markdown = build_map(state)

    # --- Le JSON est bien formé ---
    assert data["count"] == 2
    assert len(data["assets"]) == 2
    json.dumps(data)        # doit être sérialisable (aucun set résiduel)

    # chaque asset porte bien tous les champs attendus
    for asset in data["assets"]:
        for champ in ("asset", "hostnames", "network", "open_services",
                      "tls", "technologies", "confidence"):
            assert champ in asset, "champ manquant: " + champ

    # le plus prioritaire (le portail, le plus exposé) est en tête
    top = data["assets"][0]
    assert "portal.cartograph.example" in top["hostnames"]
    assert "internal-mgmt.cartograph.example" in top["tls"]["sans"]

    # --- Le résumé humain est bien formé ---
    assert markdown.startswith("# Carte de surface d'attaque")
    assert "Top 5 des cibles prioritaires" in markdown
    assert top["asset"] in markdown

    print("attack-surface-ok")


if __name__ == "__main__":
    main()
