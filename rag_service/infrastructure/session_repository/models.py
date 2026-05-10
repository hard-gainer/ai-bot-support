import json
from dataclasses import dataclass


@dataclass
class QAPairRecord:
    question: str
    answer: str

    def to_json(self) -> str:
        return json.dumps({"question": self.question, "answer": self.answer}, ensure_ascii=False)

    @classmethod
    def from_json(cls, raw: str) -> "QAPairRecord":
        data = json.loads(raw)
        return cls(question=data["question"], answer=data["answer"])
