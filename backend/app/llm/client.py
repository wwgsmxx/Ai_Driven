from __future__ import annotations

import json
from typing import Any, Protocol

import httpx

from app.core.config import settings


class LLMError(Exception):
    """Жергілікті LLM шақыруындағы немесе жауабындағы қате."""


class LLMClient(Protocol):
    model: str

    def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
    ) -> str: ...

    def status(self) -> str: ...


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.model = model or settings.llm_model
        self.timeout = (
            timeout if timeout is not None else settings.llm_timeout_seconds
        )

    def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
    ) -> str:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "format": schema,
            "stream": False,
            "options": {"temperature": 0.2},
        }
        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json=body,
                timeout=self.timeout,
            )
            response.raise_for_status()
            content = response.json()["message"]["content"]
        except httpx.TimeoutException as exc:
            raise LLMError(
                f"LLM жауап беру уақыты өтті ({self.timeout} с)"
            ) from exc
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise LLMError(f"LLM қатесі: {exc!r}") from exc

        if not isinstance(content, str) or not content.strip():
            raise LLMError("LLM бос жауап қайтарды")
        return content

    def status(self) -> str:
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=2.0)
            response.raise_for_status()
            models = [
                str(item.get("name", ""))
                for item in response.json().get("models", [])
            ]
        except (httpx.HTTPError, ValueError):
            return "down"

        target_base = self.model.split(":", 1)[0]
        for name in models:
            if name == self.model or name.split(":", 1)[0] == target_base:
                return "up"
        return "model-missing"


class FakeLLMClient:
    """Тесттер мен әлсіз ПК үшін бір дайын JSON қайтаратын фейк клиент."""

    def __init__(
        self,
        response_json: str | None = None,
        model: str = "fake",
    ) -> None:
        self.model = model
        self._response_json = response_json or json.dumps(
            {
                "questions": [
                    {
                        "text": "HTTP деген не?",
                        "options": [
                            "Гипермәтінді беру хаттамасы",
                            "Бағдарламалау тілі",
                            "Дерекқор жүйесі",
                            "Операциялық жүйе",
                        ],
                        "correct_index": 0,
                    }
                ]
            },
            ensure_ascii=False,
        )

    def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
    ) -> str:
        return self._response_json

    def status(self) -> str:
        return "fake"


def get_llm_client() -> LLMClient:
    if settings.llm_provider == "fake":
        return FakeLLMClient()
    return OllamaClient()
