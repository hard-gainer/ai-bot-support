from dataclasses import dataclass


@dataclass
class Source:
    content: str
    score: float
