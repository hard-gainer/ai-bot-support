from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: Optional[str] = Field(
        default=None,
        description="Идентификатор сессии. Если не указан — создаётся автоматически.",
    )
    message: str = Field(..., description="Сообщение пользователя")


class SourceResponse(BaseModel):
    content: str
    score: float


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    suggested_questions: list[str] = []
    sources: list[SourceResponse] = []


class IngestRequest(BaseModel):
    text: Optional[str] = Field(default=None, description="Текст для прямой загрузки")
    s3_key: Optional[str] = Field(default=None, description="Ключ объекта в S3")
    source_name: Optional[str] = Field(default=None, description="Имя источника для метаданных")


class IngestResponse(BaseModel):
    status: str = "success"
    chunks_count: int
    source_name: str


class HealthResponse(BaseModel):
    status: str
    vector_db: str
    session_store: str
