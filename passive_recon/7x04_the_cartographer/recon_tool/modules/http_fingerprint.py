"""Module de fingerprinting HTTP : interroge les services web et devine leur techno."""
import re
import time
from urllib.parse import urljoin, urlparse

import requests

from core.module_base import ModuleBase


class HttpFingerprintModule(ModuleBase):
    """Interroge chaque service web in-scope et identifie serveur / framework / langage."""

    name = "http"
    dependencies = ["portscan"]

    # On s'identifie clairement (recon « propre », pas furtif).
    USER_AGENT = "Cartographer-Recon/1.0"
    # Si un service ne répond pas dans ce délai, on abandonne sans planter.
    TIMEOUT = 5
    # Nombre max de redirections qu'on accepte de suivre (évite les boucles).
    MAX_REDIRECTS = 5
    # Fichiers « bien connus » à tester : ils sont toujours au même endroit.
    WELL_KNOWN = [
        "/robots.txt",
        "/.well-known/security.txt",
    ]

    def _targets(self, state):
        """Construit la liste des URLs web (scheme + host + port) à interroger."""
        # Ports web courants, au cas où nmap n'aurait pas nommé le service "http".
        PORTS_WEB = {"80", "443", "8080", "8443", "8000"}
        urls = []
        for (host, port), svc in state.services.items():
            service = svc.get("service", "")
            # Est-ce un service web ? nom qui contient "http" OU port web connu.
            if "http" not in service and port not in PORTS_WEB:
                continue
            # http ou https ? (443/8443, ou nom "https"/"ssl" => chiffré)
            if port in {"443", "8443"} or "https" in service or "ssl" in service:
                scheme = "https"
            else:
                scheme = "http"
            urls.append(scheme + "://" + host + ":" + port + "/")
        return urls

    def _fetch(self, url, scope):
        """Fait un GET et suit les redirections seulement si elles restent dans le scope.

        Renvoie la reponse finale, ou None (erreur / timeout / trop de redirections).
        """
        headers = {"User-Agent": self.USER_AGENT}
        for _ in range(self.MAX_REDIRECTS):
            try:
                resp = requests.get(
                    url, headers=headers, timeout=self.TIMEOUT,
                    allow_redirects=False,
                )
            except requests.RequestException:
                return None
            # Pas un code de redirection -> c'est la reponse finale.
            if resp.status_code not in (301, 302, 303, 307, 308):
                return resp
            # Redirection : ou veut-on nous envoyer ?
            location = resp.headers.get("Location", "")
            if not location:
                return resp
            url = urljoin(url, location)           # gere les URL relatives
            host = urlparse(url).hostname or ""
            # On ne suit QUE si la destination reste dans le scope.
            if scope is not None and not scope.check(host):
                return resp
        # Trop de redirections -> on abandonne.
        return None

    def _fingerprint(self, resp):
        """Lit les en-tetes et le corps pour deviner serveur / framework / langage."""
        info = {}
        headers = resp.headers

        # --- En-tetes qui parlent directement ---
        if headers.get("Server"):
            info["server"] = headers["Server"]
        if headers.get("X-Powered-By"):
            info["powered_by"] = headers["X-Powered-By"]

        # --- En-tetes specifiques a un framework ---
        if headers.get("X-AspNet-Version"):
            info["framework"] = "ASP.NET/" + headers["X-AspNet-Version"]
        elif headers.get("X-Runtime"):             # typique de Rails / Rack
            info["framework"] = "Rails"

        # --- Corps de la page : balise <meta name="generator"> ---
        match = re.search(
            r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)',
            resp.text, re.IGNORECASE,
        )
        if match and "framework" not in info:
            info["framework"] = match.group(1)

        # --- Corps : chemins d'assets revelateurs ---
        if "framework" not in info:
            if "/wp-content/" in resp.text:
                info["framework"] = "WordPress"
            elif "csrftoken" in resp.text or "/static/admin/" in resp.text:
                info["framework"] = "Django"

        return info

    def _well_known(self, base, scope):
        """Teste les endpoints bien connus ; renvoie ceux qui existent (code 200)."""
        found = []
        for path in self.WELL_KNOWN:
            url = urljoin(base, path)
            resp = self._fetch(url, scope)
            if resp is not None and resp.status_code == 200:
                found.append(path)
        return found

    def run(self, state):
        """Fingerprinte chaque service web in-scope et range les resultats dans le state."""
        scope = state.scope
        logger = state.logger
        # Delai entre deux requetes, impose par le module scope (rate limit).
        delay = getattr(scope, "rate_limit", 0)

        for url in self._targets(state):
            host = urlparse(url).hostname or ""
            # On ne contacte jamais un hote hors scope.
            if scope is not None and not scope.check(host):
                if logger is not None:
                    logger.blocked("http hors scope: " + host)
                continue

            if logger is not None:
                logger.info("http fingerprint: " + url)

            time.sleep(delay)                      # rate limit : on ralentit
            resp = self._fetch(url, scope)
            if resp is None:
                continue                           # injoignable / timeout -> suivant

            info = self._fingerprint(resp)
            disclosures = self._well_known(url, scope)

            # On range le resultat dans le state, rattache a l'hote.
            state.add_technology(
                host,
                server=info.get("server", ""),
                powered_by=info.get("powered_by", ""),
                framework=info.get("framework", ""),
                disclosures=disclosures,
            )
