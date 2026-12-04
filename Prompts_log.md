# Prompt log

Курс бойы жүргізілетін AI әрекеттесу журналы. Әр маңызды промпттан кейін бір жол қосыңыз.
Бұл журнал аралық бақылауда (15 ұпай) және жеке қорғауда (15 ұпай) бағаланады.

**Ереже:** құпия кілттер, парольдер, жеке деректер журналға да, AI чатқа да жазылмайды.

| № | Күні | Тапсырма | Құрал / модель | Промпт (қысқаша) | Нәтиже | Шешім | Себебі |
|---|------|----------|----------------|------------------|--------|-------|--------|
| 1 | 2026-11-02 | QuizAI-да AI функциясының спецификациясы | Antigravity · Gemini | «Мұғалімге арналған AI функциясының спецификациясын docs/ai-feature-spec.md үлгісімен жаса» | Агент timeout пен fallback-ты жазбады | ✏️ өзгертілді | Қателер жолын өзім қостым |
| 2 | 2026-11-09 | Backend қабат картасын түзету және Mermaid сызбасын қосу | Antigravity · Gemini | «@docs/layers.md әр ұяшықты тексер, Mermaid сызбасын қос, кестені түзет» | Mermaid flowchart қосылды, Router, Schema, Service, Repository және Model қабаттары архитектураға сай түзетілді | ✅ қабылданды | Қабаттардың жауапкершілігі мен AGENTS.md ережелері толық сәйкестендірілді |
| 3 | 2026-11-09 | Backend қаңқасын құру (app/ папкалары, config, requirements) | Antigravity · Gemini | «@AGENTS.md @docs/layers.md бойынша backend ҚАҢҚАСЫН жаса...» | core, routers, schemas, services, repositories, models пакеттері, config.py, .env.example, requirements және pyproject.toml құрылып, ruff-пен тексерілді | ✅ қабылданды | Талап бойынша endpoint, model, SQL, main.py жазылмай, таза қаңқа дайындалды |
| 4 | 2026-11-16 | П1: ER диаграммасын жобалау және тексеру (6-сабақ) | Antigravity · Gemini | «@docs/user-stories.md @docs/er-diagram.md — менің кестелер тізімім...» | Агент кестелер арасындағы FK-ларды дұрыстады, бірақ `users` ішіне `password` бағанын және бөлек `roles` кестесін ұсынды | ❌ қабылданбады | Қауіпсіздік ережесі бойынша кіру Keycloak-та болады, пароль кестеге жазылмайды және бір `role` бағаны жеткілікті |
| 5 | 2026-11-16 | П2: API маршруттарын жобалау (6-сабақ) | Antigravity · Gemini | «@docs/user-stories.md @docs/er-diagram.md @docs/api.md — менің API жобам...» | Агент жолдардан етістіктерді алып тастап, REST көпше түріне келтірді және толық жауап кодтарын ұсынды | ✅ қабылданды | Әр Must story-ге кемінде бір endpoint сәйкестендірілді, REST ережелері сақталды |
| 6 | 2026-11-16 | П3: Жүйе архитектурасын сынау (6-сабақ) | Antigravity · Gemini | «Архитектура ұсын — сосын сынаймыз...» | Агент микросервистерді, Kafka кезегін және бөлек кэштеу серверін қосуды ұсынды | ❌ қабылданбады | 1 адам, 8 апталық жоба үшін тым күрделі (қызыл белгі); сабақ эталонына сай монолит (FastAPI + PostgreSQL + Keycloak + Ollama) таңдалды |
| 7 | 2026-11-16 | П4: Төрт құжаттың сәйкестігін тексеру (6-сабақ) | Antigravity · Gemini | «@docs/user-stories.md @docs/er-diagram.md @docs/api.md @docs/architecture.md сәйкестігін тексер...» | Төрт файлдағы атаулар (`quizzes`, `questions`, `attempts`), рөлдер мен компоненттер толық сәйкестендірілді | ✅ қабылданды | Барлық Must story-лерде endpoint пен кесте бар, бос ұяшық жоқ |
| 8 | 2026-11-20 | П1: Дерекқор қабаты мен модельдер (8-сабақ) | Antigravity · Gemini | «@AGENTS.md @docs/er-diagram.md @docs/layers.md бойынша дерекқор қабатын жаса...» | `database.py` және `User`, `Quiz`, `Question`, `Attempt` модельдері жасалды; `psycopg2` орнына `psycopg` драйвері және `ck_users_role` атауы түзетілді | ✏️ өзгертілді | Пароль мен `keycloak_id` қосылмады, барлық FK `ondelete="CASCADE"`, CHECK шектеулері сақталды |
| 9 | 2026-11-23 | П2: 0001 миграциясын тексеру парағы (8-сабақ) | Antigravity · Gemini | «Миграцияны ER диаграммамен салыстыр (6 сұрақ)...» | 1) 4 кесте бар; 2) Артық баған (`password`) жоқ; 3) 4 FK бәрі CASCADE; 4) `ix_users_email` UNIQUE, `ck_users_role` т.б. CHECK бар; 5) `downgrade()` кері ретпен (`questions`→`attempts`→`quizzes`→`users`); 6) `--sql` сәтті тексерілді | ✅ қабылданды | Барлық 6 критерий орындалды; `alembic upgrade head --sql` арқылы SQL расталды |
| 10 | 2026-11-23 | П3: Health endpoint-ке ДҚ тексеруін және conftest.py қосу (8-сабақ) | Antigravity · Gemini | «/api/health дерекқорды да тексерсін...» | `HealthRead`-қа `services: dict[str, str]` қосылды, `SELECT 1` сәтті болса `ok`/`up`, қате болса `degraded`/`down` қайтарады; `tests/conftest.py` (`quizai_test`) қосылды | ✅ қабылданды | 500 қатесін бермейді, тесттер бөлек `quizai_test` базасында жүреді |
| 11 | 2026-11-23 | П1–П3: Негізгі объект (`quiz`) үшін Schema, Repository, Service, Router және Seed (9-сабақ) | Antigravity · Gemini | «Негізгі объектім quiz үшін schema, repository, service, errors.py, deps.py, seed.py және 5 CRUD endpoint жаса» | `QuizCreate`, `QuizUpdate`, `QuizRead`, `QuizRepository`, `QuizService`, `errors.py`, `deps.py`, `seed.py` және `routers/quizzes.py` құрылды | ✅ қабылданды | Router-де SQL жоқ, Service-те `HTTPException` жоқ, `update`-те `exclude_unset=True, exclude_none=True` қолданылды |
| 12 | 2026-11-26 | П4–П5: Тіркелу (`argon2`), 0002 миграция және пайдаланушыларды басқару (`admin`) (9-сабақ) | Antigravity · Gemini | «Тіркелу мен кіруді тексеруді жаса (pwdlib[argon2], UserRegister, UserLogin) және admin үшін /api/users CRUD қос» | `core/passwords.py` (`$argon2id$`), `0002` миграциясы (`password_hash`), `routers/auth.py` және `routers/users.py` жасалды | ✅ қабылданды | Дерекқорда тек `$argon2id$` хэш сақталады, `UserRead`-та пароль жоқ, өз рөлін өзгерту/өзін өшіру 400 қайтарады |
| 13 | 2026-11-26 | П6: Бағынышты объект (`question`) және негізгі әрекет (`publish`, `attempt`) + автотесттер (9-сабақ) | Antigravity · Gemini | «Бағынышты объект question және негізгі әрекет attempt үшін қабаттар мен автотесттерді жаса» | `questions.py`, `attempts.py` роутерлері/сервистері/репозиторийлері және `test_users.py`, `test_auth.py`, `test_quizzes.py`, `test_questions.py`, `test_attempts.py` жасалды | ✅ қабылданды | Жарияланған тестті өзгерту → 400, сұрақсыз жариялау → 400, бөтен тест → 403, студентке `correct_index` берілмейді |
| 14 | 2026-11-26 | П1: Keycloak realm (`realm-quizai.json`) генерациялау (10-сабақ) | Antigravity · Gemini | «Keycloak 26 үшін keycloak/realm-quizai.json жаса: realm quizai, 3 рөл, quizai-web PKCE S256, audience quizai-api, 3 демо-пайдаланушы» | `keycloak/realm-quizai.json` құрылды, бірақ демо-пайдаланушыларда `account` клиент рөлдері болмай `/account` 401 қайтарды | ✏️ өзгертілді | Демо-пайдаланушыларға `clientRoles: {"account": ["manage-account", "view-profile"]}` қосылып, Docker-ге импортталды |
| 15 | 2026-11-26 | П2: `core/security.py` — JWKS арқылы RS256 JWT тексеру (10-сабақ) | Antigravity · Gemini | «@AGENTS.md бойынша core/security.py жаса: PyJWKClient(cache_keys=True), тек RS256, require exp/iat/iss/sub/aud, realm_access.roles» | `KeycloakVerifier`, `AuthUnavailableError`, `Identity` және `identity_from_claims` жасалды; токен еш жерде логқа жазылмайды | ✅ қабылданды | Алгоритм қатаң `["RS256"]`, рөл тек `realm_access.roles`-тан алынады (`APP_ROLES` иерархиясымен) |
| 16 | 2026-11-26 | П3: `0003` миграциясы, `UserRepository.sync()`, `deps.py`, `auth/me` және пароль кодын өшіру (10-сабақ) | Antigravity · Gemini | «User моделіне keycloak_id қос, password_hash пен пароль эндпоинттерін өшір, 3 қадамды 0003 миграция және sync() жаса» | `0003_keycloak_users.py` (`legacy-\|\|id` толтырумен), `UserRepository.sync()`, `OAuth2AuthorizationCodeBearer`, `GET /api/auth/me` жасалды; `passwords.py`, `register`, `login`, `PATCH /api/users/{id}` өшірілді | ✅ қабылданды | Бос емес `users` кестесінде `NOT NULL` қатесі шықпас үшін 3 қадамды миграция және `legacy-*` байланыстыру қолданылды |
| 17 | 2026-11-26 | П4: Keycloak-сыз RSA автотесттер (`test_auth.py`) және рөл матрицасы (10-сабақ) | Antigravity · Gemini | «tests/conftest.py ішінде RSA кілт жұбын генерациялап, 401/403/503 және алғашқы кіру sync() автотесттерін жаз» | `make_token`, `_TestVerifier` арқылы 401 (бос, қоқыс, мерзімі өткен, бөтен `iss`/`aud`/кілт), 403 (рөлсіз, бөтен рөл, бөтен объект), 503 және `sync()` тесттері жазылды | ✅ қабылданды | Тесттер сыртқы Keycloak контейнеріне тәуелді емес, барлық тексеруден өтті |
| 18 | 2026-11-30 | П1: Жергілікті LLM клиентін қосу (`app/llm/client.py`, `/api/health`) (13-сабақ) | Antigravity · Gemini | «@AGENTS.md бойынша жергілікті LLM клиентін қос: config.py, .env.example, OllamaClient, FakeLLMClient, health.py» | `LLMError`, `LLMClient(Protocol)`, `OllamaClient` (`POST /api/chat`, `format: schema`, `temperature: 0.2`, `timeout=60`, `status()`), `FakeLLMClient` (`status() == "fake"`) және `/api/health` ішінде `"llm"` тексеруі жасалды | ✏️ өзгертілді | Алғашқы нұсқада `FakeLLMClient.status()` `"up"` қайтарды және `LLM_MODEL` `7b` болды; 13-сабақ эталонына сай `"fake"` және `qwen2.5:3b` (`timeout=60`), `httpx.post` қолданылатын етіп түзетілді |
| 19 | 2026-11-30 | П2–П3: AI функциясын таңдау және `docs/ai-feature-spec.md` спецификациясын жазу (13-сабақ) | Antigravity · Gemini | «Жергілікті 3B модель орындай алатын 3 AI функциясын ұсын және docs/ai-feature-spec.md кестесін толтыр» | 3 нұсқа салыстырылды, негізгі функция ретінде сабақ мәтінінен тест сұрақтарын генерациялау (`US-4`) таңдалып, `docs/ai-feature-spec.md` (кіріс `text 50..6000`, `count 1..10`, `language`, шығыс, `<<< >>>` промпт, қателер, «бос орынды толтыр» fallback) толтырылды | ✅ қабылданды | Сұхбаттағы мұғалімнің уақыт тапшылығы мәселесін тікелей шешеді, шығысы Pydantic-пен тексеріледі, fallback жұмыс істейтін сұрақтар береді |
| 20 | 2026-12-02 | Үй тапсырмасы: `test_llm_client.py` (Ollama-сыз) және `docs/stack.md` (13-сабақ) | Antigravity · Gemini | «13-сабақ презентациясындағы барлық модульдерді толық аяқта: test_llm_client.py (monkeypatch httpx.post) және docs/stack.md» | `tests/test_llm_client.py` (схема, timeout → `LLMError`, 500 → `LLMError`, `status()`, `FakeLLMClient`), `conftest.py` ішінде `LLM_PROVIDER="fake"` және `docs/stack.md` (Ollama, JSON Schema, httpx + timeout) жасалды | ✅ қабылданды | Тесттер Ollama-сыз өтеді, `requirements.txt` өзгермеген, `except Exception: pass` жоқ |
| 21 | 2026-12-02 | П1: AI схемасы мен сервисі (`schemas/ai.py`, `services/ai_service.py`) (14-сабақ) | Antigravity · Gemini | «Спецификация бойынша AI сервисін жаз: schemas/ai.py, services/ai_service.py (SYSTEM_PROMPT, build_prompt, PROMPT_VERSION, <<< >>>, fallback, except Exception жоқ)» | `GenerateRequest`/`GeneratedQuestion`/`LLMQuestionList`/`GenerateResponse` және `AIService` («бос орынды толтыр» ережелі fallback-пен, `LLMError`/`ValidationError` өңдеуімен) жасалды | ✅ қабылданды | Барлық шектеулер спецификациямен бірдей, `except Exception` жоқ, логқа пайдаланушы мәтіні жазылмайды |
| 22 | 2026-12-02 | П2: AI эндпоинті (`routers/ai.py`), `docs/api.md` және автотесттер (14-сабақ) | Antigravity · Gemini | «AI функциясының endpoint-ін қос: core/deps.py get_ai_service, routers/ai.py POST /api/ai/generate-questions, main.py, docs/api.md» | Жұқа `routers/ai.py` (`require_role("teacher", "admin")`, ДҚ-ға сақтамайды), `get_ai_service`, `docs/api.md` рөл матрицасы қосылды | ✅ қабылданды | Студент LLM-ге жетпейді (`403`), қысқа мәтін → `422`, ДҚ-да жаңа жол құрылмайды |
| 23 | 2026-12-02 | П3: Сәтсіздік сценарийлерінің тесттері (`tests/test_ai.py`) (14-сабақ) | Antigravity · Gemini | «tests/test_ai.py жаз: app.dependency_overrides[get_ai_service] — FakeLLMClient, LLMError, жарамсыз JSON/correct_index, 403/422, fallback функциясының өзі» | `test_ai.py` 6 жеке тестпен толықтырылды (`test_generate_with_fake_llm`, `test_llm_down_uses_fallback`, `test_invalid_llm_json_is_rejected`, `test_students_cannot_use_ai`, `test_too_short_text_returns_422`, `test_fallback_answer_is_in_options`) | ✏️ өзгертілді | Бастапқы нұсқада 403 пен 422 бір тестке біріктіріліп, `GenerateResponse`-та `model` өрісі ұмытылған еді — 14-сабақ эталонына сай бөлек 6 тест және `model` өрісі қосылды |
| 24 | 2026-12-04 | Үй тапсырмасы: `README.md`, `docs/stack.md` (+4 технология) және 14-сабақ қорытындысы | Antigravity · Gemini | «14-сабақты толық аяқта: GenerateResponse.model, 6 тест, README AI бөлімі, docs/stack.md +4 жол, Prompt log қорытындысы» | `README.md` (іске қосу + AI функциясы), `docs/stack.md` (Промпт кодта, Pydantic `model_validate_json`, Fallback, `Depends` + `dependency_overrides`), `Prompts_log.md` жаңартылды | ✅ қабылданды | Барлық 14-сабақ талаптары (10/10 балл критерийі) толық орындалып, `ruff` және `pytest -q` (30 тест) Ollama-сыз сәтті өтті |

