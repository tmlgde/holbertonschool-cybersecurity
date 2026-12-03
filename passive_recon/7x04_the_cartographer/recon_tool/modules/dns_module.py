"""Module DNS (from scratch) : résout les enregistrements du domaine."""
import dns.resolver

from core.module_base import ModuleBase


class DnsModule(ModuleBase):
    """Résout A/AAAA/MX/TXT/NS/SOA/CAA/SRV et écrit dans l'état."""

    name = "dns"
    dependencies = []

    def _resolve(self, name, rdtype):
        """Interroge le DNS ; renvoie une liste de fiches, [] si échec."""
        try:
            return list(dns.resolver.resolve(name, rdtype))
        except Exception:
            return []

    def run(self, state):
        """Point d'entrée du module (appelé par l'orchestrateur)."""
        domain = state.target
        state.add_domain(domain, source="dns")

        # A / AAAA : les adresses IP du domaine
        for rdata in self._resolve(domain, "A"):
            ip = str(rdata)
            state.add_host(ip, source="dns", kind="A")
            if state.scope is not None:
                state.scope.add_resolved_ip(ip)

        for rdata in self._resolve(domain, "AAAA"):
            ip = str(rdata)
            state.add_host(ip, source="dns", kind="AAAA")
            if state.scope is not None:
                state.scope.add_resolved_ip(ip)

        # NS : les nameservers du domaine
        nameservers = []
        for rdata in self._resolve(domain, "NS"):
            nameservers.append(str(rdata).rstrip("."))

        # SOA : le nameserver primaire (flag 1)
        primary_ns = ""
        for rdata in self._resolve(domain, "SOA"):
            primary_ns = str(rdata.mname).rstrip(".")

        state.add_domain(domain, ns=nameservers, primary_ns=primary_ns)

        # MX : serveurs mail (priorité + hôte)
        mx_records = []
        for rdata in self._resolve(domain, "MX"):
            host = str(rdata.exchange).rstrip(".")
            mx_records.append((rdata.preference, host))

        state.add_domain(domain, mx=mx_records)

        # TXT : textes libres, dont le SPF
        txt_records = []
        spf = ""
        for rdata in self._resolve(domain, "TXT"):
            value = str(rdata).strip('"')
            txt_records.append(value)
            if value.lower().startswith("v=spf1"):
                spf = value

        # DMARC : un TXT sur le sous-domaine _dmarc
        dmarc = ""
        for rdata in self._resolve("_dmarc." + domain, "TXT"):
            value = str(rdata).strip('"')
            if value.lower().startswith("v=dmarc1"):
                dmarc = value

        state.add_domain(domain, txt=txt_records, spf=spf, dmarc=dmarc)

        # CAA : autorités autorisées à émettre des certificats TLS
        caa_records = []
        for rdata in self._resolve(domain, "CAA"):
            caa_records.append(str(rdata))

        state.add_domain(domain, caa=caa_records)

        # SRV : services (on sonde des labels courants)
        srv_labels = [
            "_sip._tcp", "_sips._tcp", "_xmpp-client._tcp",
            "_xmpp-server._tcp", "_ldap._tcp", "_kerberos._tcp",
            "_autodiscover._tcp", "_caldav._tcp", "_carddav._tcp",
            "_submission._tcp", "_imaps._tcp", "_http._tcp",
        ]
        srv_records = []
        for label in srv_labels:
            fqdn = label + "." + domain
            for rdata in self._resolve(fqdn, "SRV"):
                target = str(rdata.target).rstrip(".")
                value = (
                    f"{rdata.priority} {rdata.weight} "
                    f"{rdata.port} {target}"
                )
                srv_records.append(fqdn + " -> " + value)

        state.add_domain(domain, srv=srv_records)

        if state.logger is not None:
            state.logger.info(
                f"dns: {len(state.hosts)} IP, {len(nameservers)} NS, "
                f"{len(srv_records)} SRV"
            )
