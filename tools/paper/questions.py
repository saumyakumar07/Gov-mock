"""
IBPS RRB Clerk (Office Assistant) Prelims, Practice Set 1: single source of truth.

Every question is defined here exactly once. Running build.py turns this file
into both the website's question bank (src/data/exams/rrbClerkPrelimsSet1.ts)
and the PDF (question-paper/RRB_Clerk_Sample_Paper.pdf), so the two can never
disagree.

Correctness guarantees:
  * Every puzzle set is brute-forced (solvers.py): build fails unless it has
    exactly ONE arrangement, and every answer is read from that arrangement.
  * Syllogisms and inequalities are decided by exhaustive model checking.
  * The coding-decoding set is checked to have a unique word->code mapping.
  * Every numeric answer is computed in Python; option lists are asserted to
    contain the answer exactly once.

Question distribution follows the research in research/RRB_Clerk_Exam_Research.md
(2023-2025 prelims weightage):
  Reasoning (40): Puzzles 18 (box 5, floor+month 5, circular 5, comparison 3),
    alphanumeric series 5, inequality 4, syllogism 4, coding-decoding 3,
    direction & distance 3, blood relation 2, number-based 1.
  Numerical Ability (40): simplification 8 + approximation 7, number series 5
    (3 wrong + 2 missing), DI 10 (two sets of 5), arithmetic 10.
"""

import math
import random
from solvers import (solve_linear, solve_circle, solve_order, syllogism,
                     inequality, coding_unique)

REASONING = "Reasoning Ability"
QUANT = "Numerical Ability"

questions = []          # final ordered list
_rng = random.Random(20251206)
# Balanced answer-key positions for questions whose options may be reordered.
_slots = []


def _next_slot():
    global _slots
    if not _slots:
        _slots = [0, 1, 2, 3] * 3
        _rng.shuffle(_slots)
    return _slots.pop()


def fmt(x):
    """Pretty number: drop trailing .0, keep up to 2 decimals."""
    if isinstance(x, str):
        return x
    if abs(x - round(x)) < 1e-9:
        return f"{int(round(x)):,}" if abs(x) >= 10000 else str(int(round(x)))
    return f"{x:.2f}".rstrip("0").rstrip(".")


def add(subject, topic, difficulty, text, correct, distractors, explanation,
        passage=None, table=None, shuffle=True, set_title=None):
    correct = fmt(correct)
    distractors = [fmt(d) for d in distractors]
    assert len(distractors) == 3, text
    assert correct not in distractors and len(set(distractors)) == 3, (text, correct, distractors)
    if shuffle:
        others = distractors[:]
        _rng.shuffle(others)
        slot = _next_slot()
        options = others[:slot] + [correct] + others[slot:]
    else:
        options = [correct] + distractors  # caller passes fixed order via add_fixed
    q = dict(subject=subject, topic=topic, difficulty=difficulty, text=text,
             options=options, answer=options.index(correct), explanation=explanation)
    if passage:
        q["passage"] = passage
    if set_title:
        q["set_title"] = set_title
    if table:
        q["table"] = table
    questions.append(q)


def add_fixed(subject, topic, difficulty, text, options, answer_text, explanation,
              passage=None, set_title=None):
    assert options.count(answer_text) == 1
    q = dict(subject=subject, topic=topic, difficulty=difficulty, text=text,
             options=options, answer=options.index(answer_text), explanation=explanation)
    if passage:
        q["passage"] = passage
    if set_title:
        q["set_title"] = set_title
    questions.append(q)


# ════════════════════════════════════════════════════════════════════════
#  REASONING ABILITY (40)
# ════════════════════════════════════════════════════════════════════════

# ── Inequality (4) ───────────────────────────────────────────────────────
INEQ_DIR = ("In the following question, the relationship between different elements is "
            "shown in the statement(s). The statement(s) are followed by two conclusions. "
            "Study the conclusions based on the given statement(s) and select the appropriate answer.")
CONC_OPTS = ["Only conclusion I follows", "Only conclusion II follows",
             "Both conclusions I and II follow", "Neither conclusion I nor II follows"]

SYM = {">": ">", "<": "<", ">=": "≥", "<=": "≤", "=": "="}


def ineq_q(vars_, stmts, c1, c2, difficulty, why):
    def show(rel):
        return f"{rel[0]} {SYM[rel[1]]} {rel[2]}"
    # statement text written as chains separated by commas
    a = inequality(vars_, stmts, c1)
    b = inequality(vars_, stmts, c2)
    ans = CONC_OPTS[{(True, False): 0, (False, True): 1, (True, True): 2, (False, False): 3}[(a, b)]]
    return ans, show(c1), show(c2)


INEQ = [
    ("Statement: P ≥ Q > R = S ≤ T < U", list("PQRSTU"),
     [("P", ">=", "Q"), ("Q", ">", "R"), ("R", "=", "S"), ("S", "<=", "T"), ("T", "<", "U")],
     ("P", ">", "S"), ("U", ">", "S"), "Easy",
     "P ≥ Q > R = S gives P > S, so I follows. S ≤ T < U gives U > S, so II follows."),
    ("Statement: A < B ≤ C = D > E ≥ F", list("ABCDEF"),
     [("A", "<", "B"), ("B", "<=", "C"), ("C", "=", "D"), ("D", ">", "E"), ("E", ">=", "F")],
     ("A", "<", "D"), ("B", ">", "F"), "Easy",
     "A < B ≤ C = D gives A < D, so I follows. B and F are linked through C = D > E ≥ F, but B ≤ C and C > F do not fix B against F, so II does not follow."),
    ("Statements: M > N ≥ O ≥ K, O < L = J", list("MNOKLJ"),
     [("M", ">", "N"), ("N", ">=", "O"), ("O", ">=", "K"), ("O", "<", "L"), ("L", "=", "J")],
     ("N", ">", "K"), ("M", ">", "K"), "Medium",
     "N ≥ O ≥ K gives only N ≥ K, so N > K is not certain and I does not follow. M > N ≥ O ≥ K gives M > K, so II follows."),
    ("Statements: W ≤ X < Y ≥ Z > V", list("WXYZV"),
     [("W", "<=", "X"), ("X", "<", "Y"), ("Y", ">=", "Z"), ("Z", ">", "V")],
     ("W", "<", "Z"), ("X", ">", "V"), "Medium",
     "W and Z, and X and V, are connected only through Y with opposite signs (X < Y ≥ Z), so no definite relation exists. Neither follows."),
]
for stmt_text, vs, st, c1, c2, diff, why in INEQ:
    ans, s1, s2 = ineq_q(vs, st, c1, c2, diff, why)
    add_fixed(REASONING, "Inequality", diff,
              f"{INEQ_DIR}\n\n{stmt_text}\nConclusions:\nI. {s1}\nII. {s2}",
              CONC_OPTS, ans, why)