### 8-сабақ · Тексеру нәтижелері (psql шектеулері және миграция)
- **Миграция тексеруінің 6 жауабы:** 1) 4 кесте (`users`, `quizzes`, `attempts`, `questions`); 2) `password` жоқ; 3) 4 FK (`ON DELETE CASCADE`); 4) UNIQUE (`ix_users_email`) және CHECK (`ck_users_role`, `ck_questions_source`, `ck_questions_correct_index`, `ck_attempts_score`, `ck_attempts_total`); 5) `downgrade()` кері ретпен жояды; 6) `alembic upgrade head --sql` валидацияланды.
- **Бұзылған 3 шектеу (psql тексеруі):**
  1. `UNIQUE` (`ix_users_email`): бірдей `email` екінші рет қосылғанда `duplicate key value violates unique constraint "ix_users_email"` қатесі.
  2. `CHECK` (`ck_users_role`): `role = 'boss'` берілгенде `violates check constraint "ck_users_role"` қатесі.
  3. `FOREIGN KEY` (`quizzes_owner_id_fkey`): жоқ `owner_id = 999` берілгенде `violates foreign key constraint` қатесі.

---

### 9-сабақ · Өз жобамызға аудару кестесі (QuizAI)
- **Рөлдер:** `student` · `teacher` · `admin`
- **Негізгі объект (`<объект>`):** тест (`quiz`)
- **Бағынышты объект (`<бағынышты>`):** сұрақ (`question`)
- **Негізгі әрекет (`<әрекет>`):** тестті жариялау (`publish`) және тапсыру (`attempt`)
- **«Менің ...»:** менің нәтижелерім (`GET /api/attempts/me`)
- **Бизнес-ереже → 400:** сұрақсыз тестті жариялау, жарияланған тесттің сұрағын өзгерту, `correct_index >= len(options)`, жауап санының сұрақ санына сәйкес келмеуі.

