import { ExamSet } from "@/types/exam";
import rrbClerkPrelimsSet1 from "./rrbClerkPrelimsSet1";
import rrbClerkPrelimsSet2 from "./rrbClerkPrelimsSet2";
import rrbClerkPrelimsSet3 from "./rrbClerkPrelimsSet3";
import rrbClerkPrelimsSet4 from "./rrbClerkPrelimsSet4";
import rrbClerkPrelimsSet5 from "./rrbClerkPrelimsSet5";
import rrbClerkPrelimsSet6 from "./rrbClerkPrelimsSet6";

/**
 * Registry of all available exams, in the order students should attempt them.
 * To add a new exam:
 *   1. Create a new file (generate one with tools/paper/build.py).
 *   2. Import it here and add it to this array.
 * It then appears automatically in the set picker on the home page.
 */
export const examSets: ExamSet[] = [
  rrbClerkPrelimsSet1,
  rrbClerkPrelimsSet2,
  rrbClerkPrelimsSet3,
  rrbClerkPrelimsSet4,
  rrbClerkPrelimsSet5,
  rrbClerkPrelimsSet6,
];

export function getExamSet(id: string): ExamSet | undefined {
  return examSets.find((e) => e.id === id);
}

/** The set that follows `id` in the registry, if any. */
export function getNextExamSet(id: string): ExamSet | undefined {
  const i = examSets.findIndex((e) => e.id === id);
  return i >= 0 ? examSets[i + 1] : undefined;
}

/** Short label such as "Set 3", derived from the title. */
export function setLabel(exam: ExamSet): string {
  const m = exam.title.match(/Set (\d+)/);
  return m ? `Set ${m[1]}` : exam.title;
}
