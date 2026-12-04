from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select

from app.core.deps import get_ai_service
from app.llm.client import FakeLLMClient, LLMError
from app.main import app
from app.models.question import Question
from app.schemas.ai import GenerateRequest
from app.services.ai_service import AIService, fallback_questions

SAMPLE_TEXT = (
    "HTTP (HyperText Transfer Protocol) — клиент пен сервер арасында гипермәтін "
    "алмасуға арналған хаттама. GET сұранысы деректі оқу үшін, ал POST сұранысы "
    "жаңа ресурс құру үшін қолданылады."
)


class _BrokenLLMClient:
    model = "broken"

    def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
    ) -> str:
        raise LLMError("LLM қолжетімсіз")

    def status(self) -> str:
        return "down"


class _StaticLLMClient:
    model = "static"

    def __init__(self, raw: str) -> None:
        self._raw = raw

    def generate_json(
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any],
    ) -> str:
        return self._raw

    def status(self) -> str:
        return "fake"


def test_generate_with_fake_llm(client, db, make_token, bearer):
    app.dependency_overrides[get_ai_service] = lambda: AIService(FakeLLMClient())
    teacher_headers = bearer(make_token(roles=("teacher",)))

    res = client.post(
        "/api/ai/generate-questions",
        json={"text": SAMPLE_TEXT, "count": 1, "language": "kk"},
        headers=teacher_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "ai"
    assert body["model"] == "fake"
    assert body["warning"] is None
    assert body["prompt_version"] == "v1"
    assert len(body["questions"]) == 1
    assert db.scalars(select(Question)).all() == []


def test_llm_down_uses_fallback(client, make_token, bearer):
    app.dependency_overrides[get_ai_service] = lambda: AIService(_BrokenLLMClient())
    teacher_headers = bearer(make_token(roles=("teacher",)))

    res = client.post(
        "/api/ai/generate-questions",
        json={"text": SAMPLE_TEXT, "count": 3, "language": "kk"},
        headers=teacher_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "fallback"
    assert body["model"] is None
    assert body["warning"]
    assert len(body["questions"]) == 3


def test_invalid_llm_json_is_rejected(client, make_token, bearer):
    teacher_headers = bearer(make_token(roles=("teacher",)))

    # 1) Жарамсыз JSON
    app.dependency_overrides[get_ai_service] = lambda: AIService(
        _StaticLLMClient("not-a-json")
    )
    r1 = client.post(
        "/api/ai/generate-questions",
        json={"text": SAMPLE_TEXT, "count": 2, "language": "kk"},
        headers=teacher_headers,
    )
    assert r1.status_code == 200
    assert r1.json()["source"] == "fallback"
    assert r1.json()["model"] is None
    assert r1.json()["warning"]

    # 2) correct_index нұсқалар санынан тыс
    bad_index = json.dumps(
        {
            "questions": [
                {
                    "text": "HTTP деген не?",
                    "options": ["Хаттама", "Тіл"],
                    "correct_index": 5,
                }
            ]
        }
    )
    app.dependency_overrides[get_ai_service] = lambda: AIService(
        _StaticLLMClient(bad_index)
    )
    r2 = client.post(
        "/api/ai/generate-questions",
        json={"text": SAMPLE_TEXT, "count": 2, "language": "kk"},
        headers=teacher_headers,
    )
    assert r2.status_code == 200
    assert r2.json()["source"] == "fallback"
    assert r2.json()["model"] is None
    assert r2.json()["warning"]

    # 3) Бос сұрақтар тізімі
    app.dependency_overrides[get_ai_service] = lambda: AIService(
        _StaticLLMClient('{"questions": []}')
    )
    r3 = client.post(
        "/api/ai/generate-questions",
        json={"text": SAMPLE_TEXT, "count": 2, "language": "kk"},
        headers=teacher_headers,
    )
    assert r3.status_code == 200
    assert r3.json()["source"] == "fallback"
    assert r3.json()["model"] is None
    assert r3.json()["warning"]


def test_students_cannot_use_ai(client, make_token, bearer):
    app.dependency_overrides[get_ai_service] = lambda: AIService(FakeLLMClient())
    payload = {"text": SAMPLE_TEXT, "count": 2, "language": "kk"}

    # Токенсіз -> 401
    assert client.post("/api/ai/generate-questions", json=payload).status_code == 401

    # Рұқсаты жоқ рөл (student) -> 403
    student_headers = bearer(
        make_token(sub="kc-s1", email="student@demo.kz", roles=("student",))
    )
    assert (
        client.post(
            "/api/ai/generate-questions",
            json=payload,
            headers=student_headers,
        ).status_code
        == 403
    )


def test_too_short_text_returns_422(client, make_token, bearer):
    app.dependency_overrides[get_ai_service] = lambda: AIService(FakeLLMClient())
    teacher_headers = bearer(make_token(roles=("teacher",)))

    assert (
        client.post(
            "/api/ai/generate-questions",
            json={"text": "Қысқа мәтін", "count": 2},
            headers=teacher_headers,
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/ai/generate-questions",
            json={"text": SAMPLE_TEXT, "count": 15},
            headers=teacher_headers,
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/ai/generate-questions",
            json={"text": SAMPLE_TEXT, "count": 2, "extra_field": "bad"},
            headers=teacher_headers,
        ).status_code
        == 422
    )


def test_fallback_answer_is_in_options():
    req = GenerateRequest(text=SAMPLE_TEXT, count=3, language="kk")
    questions = fallback_questions(req)

    assert len(questions) == 3
    for q in questions:
        assert "_____" in q.text
        assert 2 <= len(q.options) <= 6
        assert len(set(q.options)) == len(q.options)
        assert 0 <= q.correct_index < len(q.options)
        correct_answer = q.options[q.correct_index]
        assert correct_answer in q.options
        assert correct_answer in SAMPLE_TEXT
