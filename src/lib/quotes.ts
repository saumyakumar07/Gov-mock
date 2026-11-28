export const motivationalQuotes: string[] = [
  "Accuracy first, speed next: speed comes from practice, not from guessing.",
  "Solve the puzzle you understand first; come back to the rest later.",
  "Every mock test is a rehearsal. Analyse it as seriously as you take it.",
  "Simplification marks are the fastest marks. Master your tables and squares.",
  "Negative marking rewards discipline. Skip when unsure.",
  "Consistency beats intensity: one sincere hour daily beats a weekend marathon.",
  "Read every condition in a puzzle twice before drawing the final arrangement.",
  "Your weakest topic today can be your strongest one by exam day.",
  "Approximate smartly: round to friendly numbers, then pick the closest option.",
  "Revise mistakes, not just chapters.",
  "Time is the real competitor in a 45-minute paper.",
  "Small daily improvements add up to a selection.",
];

/** Deterministic pick so server and client render the same quote (no hydration mismatch). */
export function quoteOfTheDay(): string {
  const dayOfYear = Math.floor(
    (Date.now() - new Date(new Date().getFullYear(), 0, 0).getTime()) / 86400000
  );
  return motivationalQuotes[dayOfYear % motivationalQuotes.length];
}
