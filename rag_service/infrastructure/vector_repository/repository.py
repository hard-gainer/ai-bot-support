import hashlib
import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from .models import SearchResult


def _point_id(source: str, chunk_index: int) -> str:
    """Deterministic UUID based on source + chunk index so re-ingestion overwrites duplicates."""
    h = hashlib.md5(f"{source}:{chunk_index}".encode()).hexdigest()
    return str(uuid.UUID(h))


class VectorRepository:
    def __init__(self, url: str, collection: str, embedding_dimension: int):
        self._client = AsyncQdrantClient(url=url)
        self._collection = collection
        self._dimension = embedding_dimension

    async def ensure_collection(self) -> None:
        collections = await self._client.get_collections()
        existing = {c.name for c in collections.collections}
        if self._collection not in existing:
            await self._client.create_collection(
                collection_name=self._collection,
                vectors_config=VectorParams(size=self._dimension, distance=Distance.COSINE),
            )

    async def upsert(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        source: str,
    ) -> int:
        points = [
            PointStruct(
                id=_point_id(source, i),
                vector=embedding,
                payload={"text": text, "source": source, "chunk_index": i},
            )
            for i, (text, embedding) in enumerate(zip(texts, embeddings))
        ]
        await self._client.upsert(collection_name=self._collection, points=points)
        return len(points)

    async def search(self, query_embedding: list[float], top_k: int) -> list[SearchResult]:
        # Fetch extra candidates to have room after deduplication
        hits = await self._client.search(
            collection_name=self._collection,
            query_vector=query_embedding,
            limit=top_k * 3,
            with_payload=True,
        )
        seen: set[str] = set()
        results: list[SearchResult] = []
        for h in hits:
            if not h.payload:
                continue
            text = h.payload.get("text", "")
            if text in seen:
                continue
            seen.add(text)
            results.append(
                SearchResult(
                    text=text,
                    source=h.payload.get("source", ""),
                    score=h.score,
                )
            )
            if len(results) == top_k:
                break
        return results

    async def health_check(self) -> bool:
        try:
            await self._client.get_collections()
            return True
        except Exception:
            return False
