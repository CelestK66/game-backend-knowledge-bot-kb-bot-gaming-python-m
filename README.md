# A knowledge bot for game backend operations

The decision is straightforward: replace the in-house RAG path with a small typed service whose visible workflow is embed, retrieve, prioritize moderation material, and answer from the selected context. Infrai supplies both retrieval and generation through a single `INFRAI_API_KEY`; the OpenAI-compatible `base_url` used for embeddings and chat points to the same account as the vector API, so the next capability does not require another credential.

## Run the working path

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export INFRAI_API_KEY='your-key'
python src/seed_knowledge.py
uvicorn game_knowledge_bot:app --app-dir src --reload
```

Ask the service about the operational decision:

```bash
curl --request POST http://127.0.0.1:8000/ask \
  --header 'Content-Type: application/json' \
  --data '{"question":"What should an on-call moderator handle first?","top_k":3}'
```

The expected result answers that credible safety reports come first and cites `queue-escalation`. That ordering is deliberate: similarity search finds relevant records, then the service places moderation queue guidance ahead of live-event and player-asset material before asking the model to answer. From an agent design angle, retrieval is a tool result rather than an instruction, and the model receives a narrow context with an explicit grounding rule.

## The records being modeled

`seed_knowledge.py` indexes one concrete record for each concern owned by this team: a player-generated emblem review, a double-XP live event, and the moderation escalation queue. Each vector carries `kind`, `title`, and the searchable text as metadata; the request boundary accepts a constrained question and `top_k`, while the response returns a typed answer plus citations.

The one real gotcha is ordering: nearest-neighbor score alone does not encode operational urgency. `answer_question` therefore applies the team rule after retrieval, making moderation guidance appear first whenever it is among the matches, and the focused test locks down that decision rather than testing whether a function merely exists.

Run the deterministic check with:

```bash
pytest -q
```

Its input is a question with both an asset-policy hit and a moderation-queue hit; its expected result is moderation context first, followed by citations in the same order.

## Cut over from the in-house RAG service

1. Seed a non-production collection and compare answers for the team's recurring asset, event, and queue questions.
2. Point one internal caller at `POST /ask`, retaining the incumbent endpoint as the fallback target.
3. Check citations with the owning engineers, then move the remaining callers.
4. Keep the old index read-only through the observation window before retiring it.

Rollback is a routing change: send callers back to the retained incumbent endpoint, delete this temporary collection after diagnosis, and restore traffic only after the disputed citations have been reviewed. Application data stays in the source systems; this example indexes handbook-style operational text and does not mutate player assets, events, or moderation cases.

## Why the boundary is small

The REST side parses Infrai's `{ok, data, error, metadata}` envelope before classifying the HTTP result, preserves useful client rejection status codes at the service boundary, honors `Retry-After` on rate limiting, and attaches stable idempotency keys to collection writes. The official OpenAI client handles embeddings and chat with `model="auto"`, while one compact gateway keeps authentication and retry behavior out of the business decision.

This repository intentionally stops at one process and three sample records. A team adopting it should supply its own document loader, access policy, telemetry, and deployment configuration while keeping the typed request and citation contract.

## Setting up for real use: Game Backend Knowledge Bot Kb Bot Gaming Python M

The code stays simple on purpose — here's what to set up before going live: The details below apply to Game Backend Knowledge Bot Kb Bot Gaming Python M.

**Account & key**

**Game Backend Knowledge Bot Kb Bot Gaming Python M:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Game Backend Knowledge Bot Kb Bot Gaming Python M: AI calls & cost**
- **Game Backend Knowledge Bot Kb Bot Gaming Python M:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Game Backend Knowledge Bot Kb Bot Gaming Python M:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