# ── Syllogism (4) ────────────────────────────────────────────────────────
SYL_DIR = ("In the following question, two statements are given followed by two conclusions. "
           "Take the given statements to be true even if they seem to be at variance with commonly "
           "known facts, and decide which of the given conclusions logically follow(s).")
SYL = [
    (["pen", "book", "table"], [("all", "pen", "book"), ("some", "book", "table")],
     "All pens are books.\nSome books are tables.",
     ("some", "table", "pen", "definite"), "Some tables are pens.",
     ("some", "book", "pen", "definite"), "Some books are pens.", "Easy",
     "There is no direct link between tables and pens, so I is not certain. Since all pens are books, some books are definitely pens, so II follows."),
    (["cup", "plate", "spoon"], [("no", "cup", "plate"), ("all", "plate", "spoon")],
     "No cup is a plate.\nAll plates are spoons.",
     ("some_not", "spoon", "cup", "definite"), "Some spoons are not cups.",
     ("all", "cup", "spoon", "possible"), "All cups being spoons is a possibility.", "Medium",
     "The spoons that are plates can never be cups, so some spoons are not cups and I follows. Nothing prevents cups from lying entirely inside spoons (outside plates), so II is a valid possibility. Both follow."),
    (["card", "coin", "note"], [("some", "card", "coin"), ("no", "coin", "note")],
     "Some cards are coins.\nNo coin is a note.",
     ("some_not", "card", "note", "definite"), "Some cards are not notes.",
     ("some", "note", "card", "definite"), "Some notes are cards.", "Medium",
     "The cards that are coins cannot be notes, so some cards are definitely not notes and I follows. Notes and cards may or may not overlap, so II is not certain."),
    (["river", "lake", "pond"], [("all", "river", "lake"), ("no", "lake", "pond")],
     "All rivers are lakes.\nNo lake is a pond.",
     ("some", "pond", "river", "definite"), "Some ponds are rivers.",
     ("all", "pond", "river", "possible"), "All ponds being rivers is a possibility.", "Easy",
     "Rivers lie entirely inside lakes and no lake is a pond, so no river can be a pond. I is false and II is impossible. Neither follows."),
]
for terms, stmts, stext, c1, c1t, c2, c2t, diff, why in SYL:
    a = syllogism(terms, stmts, c1)
    b = syllogism(terms, stmts, c2)
    ans = CONC_OPTS[{(True, False): 0, (False, True): 1, (True, True): 2, (False, False): 3}[(a, b)]]
    add_fixed(REASONING, "Syllogism", diff,
              f"{SYL_DIR}\n\nStatements:\n{stext}\nConclusions:\nI. {c1t}\nII. {c2t}",
              CONC_OPTS, ans, why)

# ── Puzzle 1: Box stacking (5) ──────────────────────────────────────────
BOXES = list("PQRSTUV")
COLOURS = ["Red", "Blue", "Green", "Yellow", "White", "Black", "Pink"]


def _inv(att):
    return {v: k for k, v in att.items()}


BOX_CLUES = [
    ("Only two boxes are placed between box P and box Q. Box Q is placed below box P.",
     lambda p, a: p["P"] - p["Q"] == 3),
    ("Only two boxes are placed between box P and the Red box, and the Red box is placed above box P.",
     lambda p, a: p[_inv(a)["Red"]] - p["P"] == 3),
    ("Box T is placed immediately above box R.", lambda p, a: p["T"] == p["R"] + 1),
    ("The Yellow box is placed immediately below the Red box.",
     lambda p, a: p[_inv(a)["Yellow"]] == p[_inv(a)["Red"]] - 1),
    ("The Black box is placed immediately above box P.",
     lambda p, a: p[_inv(a)["Black"]] == p["P"] + 1),
    ("Only one box is placed between the Black box and the White box.",
     lambda p, a: abs(p[_inv(a)["Black"]] - p[_inv(a)["White"]]) == 2),
    ("Box U is placed immediately below box P.", lambda p, a: p["U"] == p["P"] - 1),
    ("The Green box is placed immediately above the Pink box.",
     lambda p, a: p[_inv(a)["Green"]] == p[_inv(a)["Pink"]] + 1),
    ("Box S is not Pink and is placed below box U.",
     lambda p, a: a["S"] != "Pink" and p["S"] < p["U"]),
    ("Box V is neither Red nor Green.", lambda p, a: a["V"] not in ("Red", "Green")),
]
_sols = solve_linear(BOXES, COLOURS, [c for _, c in BOX_CLUES])
assert len(_sols) == 1, f"box puzzle has {len(_sols)} solutions"
bpos, bcol = _sols[0]
at_level = {v: k for k, v in bpos.items()}
BOX_PASSAGE = ("Seven boxes P, Q, R, S, T, U and V are placed one above another in a single stack. "
               "The bottom-most position is numbered 1 and the top-most is numbered 7. Each box is of a "
               "different colour: Red, Blue, Green, Yellow, White, Black and Pink (not necessarily in the same order).\n"
               + "\n".join(f"• {t}" for t, _ in BOX_CLUES))
BT = "Box Arrangement"
top = at_level[7]
add(REASONING, "Puzzle – Box Stacking", "Easy", "Which box is placed at the top-most position?",
    top, [b for b in ["V", "R", "S", "P"] if b != top][:3],
    f"Final stack (bottom→top): " + ", ".join(f"{at_level[i]}-{bcol[at_level[i]]}" for i in range(1, 8)) + f". {top} is at position 7.",
    passage=BOX_PASSAGE, set_title=BT)
STACK = "Stack (bottom→top): " + ", ".join(f"{at_level[i]} ({bcol[at_level[i]]})" for i in range(1, 8)) + "."
add(REASONING, "Puzzle – Box Stacking", "Easy", "What is the colour of box S?",
    bcol["S"], [c for c in ["Pink", "White", "Black", "Blue"] if c != bcol["S"]][:3], STACK,
    passage=BOX_PASSAGE, set_title=BT)
between = abs(bpos["Q"] - bpos[_inv(bcol)["Black"]]) - 1
add(REASONING, "Puzzle – Box Stacking", "Medium",
    "How many boxes are placed between box Q and the Black box?",
    between, [x for x in [1, 2, 4, 5] if x != between][:3], STACK, passage=BOX_PASSAGE, set_title=BT)


def _above_colour(b):
    return bcol[at_level[bpos[b] + 1]]


pairs = [("Q", True), ("U", True), ("P", True)]
odd_txt = f"R – {bcol['U']}"
assert _above_colour("R") != bcol["U"]
pair_opts = [f"{b} – {_above_colour(b)}" for b, _ in pairs] + [odd_txt]
add(REASONING, "Puzzle – Box Stacking", "Hard",
    "Three of the following four pairs are alike in a certain way based on the arrangement and so form a group. "
    "Which pair does NOT belong to the group?",
    odd_txt, pair_opts[:3],
    "In each group pair, the colour is that of the box placed immediately above the named box (S above Q is Green, P above U is Blue, V above P is Black). "
    f"The box above R is T, which is {bcol['T']}, not {bcol['U']}. " + STACK,
    passage=BOX_PASSAGE, set_title=BT)