#### Тексеру парағы 1 — Негізгі объект (`quizzes`): 8 сұраныс
| № | Сұраныс | Не жібереміз | Күтеміз | Алынған код |
|---|---|---|---|---|
| 1 | `GET /api/quizzes` | — | `200`, тізім | **200** |
| 2 | `POST /api/quizzes` | `{"title": "Python негіздері", "topic": "Бағдарламалау"}` | `201`, жаңа `id` | **201** |
| 3 | `GET /api/quizzes/{id}` | 2-дегі `id` | `200` | **200** |
| 4 | `PATCH /api/quizzes/{id}` | `{"topic": "Python"}` | `200`, `title` өзгермеді | **200** |
| 5 | `POST /api/quizzes` | `{"title": "ab"}` | `422` | **422** |
| 6 | `GET /api/quizzes/9999` | — | `404` | **404** |
| 7 | `DELETE /api/quizzes/{id}` | 2-дегі `id` | `204` | **204** |
| 8 | `GET /api/quizzes/{id}` | сол `id` | `404` — шынымен өшті | **404** |

#### Тексеру парағы 2 — Пайдаланушылар (`auth`, `users`): 10 сұраныс
| № | Сұраныс | Не жібереміз / кім атынан | Күтеміз | Алынған код |
|---|---|---|---|---|
| 1 | `POST /api/auth/register` | `{"email": "aru@example.com", "full_name": "Ару Сәрсен", "password": "qwerty-123", "role": "teacher"}` | `201`, `password` жоқ | **201** |
| 2 | `POST /api/auth/register` | 1-дегі JSON тағы бір рет | `409` | **409** |
| 3 | `POST /api/auth/register` | `"password": "123"` | `422` | **422** |
| 4 | `POST /api/auth/register` | `"role": "admin"` | `422` | **422** |
| 5 | `POST /api/auth/login` | `{"email": "aru@example.com", "password": "qwerty-123"}` | `200` | **200** |
| 6 | `POST /api/auth/login` | `"password": "wrong-pass"` | `401` | **401** |
| 7 | `GET /api/users` | `DEMO_USER_EMAIL=teacher@demo.kz` | `403` | **403** |
| 8 | `GET /api/users` | `DEMO_USER_EMAIL=admin@demo.kz` | `200` | **200** |
| 9 | `PATCH /api/users/{id}` | `{"role": "student"}` (тіркелген пайдаланушы) | `200` | **200** |
| 10 | `DELETE /api/users/{id}` | `admin` өзін | `400` | **400** |

