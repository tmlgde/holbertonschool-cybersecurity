"""Tous les logs"""
import sys


class Logger:
    """Trace les actions sur stderr, et les garde en mémoire."""

    def __init__(self):
        self.entries = []

    def log(self, level, message):
        """Enregistre un message et le garde sur stderr"""
        entry = "[" + level + "] " + message
        self.entries.append(entry)
        print(entry, file=sys.stderr)
   
    def info(self, message):
        """Action normale réussie."""
        self.log("INFO", message)

    def error(self, message):
        """Un module a échoué."""
        self.log("ERROR", message)

    def blocked(self, message):
        """Une cible hors périmètre a été refusée."""
        self.log("BLOCKED", message)
