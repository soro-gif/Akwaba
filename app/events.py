"""Event bus — la décision structurante de l'architecture.

Chaque fait métier (avis classifié, bad buzz détecté) est publié sur un
Redis Stream. Aujourd'hui, seul le dashboard les consomme. En Phase 2,
les agents (Djula/ventes, Sagesse/compta, stocks) s'abonneront au même
flux sans modifier le code existant.
"""
import json

import redis

from app.config import settings

STREAM = "akwaba:evenements"
_client = None


def _redis():
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def publier(type_evenement: str, donnees: dict) -> None:
    """Publie un événement, ex: publier('avis.classifie', {...}).

    Sans Redis (développement local léger), l'événement est simplement
    ignoré : l'event bus est un canal d'extension, jamais un bloqueur.
    """
    try:
        _redis().xadd(STREAM, {"type": type_evenement,
                               "donnees": json.dumps(donnees)})
    except Exception:
        pass


def lire_recents(n: int = 50) -> list[dict]:
    try:
        entrees = _redis().xrevrange(STREAM, count=n)
    except Exception:
        return []
    return [
        {"id": eid, "type": e["type"], "donnees": json.loads(e["donnees"])}
        for eid, e in entrees
    ]
