"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.auth.routes import router as auth_router
from server.deps import init_storage
from server.generation.routes import router as generation_router
from server.projects.routes import router as projects_router
from server.storage.local_data import JsonDataStorage
from server.storage.local_file import LocalFileStorage


def create_app(data_dir: str = "data") -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="AI Drama Generator API")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    data_storage = JsonDataStorage(base_dir=data_dir)
    file_storage = LocalFileStorage(base_dir=f"{data_dir}/files")
    init_storage(data_storage, file_storage)

    app.include_router(auth_router)
    app.include_router(projects_router)
    app.include_router(generation_router)

    return app


app = create_app()
