import { getFreshToken } from "./auth";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(`HTTP ${status}: ${detail}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export type UserRole = "student" | "teacher" | "admin";

export interface UserRead {
  id: number;
  email: string;
  full_name: string | null;
  role: UserRole;
  created_at: string;
}

export interface QuizRead {
  id: number;
  title: string;
  topic: string | null;
  owner_id: number;
  is_published: boolean;
  created_at: string;
}

export interface QuestionItem {
  id: number;
  quiz_id: number;
  position: number;
  text: string;
  options: string[];
  correct_index?: number;
  source?: string;
}

export interface QuizDetail extends QuizRead {
  questions: QuestionItem[];
}

export interface GeneratedQuestion {
  text: string;
  options: string[];
  correct_index: number;
}

export interface GenerateResponse {
  source: "ai" | "fallback";
  model: string | null;
  warning: string | null;
  prompt_version: string;
  questions: GeneratedQuestion[];
}

export interface AttemptRead {
  id: number;
  quiz_id: number;
  student_id: number;
  answers: number[];
  score: number;
  total: number;
  created_at: string;
}

function extractDetail(payload: unknown, fallback: string): string {
  if (!payload || typeof payload !== "object") {
    return fallback;
  }
  const detail = (payload as { detail?: unknown }).detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") {
          const loc = Array.isArray((item as { loc?: unknown }).loc)
            ? (item as { loc: unknown[] }).loc.slice(1).join(".")
            : "";
          const msg = String((item as { msg?: unknown }).msg ?? "");
          return loc ? `${loc}: ${msg}` : msg;
        }
        return "";
      })
      .filter(Boolean)
      .join("; ");
  }
  return fallback;
}

async function request<T>(
  path: `/api/${string}`,
  init: RequestInit = {},
): Promise<T> {
  const token = await getFreshToken();
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(path, {
    ...init,
    headers,
    cache: "no-store",
  });

  if (!res.ok) {
    let payload: unknown = null;
    try {
      payload = await res.json();
    } catch {
      payload = null;
    }
    const detail = extractDetail(payload, res.statusText || "Белгісіз қате");
    throw new ApiError(res.status, detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return (await res.json()) as T;
}

export const api = {
  getMe: () => request<UserRead>("/api/auth/me"),

  listQuizzes: () => request<QuizRead[]>("/api/quizzes"),

  getQuiz: (quizId: number) => request<QuizDetail>(`/api/quizzes/${quizId}`),

  createQuiz: (body: { title: string; topic?: string }) =>
    request<QuizRead>("/api/quizzes", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  publishQuiz: (quizId: number) =>
    request<QuizRead>(`/api/quizzes/${quizId}/publish`, {
      method: "POST",
    }),

  addQuestion: (
    quizId: number,
    body: {
      text: string;
      options: string[];
      correct_index: number;
      source: "manual" | "ai" | "fallback";
    },
  ) =>
    request<QuestionItem>(`/api/quizzes/${quizId}/questions`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  generateQuestions: (body: {
    text: string;
    count: number;
    language: "kk" | "ru" | "en";
  }) =>
    request<GenerateResponse>("/api/ai/generate-questions", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  submitAttempt: (quizId: number, answers: number[]) =>
    request<AttemptRead>(`/api/quizzes/${quizId}/attempts`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    }),

  listMyAttempts: () => request<AttemptRead[]>("/api/attempts/me"),
};
