"""Create and populate the game backend knowledge collection."""

from infrai_gateway import InfraiGateway
from game_knowledge_bot import COLLECTION
from knowledge_records import KnowledgeRecord


RECORDS = [
    KnowledgeRecord(
        record_id="asset-emblem-review",
        kind="player_asset",
        title="Player emblem review",
        body="New emblems remain private until automated checks and a moderator review complete.",
    ),
    KnowledgeRecord(
        record_id="event-double-xp",
        kind="live_event",
        title="Double XP event operations",
        body="Confirm the event window in UTC, publish the configuration, then watch enrollment metrics.",
    ),
    KnowledgeRecord(
        record_id="queue-escalation",
        kind="moderation_queue",
        title="Moderation escalation order",
        body="Review credible safety reports before economy abuse, naming, and cosmetic reports.",
    ),
]


def seed() -> None:
    gateway = InfraiGateway()
    embeddings = [gateway.embed(record.searchable_text()) for record in RECORDS]
    gateway.create_collection(COLLECTION, len(embeddings[0]))
    gateway.upsert(
        COLLECTION,
        [
            {
                "id": record.record_id,
                "embedding": embedding,
                "metadata": {
                    "kind": record.kind,
                    "title": record.title,
                    "text": record.searchable_text(),
                },
            }
            for record, embedding in zip(RECORDS, embeddings, strict=True)
        ],
    )
    print(f"Indexed {len(RECORDS)} game backend records into {COLLECTION}.")


if __name__ == "__main__":
    seed()
