from __future__ import annotations

from typing import Any

import pytest

from app.core.deps import get_ai_service
from app.llm.client import FakeLLMClient
from app.main import app
from app.services.ai_service import AIService

VALID_AI_TEXT = "A" * 100

PROTECTED: list[tuple[str, str]] = [
    ("GET", "/api/auth/me"),
    ("GET", "/api/quizzes"),
    ("POST", "/api/quizzes"),
    ("GET", "/api/quizzes/1"),
    ("PATCH", "/api/quizzes/1"),
    ("DELETE", "/api/quizzes/1"),
    ("POST", "/api/quizzes/1/publish"),
    ("POST", "/api/quizzes/1/questions"),
    ("PATCH", "/api/questions/1"),
    ("DELETE", "/api/questions/1"),
    ("POST", "/api/quizzes/1/attempts"),
    ("GET", "/api/attempts/me"),
    ("POST", "/api/ai/generate-questions"),
    ("GET", "/api/users"),
    ("GET", "/api/users/1"),
    ("DELETE", "/api/users/1"),
]


def _use_fake_ai() -> None:
    app.dependency_overrides[get_ai_service] = lambda: AIService(FakeLLMClient())


@pytest.mark.parametrize(
    ("method", "path"),
    PROTECTED,
    ids=[f"{method} {path}" for method, path in PROTECTED],
)
def test_protected_endpoints_require_token(client, method: str, path: str) -> None:
    _use_fake_ai()
    res = client.request(method, path)
    assert res.status_code == 401


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"text": "a" * 49, "count": 3, "language": "kk"}, "text"),
        ({"text": " " * 50, "count": 3, "language": "kk"}, "text"),
        ({"text": "a" * 6001, "count": 3, "language": "kk"}, "text"),
        ({"text": VALID_AI_TEXT, "count": 0, "language": "kk"}, "count"),
        ({"text": VALID_AI_TEXT, "count": -1, "language": "kk"}, "count"),
        ({"text": VALID_AI_TEXT, "count": 11, "language": "kk"}, "count"),
        ({"text": VALID_AI_TEXT, "count": 3, "language": "fr"}, "language"),
        (
            {"text": VALID_AI_TEXT, "count": 3, "language": "kk", "extra_field": 1},
            "extra_field",
        ),
    ],
    ids=[
        "ai_text_min_minus_1_49",
        "ai_text_whitespace_only",
        "ai_text_max_plus_1_6001",
        "ai_count_min_minus_1_0",
        "ai_count_negative",
        "ai_count_max_plus_1_11",
        "ai_language_invalid_fr",
        "ai_extra_field_forbidden",
    ],
)
def test_ai_generate_out_of_bounds_returns_422(
    client,
    make_token,
    bearer,
    payload: dict[str, Any],
    field: str,
) -> None:
    _use_fake_ai()
    headers = bearer(make_token(roles=("teacher",)))

    res = client.post("/api/ai/generate-questions", json=payload, headers=headers)
    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"][-1] == field


