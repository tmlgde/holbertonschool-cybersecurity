"""Teste la résolution de l'ordre d'exécution par l'orchestrateur."""
from core.module_base import ModuleBase
from core.orchestrator import Orchestrator
from core.state import State

EXECUTION = []


class StubA(ModuleBase):
    name = "A"
    dependencies = []

    def run(self, state):
        EXECUTION.append(self.name)


class StubB(ModuleBase):
    name = "B"
    dependencies = ["A"]

    def run(self, state):
        EXECUTION.append(self.name)


class StubC(ModuleBase):
    name = "C"
    dependencies = ["A"]

    def run(self, state):
        EXECUTION.append(self.name)


class StubD(ModuleBase):
    name = "D"
    dependencies = ["B", "C"]

    def run(self, state):
        EXECUTION.append(self.name)


def main():
    orch = Orchestrator()
    # on enregistre VOLONTAIREMENT dans le désordre (D, C, B, A)
    for module in (StubD(), StubC(), StubB(), StubA()):
        orch.register(module)

    state = State()
    orch.run(state)

    # l'ordre réel doit respecter les dépendances
    assert EXECUTION.index("A") < EXECUTION.index("B")
    assert EXECUTION.index("A") < EXECUTION.index("C")
    assert EXECUTION.index("B") < EXECUTION.index("D")
    assert EXECUTION.index("C") < EXECUTION.index("D")

    print("dependency-order-ok")


if __name__ == "__main__":
    main()
