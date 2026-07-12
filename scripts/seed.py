"""Initialise une entreprise de démo avec un compte mock, puis lance
une collecte + classification SYNCHRONE (sans Celery) pour tester vite.

Usage : python -m scripts.seed
"""
from app.connectors.registry import obtenir_connecteur
from app.database import Base, SessionLocal, engine
from app.models import Avis, Classification, CompteSocial, Entreprise
from app.nlp.classifier import classifier

Base.metadata.create_all(bind=engine)
db = SessionLocal()

entreprise = db.query(Entreprise).filter_by(nom="Boutique Awa (démo)").first()
if not entreprise:
    entreprise = Entreprise(nom="Boutique Awa (démo)")
    db.add(entreprise)
    db.flush()
    db.add(CompteSocial(entreprise_id=entreprise.id, plateforme="mock",
                        identifiant_externe="demo"))
    db.commit()

compte = db.query(CompteSocial).filter_by(entreprise_id=entreprise.id).first()
connecteur = obtenir_connecteur("mock", compte.identifiant_externe)

nouveaux = 0
for a in connecteur.recuperer_avis():
    avis = Avis(compte_id=compte.id, id_externe=a.id_externe, texte=a.texte,
                auteur=a.auteur, publie_le=a.publie_le, brut=a.brut)
    db.add(avis)
    db.flush()
    r = classifier(avis.texte)
    db.add(Classification(avis_id=avis.id, sentiment=r["sentiment"],
                          thematiques=r["thematiques"], langue=r["langue"],
                          urgence=r["urgence"], confiance=r["confiance"],
                          modele=r["modele"]))
    nouveaux += 1
    print(f"  [{r['sentiment']:>8}] {avis.texte[:60]}")

db.commit()
print(f"\n{nouveaux} avis de démo insérés et classifiés.")
