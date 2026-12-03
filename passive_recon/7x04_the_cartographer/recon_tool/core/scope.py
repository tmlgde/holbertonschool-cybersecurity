"""Garde de périmètre : empêche de cibler hors du domaine autorisé."""
import ipaddress


class ScopeGuard:
    """Autorise le domaine, ses sous-domaines et les IP résolues in-scope."""

    def __init__(self, domain):
        self.domain = domain.lower().strip(".")
        self.resolved_ips = set()
        self.resolved_networks = []

    def add_resolved_ip(self, ip):
        """Mémorise une IP résolue légitimement depuis un actif in-scope."""
        self.resolved_ips.add(str(ip))

    def add_resolved_network(self, cidr):
        """Mémorise un réseau (CIDR) résolu comme in-scope."""
        self.resolved_networks.append(ipaddress.ip_network(cidr, strict=False))

    def _as_ip(self, target):
        """Renvoie l'objet IP si target est une IP valide, sinon None."""
        try:
            return ipaddress.ip_address(target)
        except ValueError:
            return None

    def check(self, target):
        """True si target est dans le périmètre, False sinon."""
        if not target:
            return False
        target = target.lower().strip().rstrip(".")
        ip = self._as_ip(target)
        if ip is not None:
            if str(ip) in self.resolved_ips:
                return True
            return any(ip in net for net in self.resolved_networks)
        return target == self.domain or target.endswith("." + self.domain)