@pytest.mark.parametrize(
    "payload",
    [
        {"text": "a" * 50, "count": 3, "language": "kk"},
        {"text": "a" * 6000, "count": 3, "language": "kk"},
        {"text": VALID_AI_TEXT, "count": 1, "language": "kk"},
        {"text": VALID_AI_TEXT, "count": 10, "language": "kk"},
        {"text": VALID_AI_TEXT, "count": 3, "language": "kk"},
        {"text": VALID_AI_TEXT, "count": 3, "language": "ru"},
        {"text": VALID_AI_TEXT, "count": 3, "language": "en"},
    ],
    ids=[
        "ai_text_exact_min_50",
        "ai_text_exact_max_6000",
        "ai_count_exact_min_1",
        "ai_count_exact_max_10",
        "ai_language_kk",
        "ai_language_ru",
        "ai_language_en",
    ],
)
def test_ai_generate_exact_boundaries_return_200(
    client,
    make_token,
    bearer,
    payload: dict[str, Any],
) -> None:
    _use_fake_ai()
    headers = bearer(make_token(roles=("teacher",)))

    res = client.post("/api/ai/generate-questions", json=payload, headers=headers)
    assert res.status_code == 200
    assert res.json()["source"] == "ai"


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"title": "ab", "topic": "IT"}, "title"),
        ({"title": "a" * 201, "topic": "IT"}, "title"),
        ({"title": "Python", "topic": ""}, "topic"),
        ({"title": "Python", "topic": "t" * 121}, "topic"),
    ],
    ids=[
        "quiz_title_min_minus_1_2",
        "quiz_title_max_plus_1_201",
        "quiz_topic_min_minus_1_empty",
        "quiz_topic_max_plus_1_121",
    ],
)
def test_quiz_create_out_of_bounds_returns_422(
    client,
    make_token,
    bearer,
    payload: dict[str, Any],
    field: str,
) -> None:
    headers = bearer(make_token(roles=("teacher",)))

    res = client.post("/api/quizzes", json=payload, headers=headers)
    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"][-1] == field


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "abc"},
        {"title": "a" * 200},
        {"title": "Python", "topic": "x"},
        {"title": "Python", "topic": "t" * 120},
    ],
    ids=[
        "quiz_title_exact_min_3",
        "quiz_title_exact_max_200",
        "quiz_topic_exact_min_1",
        "quiz_topic_exact_max_120",
    ],
)
def test_quiz_create_exact_boundaries_return_201(
    client,
    make_token,
    bearer,
    payload: dict[str, Any],
) -> None:
    headers = bearer(make_token(roles=("teacher",)))

    res = client.post("/api/quizzes", json=payload, headers=headers)
    assert res.status_code == 201


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"text": "ab", "options": ["A", "B"], "correct_index": 0}, "text"),
        ({"text": "Сұрақ?", "options": ["A"], "correct_index": 0}, "options"),
        (
            {
                "text": "Сұрақ?",
                "options": ["A", "B", "C", "D", "E", "F", "G"],
                "correct_index": 0,
            },
            "options",
        ),
        (
            {"text": "Сұрақ?", "options": ["A", "B"], "correct_index": -1},
            "correct_index",
        ),
        (
            {
                "text": "Сұрақ?",
                "options": ["A", "B"],
                "correct_index": 0,
                "position": 0,
            },
            "position",
        ),
        (
            {
                "text": "Сұрақ?",
                "options": ["A", "B"],
                "correct_index": 0,
                "source": "unknown",
            },
            "source",
        ),
    ],
    ids=[
        "question_text_min_minus_1_2",
        "question_options_min_minus_1_1",
        "question_options_max_plus_1_7",
        "question_correct_index_min_minus_1",
        "question_position_min_minus_1_0",
        "question_source_invalid",
    ],
)
def test_question_create_out_of_bounds_returns_422(
    client,
    make_token,
    bearer,
    payload: dict[str, Any],
    field: str,
) -> None:
    headers = bearer(make_token(roles=("teacher",)))
    quiz_id = client.post(
        "/api/quizzes", json={"title": "Boundary quiz"}, headers=headers
    ).json()["id"]

    res = client.post(
        f"/api/quizzes/{quiz_id}/questions", json=payload, headers=headers
    )
    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"][-1] == field


@pytest.mark.parametrize(
    "payload",
    [
        {"text": "123", "options": ["A", "B"], "correct_index": 0},
        {
            "text": "Алты нұсқа?",
            "options": ["A", "B", "C", "D", "E", "F"],
            "correct_index": 5,
        },
        {"text": "Позиция?", "options": ["A", "B"], "correct_index": 0, "position": 1},
        {
            "text": "Manual?",
            "options": ["A", "B"],
            "correct_index": 0,
            "source": "manual",
        },
        {"text": "AI?", "options": ["A", "B"], "correct_index": 0, "source": "ai"},
        {
            "text": "Fallback?",
            "options": ["A", "B"],
            "correct_index": 0,
            "source": "fallback",
        },
    ],
    ids=[
        "question_text_min_3_and_options_min_2",
        "question_options_exact_max_6",
        "question_position_exact_min_1",
        "question_source_manual",
        "question_source_ai",
        "question_source_fallback",
    ],
)
def test_question_create_exact_boundaries_return_201(
    client,
    make_token,
    bearer,
    payload: dict[str, Any],
) -> None:
    headers = bearer(make_token(roles=("teacher",)))
    quiz_id = client.post(
        "/api/quizzes", json={"title": "Boundary quiz"}, headers=headers
    ).json()["id"]

    res = client.post(
        f"/api/quizzes/{quiz_id}/questions", json=payload, headers=headers
    )
    assert res.status_code == 201


def test_attempt_answers_empty_returns_422_and_min_1_returns_201(
    client,
    make_token,
    bearer,
) -> None:
    teacher_headers = bearer(make_token(roles=("teacher",)))
    student_headers = bearer(
        make_token(sub="kc-student-b1", email="student@demo.kz", roles=("student",))
    )

    quiz_id = client.post(
        "/api/quizzes", json={"title": "Attempt boundary quiz"}, headers=teacher_headers
    ).json()["id"]
    client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "text": "HTTP деген не?",
            "options": ["Хаттама", "Тіл"],
            "correct_index": 0,
        },
        headers=teacher_headers,
    )
    client.post(f"/api/quizzes/{quiz_id}/publish", headers=teacher_headers)

    # min - 1: бос тізім -> 422
    r_bad = client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": []},
        headers=student_headers,
    )
    assert r_bad.status_code == 422
    assert r_bad.json()["detail"][0]["loc"][-1] == "answers"

    # exact min (1) -> 201
    r_ok = client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": [0]},
        headers=student_headers,
    )
    assert r_ok.status_code == 201
    assert r_ok.json()["score"] == 1
