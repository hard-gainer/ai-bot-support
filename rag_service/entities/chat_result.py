from dataclasses import dataclass, field

from .source import Source


@dataclass
class ChatResult:
    session_id: str
    answer: str
    suggested_questions: list[str] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