true_stmt = f"Box U is the {bcol['U']} box."
assert bcol["U"] == "White"
add(REASONING, "Puzzle – Box Stacking", "Medium", "Which of the following statements is true?",
    true_stmt,
    ["Box V is placed immediately below box P.", "The Yellow box is placed at the top-most position.",
     "Two boxes are placed between box S and box P."],
    STACK + " V is above P, the Red box is at the top, and only one box (U) is between S and P.",
    passage=BOX_PASSAGE, set_title=BT)
assert bpos["V"] > bpos["P"] and bcol[top] == "Red" and abs(bpos["S"] - bpos["P"]) - 1 == 1

# ── Alphanumeric series (5) ──────────────────────────────────────────────
SERIES = "K 7 # R 3 M @ 9 E 4 $ T 2 U % 8 B 6 & H W 5 * D".split()
SYMS = set("#@$%&*")
isnum = lambda t: t.isdigit()
issym = lambda t: t in SYMS
islet = lambda t: t.isalpha()
SERIES_PASSAGE = "Study the following arrangement carefully:\n\n" + "  ".join(SERIES)
ST = "Alphanumeric Series"
n1 = sum(1 for i in range(1, len(SERIES) - 1)
         if issym(SERIES[i]) and isnum(SERIES[i - 1]) and islet(SERIES[i + 1]))
add(REASONING, "Alphanumeric Series", "Medium",
    "How many symbols in the arrangement are immediately preceded by a number and immediately followed by a letter?",
    n1, [x for x in [1, 2, 3, 4, 5] if x != n1][:3],
    "Qualifying cases: " + ", ".join(f"{SERIES[i-1]} {SERIES[i]} {SERIES[i+1]}" for i in range(1, len(SERIES) - 1)
                                     if issym(SERIES[i]) and isnum(SERIES[i - 1]) and islet(SERIES[i + 1])) + f", so {n1}.",
    passage=SERIES_PASSAGE, set_title=ST)
e = SERIES[9 - 1 + 7]
add(REASONING, "Alphanumeric Series", "Easy",
    "Which element is 7th to the right of the 9th element from the left end?",
    e, [SERIES[14], SERIES[16], SERIES[17]],
    f"The 9th element from the left is {SERIES[8]}; 7th to its right is the 16th element from the left, i.e. {e}.",
    passage=SERIES_PASSAGE, set_title=ST)
n3 = sum(1 for i in range(len(SERIES) - 1) if isnum(SERIES[i]) and issym(SERIES[i + 1]))
add(REASONING, "Alphanumeric Series", "Easy",
    "How many numbers in the arrangement are immediately followed by a symbol?",
    n3, [x for x in [3, 4, 5, 6, 7] if x != n3][:3],
    "Cases: " + ", ".join(f"{SERIES[i]} {SERIES[i+1]}" for i in range(len(SERIES) - 1)
                          if isnum(SERIES[i]) and issym(SERIES[i + 1])) + f", so {n3}.",
    passage=SERIES_PASSAGE, set_title=ST)
nosym = [t for t in SERIES if not issym(t)]
e4 = nosym[-6]
add(REASONING, "Alphanumeric Series", "Medium",
    "If all the symbols are removed from the arrangement, which element will be 6th from the right end?",
    e4, [x for x in [nosym[-5], nosym[-7], nosym[-4], SERIES[-6]] if x != e4][:3],
    "Without symbols the arrangement is: " + " ".join(nosym) + f". The 6th from the right is {e4}.",
    passage=SERIES_PASSAGE, set_title=ST)
n5 = sum(1 for i in range(1, len(SERIES)) if SERIES[i] in "AEIOU" and isnum(SERIES[i - 1]))
add(REASONING, "Alphanumeric Series", "Easy",
    "How many vowels in the arrangement are immediately preceded by a number?",
    n5, [x for x in [0, 1, 2, 3, 4] if x != n5][:3],
    "E is preceded by 9 and U is preceded by 2; no other vowel appears, so the answer is " + str(n5) + ".",
    passage=SERIES_PASSAGE, set_title=ST)

# ── Puzzle 2: Floor + month (5) ─────────────────────────────────────────
PEOPLE = list("ABCDEFG")
MONTHS = ["January", "March", "April", "June", "August", "October", "December"]
D31 = {"January", "March", "August", "October", "December"}


def who(a, m):
    return _inv(a)[m]


FLOOR_CLUES = [
    ("A lives on an even-numbered floor and was born in a month having 31 days.",
     lambda p, a: p["A"] % 2 == 0 and a["A"] in D31),
    ("Only two persons live between A and the one born in March, who lives above A.",
     lambda p, a: p[who(a, "March")] - p["A"] == 3),
    ("E lives immediately above the person born in October.",
     lambda p, a: p["E"] == p[who(a, "October")] + 1),
    ("The person born in June lives immediately below A.",
     lambda p, a: p[who(a, "June")] == p["A"] - 1),
    ("Only one person lives between C and the person born in June.",
     lambda p, a: abs(p["C"] - p[who(a, "June")]) == 2),
    ("D was born in April and lives below F.", lambda p, a: a["D"] == "April" and p["D"] < p["F"]),
    ("G lives on an odd-numbered floor, above A but below the person born in October.",
     lambda p, a: p["G"] % 2 == 1 and p["A"] < p["G"] < p[who(a, "October")]),
    ("F lives on an odd-numbered floor.", lambda p, a: p["F"] % 2 == 1),
    ("The person born in December lives on an even-numbered floor.",
     lambda p, a: p[who(a, "December")] % 2 == 0),
    ("G was not born in August.", lambda p, a: a["G"] != "August"),
]
_sols = solve_linear(PEOPLE, MONTHS, [c for _, c in FLOOR_CLUES])
assert len(_sols) == 1, f"floor puzzle has {len(_sols)} solutions"
fpos, fmon = _sols[0]
on_floor = {v: k for k, v in fpos.items()}
FLOOR_PASSAGE = ("Seven persons A, B, C, D, E, F and G live on seven different floors of a building. "
                 "The lowermost floor is numbered 1 and the topmost floor is numbered 7. Each of them was born in a "
                 "different month: January, March, April, June, August, October and December (not necessarily in the same order).\n"
                 + "\n".join(f"• {t}" for t, _ in FLOOR_CLUES))
