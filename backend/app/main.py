from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.auth.routes import router
from app.catalog import router as catalog_router
from app.config import Settings
from app.ranking import router as ranking_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            pool_timeout=5,
            connect_args={"connect_timeout": 3},
        )
        cache = Redis.from_url(settings.redis_url, socket_timeout=2, socket_connect_timeout=2)
        app.state.sessions = sessionmaker(engine, expire_on_commit=False)
        app.state.cache = cache
        try:
            yield
        finally:
            cache.close()
            engine.dispose()

    app = FastAPI(title="ReelRank API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.include_router(ranking_router, prefix="/api/v1")
    app.include_router(catalog_router, prefix="/api/v1")
    app.include_router(router, prefix="/api/v1")

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()
                ],
            },
        )

    @app.get("/api/health/live")
    def live() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/api/health/ready")
    def ready() -> dict[str, str]:
        try:
            with app.state.sessions() as db:
                db.execute(text("SELECT 1 FROM users LIMIT 1"))
            app.state.cache.ping()
        except (SQLAlchemyError, RedisError) as exc:
            raise HTTPException(503, "Dependencies unavailable") from exc
        return {"status": "ready"}

    return app
