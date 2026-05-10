from fastapi import APIRouter

from infrastructure.session_repository.repository import SessionRepository
from presenter.models import ChatRequest, ChatResponse
from usecases.chat_usecase import ChatUseCase


def create_router(chat_usecase: ChatUseCase, session_repo: SessionRepository) -> APIRouter:
    router = APIRouter(prefix="/chat", tags=["chat"])

    @router.post("", response_model=ChatResponse)
    async def chat(request: ChatRequest) -> ChatResponse:
        session_id = request.session_id or SessionRepository.new_session_id()
        result = await chat_usecase.execute(session_id=session_id, question=request.message)
        return ChatResponse(
            session_id=result.session_id,
            answer=result.answer,
            suggested_questions=result.suggested_questions,
            sources=[
                {"content": s.content, "score": s.score} for s in result.sources
            ],
        )

    return router
