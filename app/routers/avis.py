from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Avis, Classification

router = APIRouter(prefix="/avis", tags=["avis"])


@router.get("")
def lister_avis(sentiment: str | None = None, urgence: bool | None = None,
                limite: int = 50, db: Session = Depends(get_db)):
    q = db.query(Avis).join(Classification, isouter=True)
    if sentiment:
        q = q.filter(Classification.sentiment == sentiment)
    if urgence is not None:
        q = q.filter(Classification.urgence == urgence)
    resultats = q.order_by(Avis.publie_le.desc()).limit(limite).all()
    return [
        {
            "id": a.id,
            "auteur": a.auteur,
            "texte": a.texte,
            "publie_le": a.publie_le,
            "sentiment": a.classification.sentiment if a.classification else None,
            "thematiques": a.classification.thematiques if a.classification else [],
            "urgence": a.classification.urgence if a.classification else False,
        }
        for a in resultats
    ]
