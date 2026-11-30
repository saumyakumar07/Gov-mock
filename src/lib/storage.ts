const SESSION_KEY = "examprep.session";
const RESULT_KEY = "examprep.result";

function readJson<T>(key: string): T | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

function writeJson<T>(key: string, value: T): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(key, JSON.stringify(value));
  } catch {
    // sessionStorage unavailable (e.g. private browsing) — fail silently.
  }
}

function remove(key: string): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(key);
  } catch {
    // ignore
  }
}

import type { ExamSession, ExamResult } from "@/types/exam";

export const sessionStore = {
  get: () => readJson<ExamSession>(SESSION_KEY),
  set: (session: ExamSession) => writeJson(SESSION_KEY, session),
  clear: () => remove(SESSION_KEY),
};

export const resultStore = {
  get: () => readJson<ExamResult>(RESULT_KEY),
  set: (result: ExamResult) => writeJson(RESULT_KEY, result),
  clear: () => remove(RESULT_KEY),
};

// ── Per-device attempt history (localStorage) ─────────────────────────────
// Only a convenience so students can see which sets they have already
// attempted on this device. Never sent anywhere.
const ATTEMPTS_KEY = "examprep.attempts";
const NAME_KEY = "examprep.name";

export interface AttemptSummary {
  attempts: number;
  lastScore: number;
  bestScore: number;
  maxScore: number;
  lastSubmittedAt: number;
}
export type AttemptHistory = Record<string, AttemptSummary>;

function readLocal<T>(key: string): T | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

function writeLocal<T>(key: string, value: T): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // localStorage unavailable — the picker simply shows no history.
  }
}

export const attemptStore = {
  all: (): AttemptHistory => readLocal<AttemptHistory>(ATTEMPTS_KEY) ?? {},
  /** Record a submitted result once (re-opening the same result does not count twice). */
  record(examId: string, score: number, maxScore: number, submittedAt: number): void {
    const all = attemptStore.all();
    const prev = all[examId];
    if (prev && prev.lastSubmittedAt === submittedAt) return;
    all[examId] = {
      attempts: (prev?.attempts ?? 0) + 1,
      lastScore: score,
      bestScore: prev ? Math.max(prev.bestScore, score) : score,
      maxScore,
      lastSubmittedAt: submittedAt,
    };
    writeLocal(ATTEMPTS_KEY, all);
  },
};

export const nameStore = {
  get: (): string => readLocal<string>(NAME_KEY) ?? "",
  set: (name: string) => writeLocal(NAME_KEY, name),
};
