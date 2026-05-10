import uuid

import redis.asyncio as aioredis

from entities.qa_pair import QAPair

from .models import QAPairRecord


class SessionRepository:
    def __init__(self, redis_url: str, ttl_seconds: int, max_pairs: int):
        self._redis = aioredis.from_url(redis_url, decode_responses=True)
        self._ttl = ttl_seconds
        self._max_pairs = max_pairs

    def _key(self, session_id: str) -> str:
        return f"session:{session_id}"

    async def get_history(self, session_id: str) -> list[QAPair]:
        raws = await self._redis.lrange(self._key(session_id), 0, -1)
        return [
            QAPair(question=r.question, answer=r.answer)
            for raw in raws
            for r in [QAPairRecord.from_json(raw)]
        ]

    async def add_pair(self, session_id: str, question: str, answer: str) -> None:
        key = self._key(session_id)
        record = QAPairRecord(question=question, answer=answer)
        async with self._redis.pipeline() as pipe:
            pipe.rpush(key, record.to_json())
            pipe.ltrim(key, -self._max_pairs, -1)
            pipe.expire(key, self._ttl)
            await pipe.execute()

    async def health_check(self) -> bool:
        try:
            await self._redis.ping()
            return True
        except Exception:
            return False

    @staticmethod
    def new_session_id() -> str:
        return str(uuid.uuid4())
