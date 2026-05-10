import logging

from config import settings
from infrastructure.llm.openai_provider import OpenAIProvider
from infrastructure.session_repository.repository import SessionRepository
from infrastructure.vector_repository.repository import VectorRepository
from presenter.server import Server
from usecases.chat_usecase import ChatUseCase
from usecases.ingest_usecase import IngestUseCase

logging.basicConfig(level=logging.INFO)


def create_server() -> Server:
    llm = OpenAIProvider(
        api_key=settings.api_key,
        base_url=settings.api_base_url,
        llm_model=settings.llm_model,
        embedding_model=settings.embedding_model,
    )
    vector_repo = VectorRepository(
        url=settings.qdrant_url,
        collection=settings.qdrant_collection,
        embedding_dimension=settings.embedding_dimension,
    )
    session_repo = SessionRepository(
        redis_url=settings.redis_url,
        ttl_seconds=settings.session_ttl_seconds,
        max_pairs=settings.max_history_pairs,
    )
    chat_uc = ChatUseCase(
        llm=llm,
        vector_repo=vector_repo,
        session_repo=session_repo,
        top_k=settings.top_k,
    )
    ingest_uc = IngestUseCase(
        llm=llm,
        vector_repo=vector_repo,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        embedding_batch_size=settings.embedding_batch_size,
        s3_endpoint=settings.s3_endpoint,
        s3_access_key=settings.s3_access_key,
        s3_secret_key=settings.s3_secret_key,
        s3_bucket=settings.s3_bucket,
    )
    return Server(
        chat_usecase=chat_uc,
        ingest_usecase=ingest_uc,
        vector_repo=vector_repo,
        session_repo=session_repo,
    )


_server = create_server()
app = _server.app

if __name__ == "__main__":
    _server.run()