---

### 10-сабақ · Swagger + Keycloak тексеру парағы: 10 сұраныс
| № | Кім болып кірдіңіз | Сұраныс | Күтеміз | Алынған код |
|---|---|---|---|---|
| 1 | Кірмей (Logout) | `GET /api/auth/me` | `401` | **401** |
| 2 | Кірмей (Logout) | `GET /api/quizzes` | `401` | **401** |
| 3 | `student@demo.kz` | `GET /api/auth/me` | `200`, `"role": "student"` | **200** |
| 4 | `student@demo.kz` | `POST /api/quizzes` | `403` | **403** |
| 5 | `student@demo.kz` | `GET /api/users` | `403` | **403** |
| 6 | `teacher@demo.kz` | `POST /api/quizzes` | `201`, `owner_id` = сіздің `id` | **201** |
| 7 | `teacher@demo.kz` | `GET /api/users` | `403` | **403** |
| 8 | `admin@demo.kz` | `GET /api/users` | `200`, кемінде 3 пайдаланушы | **200** |
| 9 | `admin@demo.kz` | `DELETE /api/users/{өз_id}` | `400` — өзін өшіре алмайды | **400** |
| 10 | Жаңа тіркелген (`Register`) | `GET /api/auth/me` | `200`, `"role": "student"` (әдепкі рөл) | **200** |

