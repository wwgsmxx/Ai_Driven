# QuizAI (`Ai_Driven`)

## Мақсаты
Мұғалімдерге арналған AI тест генераторы. Стек: **FastAPI** (`backend/`), **PostgreSQL + SQLAlchemy 2 + Alembic**, **Keycloak (OIDC / RS256)** және жергілікті **Ollama** LLM.

---

## Іске қосу

1. **Дерекқор мен Keycloak-ты іске қосу:**
   ```bash
   docker compose up -d
   ```
2. **Орта айнымалыларын баптау:**
   `backend/.env.example` файлын `backend/.env` етіп көшіріп, қажетті мәндерді тексеріңіз.
3. **Миграцияларды қолдану және API-ды қосу:**
   ```bash
   cd backend
   alembic upgrade head
   uvicorn app.main:app --reload
   ```
   Swagger құжаттамасы: `http://127.0.0.1:8000/docs`
4. **Линтер мен автотесттерді іске қосу (Ollama-сыз өтеді):**
   ```bash
   cd backend
   ruff check .
   pytest -q
   ```

---

## AI функциясы (13–14-сабақ)

- **Endpoint:** `POST /api/ai/generate-questions` (`teacher` және `admin` рөлдеріне ғана рұқсат; `student` → `403`, токенсіз → `401`).
- **Жергілікті LLM (Ollama):**
  ```bash
  ollama pull qwen2.5:3b
  ```
  `backend/.env` файлында әдепкі бойынша `LLM_PROVIDER=ollama`, `LLM_BASE_URL=http://127.0.0.1:11434`, `LLM_MODEL=qwen2.5:3b`, `LLM_TIMEOUT_SECONDS=60.0` қолданылады.
- **Әлсіз ПК немесе Ollama-сыз іске қосу:** `backend/.env` файлында `LLM_PROVIDER=fake` деп орнатыңыз — `FakeLLMClient` дайын JSON қайтарады, ал тесттер әрдайым `LLM_PROVIDER=fake` және `app.dependency_overrides[get_ai_service]` арқылы Ollama-сыз өтеді.
- **Сенімділік және Fallback:** LLM жауабы әрдайым Pydantic (`LLMQuestionList.model_validate_json`) арқылы тексеріледі. Ollama өшік болса, timeout өтсе немесе модель жарамсыз JSON қайтарса, сервер `500` бермейді — `"source": "fallback"`, `"model": null` және `"warning"` хабарымен бірге «бос орынды толтыр» ережесі бойынша жұмыс істейтін сұрақтарды қайтарады (`GET /api/health` күйінде `"llm": "up" | "model-missing" | "down" | "fake"` көрінеді).
- **Адам бақылауы («AI ұсынады — мұғалім шешеді»):** `POST /api/ai/generate-questions` нәтижені дерекқорға **сақтамайды**. Мұғалім ұсынылған сұрақтарды тексеріп, қажет болса түзетіп, `POST /api/quizzes/{id}/questions` эндпоинті арқылы сақтайды.
