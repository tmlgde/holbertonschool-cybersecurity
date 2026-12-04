"""Calcule l'ordre d'exécution et fait circuler l'état."""
import subprocess

from core.logger import Logger

class Orchestrator:
    """Enregistre les modules, résout l'ordre, lance le pipeline."""

    def __init__(self, scope=None, logger=None):
        self.modules = {}
        self.scope = scope
        self.logger = logger or Logger()

    def register(self, module):
        """Ajoute un module au pipeline ; refuse un nom déjà pris."""
        if module.name in self.modules:
            raise ValueError("nom de module déjà pris: " + module.name)
        self.modules[module.name] = module

    def resolve_order(self):
        """Tri topologique : chaque module placé après ses dépendances.

        Détecte une dépendance circulaire (circular dependency / cycle).
        """
        order = []
        done = set()
        remaining = list(self.modules.values())
        while remaining:
            progressed = False
            for module in list(remaining):
                if all(dep in done for dep in module.dependencies):
                    order.append(module)
                    done.add(module.name)
                    remaining.remove(module)
                    progressed = True
            if not progressed:
                # dépendance circulaire : un cycle rend le tri impossible
                raise ValueError("circular dependency (cycle) détecté")
        return order

    def run(self, state):
        """Lance chaque module dans l'ordre résolu, avec l'état partagé."""
        state.scope = self.scope
        state.logger = self.logger
        for module in self.resolve_order():
            try:
                self.logger.info("module" + module.name + "démarre")
                module.run(state)
            except (TimeoutError, subprocess.TimeoutExpired) as exc:
                # Module timeout : capture, logge, et le pipeline continue
                self.logger.error(module.name + " timeout: " + str(exc))
                continue
            except Exception as exc:
                self.logger.error(module.name + " a échoué " + str(exc))
                continue
        return state
