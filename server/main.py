"""FastAPI application factory."""

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from server.auth.routes import router as auth_router
from server.brainstorm.routes import router as brainstorm_router
from server.categories.routes import router as categories_router
from server.deps import init_llm, init_storage
from server.generation.routes import router as generation_router
from server.llm.minimax_provider import MiniMaxProvider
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
    init_llm(MiniMaxProvider(api_key="MOCK"))

    app.include_router(auth_router)
    app.include_router(projects_router)
    app.include_router(categories_router)
    app.include_router(generation_router)
    app.include_router(brainstorm_router)

    @app.get("/api/files/{project_id}/{category}/{filename}")
    def serve_file(project_id: str, category: str, filename: str):
        path = file_storage.get_file_path(project_id, category, filename)
        if not os.path.exists(path):
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(path)

    return app


app = create_app()
