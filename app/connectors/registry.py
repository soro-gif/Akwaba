from app.connectors.base import ConnecteurBase
from app.connectors.meta import ConnecteurFacebook
from app.connectors.mock import ConnecteurMock

CONNECTEURS: dict[str, type[ConnecteurBase]] = {
    "mock": ConnecteurMock,
    "facebook": ConnecteurFacebook,
}


def obtenir_connecteur(plateforme: str, identifiant: str,
                       jeton: str | None = None) -> ConnecteurBase:
    cls = CONNECTEURS.get(plateforme)
    if cls is None:
        raise ValueError(f"Aucun connecteur pour la plateforme: {plateforme}")
    return cls(identifiant, jeton)
