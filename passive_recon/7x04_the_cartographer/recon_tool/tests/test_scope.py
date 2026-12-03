"""Teste le garde de périmetre contre une cible hors scope"""
from core.scope import ScopeGuard



def main():
    guard = ScopeGuard("cartograph.example")

    # dans le périmètre -> doit être autorisé
    assert guard.check("cartograph.example")
    assert guard.check("portal.cartograph.example")

    # hors périmètre -> doit être bloqué
    assert not guard.check("cartograph.example.attacker.test")
    assert not guard.check("evil.test")
    assert not guard.check("8.8.8.8")

    print("scope-guard-ok")

if __name__ == "__main__":
    main()
