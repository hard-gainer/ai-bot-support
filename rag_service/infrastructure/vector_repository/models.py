from dataclasses import dataclass


@dataclass
class SearchResult:
    text: str
    source: str
    score: float
