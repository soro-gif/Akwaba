"""Recommandations : génération à la demande + cycle de vie (fait / ignoré)."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.events import publier
from app.models import (Avis, Classification, Recommandation, Sentiment,
                        StatutRecommandation)
from app.nlp import recommandations as moteur

router = APIRouter(prefix="/recommandations", tags=["recommandations"])


def _serialiser(r: Recommandation) -> dict:
    return {
        "id": r.id,
        "thematique": r.thematique,
        "priorite": r.priorite,
        "constat": r.constat,
        "action": r.action,
        "impact_estime": r.impact_estime,
        "statut": r.statut.value,
        "cree_le": r.cree_le,
        "traite_le": r.traite_le,
    }


@router.get("")
def lister(statut: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Recommandation).order_by(Recommandation.cree_le.desc())
    if statut:
        q = q.filter(Recommandation.statut == statut)
    return [_serialiser(r) for r in q.limit(50).all()]


@router.post("/generer")
def generer(db: Session = Depends(get_db)):
    lignes = db.query(Classification.thematiques, Classification.sentiment).all()
    stats: dict[str, dict[str, int]] = {}
    for themes, sentiment in lignes:
        s = sentiment.value if hasattr(sentiment, "value") else sentiment
        for t in themes or []:
            stats.setdefault(t, {})
            stats[t][s] = stats[t].get(s, 0) + 1

    exemples = [
        a.texte
        for a in db.query(Avis).join(Classification)
        .filter(Classification.sentiment == Sentiment.negatif)
        .order_by(Avis.publie_le.desc()).limit(15).all()
    ]

    nouvelles = moteur.generer(stats, exemples)
    if not nouvelles:
        return {"generees": 0, "message": "Aucun avis négatif : rien à recommander."}

    # Les propositions en attente sont remplacées par la nouvelle analyse.
    db.query(Recommandation).filter(
        Recommandation.statut == StatutRecommandation.proposee
    ).delete()

    objets = []
    for n in nouvelles:
        objets.append(Recommandation(
            thematique=n.get("thematique", "autre"),
            priorite=n.get("priorite", "moyenne"),
            constat=n.get("constat", ""),
            action=n.get("action", ""),
            impact_estime=n.get("impact_estime", ""),
        ))
    db.add_all(objets)
    db.commit()
    publier("recommandations.generees", {"nombre": len(objets)})
    return {"generees": len(objets)}


class MiseAJourStatut(BaseModel):
    statut: StatutRecommandation


@router.post("/{recommandation_id}/statut")
def changer_statut(recommandation_id: int, corps: MiseAJourStatut,
                   db: Session = Depends(get_db)):
    r = db.get(Recommandation, recommandation_id)
    if r is None:
        raise HTTPException(404, "Recommandation introuvable")
    r.statut = corps.statut
    r.traite_le = datetime.utcnow()
    db.commit()
    publier("recommandation.statut", {"id": r.id, "statut": r.statut.value})
    return _serialiser(r)
