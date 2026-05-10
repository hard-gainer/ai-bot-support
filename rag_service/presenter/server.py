import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from infrastructure.session_repository.repository import SessionRepository
from infrastructure.vector_repository.repository import VectorRepository
from presenter.models import HealthResponse
from presenter.routers import chat, documents
from usecases.chat_usecase import ChatUseCase
from usecases.ingest_usecase import IngestUseCase

logger = logging.getLogger(__name__)


class Server:
    def __init__(
        self,
        chat_usecase: ChatUseCase,
        ingest_usecase: IngestUseCase,
        vector_repo: VectorRepository,
        session_repo: SessionRepository,
    ):
        self._vector_repo = vector_repo
        self._session_repo = session_repo

        @asynccontextmanager
        async def lifespan(app: FastAPI):
            logger.info("Initializing vector store collection...")
            await self._vector_repo.ensure_collection()
            logger.info("Ensuring S3 bucket exists...")
            ingest_usecase.ensure_bucket()
            logger.info("RAG service is ready.")
            yield

        self.app = FastAPI(lifespan=lifespan)

        self.app.include_router(chat.create_router(chat_usecase, session_repo))
        self.app.include_router(documents.create_router(ingest_usecase))
        self._register_health()

    def _register_health(self) -> None:
        @self.app.get("/health", response_model=HealthResponse, tags=["system"])
        async def health() -> HealthResponse:
            vdb_ok = await self._vector_repo.health_check()
            redis_ok = await self._session_repo.health_check()
            return HealthResponse(
                status="ok",
                vector_db="ok" if vdb_ok else "error",
                session_store="ok" if redis_ok else "error",
            )

    def run(self, host: str = "0.0.0.0", port: int = 8000) -> None:
        uvicorn.run(self.app, host=host, port=port)
