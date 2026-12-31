"""Read-only FastAPI deployment behind the Databricks Apps identity proxy."""

import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse


def create_app(root):
    owner = (root / "owner.txt").read_text().strip().casefold()
    if not owner:
        raise ValueError("Missing owner")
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

    @app.get("/v1/network")
    async def network(request: Request):
        # Only deploy behind Databricks Apps. Never trust client-supplied identities on a raw port.
        emails = request.headers.getlist("x-forwarded-email")
        if not emails:
            raise HTTPException(401)
        if len(emails) != 1 or emails[0].casefold() != owner:
            raise HTTPException(403)
        return data

    return app


def factory():
    return create_app(Path(__file__).parent)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        factory(), host="0.0.0.0", port=int(os.environ["DATABRICKS_APP_PORT"]), access_log=False
    )
