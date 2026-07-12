"""Contrat commun à tous les connecteurs de réseaux sociaux.

Chaque plateforme (Meta, TikTok, Google Business...) implémente
`recuperer_avis()` et retourne des avis NORMALISÉS au même format,
quel que soit le format d'origine (conservé dans `brut`).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class AvisNormalise:
    id_externe: str
    texte: str
    publie_le: datetime
    auteur: str | None = None
    brut: dict = field(default_factory=dict)


class ConnecteurBase(ABC):
    plateforme: str = "base"

    def __init__(self, identifiant_externe: str, jeton_acces: str | None = None):
        self.identifiant_externe = identifiant_externe
        self.jeton_acces = jeton_acces

    @abstractmethod
    def recuperer_avis(self, depuis: datetime | None = None) -> list[AvisNormalise]:
        """Récupère les avis publiés depuis `depuis` (ou tout si None)."""
        ...