FT = "Floor & Month Puzzle"
FLOORS = "Floors (1→7): " + ", ".join(f"{on_floor[i]} ({fmon[on_floor[i]]})" for i in range(1, 8)) + "."
add(REASONING, "Puzzle – Floor & Month", "Easy", "Who lives on the topmost floor?",
    on_floor[7], [x for x in ["B", "G", "A", "C"] if x != on_floor[7]][:3], FLOORS,
    passage=FLOOR_PASSAGE, set_title=FT)
add(REASONING, "Puzzle – Floor & Month", "Medium", "Who was born in January?",
    who(fmon, "January"), [x for x in ["C", "A", "B", "E"] if x != who(fmon, "January")][:3], FLOORS,
    passage=FLOOR_PASSAGE, set_title=FT)
nb = abs(fpos["D"] - fpos[who(fmon, "October")]) - 1
add(REASONING, "Puzzle – Floor & Month", "Medium",
    "How many persons live between D and the person born in October?",
    nb, [x for x in [1, 2, 4, 5] if x != nb][:3], FLOORS, passage=FLOOR_PASSAGE, set_title=FT)
above_june = on_floor[fpos[who(fmon, "June")] + 1]
add(REASONING, "Puzzle – Floor & Month", "Medium",
    "Who lives immediately above the person born in June?",
    above_june, [x for x in ["D", "G", "C", "B"] if x != above_june][:3], FLOORS,
    passage=FLOOR_PASSAGE, set_title=FT)
right_combo = f"C – Floor {fpos['C']} – {fmon['C']}"
add(REASONING, "Puzzle – Floor & Month", "Hard",
    "Which of the following combinations (Person – Floor – Month) is correct?",
    right_combo, ["B – Floor 5 – October", "F – Floor 3 – April", "G – Floor 6 – January"], FLOORS,
    passage=FLOOR_PASSAGE, set_title=FT)
assert not (fpos["B"] == 5) and fmon["F"] != "April" and fpos["G"] != 6

# ── Coding–decoding (3) ─────────────────────────────────────────────────
CODE_SENT = [
    ("save money in bank", "zo ka ne pi"),
    ("bank gives money daily", "mi zo ru ka"),
    ("daily save more time", "te bo ne mi"),
    ("time in money matters", "xa pi te zo"),
]
cmap = coding_unique([(w.split(), c.split()) for w, c in CODE_SENT])
rmap = {v: k for k, v in cmap.items()}
CODE_PASSAGE = ("In a certain code language:\n" +
                "\n".join(f"'{w}' is written as '{c}'" for w, c in CODE_SENT) +
                "\n(The codes of the words are not necessarily in the same order as the words.)")
CT = "Coding–Decoding"
add(REASONING, "Coding–Decoding", "Easy", "What is the code for 'bank'?",
    cmap["bank"], [x for x in ["zo", "pi", "mi", "ne"] if x != cmap["bank"]][:3],
    "'bank' and 'money' are common to the first two sentences (codes ka, zo). 'money' and 'in' are common to sentences 1 and 4 (codes zo, pi), so money = zo, in = pi and therefore bank = ka.",
    passage=CODE_PASSAGE, set_title=CT)
mt = " ".join(cmap[w] for w in ["more", "time", "daily"])
add(REASONING, "Coding–Decoding", "Medium", "Which of the following could be the code for 'more time daily'?",
    mt, [f"{cmap['more']} {cmap['time']} {cmap['save']}", f"{cmap['time']} {cmap['money']} {cmap['daily']}",
         f"{cmap['more']} {cmap['matters']} {cmap['daily']}"],
    f"daily = mi (common to sentences 2 and 3), time = te (common to 3 and 4), save = ne (common to 1 and 3), so more = bo. Hence 'more time daily' = {mt} (in any order).",
    passage=CODE_PASSAGE, set_title=CT)
add(REASONING, "Coding–Decoding", "Medium", "Which word is coded as 'xa'?",
    rmap["xa"], ["time", "in", "gives"],
    "In sentence 4, time = te, in = pi, money = zo, so the remaining code xa stands for 'matters'.",
    passage=CODE_PASSAGE, set_title=CT)

# ── Puzzle 3: Circular arrangement (5) ──────────────────────────────────
CIRC = ["J", "K", "L", "M", "N", "O", "W", "X"]
N8 = 8
LEFT = lambda s, x, k: (s[x] + k) % N8
RIGHT = lambda s, x, k: (s[x] - k) % N8
CIRC_CLUES = [
    ("K sits second to the left of J.", lambda s: s["K"] == LEFT(s, "J", 2)),
    ("Only three persons sit between K and L.", lambda s: (s["L"] - s["K"]) % N8 == 4),
    ("O sits to the immediate right of J.", lambda s: s["O"] == RIGHT(s, "J", 1)),
    ("M sits third to the right of O.", lambda s: s["M"] == RIGHT(s, "O", 3)),
    ("W sits to the immediate left of M.", lambda s: s["W"] == LEFT(s, "M", 1)),
    ("N sits to the immediate right of K.", lambda s: s["N"] == RIGHT(s, "K", 1)),
]
_sols = solve_circle(CIRC, [c for _, c in CIRC_CLUES])
assert len(_sols) == 1, f"circle puzzle has {len(_sols)} solutions"
seat = _sols[0]
at_seat = {v: k for k, v in seat.items()}
CIRC_PASSAGE = ("Eight persons J, K, L, M, N, O, W and X are sitting around a circular table, equidistant from "
                "each other, and all of them are facing the centre.\n"
                + "\n".join(f"• {t}" for t, _ in CIRC_CLUES))
CRT = "Circular Seating"
ORDER = "Clockwise order starting from J: " + ", ".join(at_seat[i] for i in range(8)) + " (facing the centre, left = clockwise)."
r2x = at_seat[RIGHT(seat, "X", 2)]
add(REASONING, "Puzzle – Circular Seating", "Medium", "Who sits second to the right of X?",
    r2x, [x for x in ["M", "J", "W", "K"] if x != r2x][:3], ORDER, passage=CIRC_PASSAGE, set_title=CRT)
opp = at_seat[(seat["J"] + 4) % 8]
add(REASONING, "Puzzle – Circular Seating", "Easy", "Who sits exactly opposite J?",
    opp, [x for x in ["X", "W", "L", "N"] if x != opp][:3], ORDER, passage=CIRC_PASSAGE, set_title=CRT)
cnt = (seat["K"] - seat["O"]) % 8 - 1
add(REASONING, "Puzzle – Circular Seating", "Medium",
    "How many persons sit between O and K when counted to the left of O?",
    cnt, [x for x in [1, 3, 4, 5] if x != cnt][:3],
    ORDER + f" Moving left (clockwise) from O we pass J and N before reaching K, so {cnt}.",
    passage=CIRC_PASSAGE, set_title=CRT)
