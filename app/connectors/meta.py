"""Connecteur Meta (Facebook Pages + Instagram) — squelette.

À compléter une fois la validation d'app Meta obtenue.
Permissions requises : pages_read_engagement, pages_read_user_content,
instagram_basic, instagram_manage_comments.
Docs : https://developers.facebook.com/docs/graph-api
"""
from datetime import datetime

import httpx

from app.connectors.base import AvisNormalise, ConnecteurBase

GRAPH = "https://graph.facebook.com/v21.0"


class ConnecteurFacebook(ConnecteurBase):
    plateforme = "facebook"

    def recuperer_avis(self, depuis: datetime | None = None) -> list[AvisNormalise]:
        if not self.jeton_acces:
            raise RuntimeError("Jeton d'accès Meta manquant")
        # 1) posts récents de la page, 2) commentaires de chaque post.
        params = {"access_token": self.jeton_acces, "fields": "id,created_time"}
        r = httpx.get(f"{GRAPH}/{self.identifiant_externe}/posts", params=params)
        r.raise_for_status()
        avis: list[AvisNormalise] = []
        for post in r.json().get("data", []):
            rc = httpx.get(
                f"{GRAPH}/{post['id']}/comments",
                params={
                    "access_token": self.jeton_acces,
                    "fields": "id,message,from,created_time",
                },
            )
            rc.raise_for_status()
            for c in rc.json().get("data", []):
                if not c.get("message"):
                    continue
                avis.append(
                    AvisNormalise(
                        id_externe=c["id"],
                        texte=c["message"],
                        auteur=(c.get("from") or {}).get("name"),
                        publie_le=datetime.fromisoformat(
                            c["created_time"].replace("+0000", "+00:00")
                        ).replace(tzinfo=None),
                        brut=c,
                    )
                )
        return avis
