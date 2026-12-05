"""Small Infrai boundary for vector search and OpenAI-compatible AI calls."""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from typing import Any
from uuid import uuid4

import requests
from openai import OpenAI


BASE_URL = "https://api.infrai.cc/v1"


class InfraiError(Exception):
    def __init__(self, code: str, detail: object, status_code: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiGateway:
    def __init__(
        self,
        api_key: str | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        key = api_key or os.environ["INFRAI_API_KEY"]
        self._headers = {"Authorization": f"Bearer {key}"}
        self._session = requests.Session()
        self._sleep = sleep
        self._ai = OpenAI(base_url="https://api.infrai.cc/v1", api_key=key)

    def embed(self, text: str) -> list[float]:
        result = self._ai.embeddings.create(model="auto", input=text)
        return result.data[0].embedding

    def create_collection(self, collection: str, dimension: int) -> None:
        self._request(
            "POST",
            "/vector/collection/create",
            {
                "collection": collection,
                "dimension": dimension,
                "metric": "cosine",
                "metadata": {"purpose": "game-backend-knowledge"},
            },
            idempotency_key=f"collection:{collection}:{uuid4()}",
        )

    def upsert(self, collection: str, vectors: list[dict[str, Any]]) -> None:
        stable_ids = ",".join(sorted(str(vector["id"]) for vector in vectors))
        self._request(
            "POST",
            "/vector/upsert",
            {"collection": collection, "vectors": vectors},
            idempotency_key=f"upsert:{collection}:{stable_ids}:{uuid4()}",
        )

    def query(self, collection: str, question: str, top_k: int) -> list[dict[str, Any]]:
        data = self._request(
            "POST",
            "/vector/query",
            {
                "collection": collection,
                "embedding": self.embed(question),
                "top_k": top_k,
                "filter": {},
                "include_metadata": True,
            },
        )
        return list(data["items"])

    def answer(self, question: str, context: list[str]) -> str:
        joined = "\n\n".join(context)
        completion = self._ai.chat.completions.create(
            model="auto",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer only from the supplied game-backend context. "
                        "State when the context does not contain the answer."
                    ),
                },
                {"role": "user", "content": f"Context:\n{joined}\n\nQuestion: {question}"},
            ],
        )
        return completion.choices[0].message.content or "No answer was returned."

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> Any:
        headers = dict(self._headers)
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(4):
            response = self._session.request(
                method=method,
                url=f"{BASE_URL}{path}",
                headers=headers,
                json=payload,
                timeout=30,
            )
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise InfraiError("INVALID_RESPONSE", "Response was not JSON", response.status_code)

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    self._sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
                raise InfraiError(
                    str(error.get("code", "REQUEST_REJECTED")),
                    error,
                    response.status_code,
                )
            if response.status_code >= 500:
                response.raise_for_status()
            return envelope.get("data")

        raise RuntimeError(f"request attempts exhausted: {uuid4()}")
