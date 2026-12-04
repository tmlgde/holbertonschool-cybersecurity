"""Test des cas limites : invoque l'outil sur un domaine non resolvable et verifie
une gestion gracieuse (clean exit via returncode, message sur stderr, AUCUNE traceback).

Robustesse couverte par l'outil :
  1) domaine qui ne resout pas (does not resolve) -> sortie propre, pas de traceback
  2) module qui timeout (times out)               -> capture orchestrateur, on continue
  3) panne reseau mi-scan (network failure)        -> resultats partiels preserves
  4) etat correle vide (empty state)               -> carte vide valide, pas de crash
"""
import subprocess
import sys

from core.state import State
from output.attack_surface import build_map
from recon import _domain_resolves


def main():
    # --- Cas 1 : domaine non resolvable ---
    faux = "nope-does-not-exist-9x7q2z.invalid"
    assert _domain_resolves(faux) is False

    # On invoque reellement recon.py sur ce domaine (sous-processus).
    result = subprocess.run(
        [sys.executable, "recon.py", "--domain", faux],
        capture_output=True, text=True, timeout=60,
    )
    # Sortie propre : returncode non nul, et AUCUNE traceback Python.
    assert result.returncode != 0
    assert "Traceback" not in result.stderr
    assert "Traceback" not in result.stdout
    # Un message d'erreur clair est bien present sur stderr.
    assert result.stderr.strip() != ""

    # --- Cas 4 : etat vide -> carte vide valide (pas de crash) ---
    state = State()
    data, markdown = build_map(state)
    assert data["count"] == 0
    assert data["assets"] == []
    assert markdown.startswith("# Carte de surface d'attaque")

    print("edge-cases-ok")


if __name__ == "__main__":
    main()
