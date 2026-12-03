"""Entrepot partagé: stocke les trouvailles et déduplique les actifs"""


class State:
    """Entrepot central où chaque module lit et écrit."""

    def __init__(self):
        self.domains = {}
        self.subdomains = {}
        self.hosts = {}
        self.services = {}
        self.certificates = {}
        self.technologies = {}

    def _add(self, store, key, data):
        """Insere une fiche, ou la fusionne si l'actif existe déjà"""
        if key in store:
            store[key].update(data)
            return False
        store[key] = dict(data)
        return True


    def add_domain(self, name, **data):
        return self._add(self.domains, name, data)

    def add_subdomain(self, name, **data):
        return self._add(self.subdomains, name, data)

    def add_host(self, ip, **data):
        return self._add(self.hosts, ip, data)

    def add_service(self, host, port, **data):
        return self._add(self.services, (host, port), data)

    def add_certificate(self, host, **data):
        return self._add(self.certificates, host, data)

    def add_technology(self, host, tech, **data):
        return self._add(self.technologies, (host, tech), data)
