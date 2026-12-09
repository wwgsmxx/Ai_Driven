"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  AttemptRead,
  GeneratedQuestion,
  GenerateResponse,
  QuizDetail,
  QuizRead,
  UserRead,
  api,
} from "./lib/api";
import { initAuth, login, logout } from "./lib/auth";

function errorMessage(err: unknown): string {
  if (err instanceof Error) return err.message;
  return "Белгісіз қате орын алды";
}

export default function HomePage() {
  const [authLoading, setAuthLoading] = useState(true);
  const [authenticated, setAuthenticated] = useState(false);
  const [user, setUser] = useState<UserRead | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Ортақ тесттер күйі
  const [quizzes, setQuizzes] = useState<QuizRead[]>([]);
  const [selectedQuiz, setSelectedQuiz] = useState<QuizDetail | null>(null);

  // Мұғалім: жаңа тест
  const [newTitle, setNewTitle] = useState("");
  const [newTopic, setNewTopic] = useState("");
  const [creatingQuiz, setCreatingQuiz] = useState(false);

  // Мұғалім: AI генерациясы
  const [aiText, setAiText] = useState("");
  const [aiCount, setAiCount] = useState(3);
  const [aiLanguage, setAiLanguage] = useState<"kk" | "ru" | "en">("kk");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState<GenerateResponse | null>(null);
  const [drafts, setDrafts] = useState<GeneratedQuestion[]>([]);
  const [savingIdx, setSavingIdx] = useState<number | null>(null);

  // Студент: тест тапсыру және нәтижелер
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [submittingAttempt, setSubmittingAttempt] = useState(false);
  const [attempts, setAttempts] = useState<AttemptRead[]>([]);

  async function refreshQuizzes(keepId?: number) {
    const list = await api.listQuizzes();
    setQuizzes(list);
    const targetId = keepId ?? selectedQuiz?.id ?? list[0]?.id;
    if (targetId) {
      const detail = await api.getQuiz(targetId);
      setSelectedQuiz(detail);
    } else {
      setSelectedQuiz(null);
    }
  }

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const ok = await initAuth();
        if (!active) return;
        setAuthenticated(ok);
        if (ok) {
          const me = await api.getMe();
          if (!active) return;
          setUser(me);
          const list = await api.listQuizzes();
          if (!active) return;
          setQuizzes(list);
          if (list.length > 0) {
            const detail = await api.getQuiz(list[0].id);
            if (!active) return;
            setSelectedQuiz(detail);
          }
          if (me.role === "student") {
            const myAttempts = await api.listMyAttempts();
            if (!active) return;
            setAttempts(myAttempts);
          }
        }
      } catch (err) {
        if (active) setError(errorMessage(err));
      } finally {
        if (active) setAuthLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  async function handleLogin() {
    setError(null);
    try {
      await login();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function handleLogout() {
    setError(null);
    try {
      await logout();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function handleSelectQuiz(quizId: number) {
    setError(null);
    setNotice(null);
    setAnswers({});
    try {
      const detail = await api.getQuiz(quizId);
      setSelectedQuiz(detail);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function handleCreateQuiz(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setCreatingQuiz(true);
    try {
      const created = await api.createQuiz({
        title: newTitle.trim(),
        topic: newTopic.trim() || undefined,
      });
      setNewTitle("");
      setNewTopic("");
      await refreshQuizzes(created.id);
      setNotice(`«${created.title}» тесті құрылды.`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setCreatingQuiz(false);
    }
  }

  async function handlePublishQuiz(quizId: number) {
    setError(null);
    setNotice(null);
    try {
      await api.publishQuiz(quizId);
      await refreshQuizzes(quizId);
      setNotice("Тест жарияланды — студенттер енді тапсыра алады.");
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function handleGenerateAi(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setAiLoading(true);
    try {
      const res = await api.generateQuestions({
        text: aiText,
        count: aiCount,
        language: aiLanguage,
      });
      setAiResult(res);
      setDrafts(res.questions.map((q) => ({ ...q, options: [...q.options] })));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setAiLoading(false);
    }
  }

  function updateDraftText(idx: number, value: string) {
    setDrafts((prev) =>
      prev.map((item, i) => (i === idx ? { ...item, text: value } : item)),
    );
  }

  function updateDraftOption(qIdx: number, optIdx: number, value: string) {
    setDrafts((prev) =>
      prev.map((item, i) =>
        i === qIdx
          ? {
              ...item,
              options: item.options.map((o, j) => (j === optIdx ? value : o)),
            }
          : item,
      ),
    );
  }

  function updateDraftCorrect(qIdx: number, correctIndex: number) {
    setDrafts((prev) =>
      prev.map((item, i) =>
        i === qIdx ? { ...item, correct_index: correctIndex } : item,
      ),
    );
  }

  async function handleSaveDraft(idx: number) {
    if (!selectedQuiz || !aiResult) {
      setError("Алдымен сол жақтан сақтайтын тестті таңдаңыз немесе құрыңыз.");
      return;
    }
    const draft = drafts[idx];
    if (!draft) return;

    setError(null);
    setNotice(null);
    setSavingIdx(idx);
    try {
      await api.addQuestion(selectedQuiz.id, {
        text: draft.text,
        options: draft.options,
        correct_index: draft.correct_index,
        source: aiResult.source,
      });
      setDrafts((prev) => prev.filter((_, i) => i !== idx));
      await refreshQuizzes(selectedQuiz.id);
      setNotice(`Сұрақ «${selectedQuiz.title}» тестіне сақталды.`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSavingIdx(null);
    }
  }

  async function handleSubmitAttempt(e: FormEvent) {
    e.preventDefault();
    if (!selectedQuiz) return;
    setError(null);
    setNotice(null);

    const ordered = selectedQuiz.questions.map((_, idx) => answers[idx]);
    if (ordered.some((val) => val === undefined)) {
      setError("Барлық сұрақтарға жауап таңдаңыз.");
      return;
    }

    setSubmittingAttempt(true);
    try {
      const attempt = await api.submitAttempt(selectedQuiz.id, ordered);
      setNotice(
        `Нәтиже сақталды: ${attempt.score} / ${attempt.total} дұрыс жауап.`,
      );
      const myAttempts = await api.listMyAttempts();
      setAttempts(myAttempts);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmittingAttempt(false);
    }
  }

  const isTeacher = user?.role === "teacher" || user?.role === "admin";

  return (
    <main className="container">
      <header className="topbar">
        <h1 className="brand">QuizAI</h1>
        <div className="user-bar">
          {user && (
            <>
              <span>
                {user.full_name || user.email}{" "}
                <span className="badge">{user.role}</span>
              </span>
              <button type="button" className="secondary" onClick={handleLogout}>
                Шығу
              </button>
            </>
          )}
        </div>
      </header>

      {error && (
        <div className="alert error" role="alert">
          <strong>Қате:</strong> {error}
        </div>
      )}

      {notice && (
        <div className="alert success" role="status">
          {notice}
        </div>
      )}

      {authLoading && (
        <section className="card">
          <p className="muted">Keycloak күйі тексерілуде...</p>
        </section>
      )}

      {!authLoading && !authenticated && (
        <section className="card">
          <h2>Жүйеге кіру</h2>
          <p className="muted">
            QuizAI жүйесіне кіру тек Keycloak (OIDC + PKCE S256) арқылы
            орындалады. Құпиясөз бұл бетте терілмейді.
          </p>
          <button type="button" onClick={handleLogin}>
            Keycloak арқылы кіру
          </button>
        </section>
      )}

      {!authLoading && authenticated && user && isTeacher && (
        <>
          <section className="card">
            <h2>1. Тесттер (Мұғалім)</h2>
            <form onSubmit={handleCreateQuiz} className="row" style={{ marginBottom: 14 }}>
              <input
                type="text"
                placeholder="Жаңа тест атауы (кемінде 3 таңба)"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                required
              />
              <input
                type="text"
                placeholder="Тақырыбы (міндетті емес)"
                value={newTopic}
                onChange={(e) => setNewTopic(e.target.value)}
              />
              <button type="submit" disabled={creatingQuiz}>
                {creatingQuiz ? "Құрылуда..." : "Тест құру"}
              </button>
            </form>

            {quizzes.length === 0 ? (
              <p className="muted">Әзірге тест жоқ. Жоғарыда жаңа тест құрыңыз.</p>
            ) : (
              <div className="stack">
                {quizzes.map((q) => (
                  <div
                    key={q.id}
                    className={`quiz-item ${selectedQuiz?.id === q.id ? "active" : ""}`}
                  >
                    <div>
                      <strong>{q.title}</strong>
                      {q.topic && <span className="muted"> — {q.topic}</span>}{" "}
                      {q.is_published ? (
                        <span className="badge published">Жарияланған</span>
                      ) : (
                        <span className="badge">Жоба</span>
                      )}
                    </div>
                    <div className="row">
                      <button
                        type="button"
                        className="secondary"
                        onClick={() => handleSelectQuiz(q.id)}
                      >
                        Таңдау
                      </button>
                      {!q.is_published && (
                        <button
                          type="button"
                          onClick={() => handlePublishQuiz(q.id)}
                        >
                          Жариялау
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="card">
            <h2>2. AI сұрақ ұсынысы (тек ұсынады — өзі сақтамайды)</h2>
            <p className="muted">
              Таңдалған тест:{" "}
              <strong>
                {selectedQuiz
                  ? `${selectedQuiz.title} (${selectedQuiz.is_published ? "жарияланған" : "жоба"})`
                  : "таңдалмаған"}
              </strong>
            </p>
            <form onSubmit={handleGenerateAi} className="stack">
              <label>
                Сабақ мәтіні (50–6000 таңба)
                <textarea
                  rows={5}
                  placeholder="Мұнда сабақ мәтінін енгізіңіз..."
                  value={aiText}
                  onChange={(e) => setAiText(e.target.value)}
                  required
                />
              </label>

              <div className="row">
                <label>
                  Сұрақ саны (1–10)
                  <input
                    type="number"
                    min={1}
                    max={10}
                    value={aiCount}
                    onChange={(e) => setAiCount(Number(e.target.value))}
                  />
                </label>

                <label>
                  Тілі
                  <select
                    value={aiLanguage}
                    onChange={(e) =>
                      setAiLanguage(e.target.value as "kk" | "ru" | "en")
                    }
                  >
                    <option value="kk">Қазақша (kk)</option>
                    <option value="ru">Орысша (ru)</option>
                    <option value="en">Ағылшынша (en)</option>
                  </select>
                </label>

                <button
                  type="submit"
                  disabled={aiLoading}
                  style={{ alignSelf: "flex-end" }}
                >
                  {aiLoading ? "Ойлануда..." : "AI сұрақ ұсынсын"}
                </button>
              </div>
            </form>

            {aiLoading && (
              <p className="muted" style={{ marginTop: 12 }}>
                Ойлануда... Жергілікті LLM сұрақтар дайындап жатыр.
              </p>
            )}

            {aiResult && !aiLoading && (
              <div style={{ marginTop: 16 }} className="stack">
                <div className="row">
                  <span
                    className={`badge ${aiResult.source === "fallback" ? "fallback" : ""}`}
                  >
                    source: {aiResult.source}
                  </span>
                  <span className="badge">
                    model: {aiResult.model ?? "жоқ (fallback)"}
                  </span>
                  <span className="badge">
                    prompt: {aiResult.prompt_version}
                  </span>
                </div>

                {aiResult.warning && (
                  <div className="alert warning" role="status">
                    <strong>Ескерту (warning):</strong> {aiResult.warning}
                  </div>
                )}

                {drafts.length === 0 ? (
                  <p className="muted">
                    Барлық ұсынылған сұрақтар тексеріліп, сақталды.
                  </p>
                ) : (
                  drafts.map((draft, idx) => (
                    <div key={idx} className="draft-card stack">
                      <label>
                        Сұрақ #{idx + 1}
                        <input
                          type="text"
                          value={draft.text}
                          onChange={(e) => updateDraftText(idx, e.target.value)}
                        />
                      </label>

                      <div className="stack">
                        {draft.options.map((opt, optIdx) => (
                          <div key={optIdx} className="option-row">
                            <input
                              type="radio"
                              name={`draft-correct-${idx}`}
                              checked={draft.correct_index === optIdx}
                              onChange={() => updateDraftCorrect(idx, optIdx)}
                              aria-label={`Дұрыс жауап ${optIdx + 1}`}
                            />
                            <input
                              type="text"
                              value={opt}
                              onChange={(e) =>
                                updateDraftOption(idx, optIdx, e.target.value)
                              }
                            />
                          </div>
                        ))}
                      </div>

                      <div className="row">
                        <button
                          type="button"
                          disabled={
                            savingIdx === idx ||
                            !selectedQuiz ||
                            selectedQuiz.is_published
                          }
                          onClick={() => handleSaveDraft(idx)}
                        >
                          {savingIdx === idx
                            ? "Сақталуда..."
                            : "Тексердім, сақтау"}
                        </button>
                        {selectedQuiz?.is_published && (
                          <span className="muted">
                            Жарияланған тестке сұрақ қосуға болмайды — жоба
                            тестті таңдаңыз.
                          </span>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </section>

          {selectedQuiz && (
            <section className="card">
              <h3>
                «{selectedQuiz.title}» сұрақтары ({selectedQuiz.questions.length})
              </h3>
              {selectedQuiz.questions.length === 0 ? (
                <p className="muted">Сұрақтар әлі жоқ.</p>
              ) : (
                <ol className="stack">
                  {selectedQuiz.questions.map((q) => (
                    <li key={q.id}>
                      <strong>{q.text}</strong>{" "}
                      {q.source && <span className="badge">{q.source}</span>}
                      <ul>
                        {q.options.map((opt, i) => (
                          <li key={i}>
                            {opt}
                            {q.correct_index === i ? " ✅" : ""}
                          </li>
                        ))}
                      </ul>
                    </li>
                  ))}
                </ol>
              )}
            </section>
          )}
        </>
      )}

      {!authLoading && authenticated && user && !isTeacher && (
        <>
          <section className="card">
            <h2>Жарияланған тесттер (Студент)</h2>
            {quizzes.length === 0 ? (
              <p className="muted">Жарияланған тесттер әзірге жоқ.</p>
            ) : (
              <div className="stack">
                {quizzes.map((q) => (
                  <div
                    key={q.id}
                    className={`quiz-item ${selectedQuiz?.id === q.id ? "active" : ""}`}
                  >
                    <div>
                      <strong>{q.title}</strong>
                      {q.topic && <span className="muted"> — {q.topic}</span>}
                    </div>
                    <button
                      type="button"
                      className="secondary"
                      onClick={() => handleSelectQuiz(q.id)}
                    >
                      Ашу
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          {selectedQuiz && (
            <section className="card">
              <h2>{selectedQuiz.title}</h2>
              {selectedQuiz.questions.length === 0 ? (
                <p className="muted">Бұл тестте сұрақ жоқ.</p>
              ) : (
                <form onSubmit={handleSubmitAttempt} className="stack">
                  {selectedQuiz.questions.map((q, qIdx) => (
                    <div key={q.id} className="draft-card stack">
                      <strong>
                        {qIdx + 1}. {q.text}
                      </strong>
                      {q.options.map((opt, optIdx) => (
                        <label
                          key={optIdx}
                          style={{ flexDirection: "row", alignItems: "center" }}
                        >
                          <input
                            type="radio"
                            name={`q-${q.id}`}
                            checked={answers[qIdx] === optIdx}
                            onChange={() =>
                              setAnswers((prev) => ({ ...prev, [qIdx]: optIdx }))
                            }
                          />
                          <span>{opt}</span>
                        </label>
                      ))}
                    </div>
                  ))}
                  <button type="submit" disabled={submittingAttempt}>
                    {submittingAttempt ? "Жіберілуде..." : "Тестті тапсыру"}
                  </button>
                </form>
              )}
            </section>
          )}

          <section className="card">
            <h3>Менің нәтижелерім</h3>
            {attempts.length === 0 ? (
              <p className="muted">Әзірге тапсырылған тесттер жоқ.</p>
            ) : (
              <ul className="stack">
                {attempts.map((a) => (
                  <li key={a.id}>
                    Тест #{a.quiz_id}: <strong>{a.score} / {a.total}</strong>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}
