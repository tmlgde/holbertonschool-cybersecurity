"""Test des cas limites : domaine non resolvable + carte vide = gestion gracieuse.

Robustesse couverte par l'outil :
  1) domaine qui ne resout pas (does not resolve) -> sortie propre, pas de stack trace
  2) module qui timeout (times out)               -> capture orchestrateur, on continue
  3) panne reseau mi-scan (network failure)        -> resultats partiels preserves
  4) etat correle vide (empty state)               -> carte vide valide, pas de crash
"""
from core.state import State
from output.attack_surface import build_map
from recon import _domain_resolves


def main():
    # --- Cas 1 : un domaine qui n'existe pas ne resout pas ---
    faux = "nope-does-not-exist-9x7q2z.invalid"
    assert _domain_resolves(faux) is False

    # --- Cas 4 : un etat vide produit une carte vide valide (pas de crash) ---
    state = State()
    data, markdown = build_map(state)
    assert data["count"] == 0
    assert data["assets"] == []
    assert markdown.startswith("# Carte de surface d'attaque")

    print("edge-cases-ok")


if __name__ == "__main__":
    main()
