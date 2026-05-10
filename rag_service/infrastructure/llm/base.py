from abc import ABC, abstractmethod


class LLMProvider(ABC):
    @abstractmethod
    async def get_embedding(self, text: str) -> list[float]: ...

    @abstractmethod
    async def get_embeddings_batch(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    async def chat(self, messages: list[dict]) -> tuple[str, list[str]]:
        """Returns (answer, suggested_questions)."""
        ...