assert seat["W"] == RIGHT(seat, "L", 1)
add(REASONING, "Puzzle – Circular Seating", "Medium", "What is the position of W with respect to L?",
    "Immediate right", ["Immediate left", "Second to the left", "Third to the right"],
    ORDER, passage=CIRC_PASSAGE, set_title=CRT)
nbrs = sorted([at_seat[(seat["X"] + 1) % 8], at_seat[(seat["X"] - 1) % 8]])
add(REASONING, "Puzzle – Circular Seating", "Easy", "Who are the immediate neighbours of X?",
    f"{nbrs[0]} and {nbrs[1]}", ["N and M", "K and W", "M and W"], ORDER,
    passage=CIRC_PASSAGE, set_title=CRT)

# ── Direction & distance (3) ────────────────────────────────────────────
DIR_PASSAGE = ("Point A is 10 m north of point B. Point C is 6 m east of point B. Point D is 4 m south of "
               "point C. Point E is 8 m west of point D. Point F is 14 m north of point E.")
pts = {"B": (0, 0)}
pts["A"] = (0, 10); pts["C"] = (6, 0); pts["D"] = (6, -4); pts["E"] = (-2, -4); pts["F"] = (-2, 10)
DT = "Direction & Distance"


def direction(frm, to):
    dx, dy = pts[to][0] - pts[frm][0], pts[to][1] - pts[frm][1]
    ns = "North" if dy > 0 else "South" if dy < 0 else ""
    ew = "East" if dx > 0 else "West" if dx < 0 else ""
    return (ns + "-" + ew) if ns and ew else (ns or ew)


dFA = math.dist(pts["F"], pts["A"])
add(REASONING, "Direction & Distance", "Medium", "What is the distance and direction of point F with respect to point A?",
    f"{fmt(dFA)} m {direction('A', 'F')}", ["2 m East", "4 m West", "6 m North"],
    "Take B as (0, 0): A (0, 10), C (6, 0), D (6, −4), E (−2, −4), F (−2, 10). F is level with A and 2 m to its left, so 2 m West.",
    passage=DIR_PASSAGE, set_title=DT)
add(REASONING, "Direction & Distance", "Easy", "In which direction is point D with respect to point A?",
    direction("A", "D"), ["South-West", "North-East", "South"],
    "D (6, −4) is to the right of and below A (0, 10), so D is South-East of A.",
    passage=DIR_PASSAGE, set_title=DT)
dEC = math.dist(pts["E"], pts["C"])
assert abs(dEC - 4 * math.sqrt(5)) < 1e-9
add(REASONING, "Direction & Distance", "Hard", "What is the shortest distance between point E and point C?",
    "4√5 m", ["8 m", "4√3 m", "12 m"],
    "E (−2, −4) and C (6, 0): horizontal gap 8 m, vertical gap 4 m, so distance = √(64 + 16) = √80 = 4√5 m.",
    passage=DIR_PASSAGE, set_title=DT)

# ── Puzzle 4: Comparison (3) ────────────────────────────────────────────
WP = ["Ravi", "Sona", "Tara", "Uday", "Vikas", "Yash"]
CMP_CLUES = [
    ("Ravi is lighter than Tara but heavier than Yash.",
     lambda r: r["Tara"] < r["Ravi"] < r["Yash"]),
    ("Sona is heavier than only two persons.", lambda r: r["Sona"] == 4),
    ("Uday is lighter than Sona but heavier than Vikas.",
     lambda r: r["Sona"] < r["Uday"] < r["Vikas"]),
    ("Yash is heavier than Sona.", lambda r: r["Yash"] < r["Sona"]),
]
_sols = solve_order(WP, [c for _, c in CMP_CLUES])
assert len(_sols) == 1, f"comparison puzzle has {len(_sols)} solutions"
rank = _sols[0]
by_rank = {v: k for k, v in rank.items()}
CMP_PASSAGE = ("Six persons Ravi, Sona, Tara, Uday, Vikas and Yash have different weights.\n"
               + "\n".join(f"• {t}" for t, _ in CMP_CLUES)
               + "\n• The second heaviest person weighs 68 kg and the second lightest person weighs 52 kg.")
WT = "Comparison Puzzle"
RANKS = "Heaviest → lightest: " + " > ".join(by_rank[i] for i in range(1, 7)) + "."
add(REASONING, "Puzzle – Comparison", "Easy", "Who is the heaviest among the six persons?",
    by_rank[1], [x for x in ["Ravi", "Yash", "Sona"] if x != by_rank[1]][:3], RANKS,
    passage=CMP_PASSAGE, set_title=WT)
assert by_rank[2] == "Ravi" and by_rank[5] == "Uday" and rank["Yash"] == 3
add(REASONING, "Puzzle – Comparison", "Hard", "Which of the following can be the weight of Yash?",
    "64 kg", ["70 kg", "50 kg", "48 kg"],
    RANKS + " Yash is lighter than Ravi (68 kg) and heavier than Sona, who is heavier than Uday (52 kg). So Yash weighs between 52 kg and 68 kg; only 64 kg fits.",
    passage=CMP_PASSAGE, set_title=WT)
lighter = 6 - rank["Yash"]
add(REASONING, "Puzzle – Comparison", "Easy", "How many persons are lighter than Yash?",
    lighter, [x for x in [1, 2, 4, 5] if x != lighter][:3], RANKS, passage=CMP_PASSAGE, set_title=WT)

# ── Blood relation (2) ──────────────────────────────────────────────────
add(REASONING, "Blood Relation", "Easy",
    "Pointing to a photograph of a woman, Rohan said, \"She is the daughter of the only son of my grandfather.\" "
    "How is the woman related to Rohan?",
    "Sister", ["Cousin", "Mother", "Aunt"],
    "The only son of Rohan's grandfather is Rohan's father. The father's daughter is Rohan's sister.")
add(REASONING, "Blood Relation", "Medium",
    "A is the brother of B. B is the daughter of C. C is the wife of D. E is the father of D. How is A related to E?",
    "Grandson", ["Son", "Nephew", "Son-in-law"],
    "A and B are children of C and D. E is D's father, so A (male) is E's grandson.")

# ── Number based (1) ────────────────────────────────────────────────────
NUM = "685243714"  # no digit 9, so "+1" never produces two digits
assert "9" not in NUM
new = "".join(str(int(d) + 1) if int(d) % 2 else str(int(d) - 1) for d in NUM)
rep = sum(1 for d in set(new) if new.count(d) > 1)
add(REASONING, "Number Based", "Medium",
    f"In the number {NUM}, 1 is added to each odd digit and 1 is subtracted from each even digit. "
    "How many digits appear more than once in the new number?",
    rep, [x for x in [1, 2, 4, 0] if x != rep][:3],
    f"New number = {new}. Digits repeating: " + ", ".join(sorted(d for d in set(new) if new.count(d) > 1)) + f", so {rep}.")

