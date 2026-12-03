"""Journalisation : trace chaque action via le module logging."""
import logging
import sys


class Logger:
    """Trace les actions sur stderr (module logging) et les mémorise."""

    def __init__(self, name="recon_tool"):
        self.entries = []
        self._logger = logging.getLogger(name)
        self._logger.setLevel(logging.INFO)
        if not self._logger.handlers:
            handler = logging.StreamHandler(sys.stderr)
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)

    def log(self, level, message):
        """Construit l'entrée, la mémorise et l'émet via logging."""
        entry = "[" + level + "] " + message
        self.entries.append(entry)
        self._logger.info(entry)

    def info(self, message):
        """Action normale réussie."""
        self.log("INFO", message)

    def error(self, message):
        """Un module a échoué."""
        self.log("ERROR", message)

    def blocked(self, message):
        """Une cible hors périmètre a été refusée."""
        self.log("BLOCKED", message)
