from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.database import Base, engine
from app.routers import avis, dashboard, recommandations

app = FastAPI(
    title="Akwaba API",
    description="Analyse de sentiments des réseaux sociaux pour PME — MVP",
    version="0.1.0",
)

app.include_router(avis.router)
app.include_router(dashboard.router)
app.include_router(recommandations.router)


@app.on_event("startup")
def creer_tables():
    # MVP : create_all suffit ; passer à Alembic dès la première migration réelle.
    Base.metadata.create_all(bind=engine)


STATIC = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def racine():
    return FileResponse(STATIC / "index.html")


@app.get("/recommandations-ui", include_in_schema=False)
def page_recommandations():
    return FileResponse(STATIC / "recommandations.html")


@app.get("/sante")
def sante():
    return {"service": "akwaba", "statut": "ok"}
