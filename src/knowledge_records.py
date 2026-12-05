"""Typed records shared by indexing and retrieval."""

from typing import Literal

from pydantic import BaseModel, Field


KnowledgeKind = Literal["player_asset", "live_event", "moderation_queue"]


class KnowledgeRecord(BaseModel):
    record_id: str
    kind: KnowledgeKind
    title: str
    body: str

    def searchable_text(self) -> str:
        return f"{self.kind}: {self.title}\n{self.body}"


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    top_k: int = Field(default=4, ge=1, le=10)


class Citation(BaseModel):
    record_id: str
    kind: KnowledgeKind
    title: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
