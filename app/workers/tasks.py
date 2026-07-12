"""Tâches asynchrones : collecte -> stockage -> classification -> événements."""
from app.connectors.registry import obtenir_connecteur
from app.database import SessionLocal
from app.events import publier
from app.models import Avis, Classification, CompteSocial
from app.nlp.classifier import classifier
from app.workers.celery_app import celery


@celery.task
def collecter_tous_les_comptes():
    db = SessionLocal()
    try:
        comptes = db.query(CompteSocial).all()
        for compte in comptes:
            collecter_compte.delay(compte.id)
        return f"{len(comptes)} comptes planifiés"
    finally:
        db.close()


@celery.task
def collecter_compte(compte_id: int):
    db = SessionLocal()
    try:
        compte = db.get(CompteSocial, compte_id)
        if compte is None:
            return "compte introuvable"
        connecteur = obtenir_connecteur(
            compte.plateforme.value, compte.identifiant_externe, compte.jeton_acces
        )
        nouveaux = 0
        for a in connecteur.recuperer_avis():
            existe = (
                db.query(Avis)
                .filter_by(compte_id=compte.id, id_externe=a.id_externe)
                .first()
            )
            if existe:
                continue
            avis = Avis(
                compte_id=compte.id,
                id_externe=a.id_externe,
                texte=a.texte,
                auteur=a.auteur,
                publie_le=a.publie_le,
                brut=a.brut,
            )
            db.add(avis)
            db.flush()
            classifier_avis.delay(avis.id)
            nouveaux += 1
        db.commit()
        return f"{nouveaux} nouveaux avis"
    finally:
        db.close()


@celery.task
def classifier_avis(avis_id: int):
    db = SessionLocal()
    try:
        avis = db.get(Avis, avis_id)
        if avis is None or avis.classification is not None:
            return "rien à faire"
        resultat = classifier(avis.texte)
        classification = Classification(
            avis_id=avis.id,
            sentiment=resultat["sentiment"],
            thematiques=resultat.get("thematiques", []),
            langue=resultat.get("langue", "fr"),
            urgence=resultat.get("urgence", False),
            confiance=resultat.get("confiance", 0.0),
            modele=resultat.get("modele", "inconnu"),
        )
        db.add(classification)
        db.commit()

        # L'événement que consommeront les agents de la Phase 2.
        publier("avis.classifie", {
            "avis_id": avis.id,
            "compte_id": avis.compte_id,
            "sentiment": resultat["sentiment"],
            "thematiques": resultat.get("thematiques", []),
        })
        if resultat.get("urgence"):
            publier("badbuzz.detecte", {"avis_id": avis.id, "texte": avis.texte})
        return resultat["sentiment"]
    finally:
        db.close()
