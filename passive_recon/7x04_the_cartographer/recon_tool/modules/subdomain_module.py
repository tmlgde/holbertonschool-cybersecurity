"""Module sous-domaines (hybride) : wordlist + subfinder + wildcard."""
import random
import string
import subprocess

import dns.resolver

from core.module_base import ModuleBase


class SubdomainModule(ModuleBase):
    """Découvre les sous-domaines (logique propre + subfinder)."""

    name = "subdomain"
    dependencies = ["dns"]

    WORDLIST = [
        "www", "mail", "ftp", "webmail", "smtp", "ns1", "ns2",
        "portal", "api", "app", "dev", "staging", "test", "preprod",
        "admin", "dashboard", "monitor", "grafana", "vpn", "secure",
        "internal", "internal-svc", "internal-api", "backend",
        "backend-api", "db", "database", "git", "gitlab", "jenkins",
        "ci", "registry", "proxy", "gateway", "auth", "sso",
    ]


    def _resolve_ip(self, name):
        """Renvoie la 1re IPv4 (A) du nom, ou None si ça ne résout pas."""
        try:
            return str(dns.resolver.resolve(name, "A")[0])
        except Exception:
            return None

    def _detect_wildcard(self, domain):
        """Résout un sous-domaine aléatoire ; renvoie l'IP wildcard ou None."""
        label = "".join(random.choice(string.ascii_lowercase)
                        for _ in range(12))
        return self._resolve_ip(label + "." + domain)

    def _candidates(self, domain, state):
        """Génère les candidats : wordlist + permutations des labels connus."""
        names = set()

        # labels de base : la wordlist + les sous-domaines déjà connus
        known = set(self.WORDLIST)
        for sub in state.subdomains:
            known.add(sub.split(".")[0])

        # 1) wordlist simple : <mot>.<domaine>
        for word in self.WORDLIST:
            names.add(word + "." + domain)

        # 2) permutations : <label>-<suffixe>.<domaine>
        suffixes = ("dev", "staging", "internal", "admin", "backend", "svc")
        for label in known:
            for suffix in suffixes:
                names.add(label + "-" + suffix + "." + domain)

        return names
   
    def _run_subfinder(self, domain):
        """Appelle subfinder (passif) et parse sa sortie ; [] si indispo."""
        try:
            result = subprocess.run(
                ["subfinder", "-d", domain, "-silent"],
                capture_output=True, text=True, timeout=60,
            )
        except Exception:
            return []
        found = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if line:
                found.append(line)
        return found

   
    def run(self, state):
        """Découvre et valide les sous-domaines, filtre le wildcard."""
        domain = state.target

        # 1) détection du wildcard (IP de référence, ou None)
        wildcard_ip = self._detect_wildcard(domain)

        # 2) les deux sources fusionnées : logique propre + subfinder
        candidates = self._candidates(domain, state)
        candidates.update(self._run_subfinder(domain))

        internal_hit = ""   # flag 1 : un sous-domaine "interne" découvert

               # 3) validation : résout, filtre le wildcard, garde les vrais
        for name in candidates:
            if state.scope is not None and not state.scope.check(name):
                continue                     # hors périmètre -> on saute
            ip = self._resolve_ip(name)
            if ip is None:
                continue                     # ne résout pas -> n'existe pas
            if wildcard_ip is not None and ip == wildcard_ip:
                continue                     # artefact wildcard -> faux
            # vrai sous-domaine : on l'enregistre
            state.add_subdomain(name, source="subdomain", ip=ip)
            state.add_host(ip, source="subdomain")
            if state.scope is not None:
                state.scope.add_resolved_ip(ip)
            # flag 1 : nom à connotation interne
            for marker in ("internal", "backend", "admin"):
                if marker in name:
                    internal_hit = name

        # 4) on mémorise les flags pour recon.py
        state.add_domain(
            domain,
            wildcard_ip=(wildcard_ip or "no-wildcard"),
            internal_subdomain=internal_hit,
        )

        if state.logger is not None:
            state.logger.info(
                f"subdomain: {len(state.subdomains)} valides, "
                f"wildcard={wildcard_ip or 'no-wildcard'}"
            )
