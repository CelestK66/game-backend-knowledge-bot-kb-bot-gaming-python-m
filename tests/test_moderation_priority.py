from game_knowledge_bot import answer_question
from knowledge_records import AskRequest


class RecordingBackend:
    def __init__(self) -> None:
        self.context: list[str] = []

    def query(self, collection: str, question: str, top_k: int) -> list[dict[str, object]]:
        assert collection == "game-backend-handbook"
        assert top_k == 2
        return [
            {
                "id": "asset-1",
                "metadata": {
                    "kind": "player_asset",
                    "title": "Emblem review",
                    "text": "Asset policy",
                },
            },
            {
                "id": "queue-1",
                "metadata": {
                    "kind": "moderation_queue",
                    "title": "Safety queue",
                    "text": "Handle credible safety reports first",
                },
            },
        ]

    def answer(self, question: str, context: list[str]) -> str:
        self.context = context
        return "Escalate the credible safety report first."


def test_moderation_context_precedes_player_asset_context() -> None:
    backend = RecordingBackend()
    result = answer_question(
        AskRequest(question="What should an on-call moderator handle first?", top_k=2),
        backend,
    )

    assert backend.context == ["Handle credible safety reports first", "Asset policy"]
    assert result.answer == "Escalate the credible safety report first."
    assert [citation.record_id for citation in result.citations] == ["queue-1", "asset-1"]