---

### 13-сабақ · LLM-ді өнімге қосу (Тексеру және шешімдер)
- **Таңдалған модель:** `qwen2.5:3b` (`1.9 ГБ`, контекст терезесі `32K`; әлсіз ПК немесе тесттерде `LLM_PROVIDER=fake`).
- **Неге бұл AI функциясы таңдалды (`US-4`):** Мұғалімнің сабақ мәтінінен тест сұрақтарын қолмен құрастыруға кететін уақытын қысқартады (`docs/problem.md`), шығысы қатаң JSON Schema + Pydantic арқылы тексеріледі, ал соңғы шешімді мұғалім қабылдайды («AI ұсынады — адам шешеді»).
- **Тексеру нәтижелері:**
  - `requirements.txt` өзгермеген (жаңа кітапхана қосылған жоқ, бар `httpx` қолданылды).
  - `app/llm/client.py` ішінде `except Exception: pass` жоқ; барлық HTTP/timeout қателері `LLMError`-ға айналады.
  - `GET /api/health` → `"llm": "up" | "model-missing" | "down" | "fake"` (Ollama өшік болса да API құламайды).
  - `pytest -q` Ollama-сыз толық өтеді (`test_llm_client.py` ішінде `monkeypatch` арқылы `httpx.post` / `httpx.get` ауыстырылған).

