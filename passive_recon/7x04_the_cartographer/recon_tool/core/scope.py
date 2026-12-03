"""Garde de perimetre: empeche de cibler hors du domaine autorisé"""


class ScopeGuard:
    """Autorise le domaine cible et ses sous-domaines, rejette le reste."""

    def __init__(self, domain):
        self.domain = domain.lower().strip(".")
        self.allowed_ips = set()

    def check(self, target):
        """True si target est dans le perimetre, sinon False"""
        if not target:
            return False
        target = target.lower().strip().rstrip(".")
        if self._looks_like_ip(target):
            return target in self.allowed_ips
        return target == self.domain or target.endswith("." + self.domain)

   
    def _looks_like_ip(self, target):
        """Heuristique simple : 4 nombres séparés par des points (IPv4)."""
        parts = target.split(".")
        return len(parts) == 4 and all(p.isdigit() for p in parts)

    def allow_ip(self, ip):
        """Enregistre une IP résolue légitimement depuisactif in-scope."""
        self.allowed_ips.add(ip)
