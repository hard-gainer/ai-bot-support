from entities.chat_result import ChatResult
from entities.source import Source
from infrastructure.llm.base import LLMProvider
from infrastructure.session_repository.repository import SessionRepository
from infrastructure.vector_repository.repository import VectorRepository

_SYSTEM_PROMPT = """\
Ты — ассистент службы поддержки клиентов. Отвечай ТОЛЬКО на основе предоставленного контекста из базы знаний.
Если ответа нет в контексте, честно сообщи об этом и предложи обратиться к живому оператору.
Отвечай на том же языке, на котором задан вопрос. Будь вежливым и конкретным.

Всегда возвращай ответ строго в формате JSON (без markdown-обёрток, только чистый JSON):
{
  "answer": "твой ответ на вопрос пользователя",
  "suggested_questions": ["вопрос 1", "вопрос 2", "вопрос 3"]
}

Предложи 3 релевантных вопроса, которые пользователь мог бы задать следующими, исходя из темы разговора и базы знаний.\
"""


class ChatUseCase:
    def __init__(
        self,
        llm: LLMProvider,
        vector_repo: VectorRepository,
        session_repo: SessionRepository,
        top_k: int,
    ):
        self._llm = llm
        self._vector_repo = vector_repo
        self._session_repo = session_repo
        self._top_k = top_k

    async def execute(self, session_id: str, question: str) -> ChatResult:
        query_embedding = await self._llm.get_embedding(question)
        hits = await self._vector_repo.search(query_embedding, top_k=self._top_k)

        context = "\n\n".join(h.text for h in hits)
        sources = [Source(content=h.text, score=h.score) for h in hits]

        history = await self._session_repo.get_history(session_id)
        messages: list[dict] = [{"role": "system", "content": _SYSTEM_PROMPT}]
        for pair in history:
            messages.append({"role": "user", "content": pair.question})
            messages.append({"role": "assistant", "content": pair.answer})

        user_content = (
            f"Контекст из базы знаний:\n{context}\n\nВопрос: {question}"
            if context
            else f"Вопрос: {question}"
        )
        messages.append({"role": "user", "content": user_content})

        answer, suggested_questions = await self._llm.chat(messages)

        await self._session_repo.add_pair(session_id, question, answer)

        return ChatResult(
            session_id=session_id,
            answer=answer,
            suggested_questions=suggested_questions,
            sources=sources,
        )
