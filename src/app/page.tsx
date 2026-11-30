"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { examSets, setLabel } from "@/data/exams";
import { quoteOfTheDay } from "@/lib/quotes";
import { createSession } from "@/lib/examEngine";
import { sessionStore, resultStore, attemptStore, nameStore, AttemptHistory } from "@/lib/storage";
import BrandLogo, { TAGLINE } from "@/components/brand/BrandLogo";

const DURATIONS = [
  { label: "30 Min", minutes: 30 },
  { label: "45 Min", minutes: 45 },
  { label: "60 Min", minutes: 60 },
  { label: "75 Min", minutes: 75 },
  { label: "90 Min", minutes: 90 },
  { label: "2 Hours", minutes: 120 },
];
const DEFAULT_MINUTES = 45;

/** The "Puzzles: …" sentence at the end of a set's description. */
function puzzleMix(description: string): string {
  const i = description.indexOf("Puzzles:");
  return i >= 0 ? description.slice(i + "Puzzles:".length).trim().replace(/\.$/, "") : "";
}

function formatScore(n: number): string {
  return Number.isInteger(n) ? String(n) : n.toFixed(2);
}

function formatMinutes(minutes: number): string {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return `${m} minutes`;
  if (m === 0) return `${h} hour${h > 1 ? "s" : ""}`;
  return `${h} hour${h > 1 ? "s" : ""} ${m} minutes`;
}