# ════════════════════════════════════════════════════════════════════════
#  NUMERICAL ABILITY (40)
# ════════════════════════════════════════════════════════════════════════
SIMP_DIR = "What value should come in place of the question mark (?) in the following question?"
APPROX_DIR = ("What approximate value should come in place of the question mark (?) in the following question? "
              "(You are not expected to calculate the exact value.)")

# ── Simplification, exact (8) ───────────────────────────────────────────
v = 0.35 * 840 + 18 ** 2 - 0.25 * 456
add(QUANT, "Simplification", "Easy", f"{SIMP_DIR}\n\n35% of 840 + 18² − 25% of 456 = ?",
    v, [v - 10, v + 16, v + 26], "294 + 324 − 114 = 504.")
v = (math.isqrt(1296) + round(2744 ** (1 / 3))) * 3 - 48
add(QUANT, "Simplification", "Easy", f"{SIMP_DIR}\n\n(√1296 + ∛2744) × 3 − 48 = ?",
    v, [96, 108, 114], "√1296 = 36, ∛2744 = 14; (36 + 14) × 3 − 48 = 150 − 48 = 102.")
v = 3 / 5 * 2 / 7 * 1470 + 112
add(QUANT, "Simplification", "Easy", f"{SIMP_DIR}\n\n3/5 of 2/7 of 1470 + 112 = ?",
    v, [352, 378, 396], "2/7 of 1470 = 420; 3/5 of 420 = 252; 252 + 112 = 364.")
