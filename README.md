# RRB Clerk Mock Test

A timed MCQ practice website for the **IBPS RRB Clerk (Office Assistant, Multipurpose) Preliminary Examination**, built with Next.js, TypeScript and Tailwind CSS.

Everything runs in the candidate's browser. Answers are evaluated on submit and the result is shown immediately. There is no admin panel, no login, no database, and no server-side storage of names or scores.

## Features

- Home screen with name field, duration picker (defaults to the real 45 minutes), marking-scheme summary and a daily tip
- Exam interface: question palette, section tabs (Reasoning / Numerical), shared "Directions" panel for puzzle and DI sets, data tables, mark-for-review, clear response, previous / save & next, and a live countdown that auto-submits at zero
- Submit confirmation that warns about unanswered and marked questions
- Instant result page: total questions, attempted, correct, incorrect, unattempted, total marks (with −0.25 negative marking), percentage, pass/fail against an indicative qualifying score, section-wise breakdown, time analysis, and a full answer review with explanations

## Getting started

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Project layout

| Path | What it is |
| --- | --- |
| `src/app/page.tsx` | Home / start screen |
| `src/app/exam/page.tsx` | Exam interface |
| `src/app/result/page.tsx` | Candidate's own result (read from `sessionStorage`) |
| `src/lib/examEngine.ts` | Session creation, question status and score calculation |
| `src/data/exams/` | Question banks (`rrbClerkPrelimsSet1.ts` is generated, see below) |
| `tools/paper/` | Single source for the question paper; generates the website bank and the PDF |
| `question-paper/RRB_Clerk_Sample_Paper.pdf` | Sample paper with every answer and explanation below its question |
| `research/RRB_Clerk_Exam_Research.md` | Exam research behind the paper's pattern and topic weightage |

## Question paper (website + PDF from one source)

`tools/paper/questions.py` defines all 80 questions once. On every build it:

- brute-forces each puzzle set and fails unless the clues allow **exactly one** arrangement,
- model-checks every syllogism and inequality,
- checks that the coding-decoding set has a unique mapping,
- computes every numeric answer and asserts it appears exactly once in its options.

To regenerate both the website bank and the PDF after editing questions:

```bash
python3 -m venv .venv && .venv/bin/pip install reportlab
.venv/bin/python tools/paper/build.py
```

(The PDF uses macOS system fonts from `/System/Library/Fonts/Supplemental`; adjust `font_dir` in `build.py` on other systems.)

## Adding another exam

1. Create a new file in `src/data/exams/` exporting an `ExamSet`. Each question needs a unique `id`, `subject` (drives section tabs and the section-wise result), `topic`, `difficulty`, `text`, four `options`, `correctAnswerIndex` (0 = A), and optionally `passage` (shared set directions), `table` and `explanation`.
2. Optional exam fields: `durationMinutes` (default timer), `passingScore` and `passingNote` (enable the pass/fail banner).
3. Register it in `src/data/exams/index.ts`; it then appears in the "Select Exam" dropdown.

## Deploying

This is a standard Next.js app with no environment variables. `npm run build && npm start`, or deploy to any Next.js host.
