"""Test du moteur de corrélation : 3 findings croisés -> 1 seul record enrichi."""
from core.state import State
from core.correlation import correlate


def main():
    state = State()

    # Finding 1 (DNS) : l'IP 10.0.0.9 porte le nom app.cartograph.example.
    state.add_host("10.0.0.9", hostname="app.cartograph.example")

    # Finding 2 (portscan) : la MÊME IP a le port 443 ouvert.
    state.add_service("10.0.0.9", "443", service="https")

    # Finding 3 (TLS) : un certif dont les SAN incluent le nom de l'asset.
    state.add_certificate(
        "app.cartograph.example:443",
        hostname="app.cartograph.example",
        san=["app.cartograph.example", "internal-app.cartograph.example"],
    )

    assets = correlate(state)

    # On doit obtenir UN SEUL asset enrichi, pas trois.
    assert len(assets) == 1, "correlation ratee: " + str(len(assets)) + " records"
    asset = assets[0]

    # Et il porte bien les 3 dimensions croisees.
    assert "10.0.0.9" in asset["ips"]
    assert "443" in asset["ports"]
    assert "internal-app.cartograph.example" in asset["sans"]

    print("correlation-merge-ok")


if __name__ == "__main__":
    main()
