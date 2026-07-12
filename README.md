# Akwaba — Analyse de sentiments pour PME 🦜

MVP de la plateforme : collecte des avis clients sur les réseaux sociaux,
classification automatique (sentiment, thématiques, bad buzz), dashboard et
recommandations marketing actionnables. Architecture pensée dès le départ
pour les agents IA de la Phase 2 (Djula/ventes, Sagesse/comptabilité,
agent stocks) via un event bus.

**Aucune dépendance externe requise** : SQLite intégré, mode mock sans clé
API. Python 3.11+ suffit.

## Démarrage (Windows / Git Bash)

```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                 # SQLite par défaut, rien à modifier

python -m scripts.seed               # avis de démo + classification
uvicorn app.main:app --reload
```

Puis ouvrir :
- **http://localhost:8000** — tableau de bord (score, alertes, sujets phares)
- **http://localhost:8000/recommandations-ui** — recommandations actionnables
- http://localhost:8000/docs — API Swagger

Relancer `python -m scripts.seed` à volonté pour ajouter des avis de démo.

## Structure

```
app/
├── main.py               # API FastAPI + pages du dashboard
├── config.py             # Configuration (.env)
├── database.py           # SQLAlchemy (SQLite local, PostgreSQL en prod)
├── models.py             # Entreprise, CompteSocial, Avis, Classification,
│                         # Recommandation
├── events.py             # Event bus (optionnel, tolérant à l'absence de Redis)
├── connectors/           # Un connecteur par plateforme, format normalisé
│   ├── mock.py           #   générateur d'avis ivoiriens réalistes
│   └── meta.py           #   Facebook/Instagram (squelette, attend validation)
├── nlp/
│   ├── classifier.py     # Sentiment/thématiques : LLM few-shot ou mode mock
│   └── recommandations.py# Constat -> action marketing concrète
├── workers/              # (Optionnel) Celery : collecte planifiée
└── static/               # Dashboard + page recommandations (navy/orange)
scripts/seed.py           # Démo synchrone, sans dépendance
```

## Modes de fonctionnement

| Élément            | Sans rien installer     | Avec ANTHROPIC_API_KEY   |
|--------------------|-------------------------|--------------------------|
| Classification     | Règles lexicales (mock) | Claude Haiku few-shot    |
| Recommandations    | Modèles par thématique  | Rédigées depuis les avis |
| Base de données    | SQLite (fichier local)  | idem                     |

La collecte planifiée (Celery) et l'event bus temps réel nécessitent un
Redis — utile plus tard en déploiement serveur, jamais bloquant en local.

## Prochaines étapes

1. Validation d'app Meta (chemin critique — lancer immédiatement)
2. Dataset : 500 avis réels annotés (annotation étudiante, consensus)
3. Mesure de la précision LLM vs annotations (objectif ≥ 85 %)
4. Connecteurs Google Business et TikTok
5. Rapport hebdomadaire automatique (PDF / WhatsApp)
