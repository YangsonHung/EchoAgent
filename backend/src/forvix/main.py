import uvicorn
from fastapi import FastAPI

from forvix.api.router import api_router
from forvix.core.config import get_settings
from forvix.core.exceptions import register_exception_handlers
from forvix.core.lifespan import lifespan


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app.name,
        debug=settings.app.debug,
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(api_router)
    register_exception_handlers(app)

    @app.get("/", tags=["meta"])
    async def root() -> dict[str, str]:
        return {
            "name": settings.app.name,
            "docs_url": "/docs",
        }

    return app


app = create_app()


def run() -> None:
    settings = get_settings()
    uvicorn.run(
        "forvix.main:create_app",
        factory=True,
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
    )
