"""Interface commune dont tous les modules heritent"""
from abc import ABC, abstractmethod


class ModuleBase(ABC):
    """Contrat que les modules doivent respecter"""
    name = ""
    dependencies = []

    @abstractmethod
    def run(self, state):
        """Execute le module sur l'état partagé"""
        raise NotImplementedError

