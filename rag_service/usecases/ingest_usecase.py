import re

import boto3
from botocore.client import Config

from infrastructure.llm.base import LLMProvider
from infrastructure.vector_repository.repository import VectorRepository


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+|\n{2,}", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for sentence in sentences:
        s_len = len(sentence)
        if current_len + s_len > chunk_size and current:
            chunks.append(" ".join(current))
            overlap_buf: list[str] = []
            acc = 0
            for s in reversed(current):
                if acc + len(s) <= overlap:
                    overlap_buf.insert(0, s)
                    acc += len(s)
                else:
                    break
            current = overlap_buf
            current_len = acc
        current.append(sentence)
        current_len += s_len + 1

    if current:
        chunks.append(" ".join(current))

    return [c for c in chunks if c.strip()]


class IngestUseCase:
    def __init__(
        self,
        llm: LLMProvider,
        vector_repo: VectorRepository,
        chunk_size: int,
        chunk_overlap: int,
        embedding_batch_size: int,
        s3_endpoint: str | None,
        s3_access_key: str,
        s3_secret_key: str,
        s3_bucket: str,
    ):
        self._llm = llm
        self._vector_repo = vector_repo
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._embedding_batch_size = embedding_batch_size
        self._s3_endpoint = s3_endpoint
        self._s3_access_key = s3_access_key
        self._s3_secret_key = s3_secret_key
        self._s3_bucket = s3_bucket

    def _s3_client(self):
        return boto3.client(
            "s3",
            endpoint_url=self._s3_endpoint,
            aws_access_key_id=self._s3_access_key,
            aws_secret_access_key=self._s3_secret_key,
            config=Config(signature_version="s3v4"),
        )

    def ensure_bucket(self) -> None:
        s3 = self._s3_client()
        try:
            s3.head_bucket(Bucket=self._s3_bucket)
        except Exception:
            s3.create_bucket(Bucket=self._s3_bucket)

    async def execute_text(self, text: str, source_name: str) -> int:
        chunks = _chunk_text(text, self._chunk_size, self._chunk_overlap)
        if not chunks:
            return 0
        embeddings = await self._llm.get_embeddings_batch(chunks, batch_size=self._embedding_batch_size)
        return await self._vector_repo.upsert(chunks, embeddings, source_name)

    async def execute_s3(self, key: str) -> int:
        text = self._load_from_s3(key)
        return await self.execute_text(text, source_name=key)

    def _load_from_s3(self, key: str) -> str:
        response = self._s3_client().get_object(Bucket=self._s3_bucket, Key=key)
        return response["Body"].read().decode("utf-8")
