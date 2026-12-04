"""Module scan de ports : wrapper intelligent autour de nmap."""
import subprocess
import xml.etree.ElementTree as ET

from core.module_base import ModuleBase


class PortscanModule(ModuleBase):
    """Scanne les ports in-scope via nmap et parse le XML."""

    name = "portscan"
    dependencies = ["dns", "subdomain"]

    CONF_THRESHOLD = 7   # seuil de confiance nmap (0-10) : en dessous = suspected

    def _targets(self, state):
        """Les actifs in-scope à scanner : domaine + sous-domaines."""
        targets = set()
        targets.add(state.target)
        for sub in state.subdomains:
            targets.add(sub)
        return targets
   
    def _run_nmap(self, target):
        """Lance nmap (connect scan, -sV, T3, full range) ; renvoie le XML."""
        try:
            result = subprocess.run(
                ["nmap", "-sT", "-sV", "-T3", "-p-", "--open",
                 "-oX", "-", target],
                capture_output=True, text=True, timeout=600,
            )
            return result.stdout
        except subprocess.TimeoutExpired as exc:
            # Network failure / timeout mid-scan: keep the partial results
            return exc.stdout or ""
        except Exception:
            # Other failure: no result for this target, pipeline continues
            return ""


    def _parse(self, xml_text, target, state):
        """Parse le XML nmap et écrit les services ouverts dans l'état."""
        try:
            root = ET.fromstring(xml_text)
        except Exception:
            return
        for port in root.iter("port"):
            state_el = port.find("state")
            if state_el is None or state_el.get("state") != "open":
                continue
            portid = port.get("portid")
            service = port.find("service")
            name = product = version = ""
            conf = 0
            if service is not None:
                name = service.get("name", "")
                product = service.get("product", "")
                version = service.get("version", "")
                conf = int(service.get("conf", "0"))
            if conf >= self.CONF_THRESHOLD:
                confidence = "confirmed"
            else:
                confidence = "suspected"
            state.add_service(
                target, portid,
                service=name, product=product, version=version,
                confidence=confidence, source="portscan",
            )

       
    def run(self, state):
        """Scanne chaque actif in-scope et intègre les services trouvés."""
        for target in self._targets(state):
            if state.scope is not None and not state.scope.check(target):
                if state.logger is not None:
                    state.logger.blocked("portscan hors scope: " + target)
                continue
            if state.logger is not None:
                state.logger.info("nmap scan: " + target)
            xml_text = self._run_nmap(target)
            self._parse(xml_text, target, state)
