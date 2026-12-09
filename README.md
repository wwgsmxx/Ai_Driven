# QuizAI (`Ai_Driven`)

Мұғалімдерге арналған AI тест генераторы. Стек: **Next.js** (`web/`), **FastAPI** (`backend/`), **PostgreSQL + SQLAlchemy 2 + Alembic**, **Keycloak (OIDC / RS256)**, **Nginx** және жергілікті **Ollama** LLM.

---

## Жылдам бастау (Docker)

Бұл нұсқаулық Python, Node.js немесе PostgreSQL орнатылмаған таза компьютерге арналған — барлық сервистер (`db`, `migrate`, `api`, `keycloak`, `web`, `nginx`) бір Docker Compose арқылы іске қосылады.

### Не қажет
- **Docker Desktop** (Windows-та **WSL 2** қосулы болуы керек)
- **Git**
- **Ресурстар:** кемінде **4 ГБ RAM** (жергілікті Ollama моделімен — **8 ГБ RAM**) және **~4 ГБ** бос диск орны

### 3 командамен іске қосу

1. **Репозиторийді көшіру:**
   ```bash
   git clone https://github.com/wwgsmxx/Ai_Driven.git
   cd Ai_Driven
   ```
2. **Орта файлын дайындау:**
   ```bash
   cp .env.example .env
   ```
   *(Windows PowerShell: `Copy-Item .env.example .env`)*

   `.env` файлын ашып, `<placeholder>` тұрған құпия өрістерге өз мәндеріңізді жазыңыз:
   - `POSTGRES_PASSWORD` (және `DATABASE_URL` ішіндегі құпиясөз)
   - `KC_BOOTSTRAP_ADMIN_PASSWORD`
   - Әлсіз компьютерде немесе Ollama орнатылмаған болса: `LLM_PROVIDER=fake`
3. **Барлық сервисті жинап, іске қосу:**
   ```bash
   docker compose up -d --build
   ```
   Тексеру (`db` мен `api` — `healthy`, қалғандары `Up`, `migrate` — `Exited (0)`):
   ```bash
   docker compose ps
   ```

### Ашылатын адрестер (әдепкі `HTTP_PORT=8080`)
- **`http://localhost:8080/`** — QuizAI веб-қосымшасы
- **`http://localhost:8080/api/docs`** — Swagger API құжаттамасы
- **`http://localhost:8080/api/health`** — Дерекқор және LLM күйі

### Демо кіру (Keycloak `quizai` realm)
Веб-бетте **«Keycloak арқылы кіру»** батырмасын басыңыз. Демо пайдаланушылар:
- Мұғалім (`teacher`): `teacher@demo.kz`
- Студент (`student`): `student@demo.kz`
- Әкімші (`admin`): `admin@demo.kz`

> Демо аккаунттардың құпиясөзін **оқытушыдан** алыңыз (қауіпсіздік ережесі бойынша README-ге жазылмайды).

### Тоқтату
- **Қалыпты тоқтату (деректер сақталады):**
  ```bash
  docker compose down
  ```
- ⚠️ **Толық тазалау (`pg_data` дерекқор томымен бірге ӨШІРЕДІ):**
  ```bash
  docker compose down -v
  ```
  *Назар аударыңыз: `-v` жалаушасы барлық сақталған тесттер мен нәтижелерді жояды.*

---

## AI функциясы (13–14-сабақ)

- **Endpoint:** `POST /api/ai/generate-questions` (`teacher` және `admin` рөлдеріне ғана рұқсат; `student` → `403`, токенсіз → `401`).
- **Жергілікті LLM (Ollama):**
  ```bash
  ollama pull qwen2.5:3b
  ```
  `.env` файлында `LLM_PROVIDER=ollama`, `LLM_MODEL=qwen2.5:3b` (Docker ішінен хосттағы Ollama-ға қосылу үшін `LLM_BASE_URL=http://host.docker.internal:11434`).
- **Әлсіз компьютер / Ollama жоқ:** `.env` файлында `LLM_PROVIDER=fake` деп орнатыңыз — `FakeLLMClient` дайын JSON қайтарады.
- **Fallback және бақылау:** LLM өшік болса, timeout өтсе немесе жарамсыз JSON қайтарса, API `500` бермейді — `"source": "fallback"`, `"model": null` және `"warning"` хабарымен жұмыс істейтін сұрақтарды қайтарады. Сұрақтар автоматты сақталмайды: мұғалім экранда тексеріп/түзетіп, `POST /api/quizzes/{id}/questions` арқылы сақтайды.

---

## Линтер және автотесттер (әзірлеуші үшін)

```bash
cd backend
ruff check .
pytest -q
```
*(Тесттер Ollama-сыз және Keycloak-сыз бөлек `quizai_test` базасында өтеді.)*