v = math.isqrt(1584 // 22 * 15 - 999)
assert v * v == 1584 // 22 * 15 - 999
add(QUANT, "Simplification", "Medium", f"{SIMP_DIR}\n\n1584 ÷ 22 × 15 − (?)² = 999",
    v, [7, 11, 13], "1584 ÷ 22 = 72; 72 × 15 = 1080; (?)² = 1080 − 999 = 81, so ? = 9.")
v = 17.5 * 12 + 46.8 / 0.4
add(QUANT, "Simplification", "Medium", f"{SIMP_DIR}\n\n17.5 × 12 + 46.8 ÷ 0.4 = ?",
    v, [317, 331.5, 342], "210 + 117 = 327.")
v = (455 - 65) / 650 * 100
add(QUANT, "Simplification", "Easy", f"{SIMP_DIR}\n\n?% of 650 = 455 − 65",
    v, [55, 65, 70], "390 ÷ 650 × 100 = 60.")
add(QUANT, "Simplification", "Medium", f"{SIMP_DIR}\n\n2¼ + 3⅚ − 1 7/12 = ?",
    "4½", ["4¼", "4⅔", "5 1/12"], "9/4 + 23/6 − 19/12 = 27/12 + 46/12 − 19/12 = 54/12 = 4½.")
assert abs(9 / 4 + 23 / 6 - 19 / 12 - 4.5) < 1e-9
v = (0.25 * 1920 + 32 ** 2 - 56) / 16
add(QUANT, "Simplification", "Hard", f"{SIMP_DIR}\n\n? × 16 = 25% of 1920 + 32² − 56",
    v, [88.5, 92, 94.5], "480 + 1024 − 56 = 1448; 1448 ÷ 16 = 90.5.")

# ── Approximation (7) ───────────────────────────────────────────────────
APPROX = [
    ("24.97% of 1599.8 + 14.02 × 11.96 = ?", 0.2497 * 1599.8 + 14.02 * 11.96, 568, [520, 610, 640],
     "≈ 25% of 1600 + 14 × 12 = 400 + 168 = 568.", "Easy"),
    ("√624 × 5.02 + 199.9 ÷ 4.98 = ?", math.sqrt(624) * 5.02 + 199.9 / 4.98, 165, [145, 185, 205],
     "≈ 25 × 5 + 200 ÷ 5 = 125 + 40 = 165.", "Medium"),
    ("1249.89 ÷ 25.03 + 17.98² = ?", 1249.89 / 25.03 + 17.98 ** 2, 374, [344, 404, 424],
     "≈ 1250 ÷ 25 + 18² = 50 + 324 = 374.", "Medium"),
    ("44.98% of 819.9 − 12.03 × 15.97 = ?", 0.4498 * 819.9 - 12.03 * 15.97, 177, [157, 197, 217],
     "≈ 45% of 820 − 12 × 16 = 369 − 192 = 177.", "Medium"),
    ("∛3374 × 8.97 − 54.99 = ?", 3374 ** (1 / 3) * 8.97 - 54.99, 80, [60, 100, 120],
     "∛3374 ≈ 15; 15 × 9 − 55 = 135 − 55 = 80.", "Hard"),
    ("(7.99² + 5.98²) × 2.01 = ?", (7.99 ** 2 + 5.98 ** 2) * 2.01, 200, [180, 220, 240],
     "≈ (64 + 36) × 2 = 200.", "Easy"),
    ("659.97 ÷ 11.98 × 4.02 + 79.95 = ?", 659.97 / 11.98 * 4.02 + 79.95, 300, [280, 320, 340],
     "≈ 660 ÷ 12 × 4 + 80 = 55 × 4 + 80 = 300.", "Medium"),
]
for expr, exact, ans, dist, why, diff in APPROX:
    # the intended answer must be the closest option to the exact value
    assert min([ans] + dist, key=lambda o: abs(o - exact)) == ans, (expr, exact)
    add(QUANT, "Approximation", diff, f"{APPROX_DIR}\n\n{expr}", ans, dist, why)

# ── Number series (5) ───────────────────────────────────────────────────
WRONG_DIR = "Find the wrong number in the following number series."
MISS_DIR = "What value should come in place of the question mark (?) in the following number series?"


def check_wrong(series, gen, wrong):
    exp = gen(len(series))
    diffs = [i for i, (a, b) in enumerate(zip(series, exp)) if a != b]
    assert len(diffs) == 1 and series[diffs[0]] == wrong, (series, exp)
    return exp


s1 = [4, 6, 12, 30, 92, 315, 1260]
exp = check_wrong(s1, lambda n: [4 * math.prod([1 + 0.5 * k for k in range(1, i + 1)]) for i in range(n)], 92)
add(QUANT, "Number Series (Wrong)", "Medium", f"{WRONG_DIR}\n\n" + ", ".join(map(str, s1)),
    92, [12, 30, 315], "Pattern ×1.5, ×2, ×2.5, ×3, ×3.5, ×4: 4, 6, 12, 30, 90, 315, 1260. So 92 should be 90.")
s2 = [7, 15, 31, 63, 127, 257, 511]
check_wrong(s2, lambda n: [2 ** (i + 3) - 1 for i in range(n)], 257)
add(QUANT, "Number Series (Wrong)", "Easy", f"{WRONG_DIR}\n\n" + ", ".join(map(str, s2)),
    257, [63, 127, 511], "Pattern ×2 + 1: 7, 15, 31, 63, 127, 255, 511. So 257 should be 255.")
s3 = [11, 14, 20, 29, 41, 58, 74]
check_wrong(s3, lambda n: [11 + 3 * i * (i + 1) // 2 for i in range(n)], 58)
add(QUANT, "Number Series (Wrong)", "Medium", f"{WRONG_DIR}\n\n" + ", ".join(map(str, s3)),
    58, [20, 41, 74], "Differences are 3, 6, 9, 12, 15, 18: 11, 14, 20, 29, 41, 56, 74. So 58 should be 56.")
s4 = [n ** 3 + 1 for n in range(1, 6)]
add(QUANT, "Number Series (Missing)", "Medium", f"{MISS_DIR}\n\n" + ", ".join(map(str, s4)) + ", ?",
    6 ** 3 + 1, [215, 219, 343], "Terms are n³ + 1: 2, 9, 28, 65, 126, 217.")
s5 = [120]
for k in range(1, 5):
    s5.append(s5[-1] - k * k)
add(QUANT, "Number Series (Missing)", "Easy", f"{MISS_DIR}\n\n" + ", ".join(map(str, s5)) + ", ?",
    s5[-1] - 25, [64, 66, 70], "Subtract 1², 2², 3², 4², 5²: 120, 119, 115, 106, 90, 65.")

# ── DI set 1: table (5) ─────────────────────────────────────────────────
DI1 = {"P": [240, 310, 280, 350], "Q": [180, 220, 260, 300], "R": [300, 270, 330, 360],
       "S": [210, 250, 230, 290], "T": [260, 240, 300, 320]}
DI1_TABLE = {"caption": "Number of Kisan Credit Card (KCC) loans sanctioned by five branches of a Regional Rural Bank",
             "headers": ["Branch", "Quarter 1", "Quarter 2", "Quarter 3", "Quarter 4"],
             "rows": [[b] + [str(x) for x in v] for b, v in DI1.items()]}
DI1_PASSAGE = ("Study the following table carefully and answer the question. The table shows the number of "
               "Kisan Credit Card (KCC) loans sanctioned by five branches (P, Q, R, S and T) of a Regional Rural Bank in four quarters of a year.")
D1T = "Data Interpretation – Table (KCC loans)"
tR = sum(DI1["R"])
add(QUANT, "Data Interpretation – Table", "Easy",
    "What is the total number of KCC loans sanctioned by branch R in all four quarters together?",
    tR, [1220, 1240, 1280], "300 + 270 + 330 + 360 = 1260.", passage=DI1_PASSAGE, table=DI1_TABLE, set_title=D1T)
avg3 = sum(v[2] for v in DI1.values()) / 5
add(QUANT, "Data Interpretation – Table", "Easy",
    "What is the average number of KCC loans sanctioned by all five branches in Quarter 3?",
    avg3, [270, 276, 290], "(280 + 260 + 330 + 230 + 300) ÷ 5 = 1400 ÷ 5 = 280.",
    passage=DI1_PASSAGE, table=DI1_TABLE, set_title=D1T)
inc = (DI1["Q"][3] - DI1["Q"][0]) / DI1["Q"][0] * 100
add(QUANT, "Data Interpretation – Table", "Medium",
    "By what percentage did the number of KCC loans sanctioned by branch Q increase from Quarter 1 to Quarter 4?",
    "66⅔%", ["60%", "62½%", "75%"], f"(300 − 180) ÷ 180 × 100 = {inc:.2f}% = 66⅔%.",
    passage=DI1_PASSAGE, table=DI1_TABLE, set_title=D1T)
assert abs(inc - 200 / 3) < 1e-9
g = math.gcd(DI1["P"][1], DI1["T"][3])
add(QUANT, "Data Interpretation – Table", "Medium",
    "What is the ratio of KCC loans sanctioned by branch P in Quarter 2 to those sanctioned by branch T in Quarter 4?",
    f"{DI1['P'][1] // g} : {DI1['T'][3] // g}", ["29 : 32", "31 : 30", "8 : 9"], "310 : 320 = 31 : 32.",
    passage=DI1_PASSAGE, table=DI1_TABLE, set_title=D1T)
pct = sum(DI1["S"]) / tR * 100
add(QUANT, "Data Interpretation – Table", "Hard",
    "The total number of KCC loans sanctioned by branch S in the year is approximately what percent of the total sanctioned by branch R?",
    f"{pct:.2f}%", ["72.50%", "75.25%", "80.50%"], f"S total = 980, R total = 1260; 980 ÷ 1260 × 100 ≈ {pct:.2f}%.",
    passage=DI1_PASSAGE, table=DI1_TABLE, set_title=D1T)

# ── DI set 2: bar-graph data (5) ────────────────────────────────────────
YEARS = [2020, 2021, 2022, 2023, 2024]
DEP = [450, 520, 480, 600, 650]
LOAN = [320, 360, 410, 450, 520]
DI2_TABLE = {"caption": "Deposits mobilised and loans disbursed by a Regional Rural Bank (Rs. crore)",
             "headers": ["Year", "Deposits (Rs. crore)", "Loans disbursed (Rs. crore)"],
             "rows": [[str(y), str(d), str(l)] for y, d, l in zip(YEARS, DEP, LOAN)]}
DI2_PASSAGE = ("The following data (read from a bar graph) shows the deposits mobilised and loans disbursed "
               "by a Regional Rural Bank from 2020 to 2024, in Rs. crore. Study it carefully and answer the question.")
D2T = "Data Interpretation – Bar Graph (Deposits & Loans)"
ratios = {y: l / d for y, d, l in zip(YEARS, DEP, LOAN)}
best = max(ratios, key=ratios.get)
add(QUANT, "Data Interpretation – Bar Graph", "Hard",
    "In which year was the ratio of loans disbursed to deposits mobilised the highest?",
    str(best), [str(y) for y in [2024, 2023, 2020]],
    "Loan/deposit ratios: " + ", ".join(f"{y}: {r:.3f}" for y, r in ratios.items()) + f". Highest in {best}.",
    passage=DI2_PASSAGE, table=DI2_TABLE, set_title=D2T)
inc2 = (DEP[4] - DEP[2]) / DEP[2] * 100
add(QUANT, "Data Interpretation – Bar Graph", "Medium",
    "What is the approximate percentage increase in deposits from 2022 to 2024?",
    f"{inc2:.2f}%", ["30.75%", "32.50%", "38.20%"], f"(650 − 480) ÷ 480 × 100 = {inc2:.2f}%.",
    passage=DI2_PASSAGE, table=DI2_TABLE, set_title=D2T)
avgL = sum(LOAN) / 5
add(QUANT, "Data Interpretation – Bar Graph", "Easy",
    "What is the average amount of loans disbursed per year over the five years (in Rs. crore)?",
    avgL, [398, 405, 420], "(320 + 360 + 410 + 450 + 520) ÷ 5 = 2060 ÷ 5 = 412.",
    passage=DI2_PASSAGE, table=DI2_TABLE, set_title=D2T)
diff_tot = sum(DEP) - sum(LOAN)
add(QUANT, "Data Interpretation – Bar Graph", "Medium",
    "What is the difference between the total deposits and the total loans disbursed over all five years (in Rs. crore)?",
    diff_tot, [600, 620, 680], "Total deposits = 2700, total loans = 2060; difference = 640.",
    passage=DI2_PASSAGE, table=DI2_TABLE, set_title=D2T)
l25 = LOAN[4] * 1.15
add(QUANT, "Data Interpretation – Bar Graph", "Easy",
    "If loans disbursed in 2025 are 15% more than in 2024, what will the loans disbursed in 2025 be (in Rs. crore)?",
    l25, [580, 590, 608], "520 × 1.15 = 598.", passage=DI2_PASSAGE, table=DI2_TABLE, set_title=D2T)

# ── Arithmetic (10) ─────────────────────────────────────────────────────
sp = 750 * 1.4 * 0.8
add(QUANT, "Arithmetic – Profit, Loss & Discount", "Medium",
    "A shopkeeper marks an article 40% above its cost price and then allows a discount of 20%. "
    "If the cost price is Rs. 750, what is his profit percentage?",
    f"{fmt((sp - 750) / 750 * 100)}%", ["10%", "15%", "20%"], "MP = 750 × 1.4 = 1050; SP = 1050 × 0.8 = 840; profit = 90 on 750 = 12%.")
t = (240 + 310) / (240 / 12 + 18 * 5 / 18)
add(QUANT, "Arithmetic – Speed, Time & Distance", "Medium",
    "A 240 m long train crosses a pole in 12 seconds. If its speed is increased by 18 km/h, how long will it take to cross a 310 m long platform?",
    f"{fmt(t)} seconds", ["20 seconds", "24 seconds", "27.5 seconds"],
    "Speed = 240 ÷ 12 = 20 m/s; 18 km/h = 5 m/s, so new speed = 25 m/s. Time = (240 + 310) ÷ 25 = 22 s.")
x = 6  # 4(5x+6) = 3(7x+6) -> x = 6
assert 4 * (5 * x + 6) == 3 * (7 * x + 6)
add(QUANT, "Arithmetic – Ages", "Medium",
    "The ratio of the present ages of A and B is 5 : 7. After 6 years, the ratio of their ages will be 3 : 4. What is B's present age?",
    f"{7 * x} years", ["35 years", "49 years", "28 years"],
    "(5x + 6) : (7x + 6) = 3 : 4 ⇒ 20x + 24 = 21x + 18 ⇒ x = 6. B = 7 × 6 = 42 years.")
P = 64 / 0.1 ** 2
add(QUANT, "Arithmetic – Simple & Compound Interest", "Medium",
    "The difference between the compound interest and the simple interest on a sum for 2 years at 10% per annum is Rs. 64. Find the sum.",
    f"Rs. {round(P):,}", ["Rs. 6,000", "Rs. 6,800", "Rs. 7,200"],
    "For 2 years, CI − SI = P × (r/100)² ⇒ 64 = P × 0.01 ⇒ P = Rs. 6,400.")
days = 4 + (1 - 4 * (1 / 12 + 1 / 18)) * 18
add(QUANT, "Arithmetic – Time & Work", "Medium",
    "A can complete a piece of work in 12 days and B can complete it in 18 days. They work together for 4 days, "
    "after which A leaves. In how many days in total will the work be completed?",
    f"{fmt(days)} days", ["10 days", "11 days", "13 days"],
    "Together in 4 days: 4 × (1/12 + 1/18) = 5/9. Remaining 4/9 by B = 4/9 × 18 = 8 days. Total = 4 + 8 = 12 days.")
add(QUANT, "Arithmetic – Percentage", "Easy",
    "A's salary is 25% more than B's salary. By what percentage is B's salary less than A's salary?",
    "20%", ["25%", "15%", "22.5%"], "If B = 100, A = 125. B is less by 25/125 × 100 = 20%.")
stream = (48 / 4 - 48 / 6) / 2
add(QUANT, "Arithmetic – Boats & Streams", "Easy",
    "A boat covers 48 km downstream in 4 hours and the same distance upstream in 6 hours. What is the speed of the stream?",
    f"{fmt(stream)} km/h", ["3 km/h", "4 km/h", "1.5 km/h"],
    "Downstream speed = 12 km/h, upstream = 8 km/h; stream = (12 − 8) ÷ 2 = 2 km/h.")
milk, water = 35, 25
add_w = milk * 8 / 7 - water
add(QUANT, "Arithmetic – Mixture & Alligation", "Hard",
    "A 60-litre mixture contains milk and water in the ratio 7 : 5. How many litres of water must be added to make the ratio 7 : 8?",
    f"{fmt(add_w)} litres", ["12 litres", "18 litres", "20 litres"],
    "Milk = 35 L, water = 25 L. For 7 : 8 water must be 35 × 8/7 = 40 L, so add 40 − 25 = 15 L.")
nums = [47 - 4, 47 - 2, 47, 47 + 2, 47 + 4]
add(QUANT, "Arithmetic – Average", "Medium",
    "The average of five consecutive odd numbers is 47. What is the product of the smallest and the largest of these numbers?",
    nums[0] * nums[-1], [2183, 2201, 2205],
    "The numbers are 43, 45, 47, 49, 51. Product = 43 × 51 = 2193.")
a_cap = 24000 * 4 + 36000 * 8
b_cap = 36000 * 12
B_share = 20400 * b_cap / (a_cap + b_cap)
add(QUANT, "Arithmetic – Partnership", "Hard",
    "A starts a business with Rs. 24,000 and B joins him at the same time with Rs. 36,000. After 4 months, A invests "
    "Rs. 12,000 more. At the end of the year the total profit is Rs. 20,400. What is B's share of the profit?",
    f"Rs. {fmt(B_share)}", ["Rs. 9,600", "Rs. 10,200", "Rs. 11,400"],
    "A = 24,000 × 4 + 36,000 × 8 = 3,84,000; B = 36,000 × 12 = 4,32,000. Ratio 8 : 9. B's share = 20,400 × 9/17 = Rs. 10,800.")

# ── Final integrity checks ──────────────────────────────────────────────
assert len(questions) == 80, len(questions)
assert sum(q["subject"] == REASONING for q in questions) == 40
assert sum(q["subject"] == QUANT for q in questions) == 40
for i, q in enumerate(questions, 1):
    q["id"] = f"rrb-oa-s1-q{i}"
    assert len(q["options"]) == 4 and len(set(q["options"])) == 4, q
    assert 0 <= q["answer"] < 4
