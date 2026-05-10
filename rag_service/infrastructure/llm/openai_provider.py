import json
import re

from openai import AsyncOpenAI

from .base import LLMProvider


class OpenAIProvider(LLMProvider):
    def __init__(
        self,
        api_key: str,
        base_url: str,
        llm_model: str,
        embedding_model: str,
    ):
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self._llm_model = llm_model
        self._embedding_model = embedding_model

    async def get_embedding(self, text: str) -> list[float]:
        response = await self._client.embeddings.create(
            model=self._embedding_model,
            input=text,
        )
        return response.data[0].embedding

    async def get_embeddings_batch(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        all_embeddings: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            response = await self._client.embeddings.create(
                model=self._embedding_model,
                input=batch,
            )
            all_embeddings.extend(
                item.embedding for item in sorted(response.data, key=lambda x: x.index)
            )
        return all_embeddings

    async def chat(self, messages: list[dict]) -> tuple[str, list[str]]:
        response = await self._client.chat.completions.create(
            model=self._llm_model,
            max_tokens=800,
            temperature=0.5,
            top_p=0.95,
            messages=messages,
        )
        content = response.choices[0].message.content or ""
        return self._parse_response(content)

    @staticmethod
    def _parse_response(content: str) -> tuple[str, list[str]]:
        content = content.strip()

        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n?", "", content)
            content = re.sub(r"\n?```$", "", content.strip()).strip()

        try:
            data = json.loads(content)
            answer = str(data.get("answer", ""))
            questions = [str(q) for q in data.get("suggested_questions", []) if q]
            return answer, questions
        except json.JSONDecodeError:
            pass

        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group())
                return str(data.get("answer", content)), [
                    str(q) for q in data.get("suggested_questions", []) if q
                ]
            except json.JSONDecodeError:
                pass

        return content, []
