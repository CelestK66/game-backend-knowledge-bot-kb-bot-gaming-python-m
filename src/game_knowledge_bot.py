"""HTTP entry point for the game backend knowledge assistant."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException

from infrai_gateway import InfraiError, InfraiGateway
from knowledge_records import AskRequest, AskResponse, Citation


COLLECTION = "game-backend-handbook"
PRIORITY = {"moderation_queue": 0, "live_event": 1, "player_asset": 2}


def answer_question(request: AskRequest, backend: Any) -> AskResponse:
    hits = backend.query(COLLECTION, request.question, request.top_k)
    ranked = sorted(
        hits,
        key=lambda hit: PRIORITY.get(str(hit["metadata"]["kind"]), len(PRIORITY)),
    )
    context = [str(hit["metadata"]["text"]) for hit in ranked]
    answer = backend.answer(request.question, context)
    citations = [
        Citation(
            record_id=str(hit["id"]),
            kind=hit["metadata"]["kind"],
            title=str(hit["metadata"]["title"]),
        )
        for hit in ranked
    ]
    return AskResponse(answer=answer, citations=citations)


app = FastAPI(title="Game backend knowledge bot")


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    try:
        return answer_question(request, InfraiGateway())
    except InfraiError as exc:
        client_status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(
            status_code=client_status,
            detail={"code": exc.code, "message": str(exc.detail)},
        ) from exc
