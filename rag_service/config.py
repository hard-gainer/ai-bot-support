from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # LLM provider
    api_key: str
    api_base_url: str = "https://foundation-models.api.cloud.ru/v1"
    llm_model: str = "GigaChat/GigaChat-2-Max"
    embedding_model: str = "Qwen/Qwen3-Embedding-0.6B"
    embedding_dimension: int = 1024

    # Qdrant
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "knowledge_base"

    # S3 / MinIO
    s3_endpoint: Optional[str] = "http://minio:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "knowledge-base"

    # RAG params
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 5
    embedding_batch_size: int = 8

    # Redis session store
    redis_url: str = "redis://redis:6379"
    # 30 minutes ttl
    session_ttl_seconds: int = 1800
    max_history_pairs: int = 3

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
