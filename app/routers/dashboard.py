"""L'insight en 10 secondes : score, tendance, alertes, sujets phares."""
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.events import lire_recents
from app.models import Avis, Classification, Sentiment

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/resume")
def resume(db: Session = Depends(get_db)):
    total = db.query(func.count(Classification.id)).scalar() or 0
    par_sentiment = dict(
        db.query(Classification.sentiment, func.count(Classification.id))
        .group_by(Classification.sentiment)
        .all()
    )
    positifs = par_sentiment.get(Sentiment.positif, 0)
    negatifs = par_sentiment.get(Sentiment.negatif, 0)
    urgents = (
        db.query(func.count(Classification.id))
        .filter(Classification.urgence.is_(True))
        .scalar() or 0
    )
    # Score de réputation simple : part du positif, pénalisée par l'urgent.
    score = 0
    if total:
        score = max(0, min(100, round(100 * positifs / total - 10 * urgents / total * 10)))
    return {
        "score_reputation": score,
        "total_avis": total,
        "repartition": {s.value if hasattr(s, "value") else s: n
                        for s, n in par_sentiment.items()},
        "alertes_urgentes": urgents,
    }


@router.get("/thematiques")
def thematiques(db: Session = Depends(get_db)):
    lignes = db.query(Classification.thematiques, Classification.sentiment).all()
    compte: dict[str, dict[str, int]] = {}
    for themes, sentiment in lignes:
        s = sentiment.value if hasattr(sentiment, "value") else sentiment
        for t in themes or []:
            compte.setdefault(t, {"positif": 0, "negatif": 0, "neutre": 0, "mixte": 0})
            compte[t][s] = compte[t].get(s, 0) + 1
    return compte


@router.get("/evenements")
def evenements(n: int = 20):
    return lire_recents(n)
