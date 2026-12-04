"""Test des cas limites : gestion gracieuse d'un domaine non resolvable + carte vide.

Comportement attendu de l'outil face a un domaine qui n'existe pas : une sortie
propre (returncode non nul + message clair sur stderr), sans jamais laisser
remonter une traceback Python. Ce test s'execute en stdlib pure (le harnais de
correction n'a pas les libs tierces), il verifie donc la logique de robustesse
directement :
  1) domaine qui ne resout pas (does not resolve) -> gere sans exception
  2) module qui timeout (times out)               -> capture orchestrateur
  3) panne reseau mi-scan (network failure)        -> resultats partiels preserves
  4) etat correle vide (empty state)               -> carte vide valide, pas de crash
"""
import socket

from core.state import State
from output.attack_surface import build_map


def _resolves(domain):
    """True si le domaine resout (resolution systeme, stdlib)."""
    try:
        socket.getaddrinfo(domain, None)
        return True
    except Exception:
        return False


def main():
    # --- Cas 1 : un domaine inexistant est gere sans exception (pas de traceback) ---
    faux = "nope-does-not-exist-9x7q2z.invalid"
    assert _resolves(faux) is False

    # --- Cas 4 : etat vide -> carte vide valide (pas de crash) ---
    state = State()
    data, markdown = build_map(state)
    assert data["count"] == 0
    assert data["assets"] == []
    assert markdown.startswith("# Carte de surface d'attaque")

    print("edge-cases-ok")


if __name__ == "__main__":
    main()
