"""Teste l'interface de module et le déduplication de l'état partagé"""
from core.module_base import ModuleBase
from core.state import State


class StubA(ModuleBase):
    name = "stub_a"
    dependencies = []

    def run(self, state):
        state.add_host("10.0.0.1", source="stub_a")


class StubB(ModuleBase):
    name = "stub_b"
    dependencies = ["stub_a"]

    def run(self, state):
        state.add_host("10.0.0.1", role="portal")


def main():
    state = State()
    for module in (StubA(), StubB()):
        module.run(state)

    assert len(state.hosts) == 1
    merged = state.hosts["10.0.0.1"]

    assert merged.get("source") == "stub_a"
    assert merged.get("role") == "portal"

    print ("state-dedup-ok")

if __name__ == "__main__":
    main()
