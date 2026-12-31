"""Read-only FastAPI deployment behind the Databricks Apps identity proxy."""

import json
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

if __package__:
    from .assistant import answer
else:
    from assistant import answer


class Question(BaseModel):
    audience: Literal["patient", "staff"]
    site: str = Field(pattern=r"^H(0[1-9]|10)$")
    question: str = Field(min_length=3, max_length=240)


def create_app(root):
    owner = (root / "owner.txt").read_text().strip().casefold()
    if not owner:
        raise ValueError("Missing owner")
    grants_file = root / "chat-access.json"
    grants = json.loads(grants_file.read_bytes()) if grants_file.exists() else {}
    data = json.loads((root / "release.json").read_bytes())
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def protect(request, call_next):
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "private, no-store",
                "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
            }
        )
        return response

    @app.get("/")
    async def index():
        return FileResponse(root / "index.html")

    @app.get("/app.js")
    async def script():
        return FileResponse(root / "app.js", media_type="text/javascript")

    @app.get("/app.css")
    async def css():
        return FileResponse(root / "app.css", media_type="text/css")

    def identity(request):
        # Only deploy behind Databricks Apps. Never trust client-supplied identities on a raw port.
        emails = request.headers.getlist("x-forwarded-email")
        if not emails:
            raise HTTPException(401)
        if len(emails) != 1:
            raise HTTPException(403)
        email = emails[0].casefold()
        if email == owner:
            return None
        grant = grants.get(email)
        if not grant or grant.get("role") not in {"patient", "staff"}:
            raise HTTPException(403)
        return grant

    @app.get("/v1/access")
    async def access(request: Request):
        return identity(request) or {"role": "owner"}

    @app.get("/v1/network")
    async def network(request: Request):
        if identity(request) is not None:
            raise HTTPException(403)
        return data

    @app.post("/v1/ask")
    def ask(request: Request, query: Question):
        grant = identity(request)
        if grant and (query.site != grant.get("site") or query.audience != grant["role"]):
            raise HTTPException(403)
        if request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
            raise HTTPException(403)
        site = next((r for r in data["hospitals"] if r["site"] == query.site), None)
        if site is None:
            raise HTTPException(404)
        return answer(query.audience, site, query.question)

    return app


def factory():
    return create_app(Path(__file__).parent)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        factory(), host="0.0.0.0", port=int(os.environ["DATABRICKS_APP_PORT"]), access_log=False
    )