export default function HomePage() {
  const router = useRouter();
  const [examId, setExamId] = useState(examSets[0]?.id ?? "");
  const [minutes, setMinutes] = useState<number>(examSets[0]?.durationMinutes ?? DEFAULT_MINUTES);
  const [name, setName] = useState("");
  const [starting, setStarting] = useState(false);
  const [history, setHistory] = useState<AttemptHistory>({});

  // Load this device's attempt history and remembered name after mount
  // (localStorage is unavailable during server rendering). Preselect the set
  // named in ?set=, otherwise the first set not yet attempted.
  useEffect(() => {
    const h = attemptStore.all();
    const wanted = new URLSearchParams(window.location.search).get("set");
    const pick =
      examSets.find((e) => e.id === wanted) ?? examSets.find((e) => !h[e.id]) ?? examSets[0];
    /* eslint-disable react-hooks/set-state-in-effect */
    setHistory(h);
    setName((n) => n || nameStore.get());
    if (pick) {
      setExamId(pick.id);
      if (pick.durationMinutes) setMinutes(pick.durationMinutes);
    }
    /* eslint-enable react-hooks/set-state-in-effect */
  }, []);

  function chooseSet(id: string) {
    setExamId(id);
    const next = examSets.find((x) => x.id === id);
    if (next?.durationMinutes) setMinutes(next.durationMinutes);
  }

  const selectedExam = examSets.find((e) => e.id === examId);
  const quote = quoteOfTheDay();
  const trimmedName = name.trim();

  function handleStart() {
    if (!selectedExam || !trimmedName) return;
    setStarting(true);
    resultStore.clear();
    nameStore.set(trimmedName);
    const session = createSession(selectedExam.id, minutes * 60, trimmedName);
    sessionStore.set(session);
    router.push("/exam");
  }

  return (
    <main className="flex-1 flex flex-col items-center px-4 py-10 sm:py-14">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-8">
          <div className="flex justify-center mb-6">
            <BrandLogo height={48} />
          </div>
          <p className="text-sm font-semibold tracking-widest text-blue-400 uppercase mb-2">
            {TAGLINE}
          </p>
          <h1 className="text-3xl sm:text-4xl font-bold text-zinc-50 mb-4">
            RRB Clerk Prelims Mock Test
          </h1>
          <p className="text-sm text-pink-300 mb-5">
            Made for my love Drishya <span aria-hidden="true">♥</span>
          </p>
          <blockquote className="text-zinc-300 italic text-base sm:text-lg border-l-4 border-blue-500 pl-4 text-left max-w-xl mx-auto">
            &ldquo;{quote}&rdquo;
          </blockquote>
        </div>

        <div className="bg-zinc-900/90 backdrop-blur rounded-xl shadow-lg shadow-black/40 border border-zinc-800 p-6 sm:p-8">
          <div className="mb-6">
            <label className="block text-sm font-semibold text-zinc-100 mb-2">Your Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Enter your full name"
              maxLength={80}
              className="w-full bg-zinc-950 border border-zinc-700 rounded-lg px-3 py-2.5 text-zinc-50 placeholder:text-zinc-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p className="text-xs text-zinc-400 mt-1.5">
              Shown only on your own result screen. Nothing is sent to or stored on a server.
            </p>
          </div>

          <div className="mb-6">
            <div className="flex items-baseline justify-between gap-3 mb-2">
              <p className="text-sm font-semibold text-zinc-100" id="set-picker-label">
                Choose a Practice Set
              </p>
              <p className="text-xs text-zinc-400">
                {examSets.filter((e) => history[e.id]).length} of {examSets.length} attempted
              </p>
            </div>
            <div
              role="radiogroup"
              aria-labelledby="set-picker-label"
              className="grid grid-cols-2 sm:grid-cols-3 gap-3"
            >
              {examSets.map((e) => {
                const h = history[e.id];
                const active = e.id === examId;
                return (
                  <button
                    key={e.id}
                    type="button"
                    role="radio"
                    aria-checked={active}
                    onClick={() => chooseSet(e.id)}
                    className={`text-left rounded-lg border-2 p-3 transition-colors cursor-pointer ${
                      active
                        ? "border-blue-500 bg-blue-500/10"
                        : "border-zinc-800 hover:border-zinc-600"
                    }`}
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span className={`font-semibold ${active ? "text-blue-400" : "text-zinc-100"}`}>
                        {setLabel(e)}
                      </span>
                      {h ? (
                        <span className="text-[11px] font-medium rounded-full px-2 py-0.5 bg-green-500/15 text-green-400">
                          Done
                        </span>
                      ) : (
                        <span className="text-[11px] font-medium rounded-full px-2 py-0.5 bg-zinc-800 text-zinc-400">
                          New
                        </span>
                      )}
                    </span>
                    <span className="block text-xs text-zinc-400 mt-1">
                      {h
                        ? `Best ${formatScore(h.bestScore)}/${h.maxScore} · ${h.attempts} attempt${h.attempts > 1 ? "s" : ""}`
                        : `${e.questions.length} questions`}
                    </span>
                  </button>
                );
              })}
            </div>
            {selectedExam && (
              <p className="text-xs text-zinc-400 mt-2 leading-relaxed">
                <span className="text-zinc-300 font-medium">{setLabel(selectedExam)} puzzles:</span>{" "}
                {puzzleMix(selectedExam.description)}. All sets follow the same 40 + 40 pattern with fresh questions.
              </p>
            )}
          </div>

          <div className="mb-6">
            <label className="block text-sm font-semibold text-zinc-100 mb-2">
              Select Exam Duration
            </label>
            <div className="grid grid-cols-3 gap-3">
              {DURATIONS.map((d) => (
                <button
                  key={d.minutes}
                  type="button"
                  onClick={() => setMinutes(d.minutes)}
                  className={`rounded-lg border-2 py-3 text-sm font-semibold transition-colors cursor-pointer ${
                    minutes === d.minutes
                      ? "border-blue-500 bg-blue-500/10 text-blue-400"
                      : "border-zinc-800 text-zinc-300 hover:border-zinc-600"
                  }`}
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>

          {selectedExam && (
            <div className="mb-6 rounded-lg bg-zinc-800/60 border border-zinc-800 p-4 text-sm text-zinc-300">
              <p className="font-semibold text-zinc-100 mb-2">Before you begin:</p>
              <ul className="list-disc list-inside space-y-1">
                <li>{selectedExam.questions.length} questions, {formatMinutes(minutes)} duration.</li>
                <li>
                  Marking scheme: +{selectedExam.markingScheme.correct} for each correct answer,
                  &minus;{selectedExam.markingScheme.incorrect} for each incorrect answer.
                </li>
                {selectedExam.durationMinutes && (
                  <li>The actual exam allows {selectedExam.durationMinutes} minutes; choose a different duration only for untimed-style practice.</li>
                )}
                <li>The timer starts immediately and the exam auto-submits when time runs out.</li>
                <li>You can mark questions for review and revisit them anytime before submitting.</li>
                <li>Your result (score, percentage and answer review) is shown immediately after you submit.</li>
              </ul>
            </div>
          )}

          <button
            type="button"
            onClick={handleStart}
            disabled={!selectedExam || !trimmedName || starting}
            className="w-full bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold rounded-lg py-3.5 text-base transition-colors cursor-pointer"
          >
            {starting
              ? "Starting…"
              : !trimmedName
                ? "Enter your name to continue"
                : `Start ${selectedExam ? setLabel(selectedExam) : "Exam"}`}
          </button>
        </div>

      </div>
    </main>
  );
}
