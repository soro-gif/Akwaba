"""Connecteur factice — génère des avis réalistes (français ivoirien / nouchi)
pour développer et démontrer sans attendre la validation Meta."""
import random
import uuid
from datetime import datetime, timedelta

from app.connectors.base import AvisNormalise, ConnecteurBase

EXEMPLES = [
    ("Awa", "Le môgô là a géré, livraison rapide même 🔥🔥"),
    ("Koffi", "C'est trop cher deh, mais la qualité est top"),
    ("Mariam", "J'ai commandé lundi, on est vendredi toujours rien reçu 😡"),
    ("Yao", "Service client au top, ils répondent vite merci 👍"),
    ("Aminata", "Vous êtes des arnaqueurs, je vais tout balancer sur TikTok"),
    ("Ibrahim", "Produit correct sans plus"),
    ("Fatou", "La robe est belle mais la taille est petite, faut prévoir"),
    ("Jean-Marc", "Prix abordable, je recommande la boutique ✨"),
    ("Adjoua", "Deuxième commande, toujours aussi déçu de la livraison"),
    ("Sekou", "C'est doux ooo, mes gars ont validé 🔥"),
]


class ConnecteurMock(ConnecteurBase):
    plateforme = "mock"

    def recuperer_avis(self, depuis: datetime | None = None) -> list[AvisNormalise]:
        maintenant = datetime.utcnow()
        avis = []
        for auteur, texte in random.sample(EXEMPLES, k=random.randint(2, 5)):
            avis.append(
                AvisNormalise(
                    id_externe=str(uuid.uuid4()),
                    texte=texte,
                    auteur=auteur,
                    publie_le=maintenant - timedelta(minutes=random.randint(1, 120)),
                    brut={"source": "generateur_mock"},
                )
            )
        return avis
