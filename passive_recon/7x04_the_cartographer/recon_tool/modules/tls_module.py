"""Module TLS : récupère et analyse le certificat X.509 de chaque service TLS."""
import socket
import ssl

from cryptography import x509

from core.module_base import ModuleBase


class TlsModule(ModuleBase):
    """Se connecte à chaque service TLS in-scope et extrait son certificat."""

    name = "tls"
    dependencies = ["portscan"]

    # Délai max pour établir la connexion TLS (sinon on abandonne l'hôte).
    TIMEOUT = 5

    # Ports qu'on considère comme « parlant TLS » par défaut.
    TLS_PORTS = {"443", "8443", "993", "995", "465"}

    # Marqueurs qui trahissent un nom interne dans un SAN (pour le flag 1).
    INTERNAL_MARKERS = ("internal", "admin",  "mgmt", "intranet", "corp", "local", "lan", "backend")

    def _targets(self, state):
        """Construit la liste des (host, port) qui parlent TLS."""
        targets = []
        for (host, port), svc in state.services.items():
            service = svc.get("service", "")
            # TLS si le nom contient https/ssl/tls, OU si le port est un port TLS connu.
            if (port in self.TLS_PORTS
                    or "https" in service
                    or "ssl" in service
                    or "tls" in service):
                targets.append((host, port))
        return targets

    def _fetch_cert(self, host, port):
        """Se connecte en TLS et renvoie (certif, protocole, cipher), ou None."""
        # Contexte TLS SANS vérification : on veut INSPECTER le certif, pas le valider.
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        try:
            with socket.create_connection((host, int(port)), timeout=self.TIMEOUT) as sock:
                with context.wrap_socket(sock, server_hostname=host) as tls:
                    der = tls.getpeercert(binary_form=True)
                    protocole = tls.version()
                    cipher = tls.cipher()
                    cert = x509.load_der_x509_certificate(der)
                    return cert, protocole, cipher
        except Exception:
            return None

    def _extract(self, cert):
        """Fouille le certificat et renvoie ses champs importants dans un dico."""
        # SAN : la liste des noms DNS couverts par le certificat.
        try:
            ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
            san = ext.value.get_values_for_type(x509.DNSName)
        except x509.ExtensionNotFound:
            san = []

        # Algo de signature (on garde le nom du hash, ex: "sha256").
        try:
            algo = cert.signature_hash_algorithm.name
        except Exception:
            algo = ""

        return {
            "san": san,
            "issuer": cert.issuer.rfc4514_string(),
            "subject": cert.subject.rfc4514_string(),
            "expiry": cert.not_valid_after_utc.isoformat(),
            "sig_algo": algo,
            "self_signed": cert.issuer == cert.subject,
        }

    def run(self, state):
        """Récupère et analyse le certificat de chaque service TLS in-scope."""
        scope = state.scope
        logger = state.logger

        for host, port in self._targets(state):
            # On ne contacte jamais un hôte hors scope.
            if scope is not None and not scope.check(host):
                if logger is not None:
                    logger.blocked("tls hors scope: " + host)
                continue

            if logger is not None:
                logger.info("tls check: " + host + ":" + port)

            result = self._fetch_cert(host, port)
            if result is None:
                continue                       # injoignable / pas de TLS -> suivant

            cert, protocole, cipher = result
            info = self._extract(cert)

            # On range le certificat dans le state, clé = host:port.
            state.add_certificate(
                host + ":" + port,
                hostname=host,
                port=port,
                san=info["san"],
                issuer=info["issuer"],
                subject=info["subject"],
                expiry=info["expiry"],
                sig_algo=info["sig_algo"],
                self_signed=info["self_signed"],
                protocol=protocole,
                cipher=cipher[0] if cipher else "",
            )