---

### 14-сабақ · AI функциясын іске асыру (Swagger тексеруі және қорытынды)

#### 4 сценарий кестесі (`POST /api/ai/generate-questions`)
| № | Сценарий | Кіріс / рөл / LLM күйі | Күтетін мәртебе | `source` / `model` / ДҚ |
|---|---|---|---|---|
| 1 | Сәтті генерация | `teacher` + жарамды мәтін (≥ 50 таңба) + Ollama / `FakeLLMClient` қосулы | **200 OK** | `"source": "ai"`, `"model": "qwen2.5:3b"` (немесе `"fake"`), `"warning": null`, ДҚ-да жаңа жол **жоқ** |
| 2 | Рұқсаты жоқ рөл | `student` токені (токенсіз болса → **401**) | **403 Forbidden** | LLM-ге жетпейді |
| 3 | Шектеуден тыс кіріс | `teacher` + қысқа мәтін (`< 50` таңба), `count > 10` немесе артық өріс | **422 Unprocessable Entity** | Pydantic `GenerateRequest` кеседі |
| 4 | Ollama тоқтаған / жарамсыз JSON | `teacher` + `LLMError` немесе `correct_index` ауқымнан тыс | **200 OK** | `"source": "fallback"`, `"model": null`, `"warning"` бар, жұмыс істейтін сұрақтар |

- **Ұсталып, түзетілген AI қатесі (14-сабақ):**
  Алғашқы генерацияда агент `GenerateResponse` схемасына `model: Optional[str] = None` өрісін қоспай, ал `tests/test_ai.py` ішінде `403` пен `422` тексерулерін бір тестке біріктіріп жіберді. Ревью барысында 14-сабақ эталонымен салыстырып, `FakeLLMClient.model = "fake"`, `GenerateResponse.model` өрісі және 6 жеке тест атауы (`test_generate_with_fake_llm`, `test_llm_down_uses_fallback`, `test_invalid_llm_json_is_rejected`, `test_students_cannot_use_ai`, `test_too_short_text_returns_422`, `test_fallback_answer_is_in_options`) қосылды.
- **Тексеру нәтижелері:**
  - `app/services/ai_service.py` ішінде `except Exception` жоқ, пайдаланушы мәтіні логқа жазылмайды.
  - `tests/test_ai.py` ішінде `httpx` және `11434` жоқ; `dependency_overrides` әр тесттен кейін `conftest.py` арқылы тазаланады.
  - `requirements.txt` өзгермеген; `ruff check .` және `pytest -q` (30 тест) Ollama тоқтап тұрса да өтеді.

<!-- Шешім белгілері: ✅ қабылданды · ✏️ өзгертілді · ❌ қабылданбады -->
