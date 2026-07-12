"""Génération de recommandations marketing actionnables.

Transforme les statistiques de classification ("62 % d'avis négatifs sur la
livraison") en actions concrètes ("publiez un post annonçant votre garantie
de livraison 48 h"). Même double mode que le classificateur :
- ANTHROPIC_API_KEY définie  -> génération LLM contextualisée
- clé absente                -> modèles de recommandations par thématique
"""
import json
import re

from app.config import settings

LIBELLES = {
    "prix": "le prix", "qualite": "la qualité", "livraison": "la livraison",
    "service_client": "le service client", "reputation": "la réputation",
    "autre": "divers sujets",
}

PROMPT_SYSTEME = """Tu es le conseiller marketing d'une PME ivoirienne qui vend
via les réseaux sociaux. À partir des statistiques d'avis clients et d'exemples
d'avis négatifs fournis, propose au maximum 3 recommandations concrètes et
immédiatement actionnables (posts à publier, changements d'offre, réponses à
apporter), adaptées au contexte local (Abidjan, réseaux sociaux, budget PME).

Réponds UNIQUEMENT avec un tableau JSON, sans markdown :
[{"thematique": "prix|qualite|livraison|service_client|reputation|autre",
  "priorite": "haute|moyenne",
  "constat": "le fait chiffré qui motive la recommandation",
  "action": "l'action concrète à mener cette semaine",
  "impact_estime": "l'effet attendu, en une phrase"}]
"""

MODELES_MOCK = {
    "livraison": {
        "action": ("Publiez un post annonçant un engagement de délai clair "
                   "(ex. livraison sous 48 h à Abidjan) et envoyez un message "
                   "de suivi à chaque client dès l'expédition."),
        "impact_estime": "Réduction attendue des avis négatifs liés à l'attente.",
    },
    "prix": {
        "action": ("Mettez en avant la valeur (matière, durabilité, SAV) dans "
                   "vos publications et proposez une offre bundle pour adoucir "
                   "la perception du prix sans baisser vos marges."),
        "impact_estime": "Meilleure acceptation du prix, hausse du panier moyen.",
    },
    "qualite": {
        "action": ("Publiez des photos/vidéos réelles du produit sous tous les "
                   "angles et un guide des tailles ; répondez publiquement aux "
                   "avis qualité avec une proposition d'échange."),
        "impact_estime": "Moins de déceptions à la réception, confiance renforcée.",
    },
    "service_client": {
        "action": ("Définissez un délai de réponse cible (ex. 2 h en journée) "
                   "et épinglez un post expliquant comment vous contacter."),
        "impact_estime": "Amélioration du sentiment sur l'accueil et la réactivité.",
    },
    "reputation": {
        "action": ("Répondez publiquement, calmement et factuellement aux avis "
                   "à risque, puis sollicitez vos clients satisfaits pour "
                   "publier leur retour."),
        "impact_estime": "Dilution des avis négatifs par une majorité de positifs.",
    },
    "autre": {
        "action": ("Identifiez les sujets récurrents dans les avis 'autre' et "
                   "traitez le plus fréquent dans une publication dédiée."),
        "impact_estime": "Meilleure couverture des attentes clients.",
    },
}


def _generer_mock(stats: dict, exemples: list[str]) -> list[dict]:
    classement = sorted(
        stats.items(), key=lambda kv: kv[1].get("negatif", 0), reverse=True
    )
    recommandations = []
    for rang, (theme, valeurs) in enumerate(classement[:3]):
        negatifs = valeurs.get("negatif", 0)
        if negatifs == 0:
            continue
        total = sum(valeurs.values()) or 1
        modele = MODELES_MOCK.get(theme, MODELES_MOCK["autre"])
        recommandations.append({
            "thematique": theme,
            "priorite": "haute" if rang == 0 else "moyenne",
            "constat": (f"{negatifs} avis négatifs sur {total} concernant "
                        f"{LIBELLES.get(theme, theme)} "
                        f"({round(100 * negatifs / total)} %)."),
            "action": modele["action"],
            "impact_estime": modele["impact_estime"],
        })
    return recommandations


def _generer_llm(stats: dict, exemples: list[str]) -> list[dict]:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    contexte = {
        "statistiques_par_thematique": stats,
        "exemples_avis_negatifs": exemples[:15],
    }
    reponse = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1200,
        system=PROMPT_SYSTEME,
        messages=[{"role": "user",
                   "content": json.dumps(contexte, ensure_ascii=False)}],
    )
    contenu = re.sub(r"```json|```", "", reponse.content[0].text).strip()
    return json.loads(contenu)


def generer(stats: dict, exemples: list[str]) -> list[dict]:
    if settings.anthropic_api_key:
        try:
            return _generer_llm(stats, exemples)
        except Exception:
            pass
    return _generer_mock(stats, exemples)
