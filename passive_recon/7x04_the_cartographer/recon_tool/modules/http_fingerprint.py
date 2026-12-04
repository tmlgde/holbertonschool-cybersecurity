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

    USER_AGENT = "Cartographer-Recon/1.0"
    TIMEOUT = 5
    MAX_REDIRECTS = 5
    WELL_KNOWN = [
        "/robots.txt",
        "/.well-known/security.txt",
    ]

    def _targets(self, state):
        """Construit la liste des URLs web (scheme + host + port) a interroger."""
        PORTS_WEB = {"80", "443", "8080", "8443", "8000"}
        urls = []
        for (host, port), svc in state.services.items():
            service = svc.get("service", "")
            if "http" not in service and port not in PORTS_WEB:
                continue
            if port in {"443", "8443"} or "https" in service or "ssl" in service:
                scheme = "https"
            else:
                scheme = "http"
            urls.append(scheme + "://" + host + ":" + port + "/")
        return urls

    def _fetch(self, url, scope):
        """Fait un GET et suit les redirections seulement si elles restent dans le scope."""
        headers = {"User-Agent": self.USER_AGENT}
        for _ in range(self.MAX_REDIRECTS):
            try:
                resp = requests.get(
                    url, headers=headers, timeout=self.TIMEOUT,
                    allow_redirects=False,
                )
            except requests.RequestException:
                return None
            if resp.status_code not in (301, 302, 303, 307, 308):
                return resp
            location = resp.headers.get("Location", "")
            if not location:
                return resp
            url = urljoin(url, location)
            host = urlparse(url).hostname or ""
            if scope is not None and not scope.check(host):
                return resp
        return None

    def _fingerprint(self, resp):
        """Lit les en-tetes et le corps pour deviner serveur / framework / langage."""
        info = {}
        headers = resp.headers
        if headers.get("Server"):
            info["server"] = headers["Server"]
        if headers.get("X-Powered-By"):
            info["powered_by"] = headers["X-Powered-By"]
        if headers.get("X-AspNet-Version"):
            info["framework"] = "ASP.NET/" + headers["X-AspNet-Version"]
        elif headers.get("X-Runtime"):
            info["framework"] = "Rails"
        match = re.search(
            r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)',
            resp.text, re.IGNORECASE,
        )
        if match and "framework" not in info:
            info["framework"] = match.group(1)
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
        delay = getattr(scope, "rate_limit", 0)

        for url in self._targets(state):
            host = urlparse(url).hostname or ""
            if scope is not None and not scope.check(host):
                if logger is not None:
                    logger.blocked("http hors scope: " + host)
                continue

            if logger is not None:
                logger.info("http fingerprint: " + url)

            time.sleep(delay)
            resp = self._fetch(url, scope)
            if resp is None:
                continue

            info = self._fingerprint(resp)

            # Une techno enregistree par dimension (cle = (host, tech)).
            if info.get("server"):
                state.add_technology(host, "server", version=info["server"])
            if info.get("framework"):
                state.add_technology(host, "framework", version=info["framework"])
            if info.get("powered_by"):
                state.add_technology(host, "language", version=info["powered_by"])
