import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import Settings
from app.database.db import Repository
from app.services.predictor import Predictor, Unavailable

log = logging.getLogger("phishguard")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.repo = Repository(settings.database_url)
        app.state.predictor = Predictor(settings.models_dir)  # loaded once
        yield

    app = FastAPI(title="PhishGuard AI", version="1.0", lifespan=lifespan,
                  description="Educational phishing detection prototype. Submitted URLs are never visited.")
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors, allow_methods=["*"], allow_headers=["*"])
    app.include_router(router)

    @app.exception_handler(Unavailable)
    def unavailable(_, exc):
        return JSONResponse({"detail": str(exc)}, 503)

    @app.exception_handler(ValueError)
    def invalid(_, exc):
        return JSONResponse({"detail": str(exc)}, 422)

    @app.exception_handler(Exception)
    def crash(_, exc):
        log.exception("unhandled error", exc_info=exc)
        return JSONResponse({"detail": "Internal error. See the server log."}, 500)

    return app


app = create_app()
