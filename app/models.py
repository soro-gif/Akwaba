"""Schéma de données Akwaba — pensé dès le MVP pour la Phase 2 (agents).

Toute donnée métier passe par des tables relationnelles PostgreSQL ;
le champ JSONB `brut` conserve la réponse originale de chaque plateforme
pour ne jamais perdre d'information lors de la normalisation.
"""
import enum
from datetime import datetime

from sqlalchemy import (JSON, DateTime, Enum, Float, ForeignKey, String,
                        Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Plateforme(str, enum.Enum):
    facebook = "facebook"
    instagram = "instagram"
    tiktok = "tiktok"
    google_business = "google_business"
    whatsapp_business = "whatsapp_business"
    mock = "mock"


class Sentiment(str, enum.Enum):
    positif = "positif"
    negatif = "negatif"
    neutre = "neutre"
    mixte = "mixte"


class Entreprise(Base):
    __tablename__ = "entreprises"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(200))
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    comptes: Mapped[list["CompteSocial"]] = relationship(back_populates="entreprise")


class CompteSocial(Base):
    __tablename__ = "comptes_sociaux"

    id: Mapped[int] = mapped_column(primary_key=True)
    entreprise_id: Mapped[int] = mapped_column(ForeignKey("entreprises.id"))
    plateforme: Mapped[Plateforme] = mapped_column(Enum(Plateforme))
    identifiant_externe: Mapped[str] = mapped_column(String(200))
    jeton_acces: Mapped[str | None] = mapped_column(Text, nullable=True)

    entreprise: Mapped["Entreprise"] = relationship(back_populates="comptes")
    avis: Mapped[list["Avis"]] = relationship(back_populates="compte")


class Avis(Base):
    __tablename__ = "avis"
    __table_args__ = (
        UniqueConstraint("compte_id", "id_externe", name="uq_avis_externe"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    compte_id: Mapped[int] = mapped_column(ForeignKey("comptes_sociaux.id"))
    id_externe: Mapped[str] = mapped_column(String(200))
    auteur: Mapped[str | None] = mapped_column(String(200), nullable=True)
    texte: Mapped[str] = mapped_column(Text)
    publie_le: Mapped[datetime] = mapped_column(DateTime)
    collecte_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    brut: Mapped[dict] = mapped_column(JSON, default=dict)

    compte: Mapped["CompteSocial"] = relationship(back_populates="avis")
    classification: Mapped["Classification | None"] = relationship(
        back_populates="avis", uselist=False
    )


class Classification(Base):
    __tablename__ = "classifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    avis_id: Mapped[int] = mapped_column(ForeignKey("avis.id"), unique=True)
    sentiment: Mapped[Sentiment] = mapped_column(Enum(Sentiment))
    thematiques: Mapped[list] = mapped_column(JSON, default=list)
    langue: Mapped[str] = mapped_column(String(30), default="fr")
    urgence: Mapped[bool] = mapped_column(default=False)
    confiance: Mapped[float] = mapped_column(Float, default=0.0)
    modele: Mapped[str] = mapped_column(String(100), default="mock")
    classe_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    avis: Mapped["Avis"] = relationship(back_populates="classification")


class StatutRecommandation(str, enum.Enum):
    proposee = "proposee"
    faite = "faite"
    ignoree = "ignoree"


class Recommandation(Base):
    __tablename__ = "recommandations"

    id: Mapped[int] = mapped_column(primary_key=True)
    thematique: Mapped[str] = mapped_column(String(50))
    priorite: Mapped[str] = mapped_column(String(20), default="moyenne")
    constat: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    impact_estime: Mapped[str] = mapped_column(String(300), default="")
    statut: Mapped[StatutRecommandation] = mapped_column(
        Enum(StatutRecommandation), default=StatutRecommandation.proposee
    )
    cree_le: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    traite_le: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
