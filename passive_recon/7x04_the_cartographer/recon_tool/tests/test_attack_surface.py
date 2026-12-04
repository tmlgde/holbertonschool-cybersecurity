"""Test du generateur de carte : etat correle fabrique -> JSON + resume bien formes."""
import json
import os

from core.state import State
from output.attack_surface import write_map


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

    # --- Asset 2 : un hote simple, peu expose ---
    state.add_host("10.0.0.20", hostname="www.cartograph.example")
    state.add_service("10.0.0.20", "80", service="http")

    # On ecrit reellement les 2 artefacts sur disque.
    json_path = "attack_surface.json"
    md_path = "attack_surface.md"
    data, markdown = write_map(state, json_path, md_path)

    # --- Validation du JSON (relu depuis le disque) ---
    assert os.path.exists(json_path)
    with open(json_path) as f:
        charge = json.load(f)              # doit parser -> JSON valide
    assert charge["count"] == 2
    assert len(charge["assets"]) == 2
    for asset in charge["assets"]:
        for champ in ("asset", "hostnames", "network", "open_services",
                      "versions", "tls", "technologies", "confidence"):
            assert champ in asset, "champ manquant: " + champ
    top = charge["assets"][0]
    assert "portal.cartograph.example" in top["hostnames"]
    assert "internal-mgmt.cartograph.example" in top["tls"]["sans"]

    # --- Validation du Markdown (relu depuis le disque) ---
    assert os.path.exists(md_path)
    with open(md_path) as f:
        contenu = f.read()
    assert contenu.startswith("# Carte de surface d'attaque")
    assert "Top 5 des cibles prioritaires" in contenu
    assert "justification" in contenu
    assert top["asset"] in contenu

    print("attack-surface-ok")


if __name__ == "__main__":
    main()
