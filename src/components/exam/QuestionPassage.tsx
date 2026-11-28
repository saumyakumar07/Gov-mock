"use client";

import { useState } from "react";

/**
 * Shared set directions (puzzle clues, DI introduction, coding rules) shown
 * above every question of the set. Collapsible so long puzzles don't push the
 * options off screen on small devices.
 */
export default function QuestionPassage({ passage }: { passage: string }) {
  const [open, setOpen] = useState(true);
  return (
    <div className="mb-4 rounded-lg border border-zinc-700 bg-zinc-950/60">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-4 py-2 text-left text-xs font-semibold uppercase tracking-wide text-blue-300 cursor-pointer"
        aria-expanded={open}
      >
        Directions
        <span className="text-zinc-400 normal-case font-medium">{open ? "Hide" : "Show"}</span>
      </button>
      {open && (
        <p className="px-4 pb-3 text-sm text-zinc-200 leading-relaxed whitespace-pre-line">{passage}</p>
      )}
    </div>
  );
}
