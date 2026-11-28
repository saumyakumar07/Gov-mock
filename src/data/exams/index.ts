import { ExamSet } from "@/types/exam";
import rrbClerkPrelimsSet1 from "./rrbClerkPrelimsSet1";

/**
 * Registry of all available exams. To add a new exam:
 *   1. Create a new file (see rrbClerkPrelimsSet1.ts for the format, or
 *      generate one with tools/paper/build.py).
 *   2. Import it here and add it to this array.
 * It will then automatically appear in the "Select Exam" dropdown.
 */
export const examSets: ExamSet[] = [rrbClerkPrelimsSet1];

export function getExamSet(id: string): ExamSet | undefined {
  return examSets.find((e) => e.id === id);
}
