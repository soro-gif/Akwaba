"""Classification de sentiments — LLM en few-shot, adapté au contexte ivoirien.

Deux modes :
- ANTHROPIC_API_KEY définie  -> classification réelle par LLM
- clé absente                -> mode mock (règles simples) pour développer sans coût

Le prompt contient des exemples nouchi / français ivoirien : c'est le
point de départ ; il sera remplacé par le fine-tuning si le volume le justifie.
"""
import json
import re

from app.config import settings

THEMATIQUES = ["prix", "qualite", "livraison", "service_client", "reputation", "autre"]

PROMPT_SYSTEME = """Tu es un classificateur d'avis clients pour des PME ivoiriennes.
Les avis sont en français, en nouchi (argot ivoirien) ou un mélange, avec emojis.

Réponds UNIQUEMENT avec un objet JSON, sans markdown, au format :
{"sentiment": "positif|negatif|neutre|mixte",
 "thematiques": ["prix", "qualite", "livraison", "service_client", "reputation", "autre"],
 "langue": "fr|nouchi|mixte|autre",
 "urgence": true|false,
 "confiance": 0.0-1.0}

"urgence" = true si l'avis peut déclencher un bad buzz (menace publique, arnaque
alléguée, colère virale). Exemples :

Avis: "Le môgô là a géré, livraison rapide même 🔥🔥" -> {"sentiment": "positif", "thematiques": ["livraison"], "langue": "nouchi", "urgence": false, "confiance": 0.95}
Avis: "C'est trop cher deh, mais la qualité est top" -> {"sentiment": "mixte", "thematiques": ["prix", "qualite"], "langue": "mixte", "urgence": false, "confiance": 0.9}
Avis: "Vous êtes des arnaqueurs, j'ai payé depuis 2 semaines rien reçu, je vais tout balancer" -> {"sentiment": "negatif", "thematiques": ["livraison", "reputation"], "langue": "fr", "urgence": true, "confiance": 0.97}
"""

MOTS_NEGATIFS = {"arnaque", "arnaqueur", "voleur", "nul", "déçu", "decu", "jamais",
                 "cher", "mauvais", "lent", "attends", "rien"}
MOTS_POSITIFS = {"top", "géré", "gere", "rapide", "merci", "super", "bien", "qualité",
                 "qualite", "🔥", "❤", "👍"}


def _classifier_mock(texte: str) -> dict:
    t = texte.lower()
    neg = sum(m in t for m in MOTS_NEGATIFS)
    pos = sum(m in t for m in MOTS_POSITIFS)
    if neg and pos:
        sentiment = "mixte"
    elif neg > pos:
        sentiment = "negatif"
    elif pos:
        sentiment = "positif"
    else:
        sentiment = "neutre"
    thematiques = []
    if any(m in t for m in ("prix", "cher", "coûte", "coute")):
        thematiques.append("prix")
    if any(m in t for m in ("livr", "reçu", "recu", "attends", "colis")):
        thematiques.append("livraison")
    if any(m in t for m in ("qualité", "qualite", "produit")):
        thematiques.append("qualite")
    if any(m in t for m in ("service", "répond", "repond", "accueil")):
        thematiques.append("service_client")
    return {
        "sentiment": sentiment,
        "thematiques": thematiques or ["autre"],
        "langue": "fr",
        "urgence": sentiment == "negatif" and ("arnaque" in t or "balancer" in t),
        "confiance": 0.5,
        "modele": "mock",
    }


def _classifier_llm(texte: str) -> dict:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    reponse = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        system=PROMPT_SYSTEME,
        messages=[{"role": "user", "content": f"Avis: {texte!r}"}],
    )
    contenu = reponse.content[0].text
    contenu = re.sub(r"```json|```", "", contenu).strip()
    resultat = json.loads(contenu)
    resultat["modele"] = "claude-haiku-4.5"
    return resultat


def classifier(texte: str) -> dict:
    """Retourne sentiment/thématiques/langue/urgence/confiance/modele."""
    if settings.anthropic_api_key:
        try:
            return _classifier_llm(texte)
        except Exception:
            pass
    return _classifier_mock(texte)
