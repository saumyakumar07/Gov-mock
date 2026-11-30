"""
Generator for IBPS RRB Clerk (Office Assistant) prelims practice sets 2-6.

Each set is built from a seed and a plan (which puzzle types appear). Every
question is computed, never typed in by hand, and checked:
  * puzzles: brute-forced to exactly ONE arrangement (puzzles.py),
  * syllogisms / inequalities: exhaustive model checking (solvers.py),
  * coding-decoding: asked words must have one code in every consistent mapping,
  * numeric answers: computed exactly (fractions) and asserted unique among options.

Topic mix per set (from research/RRB_Clerk_Exam_Research.md, 2023-2025 trend):
  Reasoning 40 = puzzles 18 (5 + 5 + 5 + comparison 3), inequality 4, syllogism 4,
    alphanumeric series 5, coding-decoding 3, direction 3, blood relation 2, number based 1
  Numerical 40 = simplification 8, approximation 7, number series 5 (3 wrong + 2 missing),
    DI 10 (table 5 + bar-graph 5), arithmetic 10
"""

import math
import random
from fractions import Fraction as F
from itertools import combinations, permutations

from puzzles import Engine, select_clues, solve_unique
from solvers import inequality, syllogism

REASONING = "Reasoning Ability"
QUANT = "Numerical Ability"
ORD = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July"]


def cap(s):
    return s[0].upper() + s[1:]


def fmt(x):
    if isinstance(x, str):
        return x
    if isinstance(x, F):
        if x.denominator == 1:
            x = x.numerator
        else:
            x = float(x)
    if abs(x - round(x)) < 1e-9:
        v = int(round(x))
        return f"{v:,}" if abs(v) >= 10000 else str(v)
    return f"{x:.2f}".rstrip("0").rstrip(".")


def mixed(fr):
    fr = F(fr)
    if fr.denominator == 1:
        return str(fr.numerator)
    w, r = divmod(fr.numerator, fr.denominator)
    return f"{w} {r}/{fr.denominator}" if w else f"{r}/{fr.denominator}"


def surd(n):
    """√n in simplest form."""
    out, inner = 1, n
    k = 2
    while k * k <= inner:
        while inner % (k * k) == 0:
            inner //= k * k
            out *= k
        k += 1
    if inner == 1:
        return str(out)
    return f"{out}√{inner}" if out > 1 else f"√{inner}"


class SetBuilder:
    def __init__(self, set_no, seed):
        self.set_no = set_no
        self.rng = random.Random(seed)
        self.questions = []
        self._slots = []

    # ── option helpers ──────────────────────────────────────────────────
    def _slot(self):
        if not self._slots:
            self._slots = [0, 1, 2, 3] * 3
            self.rng.shuffle(self._slots)
        return self._slots.pop()

    def add(self, subject, topic, difficulty, text, correct, distractors, explanation,
            passage=None, table=None, set_title=None):
        correct = fmt(correct)
        distractors = [fmt(d) for d in distractors]
        assert len(distractors) == 3, (text, distractors)
        assert correct not in distractors and len(set(distractors)) == 3, (text, correct, distractors)
        others = distractors[:]
        self.rng.shuffle(others)
        slot = self._slot()
        options = others[:slot] + [correct] + others[slot:]
        q = dict(subject=subject, topic=topic, difficulty=difficulty, text=text,
                 options=options, answer=options.index(correct), explanation=explanation)
        if passage:
            q["passage"] = passage
        if set_title:
            q["set_title"] = set_title
        if table:
            q["table"] = table
        self.questions.append(q)

    def add_fixed(self, subject, topic, difficulty, text, options, answer_text, explanation):
        assert options.count(answer_text) == 1
        self.questions.append(dict(subject=subject, topic=topic, difficulty=difficulty, text=text,
                                   options=options, answer=options.index(answer_text),
                                   explanation=explanation))

    def pick(self, pool, correct, k=3):
        pool = [p for p in dict.fromkeys(pool) if p != correct]
        assert len(pool) >= k, (pool, correct)
        return self.rng.sample(pool, k)

    def pick_pref(self, pref, fallback, correct, k=3):
        """Prefer near-miss distractors, topping up from fallback when they repeat."""
        pref = [p for p in dict.fromkeys(pref) if p != correct]
        out = self.rng.sample(pref, min(k, len(pref)))
        rest = [p for p in dict.fromkeys(fallback) if p != correct and p not in out]
        out += self.rng.sample(rest, k - len(out))
        return out

    def near(self, ans, steps=None, unit=None):
        """Three distinct plausible numeric distractors around ans."""
        ans = F(ans)
        if unit is None:
            mag = abs(ans) if ans else F(10)
            if mag < 12:
                unit = F(1)
            elif mag < 60:
                unit = F(2)
            elif mag < 200:
                unit = F(5)
            elif mag < 600:
                unit = F(10)
            elif mag < 3000:
                unit = F(25)
            else:
                unit = F(100) if mag < 20000 else F(500)
            if ans.denominator != 1:
                unit = F(1) if mag > 5 else F(1, 4)
        steps = steps or [-3, -2, -1, 1, 2, 3]
        cands = [ans + s * unit for s in steps]
        cands = [c for c in cands if c > 0 and c != ans]
        self.rng.shuffle(cands)
        out = []
        for c in cands:
            if fmt(c) != fmt(ans) and fmt(c) not in [fmt(o) for o in out]:
                out.append(c)
            if len(out) == 3:
                break
        assert len(out) == 3, (ans, cands)
        return out

    # ════════════════════════════════════════════════════════════════════
    #  REASONING
    # ════════════════════════════════════════════════════════════════════
    CONC = ["Only conclusion I follows", "Only conclusion II follows",
            "Both conclusions I and II follow", "Neither conclusion I nor II follows"]
    SYM = {">": ">", "<": "<", ">=": "≥", "<=": "≤", "=": "="}
    FLIP = {">": "<", "<": ">", ">=": "<=", "<=": ">=", "=": "="}

    def inequalities(self, count=4):
        DIR = ("In the following question, the relationship between different elements is shown in the "
               "statement(s). The statement(s) are followed by two conclusions. Study the conclusions based "
               "on the given statement(s) and select the appropriate answer.")
        targets = [0, 1, 2, 3]
        self.rng.shuffle(targets)
        for qi in range(count):
            target = targets[qi]
            for _ in range(5000):
                n = self.rng.choice([5, 6, 6])
                letters = self.rng.sample("ABCDEFGHJKLMNPQRSTUVWXYZ", n)
                ops = [self.rng.choice([">", ">", ">=", "<", "<", "<=", "="]) for _ in range(n - 1)]
                if ops.count("=") > 1:
                    continue
                rel = [(letters[i], ops[i], letters[i + 1]) for i in range(n - 1)]

                def chain_txt(ls, os_):
                    s = ls[0]
                    for o, l in zip(os_, ls[1:]):
                        s += f" {self.SYM[o]} {l}"
                    return s

                split = self.rng.random() < 0.5 and n == 6
                if split:
                    k = self.rng.randint(2, 3)
                    first = chain_txt(letters[:k + 1], ops[:k])
                    rl, ro = letters[k:][::-1], [self.FLIP[o] for o in ops[k:]][::-1]
                    second = chain_txt(rl, ro)
                    stmt = f"Statements: {first}, {second}"
                else:
                    stmt = f"Statement: {chain_txt(letters, ops)}"

                def conc():
                    i, j = sorted(self.rng.sample(range(n), 2))
                    if j - i < 2:
                        return None
                    sub = ops[i:j]
                    up = all(o in (">", ">=", "=") for o in sub)
                    down = all(o in ("<", "<=", "=") for o in sub)
                    if up:
                        o = ">" if ">" in sub else (">=" if ">=" in sub else "=")
                    elif down:
                        o = "<" if "<" in sub else ("<=" if "<=" in sub else "=")
                    else:
                        o = self.rng.choice([">", "<", ">=", "<="])
                    # sometimes over-strengthen a true relation to make it fail
                    if (up or down) and o in (">=", "<=") and self.rng.random() < 0.5:
                        o = o[0]
                    a, b = letters[i], letters[j]
                    if self.rng.random() < 0.5:
                        a, b, o = b, a, self.FLIP[o]
                    return (a, o, b), (i, j)

                c1, c2 = conc(), conc()
                if not c1 or not c2 or c1[1] == c2[1]:
                    continue
                r1 = inequality(letters, rel, c1[0])
                r2 = inequality(letters, rel, c2[0])
                ans = {(True, False): 0, (False, True): 1, (True, True): 2, (False, False): 3}[(r1, r2)]
                if ans != target:
                    continue
                break
            else:
                raise RuntimeError("inequality generation failed")

            def why(c, ok):
                (a, o, b), (i, j) = c
                path = chain_txt(letters[i:j + 1], ops[i:j])
                verdict = "follows" if ok else "does not follow"
                return f"{path} → {a} {self.SYM[o]} {b} {verdict}"

            show = lambda c: f"{c[0][0]} {self.SYM[c[0][1]]} {c[0][2]}"
            expl = "Combine the chain: I. " + why(c1, r1) + "; II. " + why(c2, r2) + "."
            if not r1 or not r2:
                expl += " A conclusion follows only if every sign between the two letters points the same way and the sign is at least as strong as claimed."
            diff = "Easy" if n == 5 else "Medium"
            self.add_fixed(REASONING, "Inequality", diff,
                           f"{DIR}\n\n{stmt}\nConclusions:\nI. {show(c1)}\nII. {show(c2)}",
                           self.CONC, self.CONC[ans], expl)

    NOUNS = [("pen", "pens"), ("book", "books"), ("table", "tables"), ("chair", "chairs"),
             ("bag", "bags"), ("box", "boxes"), ("ring", "rings"), ("watch", "watches"),
             ("phone", "phones"), ("laptop", "laptops"), ("river", "rivers"), ("hill", "hills"),
             ("cloud", "clouds"), ("star", "stars"), ("leaf", "leaves"), ("tree", "trees"),
             ("coin", "coins"), ("note", "notes"), ("shirt", "shirts"), ("shoe", "shoes"),
             ("car", "cars"), ("bus", "buses"), ("door", "doors"), ("window", "windows"),
             ("rose", "roses"), ("lily", "lilies"), ("apple", "apples"), ("mango", "mangoes")]

    def _syl_text(self, kind, a, b, P, S, mode="definite"):
        if mode == "possible":
            if kind == "all":
                return f"All {P[a]} being {P[b]} is a possibility."
            if kind == "some":
                return f"Some {P[a]} being {P[b]} is a possibility."
            if kind == "no":
                return f"No {S[a]} being a {S[b]} is a possibility."
        return {"all": f"All {P[a]} are {P[b]}.", "some": f"Some {P[a]} are {P[b]}.",
                "no": f"No {S[a]} is a {S[b]}.", "some_not": f"Some {P[a]} are not {P[b]}."}[kind]

    def syllogisms(self, count=4):
        DIR = ("In the following question, two statements are given followed by two conclusions. Take the "
               "given statements to be true even if they seem to be at variance with commonly known facts, "
               "and decide which of the given conclusions logically follow(s).")
        NEG = {"all": "some_not", "some": "no", "no": "some", "some_not": "all"}
        targets = [0, 1, 2, 3]
        self.rng.shuffle(targets)
        used = set()
        for qi in range(count):
            for _ in range(5000):
                trio = self.rng.sample(self.NOUNS, 3)
                if any(t[0] in used for t in trio):
                    continue
                terms = [t[0] for t in trio]
                S = {t[0]: t[0] for t in trio}
                P = {t[0]: t[1] for t in trio}
                a, b, c = terms
                k1 = self.rng.choice(["all", "all", "some", "no", "some_not"])
                k2 = self.rng.choice(["all", "some", "no", "no"])
                stmts = [(k1, a, b), (k2, b, c)]
                try:
                    concs = []
                    for _c in range(2):
                        x, y = self.rng.sample(terms, 2)
                        mode = self.rng.choice(["definite", "definite", "possible"])
                        kind = self.rng.choice(["all", "some", "no"] if mode == "possible"
                                               else ["all", "some", "no", "some_not"])
                        concs.append((kind, x, y, mode))
                    if concs[0][:3] == concs[1][:3]:
                        continue
                    res = [syllogism(terms, stmts, c) for c in concs]
                except AssertionError:
                    continue
                ans = {(True, False): 0, (False, True): 1, (True, True): 2, (False, False): 3}[tuple(res)]
                if ans != targets[qi]:
                    continue
                # avoid conclusions that merely repeat a statement
                if any((c[0], c[1], c[2]) in stmts for c in concs):
                    continue
                break
            else:
                raise RuntimeError("syllogism generation failed")
            used.update(terms)
            stext = "\n".join(self._syl_text(k, x, y, P, S) for k, x, y in stmts)
            ctext = [self._syl_text(c[0], c[1], c[2], P, S, c[3]) for c in concs]
            parts = []
            for roman, c, ok in zip(["I", "II"], concs, res):
                kind, x, y, mode = c
                if mode == "definite" and ok:
                    parts.append(f"{roman} is true in every Venn diagram that satisfies both statements, so it follows.")
                elif mode == "definite":
                    neg = self._syl_text(NEG[kind], x, y, P, S).rstrip(".")
                    parts.append(f"{roman} is not certain: a case where \"{neg}\" fits both statements, so it does not follow.")
                elif ok:
                    parts.append(f"{roman} is a valid possibility: at least one diagram satisfying the statements allows it, so it follows.")
                else:
                    parts.append(f"{roman} is impossible: the statements rule it out in every diagram, so it does not follow.")
            diff = "Medium" if any(c[3] == "possible" for c in concs) else "Easy"
            self.add_fixed(REASONING, "Syllogism", diff,
                           f"{DIR}\n\nStatements:\n{stext}\nConclusions:\nI. {ctext[0]}\nII. {ctext[1]}",
                           self.CONC, self.CONC[ans], " ".join(parts))

    # ── Linear puzzles (box / floor / day / month / row) ────────────────
    STYLES = {
        "box": dict(
            title="Box Arrangement", topic="Puzzle – Box Stacking", unit="box", units="boxes",
            intro=lambda P, A: (f"Seven boxes {', '.join(P[:-1])} and {P[-1]} are placed one above another in a single stack. "
                                "The bottom-most position is numbered 1 and the top-most is numbered 7. Each box is of a different "
                                f"colour: {', '.join(A[:-1])} and {A[-1]} (not necessarily in the same order)."),
            pn=lambda p: f"box {p}", an=lambda a: f"the {a} box",
            imm="{A} is placed immediately above {B}.", gap="Only {k} {u} {v} between {A} and {B}.",
            gapdir="Only {k} {u} {v} between {A} and {B}, and {A} is placed above {B}.", gv=("is placed", "are placed"),
            above="{A} is placed somewhere above {B}.", is_="{P} is {a}.", isnt="{P} is not {a}.",
            exact=lambda i: f"is placed at position {i + 1}", parity=lambda i: "is placed at an odd-numbered position" if i % 2 == 0 else "is placed at an even-numbered position",
            q_top="Which box is placed at the top-most position?", q_pos=lambda i: f"Which box is placed at position {i + 1}?",
            q_attr=lambda p: f"What is the colour of box {p}?", q_who=lambda a: f"Which box is {a}?",
            q_imm=lambda b: f"Which box is placed immediately above {b}?",
            dir_up="above", dir_dn="below", attr_word="colour", top_label="top", lo_label="bottom",
        ),
        "floor": dict(
            title="Floor Puzzle", topic="Puzzle – Floor", unit="person", units="persons",
            intro=lambda P, A: (f"Seven persons {', '.join(P[:-1])} and {P[-1]} live on seven different floors of a building. "
                                "The ground floor is numbered 1 and the topmost floor is numbered 7. Each of them likes a different "
                                f"fruit: {', '.join(A[:-1])} and {A[-1]} (not necessarily in the same order)."),
            pn=lambda p: p, an=lambda a: f"the one who likes {a}",
            imm="{A} lives immediately above {B}.", gap="Only {k} {u} {v} between {A} and {B}.",
            gapdir="Only {k} {u} {v} between {A} and {B}, and {A} lives above {B}.", gv=("lives", "live"),
            above="{A} lives on a floor somewhere above {B}.", is_="{P} likes {a}.", isnt="{P} does not like {a}.",
            exact=lambda i: f"lives on floor {i + 1}", parity=lambda i: "lives on an odd-numbered floor" if i % 2 == 0 else "lives on an even-numbered floor",
            q_top="Who lives on the topmost floor?", q_pos=lambda i: f"Who lives on floor {i + 1}?",
            q_attr=lambda p: f"Which fruit does {p} like?", q_who=lambda a: f"Who likes {a}?",
            q_imm=lambda b: f"Who lives immediately above {b}?",
            dir_up="above", dir_dn="below", attr_word="fruit", top_label="top", lo_label="bottom",
        ),
        "day": dict(
            title="Day-Based Puzzle", topic="Puzzle – Day Based", unit="person", units="persons",
            intro=lambda P, A: (f"Seven persons {', '.join(P[:-1])} and {P[-1]} have appointments on seven different days of the "
                                "same week, starting from Monday and ending on Sunday. Each of them belongs to a different city: "
                                f"{', '.join(A[:-1])} and {A[-1]} (not necessarily in the same order)."),
            pn=lambda p: p, an=lambda a: f"the one from {a}",
            imm="{A} has an appointment on the day immediately after {B}.",
            gap="Only {k} {u} {v} between {A} and {B}.",
            gapdir="Only {k} {u} {v} between {A} and {B}, and {A} has an appointment after {B}.", gv=("has an appointment", "have appointments"),
            above="{A} has an appointment on some day after {B}.", is_="{P} is from {a}.", isnt="{P} is not from {a}.",
            exact=lambda i: f"has an appointment on {DAYS[i]}", parity=None,
            q_top="Who has an appointment on Sunday?", q_pos=lambda i: f"Who has an appointment on {DAYS[i]}?",
            q_attr=lambda p: f"Which city does {p} belong to?", q_who=lambda a: f"Who is from {a}?",
            q_imm=lambda b: f"Who has an appointment on the day immediately after {b}?",
            dir_up="after", dir_dn="before", attr_word="city", top_label="Sunday", lo_label="Monday",
        ),
        "month": dict(
            title="Month-Based Puzzle", topic="Puzzle – Month Based", unit="person", units="persons",
            intro=lambda P, A: (f"Seven persons {', '.join(P[:-1])} and {P[-1]} were born in seven different months of the same "
                                "year, from January to July. Each of them likes a different colour: "
                                f"{', '.join(A[:-1])} and {A[-1]} (not necessarily in the same order)."),
            pn=lambda p: p, an=lambda a: f"the one who likes {a}",
            imm="{A} was born in the month immediately after {B}.",
            gap="Only {k} {u} {v} between {A} and {B}.",
            gapdir="Only {k} {u} {v} between {A} and {B}, and {A} was born after {B}.", gv=("was born", "were born"),
            above="{A} was born in some month after {B}.", is_="{P} likes {a}.", isnt="{P} does not like {a}.",
            exact=lambda i: f"was born in {MONTHS[i]}",
            parity=lambda i: "was born in a month having 31 days" if i % 2 == 0 else "was born in a month having fewer than 31 days",
            q_top="Who was born in July?", q_pos=lambda i: f"Who was born in {MONTHS[i]}?",
            q_attr=lambda p: f"Which colour does {p} like?", q_who=lambda a: f"Who likes {a}?",
            q_imm=lambda b: f"Who was born in the month immediately after {b}?",
            dir_up="after", dir_dn="before", attr_word="colour", top_label="July", lo_label="January",
        ),
        "row": dict(
            title="Linear Seating", topic="Puzzle – Linear Seating", unit="person", units="persons",
            intro=lambda P, A: (f"Seven persons {', '.join(P[:-1])} and {P[-1]} sit in a straight row, all facing north. "
                                f"Each of them likes a different sport: {', '.join(A[:-1])} and {A[-1]} "
                                "(not necessarily in the same order)."),
            pn=lambda p: p, an=lambda a: f"the one who likes {a}",
            imm="{A} sits immediately to the right of {B}.",
            gap="Only {k} {u} {v} between {A} and {B}.",
            gapdir="Only {k} {u} {v} between {A} and {B}, and {A} sits to the right of {B}.", gv=("sits", "sit"),
            above="{A} sits somewhere to the right of {B}.", is_="{P} likes {a}.", isnt="{P} does not like {a}.",
            exact=lambda i: ("sits at the extreme left end" if i == 0 else "sits at the extreme right end" if i == 6
                             else f"sits {ORD[i + 1]} from the left end"),
            parity=None,
            q_top="Who sits at the extreme right end?", q_pos=lambda i: f"Who sits {ORD[i + 1]} from the left end?",
            q_attr=lambda p: f"Which sport does {p} like?", q_who=lambda a: f"Who likes {a}?",
            q_imm=lambda b: f"Who sits immediately to the right of {b}?",
            dir_up="to the right of", dir_dn="to the left of", attr_word="sport", top_label="right end", lo_label="left end",
        ),
    }

    def _linear_relation_text(self, st, A, B, d):
        """True relation text for items A, B with d = pos[A] - pos[B] (or None if none fits)."""
        if d == 1:
            return st["imm"].format(A=A, B=B)
        if d == -1:
            return st["imm"].format(A=B, B=A)
        return None

    def linear_puzzle(self, style_key, persons, attrs, qcount=5):
        st = self.STYLES[style_key]
        n = 7
        rng = self.rng
        P_ = [("p", p) for p in persons]
        A_ = [("a", a) for a in attrs]
        noun = lambda it: st["pn"](it[1]) if it[0] == "p" else st["an"](it[1])
        for attempt in range(200):
            sol = dict(zip(P_, rng.sample(range(n), n)))
            sol.update(zip(A_, rng.sample(range(n), n)))
            eng = Engine(n, [P_, A_])
            pool = []
            items = P_ + A_
            for x, y in permutations(items, 2):
                d = sol[x] - sol[y]
                X, Y = noun(x), noun(y)
                if x[0] == "p" and y[0] == "a" and d == 0:
                    pool.append(dict(its=(x, y), fn=lambda a, b: a == b, kind="is",
                                     text=cap(st["is_"].format(P=X, a=y[1]))))
                if x[0] == "p" and y[0] == "a" and d != 0:
                    pool.append(dict(its=(x, y), fn=lambda a, b: a != b, kind="isnt",
                                     text=cap(st["isnt"].format(P=X, a=y[1]))))
                if x[0] == "a" and y[0] == "p" and x[1] == y[1]:
                    continue
                if d == 1:
                    pool.append(dict(its=(x, y), fn=lambda a, b: a - b == 1, kind="imm",
                                     text=cap(st["imm"].format(A=X, B=Y))))
                if d >= 2 and d <= 4:
                    k = ["", "one", "two", "three"][d - 1]
                    u = st["unit"] if d == 2 else st["units"]
                    v = st["gv"][0] if d == 2 else st["gv"][1]
                    pool.append(dict(its=(x, y), fn=(lambda dd: lambda a, b: a - b == dd)(d), kind="gapdir",
                                     text=cap(st["gapdir"].format(k=k, u=u, v=v, A=X, B=Y))))
                    if x < y:
                        pool.append(dict(its=(x, y), fn=(lambda dd: lambda a, b: abs(a - b) == dd)(d), kind="gap",
                                         text=cap(st["gap"].format(k=k, u=u, v=v, A=X, B=Y))))
                if d >= 2:
                    pool.append(dict(its=(x, y), fn=lambda a, b: a > b, kind="above",
                                     text=cap(st["above"].format(A=X, B=Y))))
            for x in items:
                i = sol[x]
                pool.append(dict(its=(x,), fn=(lambda ii: lambda a: a == ii)(i), kind="exact",
                                 text=f"{cap(noun(x))} {st['exact'](i)}."))
                if st["parity"]:
                    pool.append(dict(its=(x,), fn=(lambda ii: lambda a: a % 2 == ii % 2)(i), kind="parity",
                                     text=f"{cap(noun(x))} {st['parity'](i)}."))
            # anchor: one exact-position clue about a person, phrased first
            anchors = [rng.choice([c for c in pool if c["kind"] == "exact" and c["its"][0][0] == "p"])]
            caps = {"exact": 1, "is": 1, "isnt": 2, "above": 2, "parity": 2}
            clues = select_clues(eng, pool, rng, anchors=anchors, max_keep=11, caps=caps)
            if clues and 8 <= len(clues) <= 12:
                break
        else:
            raise RuntimeError("linear puzzle failed")
        sol2 = solve_unique(eng, clues)
        assert sol2 == sol
        pos = {it[1]: v for it, v in sol.items() if it[0] == "p"}
        apos = {it[1]: v for it, v in sol.items() if it[0] == "a"}
        at = {v: k for k, v in pos.items()}
        attr_of = {p: next(a for a, v in apos.items() if v == pos[p]) for p in persons}
        who_attr = {a: at[v] for a, v in apos.items()}
        passage = st["intro"](persons, attrs) + "\n" + "\n".join(f"• {c['text']}" for c in clues)
        order_word = {"box": "bottom → top", "floor": "floor 1 → floor 7", "day": "Monday → Sunday",
                      "month": "January → July", "row": "left → right"}[style_key]
        final = f"Final arrangement ({order_word}): " + ", ".join(f"{at[i]} ({attr_of[at[i]]})" for i in range(n)) + "."
        title, topic = st["title"], st["topic"]
        qs = []
        # 1. extreme / position
        top = at[n - 1]
        qs.append(("Easy", st["q_top"], top, self.pick(persons, top), final))
        mid = rng.choice([1, 2, 3, 4, 5])
        qs.append(("Easy", st["q_pos"](mid), at[mid], self.pick(persons, at[mid]), final))
        # 2. attribute of a person / person with attribute
        p = rng.choice(persons)
        qs.append(("Easy", st["q_attr"](p), attr_of[p], self.pick(attrs, attr_of[p]), final))
        a = rng.choice(attrs)
        qs.append(("Medium", st["q_who"](a), who_attr[a], self.pick(persons, who_attr[a]), final))
        # 3. count between
        x, y = rng.sample(persons, 2)
        while abs(pos[x] - pos[y]) < 2:
            x, y = rng.sample(persons, 2)
        b = abs(pos[x] - pos[y]) - 1
        yname = st["an"](attr_of[y])
        qs.append(("Medium", f"How many {st['units']} are there between {st['pn'](x)} and {yname}?",
                   b, [v for v in [0, 1, 2, 3, 4, 5] if v != b][:3] if b < 4 else self.pick([1, 2, 3, 4, 5], b),
                   final + f" {x} is at position {pos[x] + 1} and {yname} ({y}) is at position {pos[y] + 1}."))
        # 4. immediately above a given attribute-holder
        cands = [aa for aa in attrs if apos[aa] < n - 1]
        aa = rng.choice(cands)
        ans = at[apos[aa] + 1]
        qs.append(("Medium", st["q_imm"](st["an"](aa)), ans, self.pick([p for p in persons if p != who_attr[aa]], ans), final))
        # 5. odd one out (pairs: person – person immediately above/after)
        bases = [q for q in persons if pos[q] < n - 1]
        if len(bases) >= 4:
            three = rng.sample(bases, 4)
            good = [f"{q} – {at[pos[q] + 1]}" for q in three[:3]]
            oddp = three[3]
            choices = [at[v] for v in range(n) if v not in (pos[oddp] + 1, pos[oddp])]
            odd = f"{oddp} – {rng.choice(choices)}"
            qs.append(("Hard",
                       "Three of the following four pairs are alike in a certain way based on the given arrangement "
                       "and thus form a group. Which pair does not belong to that group?",
                       odd, good, final + f" In each of the other pairs the second {st['unit']} is immediately {st['dir_up']} the first."))
        # 6. true statement
        true_c = [c for c in self._linear_statements(st, sol, P_, A_, noun) if c[1]]
        false_c = [c for c in self._linear_statements(st, sol, P_, A_, noun) if not c[1]]
        clue_texts = {c["text"] for c in clues}
        true_c = [c for c in true_c if c[0] not in clue_texts]
        if true_c and len(false_c) >= 3:
            t = rng.choice(true_c)[0]
            fs = [f[0] for f in rng.sample(false_c, 3)]
            qs.append(("Medium", "Which of the following statements is true?", t, fs, final))
        # choose questions: one "who is where", one attribute, the count, plus two harder ones
        first = [rng.choice([0, 1]), rng.choice([2, 3]), 4]
        hard = [i for i in range(5, len(qs))]
        rng.shuffle(hard)
        idx = first + hard[:qcount - 3]
        spare = [i for i in range(len(qs)) if i not in idx]
        while len(idx) < qcount:
            idx.append(spare.pop(0))
        idx = sorted(idx)
        for i in idx:
            diff, text, ans, dist, expl = qs[i]
            self.add(REASONING, topic, diff, text, ans, dist, expl,
                     passage=passage, set_title=title)

    def _linear_statements(self, st, sol, P_, A_, noun):
        """Candidate statements with their truth value (for 'which is true')."""
        out = []
        for x, y in combinations(P_ + A_, 2):
            if x[0] == "a" and y[0] == "a":
                continue
            d = sol[x] - sol[y]
            X, Y = noun(x), noun(y)
            if d != 0:
                out.append((cap(st["imm"].format(A=X, B=Y)), d == 1))
            if x[0] == "p" and y[0] == "a":
                out.append((cap(st["is_"].format(P=X, a=y[1])), d == 0))
        return out

    # ── Circular / square seating ──────────────────────────────────────
    def seating_puzzle(self, persons, square=False, qcount=5):
        rng = self.rng
        n = 8
        shape = "square table" if square else "circular table"
        title = "Square Seating" if square else "Circular Seating"
        topic = f"Puzzle – {title}"
        items = list(persons)
        fixed = {items[0]: (0, 1) if square else (0,)}
        eng = Engine(n, [items], fixed=fixed)

        def rel_text(a, b, k):  # a sits k to the left (k>0) / right (k<0) of b
            if k in (1, -1):
                return f"{a} sits to the immediate {'left' if k > 0 else 'right'} of {b}."
            return f"{a} sits {ORD[abs(k)]} to the {'left' if k > 0 else 'right'} of {b}."

        for attempt in range(300):
            seats = rng.sample(range(n), n)
            sol = dict(zip(items, seats))
            # normalise so that items[0] sits at seat 0 (circle) or 0/1 (square)
            shift = sol[items[0]] if not square else sol[items[0]] - sol[items[0]] % 2
            sol = {k: (v - shift) % n for k, v in sol.items()}
            pool = []
            for a, b in permutations(items, 2):
                d = (sol[a] - sol[b]) % n
                if d in (1, 2, 3):
                    pool.append(dict(its=(a, b), fn=(lambda dd: lambda x, y: (x - y) % n == dd)(d), kind="rel",
                                     text=rel_text(a, b, d)))
                if d in (5, 6, 7):
                    pool.append(dict(its=(a, b), fn=(lambda dd: lambda x, y: (x - y) % n == dd)(d), kind="rel",
                                     text=rel_text(a, b, d - n)))
                if a < b and d == 4:
                    pool.append(dict(its=(a, b), fn=lambda x, y: (x - y) % n == 4, kind="opp",
                                     text=f"{a} sits opposite {b}."))
                if a < b and d not in (1, 7):
                    pool.append(dict(its=(a, b), fn=lambda x, y: (x - y) % n not in (1, n - 1), kind="nn",
                                     text=f"{a} is not an immediate neighbour of {b}."))
            if square:
                for a in items:
                    corner = sol[a] % 2 == 0
                    pool.append(dict(its=(a,), fn=(lambda c: lambda x: (x % 2 == 0) == c)(corner), kind="corner",
                                     text=f"{a} sits at one of the corners." if corner else f"{a} sits in the middle of one of the sides."))
            clues = select_clues(eng, pool, rng, max_keep=10, caps={"nn": 2, "corner": 3, "opp": 2})
            if clues and 6 <= len(clues) <= 11:
                break
        else:
            raise RuntimeError("seating failed")
        sol2 = solve_unique(eng, clues)
        assert sol2 == sol
        at = {v: k for k, v in sol.items()}
        intro = (f"Eight persons {', '.join(items[:-1])} and {items[-1]} are sitting around a {shape}, all facing the centre."
                 + (" Four of them sit at the four corners and four sit in the middle of the four sides." if square else ""))
        passage = intro + "\n" + "\n".join(f"• {c['text']}" for c in clues)
        start = items[0]
        order = [at[(sol[start] + i) % n] for i in range(n)]
        final = ("Clockwise from " + start + ": " + " → ".join(order) +
                 ". (Facing the centre, a person's left is the clockwise direction.)")
        if square:
            final += " Corners: " + ", ".join(p for p in order if sol[p] % 2 == 0) + "."
        qs = []
        x = rng.choice(items)
        k = rng.choice([2, 3])
        ans = at[(sol[x] + k) % n]
        qs.append(("Medium", f"Who sits {ORD[k]} to the left of {x}?", ans, self.pick([p for p in items if p != x], ans), final))
        y = rng.choice([p for p in items if p != x])
        ans = at[(sol[y] + 4) % n]
        qs.append(("Easy", f"Who sits exactly opposite {y}?", ans, self.pick([p for p in items if p != y], ans), final))
        a, b = rng.sample(items, 2)
        d = (sol[a] - sol[b]) % n
        names = {1: "Immediate left", 2: "Second to the left", 3: "Third to the left", 4: "Opposite",
                 5: "Third to the right", 6: "Second to the right", 7: "Immediate right"}
        while d == 4:
            a, b = rng.sample(items, 2)
            d = (sol[a] - sol[b]) % n
        qs.append(("Medium", f"What is the position of {a} with respect to {b}?", names[d],
                   self.pick(list(names.values()), names[d]), final))
        z = rng.choice(items)
        nb = sorted([at[(sol[z] + 1) % n], at[(sol[z] - 1) % n]])
        ans = f"{nb[0]} and {nb[1]}"
        wrong = []
        while len(wrong) < 3:
            pr = sorted(rng.sample([p for p in items if p != z], 2))
            w = f"{pr[0]} and {pr[1]}"
            if pr != nb and w not in wrong:
                wrong.append(w)
        qs.append(("Easy", f"Who are the immediate neighbours of {z}?", ans, wrong, final))
        a, b = rng.sample(items, 2)
        cnt = (sol[b] - sol[a]) % n - 1
        while cnt < 1:
            a, b = rng.sample(items, 2)
            cnt = (sol[b] - sol[a]) % n - 1
        qs.append(("Hard", f"How many persons sit between {a} and {b} when counted from the left of {a}?",
                   cnt, self.pick([0, 1, 2, 3, 4, 5, 6], cnt), final))
        if square:
            corner_p = rng.choice([p for p in items if sol[p] % 2 == 0])
            mids = rng.sample([p for p in items if sol[p] % 2 == 1], 3)
            qs.append(("Easy", "Which of the following persons sits at a corner?", corner_p, mids, final))
        # odd one out: X – person second to the left of X
        base = rng.sample(items, 4)
        good = [f"{p} – {at[(sol[p] + 2) % n]}" for p in base[:3]]
        oddp = base[3]
        odd = f"{oddp} – {at[(sol[oddp] + 3) % n]}"
        qs.append(("Hard", "Three of the following four pairs are alike in a certain way based on the given "
                           "seating arrangement and thus form a group. Which pair does not belong to that group?",
                   odd, good, final + " In each of the other pairs the second person sits second to the left of the first."))
        chosen = [0, 1, 2] + rng.sample(range(3, len(qs)), qcount - 3)
        for i in sorted(chosen):
            diff, text, ans, dist, expl = qs[i]
            self.add(REASONING, topic, diff, text, ans, dist, expl, passage=passage, set_title=title)

    # ── Comparison (3) ──────────────────────────────────────────────────
    def comparison(self, persons, metric):
        rng = self.rng
        M = {"weight": ("heavier", "lighter", "heaviest", "lightest", "weighs", "kg", "different weights"),
             "height": ("taller", "shorter", "tallest", "shortest", "is", "cm", "different heights"),
             "marks": ("scored more marks than", "scored fewer marks than", "highest scorer", "lowest scorer",
                       "scored", "marks", "scored different marks in a test")}[metric]
        more, less, most, least, verb, unit, intro_tail = M
        n = len(persons)
        eng = Engine(n, [persons])

        def mt(a, b):  # a more than b
            return f"{a} {more} {b}" if metric == "marks" else f"{a} is {more} than {b}"

        def lt(a, b):
            return f"{a} {less} {b}" if metric == "marks" else f"{a} is {less} than {b}"

        for attempt in range(300):
            sol = dict(zip(persons, rng.sample(range(n), n)))  # 0 = most
            pool = []
            for a, b in permutations(persons, 2):
                if sol[a] < sol[b]:
                    pool.append(dict(its=(a, b), fn=lambda x, y: x < y, kind="pair", text=mt(a, b) + "."))
            for a, b, c in permutations(persons, 3):
                if sol[c] < sol[a] < sol[b]:
                    txt = (f"{a} {less} {c} but {more} {b}." if metric == "marks"
                           else f"{a} is {less} than {c} but {more} than {b}.")
                    pool.append(dict(its=(a, b, c), fn=lambda x, y, z: z < x < y, kind="tri", text=txt))
            for a in persons:
                k = n - 1 - sol[a]
                if 1 <= k <= n - 2:
                    w = "person" if k == 1 else "persons"
                    kw_ = ["", "one", "two", "three", "four", "five"][k]
                    txt = (f"{a} {more.replace('than', '')}than only {kw_} {w}." if metric == "marks"
                           else f"{a} is {more} than only {kw_} {w}.")
                    pool.append(dict(its=(a,), fn=(lambda kk: lambda x: x == n - 1 - kk)(k), kind="only", text=txt))
            clues = select_clues(eng, pool, rng, max_keep=3, caps={"only": 1, "pair": 2})
            if clues and 3 <= len(clues) <= 5:
                r = {v: k for k, v in sol.items()}
                break
        else:
            raise RuntimeError("comparison failed")
        assert solve_unique(eng, clues) == sol
        hi = (rng.choice(range(58, 80, 2)) if metric == "weight" else rng.choice(range(160, 185, 2))
              if metric == "height" else rng.choice(range(62, 80, 2)))
        lo = hi - rng.choice([14, 16, 18, 20])
        intro = {"weight": "have different weights", "height": "have different heights",
                 "marks": "scored different marks in a test"}[metric]
        anchor = {"weight": f"The second heaviest person weighs {hi} kg and the second lightest person weighs {lo} kg.",
                  "height": f"The second tallest person is {hi} cm tall and the second shortest person is {lo} cm tall.",
                  "marks": f"The second highest scorer scored {hi} marks and the second lowest scorer scored {lo} marks."}[metric]
        passage = (f"Six persons {', '.join(persons[:-1])} and {persons[-1]} {intro}.\n"
                   + "\n".join(f"• {c['text']}" for c in clues) + f"\n• {anchor}")
        order = " > ".join(r[i] for i in range(n))
        final = f"Order ({most} → {least}): {order}."
        title = "Comparison Puzzle"
        topic = "Puzzle – Comparison"
        self.add(REASONING, topic, "Easy", f"Who is the {most} among the six persons?",
                 r[0], self.pick(persons, r[0]), final, passage=passage, set_title=title)
        p = rng.choice([r[2], r[3]])
        val = rng.choice([v for v in range(lo + 2, hi - 1)])
        dist = [hi + rng.choice([2, 4, 6]), lo - rng.choice([2, 4]), hi + rng.choice([8, 10])]
        self.add(REASONING, topic, "Hard", f"Which of the following can be the {'score' if metric == 'marks' else metric} of {p}?",
                 f"{val} {unit}", [f"{d} {unit}" for d in dist],
                 final + f" {p} is ranked {ORD[sol[p] + 1]}, between the second (= {hi} {unit}) and the fifth (= {lo} {unit}), "
                         f"so the value must lie strictly between {lo} and {hi}; only {val} {unit} fits.",
                 passage=passage, set_title=title)
        q = rng.choice(persons)
        cnt = n - 1 - sol[q]
        word = {"weight": "lighter than", "height": "shorter than", "marks": "scored fewer marks than"}[metric]
        self.add(REASONING, topic, "Easy", f"How many persons {'are ' if metric != 'marks' else ''}{word} {q}?",
                 cnt, self.pick([0, 1, 2, 3, 4, 5], cnt), final, passage=passage, set_title=title)

    # ── Alphanumeric series (5) ─────────────────────────────────────────
    def alnum_series(self):
        rng = self.rng
        syms = list("@#$%&*©")
        letters = list("ABCDEFGHIJKLMNOPRSTUVWY")
        while True:
            s = []
            for _ in range(24):
                r = rng.random()
                s.append(rng.choice(letters) if r < 0.45 else str(rng.randint(1, 9)) if r < 0.75 else rng.choice(syms))
            if any(s[i] == s[i + 1] for i in range(23)):
                continue
            isn = lambda t: t.isdigit()
            iss = lambda t: t in syms
            isl = lambda t: t.isalpha()
            c1 = [i for i in range(1, 23) if iss(s[i]) and isn(s[i - 1]) and isl(s[i + 1])]
            c2 = [i for i in range(23) if isn(s[i]) and isl(s[i + 1])]
            vow = [i for i in range(1, 24) if s[i] in "AEIOU" and iss(s[i - 1])]
            if 1 <= len(c1) <= 4 and 2 <= len(c2) <= 7 and len(vow) <= 3:
                break
        passage = "Study the following arrangement carefully:\n\n" + "  ".join(s)
        title = "Alphanumeric Series"
        T = "Alphanumeric Series"
        self.add(REASONING, T, "Medium",
                 "How many symbols in the arrangement are immediately preceded by a number and immediately followed by a letter?",
                 len(c1), self.pick([0, 1, 2, 3, 4, 5, 6], len(c1)),
                 "Qualifying cases: " + ", ".join(f"{s[i - 1]} {s[i]} {s[i + 1]}" for i in c1) + f", so {len(c1)}.",
                 passage=passage, set_title=title)
        m = rng.randint(5, 12)
        k = rng.randint(4, 9)
        e = s[m - 1 + k]
        self.add(REASONING, T, "Easy", f"Which element is {k}th to the right of the {m}th element from the left end?",
                 e, self.pick_pref([s[m - 1 + k - 1], s[m - 1 + k + 1], s[m - 1 - k] if m - 1 - k >= 0 else s[m - 2 + k + 2], s[m - 1 + k + 2]], s, e),
                 f"The {m}th element from the left is {s[m - 1]}; {k}th to its right is the {m + k}th element from the left, i.e. {e}.",
                 passage=passage, set_title=title)
        self.add(REASONING, T, "Easy", "How many numbers in the arrangement are immediately followed by a letter?",
                 len(c2), self.pick([len(c2) + d for d in (-2, -1, 1, 2, 3) if len(c2) + d >= 0], len(c2)),
                 "Cases: " + ", ".join(f"{s[i]} {s[i + 1]}" for i in c2) + f", so {len(c2)}.",
                 passage=passage, set_title=title)
        nosym = [t for t in s if t not in syms]
        r = rng.randint(4, 9)
        e4 = nosym[-r]
        self.add(REASONING, T, "Medium", f"If all the symbols are removed from the arrangement, which element will be {ORD[r] if r < 9 else '9th'} from the right end?",
                 e4, self.pick_pref([nosym[-r + 1], nosym[-r - 1], nosym[-r + 2], s[-r], nosym[-r - 2]], nosym, e4),
                 "Without symbols the arrangement is: " + " ".join(nosym) + f". Counting {r} from the right gives {e4}.",
                 passage=passage, set_title=title)
        # next group in a pattern of triplets
        st0 = rng.randint(0, 2)
        groups = []
        for g in range(4):
            i = st0 + g * 4
            if i + 2 >= 24:
                break
            groups.append(f"{s[i]}{s[i + 2]}{s[i + 1]}")
        ans = groups[3]
        i3 = st0 + 12
        wrong = [f"{s[i3]}{s[i3 + 1]}{s[i3 + 2]}", f"{s[i3 + 1]}{s[i3 + 3]}{s[i3 + 2]}", f"{s[i3 - 1]}{s[i3 + 1]}{s[i3]}"]
        wrong = [w for w in dict.fromkeys(wrong) if w != ans]
        while len(wrong) < 3:
            j = rng.randint(0, 21)
            w = f"{s[j]}{s[j + 2]}{s[j + 1]}"
            if w != ans and w not in wrong:
                wrong.append(w)
        self.add(REASONING, T, "Hard",
                 f"What should come next in the following sequence based on the arrangement?\n{groups[0]}, {groups[1]}, {groups[2]}, ?",
                 ans, wrong[:3],
                 f"Each group takes the 1st, 3rd and 2nd elements of a block, and each block starts 4 places after the previous one "
                 f"(positions {st0 + 1}, {st0 + 5}, {st0 + 9}, {st0 + 13}). The next group is {ans}.",
                 passage=passage, set_title=title)

    # ── Coding-decoding (3) ─────────────────────────────────────────────
    WORDS = ["bank", "loan", "rate", "gold", "rise", "fall", "daily", "market", "price", "save", "money",
             "grow", "fast", "safe", "trade", "high", "low", "cash", "plan", "best", "smart", "work", "time",
             "good", "news", "today"]

    def coding(self):
        rng = self.rng
        for attempt in range(500):
            words = rng.sample(self.WORDS, 8)
            codes = rng.sample(["ka", "zo", "pi", "tu", "me", "ra", "jo", "lu", "si", "vy", "qe", "nb", "dx", "fw"], 8)
            cmap = dict(zip(words, codes))
            sents = [rng.sample(words, 4) for _ in range(4)]
            if len({w for s in sents for w in s}) != 8:
                continue
            # determinable words
            sols = []
            for perm in permutations(codes):
                m = dict(zip(words, perm))
                if all({m[w] for w in s} == {cmap[w] for w in s} for s in sents):
                    sols.append(m)
                    if len(sols) > 200:
                        break
            det = [w for w in words if all(m[w] == cmap[w] for m in sols)]
            # words isolated by the intersection of two sentences
            iso = {}
            for i, j in combinations(range(4), 2):
                inter = set(sents[i]) & set(sents[j])
                if len(inter) == 1:
                    iso.setdefault(next(iter(inter)), (i, j))
            ok = [w for w in det if w in iso]
            if len(ok) >= 3:
                break
        else:
            raise RuntimeError("coding failed")
        shuffled = [rng.sample([cmap[w] for w in s], 4) for s in sents]
        passage = ("In a certain code language:\n" +
                   "\n".join(f"'{' '.join(s)}' is written as '{' '.join(c)}'" for s, c in zip(sents, shuffled)))
        title = "Coding–Decoding"
        T = "Coding–Decoding"
        w1, w2, w3 = rng.sample(ok, 3)

        def why(w):
            i, j = iso[w]
            return (f"'{w}' is the only word common to statements {i + 1} and {j + 1}, and '{cmap[w]}' is the only "
                    f"code common to them, so '{w}' = '{cmap[w]}'.")

        self.add(REASONING, T, "Easy", f"What is the code for '{w1}'?", cmap[w1],
                 self.pick(codes, cmap[w1]), why(w1), passage=passage, set_title=title)
        self.add(REASONING, T, "Medium", f"Which word is coded as '{cmap[w2]}'?", w2,
                 self.pick(words, w2), why(w2), passage=passage, set_title=title)
        new = rng.choice([w for w in self.WORDS if w not in words])
        unused = [c for c in ["hy", "gk", "oc", "wb"]]
        ans = f"{cmap[w3]} {unused[0]}"
        others = [w for w in ok if w != w3] or [w for w in det if w != w3]
        ow = others[0] if others else None
        dist = [f"{unused[1]} {cmap[w3]}" if False else f"{cmap[ow]} {unused[1]}",
                f"{cmap[w3]} {cmap[ow]}", f"{unused[2]} {cmap[ow]}"]
        self.add(REASONING, T, "Medium", f"What may be the code for '{w3} {new}'?", ans, dist,
                 why(w3) + f" '{new}' does not appear in any statement, so its code must be a new one; '{cmap[ow]}' "
                           f"already stands for '{ow}'.", passage=passage, set_title=title)

    # ── Direction (3) ───────────────────────────────────────────────────
    def direction(self):
        rng = self.rng
        V = {"North": (0, 1), "South": (0, -1), "East": (1, 0), "West": (-1, 0)}

        def dname(frm, to):
            dx, dy = to[0] - frm[0], to[1] - frm[1]
            ns = "North" if dy > 0 else "South" if dy < 0 else ""
            ew = "East" if dx > 0 else "West" if dx < 0 else ""
            return f"{ns}-{ew}" if ns and ew else (ns or ew)

        for attempt in range(1000):
            names = list(rng.choice(["ABCDEF", "PQRSTU", "JKLMNO"]))
            pts = {names[0]: (0, 0)}
            sentences = []
            axis = rng.choice(["v", "h"])
            ok = True
            for i in range(1, 6):
                d = rng.choice([3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15])
                dirn = rng.choice(["North", "South"] if axis == "v" else ["East", "West"])
                prev = pts[names[i - 1]]
                p = (prev[0] + V[dirn][0] * d, prev[1] + V[dirn][1] * d)
                if p in pts.values():
                    ok = False
                    break
                pts[names[i]] = p
                sentences.append(f"Point {names[i]} is {d} m {dirn.lower()} of point {names[i - 1]}.")
                axis = "h" if axis == "v" else "v"
            if not ok:
                continue
            aligned = [(a, b) for a, b in combinations(names, 2)
                       if (pts[a][0] == pts[b][0] or pts[a][1] == pts[b][1]) and abs(names.index(a) - names.index(b)) > 1]
            diag = [(a, b) for a, b in combinations(names, 2)
                    if pts[a][0] != pts[b][0] and pts[a][1] != pts[b][1] and abs(names.index(a) - names.index(b)) > 1]
            if aligned and len(diag) >= 2:
                break
        else:
            raise RuntimeError("direction failed")
        coords = ", ".join(f"{k} ({v[0]}, {v[1]})" for k, v in pts.items())
        passage = " ".join(sentences)
        title = "Direction & Distance"
        T = "Direction & Distance"
        a, b = rng.choice(aligned)
        dist = abs(pts[a][0] - pts[b][0]) + abs(pts[a][1] - pts[b][1])
        dn = dname(pts[a], pts[b])
        opp = {"North": "South", "South": "North", "East": "West", "West": "East"}
        side = {"North": "East", "South": "West", "East": "North", "West": "South"}
        wrong = [f"{dist} m {opp[dn]}", f"{dist + rng.choice([2, 3, 4])} m {dn}", f"{dist} m {side[dn]}"]
        self.add(REASONING, T, "Medium", f"What is the distance and direction of point {b} with respect to point {a}?",
                 f"{dist} m {dn}", wrong,
                 f"Take {names[0]} as (0, 0): {coords}. {b} is {dist} m {dn} of {a}.",
                 passage=passage, set_title=title)
        c, d_ = rng.choice(diag)
        dn2 = dname(pts[c], pts[d_])
        alld = ["North-East", "North-West", "South-East", "South-West"]
        self.add(REASONING, T, "Easy", f"In which direction is point {d_} with respect to point {c}?",
                 dn2, self.pick(alld, dn2), f"Take {names[0]} as (0, 0): {coords}. So {d_} is {dn2} of {c}.",
                 passage=passage, set_title=title)
        e, f = rng.choice([p for p in diag if p != (c, d_)] or diag)
        dx, dy = abs(pts[e][0] - pts[f][0]), abs(pts[e][1] - pts[f][1])
        sq = dx * dx + dy * dy
        ans = f"{surd(sq)} m"
        wrong = list(dict.fromkeys([f"{dx + dy} m", f"{surd(sq + 2 * dx)} m", f"{surd(abs(dx * dx - dy * dy)) if dx != dy else surd(sq + 8)} m",
                                    f"{surd(sq + 20)} m", f"{abs(dx - dy) + 1} m"]))
        wrong = [w for w in wrong if w != ans][:3]
        self.add(REASONING, T, "Hard", f"What is the shortest distance between point {e} and point {f}?",
                 ans, wrong,
                 f"{e} {pts[e]} and {f} {pts[f]}: horizontal gap {dx} m, vertical gap {dy} m, so distance = √({dx}² + {dy}²) = √{sq}" + ("." if ans == f"√{sq} m" else f" = {ans}."),
                 passage=passage, set_title=title)

    # ── Blood relations (2, hand-written, unambiguous) ──────────────────
    BLOOD = {
        2: [("Pointing to a man, Neha said, \"His mother is the only daughter of my mother.\" How is Neha related to the man?",
             "Mother", ["Aunt", "Sister", "Grandmother"],
             "The only daughter of Neha's mother is Neha herself. So the man's mother is Neha.", "Easy"),
            ("P is the father of Q. Q is the sister of R. R is the husband of S. T is the daughter of S. How is P related to T?",
             "Grandfather", ["Father", "Uncle", "Father-in-law"],
             "Q and R are P's children. T is the daughter of R (R is S's husband), so P is T's grandfather.", "Medium")],
        3: [("Introducing a woman, Arjun said, \"She is the wife of the only grandson of my grandmother.\" How is the woman related to Arjun?",
             "Wife", ["Sister-in-law", "Sister", "Cousin"],
             "Arjun is a grandson of his own grandmother; as she has only one grandson, that grandson is Arjun. So the woman is Arjun's wife.", "Medium"),
            ("M is the son of N. N is the sister of O. O is the father of P. Q is the mother of O. How is M related to Q?",
             "Grandson", ["Son", "Nephew", "Grandfather"],
             "N and O are both children of Q. M is N's son, so M is Q's grandson.", "Easy")],
        4: [("Kavya, a girl, said while looking at a portrait, \"This man's father is the only son of my father's father.\" How is the man related to Kavya?",
             "Brother", ["Father", "Cousin", "Uncle"],
             "The only son of Kavya's father's father is Kavya's father. The man is the son of Kavya's father, so he is Kavya's brother.", "Medium"),
            ("A is the mother of B. B is the brother of C. D is the husband of A. E is the son of F, and F is the only brother of D. How is C related to E?",
             "Cousin", ["Brother", "Nephew", "Uncle"],
             "C is a child of A and D. E is a child of D's brother F. Children of two brothers are cousins.", "Medium")],
        5: [("Pointing to a girl, Sameer said, \"She is the daughter of the only sister of my father.\" How is the girl related to Sameer?",
             "Cousin", ["Sister", "Niece", "Aunt"],
             "The only sister of Sameer's father is Sameer's aunt (bua). Her daughter is Sameer's cousin.", "Easy"),
            ("J is the brother of K, and K is a girl. L is the mother of J. M is the father of L. N is the wife of M. How is K related to N?",
             "Granddaughter", ["Daughter", "Niece", "Grandmother"],
             "J and K are L's children. L is the daughter of M and N. So K (a girl) is N's granddaughter.", "Medium")],
        6: [("Introducing a man, Priya said, \"His wife is the only daughter of my father.\" How is the man related to Priya's father?",
             "Son-in-law", ["Son", "Brother-in-law", "Nephew"],
             "The only daughter of Priya's father is Priya. The man is Priya's husband, i.e. the son-in-law of Priya's father.", "Easy"),
            ("F is the wife of G. G is the brother of H. H is the father of I, and I is a girl. J is the mother of G. How is I related to F?",
             "Niece", ["Daughter", "Sister-in-law", "Cousin"],
             "I is the daughter of H. F is the wife of H's brother G, i.e. I's aunt. So I is F's niece.", "Medium")],
    }

    def blood(self):
        for text, ans, dist, why, diff in self.BLOOD[self.set_no]:
            self.add(REASONING, "Blood Relation", diff, text, ans, dist, why)

    def number_based(self):
        rng = self.rng
        kind = self.set_no % 3
        digits = "".join(str(rng.randint(1, 8)) for _ in range(9))
        if kind == 0:
            asc = "".join(sorted(digits))
            same = sum(1 for a, b in zip(digits, asc) if a == b)
            self.add(REASONING, "Number Based", "Medium",
                     f"If the digits of the number {digits} are arranged in ascending order from left to right, "
                     "how many digits will remain at the same position?",
                     same, self.pick([0, 1, 2, 3, 4, 5], same),
                     f"Ascending order: {asc}. Positions where the digit is unchanged: {same}.")
        elif kind == 1:
            pairs = [(i, j) for i, j in combinations(range(9), 2)
                     if abs(int(digits[i]) - int(digits[j])) == j - i]
            self.add(REASONING, "Number Based", "Hard",
                     f"How many pairs of digits are there in the number {digits} each of which has as many digits "
                     "between them in the number as there are between them in the numerical series (in both directions)?",
                     len(pairs), self.pick([len(pairs) + d for d in (-2, -1, 1, 2, 3) if len(pairs) + d >= 0], len(pairs)),
                     "Qualifying pairs: " + (", ".join(f"{digits[i]}{digits[j]}" for i, j in pairs) or "none") + f", so {len(pairs)}.")
        else:
            rev = digits[::-1]
            v = int(rev[2]) * int(rev[-2])
            self.add(REASONING, "Number Based", "Medium",
                     f"If the digits of the number {digits} are written in reverse order, what is the product of the "
                     "third digit from the left and the second digit from the right in the new number?",
                     v, self.near(v, unit=1) if v > 3 else self.pick([v + 1, v + 2, v + 3, v + 4], v),
                     f"Reversed number: {rev}. Third from left = {rev[2]}, second from right = {rev[-2]}, product = {v}.")

    # ════════════════════════════════════════════════════════════════════
    #  NUMERICAL ABILITY
    # ════════════════════════════════════════════════════════════════════
    SIMP = "What value should come in place of the question mark (?) in the following question?"
    APPROX = ("What approximate value should come in place of the question mark (?) in the following question? "
              "(You are not expected to calculate the exact value.)")

    def simplification(self, count=8):
        rng = self.rng
        T = "Simplification"
        templates = list(range(10))
        rng.shuffle(templates)
        made = 0
        for t in templates:
            if made == count:
                break
            if t == 0:
                a, b = rng.choice([15, 25, 35, 45, 55, 65, 75]), rng.choice(range(240, 1000, 40))
                c, d, e = rng.randint(12, 24), rng.choice([20, 25, 40, 60]), rng.choice(range(200, 800, 20))
                v = F(a, 100) * b + c * c - F(d, 100) * e
                if v <= 0 or v.denominator != 1:
                    continue
                txt, why, diff = (f"{a}% of {b} + {c}² − {d}% of {e} = ?",
                                  f"{fmt(F(a, 100) * b)} + {c * c} − {fmt(F(d, 100) * e)} = {fmt(v)}.", "Easy")
            elif t == 1:
                x, y, k, m = rng.randint(14, 32), rng.randint(6, 16), rng.randint(2, 5), rng.randint(10, 90)
                v = (x + y) * k - m
                if v <= 0:
                    continue
                txt, why, diff = (f"(√{x * x} + ∛{y ** 3}) × {k} − {m} = ?",
                                  f"(√{x * x} = {x}, ∛{y ** 3} = {y}) → ({x} + {y}) × {k} − {m} = {v}.", "Easy")
            elif t == 2:
                p, q = rng.choice([(2, 3), (3, 4), (3, 5), (2, 5), (4, 7), (5, 6)])
                r, s = rng.choice([(1, 2), (2, 3), (3, 4), (5, 8), (2, 7)])
                N = q * s * rng.randint(4, 20)
                m = rng.randint(20, 150)
                v = F(p, q) * F(r, s) * N + m
                txt, why, diff = (f"{p}/{q} of {r}/{s} of {N} + {m} = ?",
                                  f"{r}/{s} of {N} = {fmt(F(r, s) * N)}; {p}/{q} of that = {fmt(F(p, q) * F(r, s) * N)}; + {m} = {fmt(v)}.", "Easy")
            elif t == 3:
                ans = rng.randint(11, 29)
                B = rng.choice([12, 14, 16, 18, 22, 24])
                C = rng.randint(8, 20)
                A = B * rng.randint(40, 90)
                D = A // B * C - ans * ans
                if D <= 0:
                    continue
                v = ans
                txt, why, diff = (f"{A} ÷ {B} × {C} − (?)² = {D}",
                                  f"{A} ÷ {B} × {C} = {A // B * C}; (?)² = {A // B * C} − {D} = {ans * ans}, so ? = {ans}.", "Medium")
            elif t == 4:
                a = F(rng.choice([125, 175, 225, 375, 145, 165]), 10)
                b = rng.randint(6, 16)
                c = F(rng.randint(20, 90) * 4, 10)
                d = F(rng.choice([2, 4, 5, 8]), 10)
                v = a * b + c / d
                txt, why, diff = (f"{fmt(a)} × {b} + {fmt(c)} ÷ {fmt(d)} = ?",
                                  f"{fmt(a * b)} + {fmt(c / d)} = {fmt(v)}.", "Medium")
            elif t == 5:
                N = rng.choice(range(200, 1000, 50))
                pct = rng.choice([12, 16, 24, 28, 32, 36, 44, 48, 52, 64, 72, 84])
                res = F(pct, 100) * N
                if res.denominator != 1:
                    continue
                K = rng.randint(20, 120)
                M = res + K
                v = pct
                txt, why, diff = (f"?% of {N} = {fmt(M)} − {K}",
                                  f"{fmt(M)} − {K} = {fmt(res)}; ? = {fmt(res)} × 100 ÷ {N} = {pct}.", "Easy")
            elif t == 6:
                fr = [F(rng.randint(1, 4)) + F(rng.randint(1, d - 1), d) for d in rng.sample([2, 3, 4, 6, 8, 12], 3)]
                v = fr[0] + fr[1] - fr[2]
                if v <= 0:
                    continue
                v = mixed(v)
                txt, why, diff = (f"{mixed(fr[0])} + {mixed(fr[1])} − {mixed(fr[2])} = ?",
                                  f"Add whole numbers and fractions separately over the LCM: result = {v}.", "Medium")
                ans_f = fr[0] + fr[1] - fr[2]
                dist = [mixed(ans_f + F(1, ans_f.denominator)), mixed(ans_f - F(1, ans_f.denominator)) if ans_f > 1 else mixed(ans_f + F(2, ans_f.denominator)),
                        mixed(ans_f + 1)]
                if len(set(dist)) < 3 or v in dist:
                    continue
                self.add(QUANT, T, diff, f"{self.SIMP}\n\n{txt}", v, dist, why)
                made += 1
                continue
            elif t == 7:
                ans = rng.randint(12, 60)
                k = rng.choice([8, 12, 15, 16, 18, 24])
                a, b = rng.choice([25, 50, 75, 20, 40]), rng.choice(range(400, 2000, 80))
                part = F(a, 100) * b
                c = rng.randint(14, 30)
                d = part + c * c - ans * k
                if part.denominator != 1 or d <= 0:
                    continue
                v = ans
                txt, why, diff = (f"? × {k} = {a}% of {b} + {c}² − {fmt(d)}",
                                  f"{fmt(part)} + {c * c} − {fmt(d)} = {ans * k}; ? = {ans * k} ÷ {k} = {ans}.", "Hard")
            elif t == 8:
                ans = rng.randint(9, 35)
                x = rng.randint(20, 90)
                txt, why, diff = (f"√? + {x} = {ans + x}",
                                  f"√? = {ans + x} − {x} = {ans}, so ? = {ans}² = {ans * ans}.", "Easy")
                v = ans * ans
            else:
                a, b = rng.randint(6, 12), rng.randint(15, 35)
                c, d = rng.randint(12, 30), rng.randint(8, 25)
                v = c * d - (a ** 3 - b * b)
                if v <= 0:
                    continue
                txt, why, diff = (f"{a}³ − {b}² + ? = {c} × {d}",
                                  f"{a ** 3} − {b * b} + ? = {c * d}, so ? = {c * d} − {a ** 3} + {b * b} = {v}.", "Medium")
            self.add(QUANT, T, diff, f"{self.SIMP}\n\n{txt}", v, self.near(v), why)
            made += 1
        assert made == count, made

    def approximation(self, count=7):
        rng = self.rng
        T = "Approximation"
        jit = lambda x: x + rng.choice([-1, 1]) * rng.choice([0.01, 0.02, 0.03, 0.04, 0.05])
        made = 0
        tpl = [0, 1, 2, 3, 4, 5, 6, 7]
        rng.shuffle(tpl)
        tries = 0
        while made < count:
            tries += 1
            assert tries < 2000
            t = tpl[made] if tries < 1500 else rng.choice(tpl)
            if t == 0:
                p, N = rng.choice([20, 25, 40, 50, 60, 75]), rng.choice(range(400, 2000, 40))
                a, b = rng.randint(11, 25), rng.randint(6, 18)
                ans = F(p, 100) * N + a * b
                if ans.denominator != 1:
                    continue
                pj, Nj, aj, bj = jit(p), jit(N), jit(a), jit(b)
                exact = pj / 100 * Nj + aj * bj
                expr = f"{pj:.2f}% of {Nj:.2f} + {aj:.2f} × {bj:.2f} = ?"
                why = f"≈ {p}% of {N} + {a} × {b} = {fmt(F(p, 100) * N)} + {a * b} = {fmt(ans)}."
            elif t == 1:
                r, k, m = rng.randint(12, 30), rng.randint(3, 9), rng.randint(20, 120)
                ans = F(r * k - m)
                if ans <= 0:
                    continue
                sq = r * r + rng.choice([-2, -1, 1, 2])
                kj, mj = jit(k), jit(m)
                exact = math.sqrt(sq) * kj - mj
                expr = f"√{sq} × {kj:.2f} − {mj:.2f} = ?"
                why = f"√{sq} ≈ {r}; {r} × {k} − {m} = {fmt(ans)}."
            elif t == 2:
                d = rng.choice([4, 5, 8, 12, 15, 25])
                s = d * rng.randint(10, 60)
                a = rng.randint(5, s - 5)
                c = rng.randint(3, 9)
                ans = F(s * c, d)
                aj, bj, cj, dj = jit(a), jit(s - a), jit(c), jit(d)
                exact = (aj + bj) * cj / dj
                expr = f"({aj:.2f} + {bj:.2f}) × {cj:.2f} ÷ {dj:.2f} = ?"
                why = f"≈ ({a} + {s - a}) × {c} ÷ {d} = {s} × {c} ÷ {d} = {fmt(ans)}."
                if ans.denominator != 1:
                    continue
            elif t == 3:
                x = rng.randint(8, 30)
                a, b = rng.randint(6, 20), rng.randint(5, 15)
                c = x * x + a * b
                aj, bj, cj = jit(a), jit(b), jit(c)
                val = cj - aj * bj
                exact = math.sqrt(val) if val > 0 else 0
                expr = f"(?)² + {aj:.2f} × {bj:.2f} = {cj:.2f}"
                why = f"≈ (?)² = {c} − {a * b} = {x * x}, so ? ≈ {x}."
                ans = F(x)
            elif t == 4:
                b = rng.choice([4, 5, 6, 8, 12, 15])
                a = b * rng.randint(8, 40)
                c = rng.randint(3, 12)
                d = a // b * c + rng.randint(30, 200)
                ans = F(d - a // b * c)
                aj, bj, cj, dj = jit(a), jit(b), jit(c), jit(d)
                exact = dj - aj / bj * cj
                expr = f"{aj:.2f} ÷ {bj:.2f} × {cj:.2f} + ? = {dj:.2f}"
                why = f"≈ {a} ÷ {b} × {c} = {a // b * c}; ? = {d} − {a // b * c} = {fmt(ans)}."
            elif t == 5:
                r = rng.randint(4, 14)
                a = rng.randint(4, 15)
                p, N = rng.choice([10, 20, 25, 30, 40, 50]), rng.choice(range(200, 1200, 20))
                pv = F(p, 100) * N
                if pv.denominator != 1:
                    continue
                ans = r * a + pv
                cube = r ** 3 + rng.choice([-3, -2, 2, 3])
                aj, pj, Nj = jit(a), jit(p), jit(N)
                exact = cube ** (1 / 3) * aj + pj / 100 * Nj
                expr = f"∛{cube} × {aj:.2f} + {pj:.2f}% of {Nj:.2f} = ?"
                why = f"∛{cube} ≈ {r}; {r} × {a} + {p}% of {N} = {r * a} + {fmt(pv)} = {fmt(ans)}."
            elif t == 6:
                (p, q), (r, s) = rng.sample([(3, 7), (2, 5), (3, 4), (5, 8), (4, 9), (2, 3)], 2)
                N1, N2 = q * rng.randint(20, 120), s * rng.randint(20, 120)
                ans = F(p, q) * N1 + F(r, s) * N2
                n1, n2 = jit(N1), jit(N2)
                exact = p / q * n1 + r / s * n2
                expr = f"{p}/{q} of {n1:.2f} + {r}/{s} of {n2:.2f} = ?"
                why = f"≈ {p}/{q} × {N1} + {r}/{s} × {N2} = {fmt(F(p, q) * N1)} + {fmt(F(r, s) * N2)} = {fmt(ans)}."
            else:
                a, b = rng.randint(7, 19), rng.randint(5, 15)
                c = rng.randint(2, 4)
                ans = F((a * a + b * b) * c)
                aj, bj, cj = jit(a), jit(b), jit(c)
                exact = (aj ** 2 + bj ** 2) * cj
                expr = f"({aj:.2f}² + {bj:.2f}²) × {cj:.2f} = ?"
                why = f"≈ ({a * a} + {b * b}) × {c} = {fmt(ans)}."
            # distractors: far enough that the intended answer is clearly the closest
            ansv = float(ans)
            step = max(5, round(ansv * 0.12 / 5) * 5) if ansv >= 40 else max(2, round(ansv * 0.2))
            dist = [ansv - step, ansv + step, ansv + 2 * step] if ansv - step > 0 else [ansv + step, ansv + 2 * step, ansv + 3 * step]
            if min([ansv] + dist, key=lambda o: abs(o - exact)) != ansv or abs(exact - ansv) >= step / 3:
                continue
            self.add(QUANT, T, "Medium" if t in (1, 3, 5) else "Easy", f"{self.APPROX}\n\n{expr}", ans, dist, why)
            made += 1
        assert made == count, made

    def number_series(self):
        rng = self.rng
        WRONG = "Find the wrong number in the following number series."
        MISS = "What value should come in place of the question mark (?) in the following number series?"

        def make(kind, n):
            if kind == "mulk":
                k, c, a = rng.choice([2, 3]), rng.choice([-3, -2, -1, 1, 2, 3, 4]), rng.randint(3, 12)
                s = [a]
                for _ in range(n - 1):
                    s.append(s[-1] * k + c)
                return s, f"Each term = previous × {k} {'+' if c > 0 else '−'} {abs(c)}."
            if kind == "sq":
                a, st = rng.randint(5, 60), rng.randint(1, 4)
                s = [a]
                for i in range(n - 1):
                    s.append(s[-1] + (st + i) ** 2)
                return s, "Differences are consecutive squares: " + ", ".join(f"{(st + i)}²" for i in range(n - 1)) + "."
            if kind == "ap2":
                a, d, e = rng.randint(5, 60), rng.randint(2, 9), rng.randint(2, 6)
                s = [a]
                for i in range(n - 1):
                    s.append(s[-1] + d + e * i)
                return s, f"Differences increase by {e}: " + ", ".join(str(d + e * i) for i in range(n - 1)) + "."
            if kind == "alt":
                a, k, c = rng.randint(3, 15), rng.choice([2, 3]), rng.randint(3, 12)
                s = [a]
                for i in range(n - 1):
                    s.append(s[-1] * k if i % 2 == 0 else s[-1] + c)
                return s, f"Alternately × {k} and + {c}."
            if kind == "fact":
                a = rng.randint(2, 9)
                s = [a]
                for i in range(1, n):
                    s.append(s[-1] * i + i)
                return s, "Each term = previous × n + n, for n = 1, 2, 3, …"
            if kind == "half":
                a = 2 * rng.randint(2, 6)
                s = [a]
                mults = [F(1), F(3, 2), F(2), F(5, 2), F(3), F(7, 2)]
                for i in range(n - 1):
                    s.append(s[-1] * mults[i])
                if any(F(x).denominator != 1 for x in s):
                    return None
                return [int(x) for x in s], "Multiply by 1, 1.5, 2, 2.5, 3, 3.5 in turn."
            if kind == "cube":
                st, c = rng.randint(1, 4), rng.choice([-2, -1, 1, 2])
                s = [(st + i) ** 3 + c for i in range(n)]
                return s, f"Terms are n³ {'+' if c > 0 else '−'} {abs(c)} for n = {st}, {st + 1}, …"
            if kind == "desc":
                a, st = rng.randint(400, 900), rng.randint(2, 5)
                s = [a]
                for i in range(n - 1):
                    s.append(s[-1] - (st + i) ** 2)
                return s, "Subtract consecutive squares: " + ", ".join(f"{st + i}²" for i in range(n - 1)) + "."

        kinds = ["mulk", "sq", "ap2", "alt", "fact", "half", "cube", "desc"]
        rng.shuffle(kinds)
        made_w = 0
        made_m = 0
        for kind in kinds:
            r = make(kind, 7)
            if r is None:
                continue
            s, rule = r
            if made_w < 3:
                j = rng.randint(2, 5)
                delta = rng.choice([-4, -3, -2, 2, 3, 4, 5]) if s[j] < 200 else rng.choice([-10, -6, -4, 4, 6, 10])
                bad = s[:]
                bad[j] = s[j] + delta
                if bad[j] in s or bad[j] <= 0:
                    continue
                others = rng.sample([bad[i] for i in range(1, 7) if i != j], 3)
                self.add(QUANT, "Number Series (Wrong)", "Medium" if kind in ("fact", "half", "alt") else "Easy",
                         f"{WRONG}\n\n" + ", ".join(map(str, bad)), bad[j], others,
                         f"{rule} Correct series: {', '.join(map(str, s))}. So {bad[j]} should be {s[j]}.")
                made_w += 1
            elif made_m < 2:
                shown = s[:6]
                ans = s[6] if kind != "desc" else s[5]
                if kind == "desc":
                    shown = s[:5]
                self.add(QUANT, "Number Series (Missing)", "Medium" if kind in ("fact", "half", "alt") else "Easy",
                         f"{MISS}\n\n" + ", ".join(map(str, shown)) + ", ?", ans, self.near(ans, unit=max(1, ans // 50) if ans > 100 else 1 if ans < 30 else 2),
                         f"{rule} Next term = {ans}.")
                made_m += 1
            if made_w == 3 and made_m == 2:
                break
        assert made_w == 3 and made_m == 2

    TABLE_CTX = [
        ("Number of savings accounts opened in five RRB branches in three months", "Branch",
         ["Branch P", "Branch Q", "Branch R", "Branch S", "Branch T"], ["April", "May", "June"], "accounts"),
        ("Number of two-wheelers sold by five dealers", "Dealer",
         ["Dealer A", "Dealer B", "Dealer C", "Dealer D", "Dealer E"], ["Model X", "Model Y", "Model Z"], "units"),
        ("Number of students enrolled in three batches at five coaching centres", "Centre",
         ["Centre J", "Centre K", "Centre L", "Centre M", "Centre N"], ["Morning", "Afternoon", "Evening"], "students"),
        ("Production of rice (in thousand tonnes) in five districts", "District",
         ["District A", "District B", "District C", "District D", "District E"], ["2023", "2024", "2025"], "thousand tonnes"),
        ("Number of ATM transactions (in thousands) at five branches in three quarters", "Branch",
         ["Branch U", "Branch V", "Branch W", "Branch X", "Branch Y"], ["Q1", "Q2", "Q3"], "thousand transactions"),
        ("Number of employees in five companies by category", "Company",
         ["Company P", "Company Q", "Company R", "Company S", "Company T"], ["Officers", "Clerks", "Support staff"], "employees"),
    ]
    BAR_CTX = [
        ("Loans sanctioned and loans disbursed (₹ crore) by an RRB", "Year", ["2021", "2022", "2023", "2024", "2025"],
         ["Sanctioned", "Disbursed"], "₹ crore"),
        ("Number of books published and sold (in hundreds) by a publisher", "Year", ["2021", "2022", "2023", "2024", "2025"],
         ["Published", "Sold"], "hundred books"),
        ("Number of applications received and approved for a crop-insurance scheme", "Month",
         ["January", "February", "March", "April", "May"], ["Received", "Approved"], "applications"),
        ("Exports and imports (₹ crore) of a company", "Year", ["2021", "2022", "2023", "2024", "2025"],
         ["Exports", "Imports"], "₹ crore"),
        ("Number of men and women visitors to a trade fair", "Day",
         ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5"], ["Men", "Women"], "visitors"),
        ("Income and expenditure (₹ lakh) of a cooperative society", "Year", ["2021", "2022", "2023", "2024", "2025"],
         ["Income", "Expenditure"], "₹ lakh"),
    ]

    def di_table(self, ctx_i):
        rng = self.rng
        title, rl, rows, cols, unit = self.TABLE_CTX[ctx_i]
        for _ in range(500):
            data = [[rng.choice(range(120, 620, 20)) for _ in cols] for _ in rows]
            tots = [sum(r) for r in data]
            if len(set(tots)) == 5 and len({c for r in data for c in r}) > 10:
                break
        table = dict(caption=title, headers=[rl] + cols, rows=[[r] + [str(v) for v in d] for r, d in zip(rows, data)])
        passage = f"Study the following table carefully and answer the questions. The table shows the {title[0].lower() + title[1:]}."
        T = "Data Interpretation – Table"
        st = "Table DI"
        kw = dict(passage=passage, table=table, set_title=st)
        # 1 ratio
        a, b, c, d = rng.sample(range(5), 4)
        x, y = rng.sample(range(3), 2)
        num, den = data[a][x] + data[b][x], data[c][y] + data[d][y]
        g = math.gcd(num, den)
        ans = f"{num // g} : {den // g}"
        wrong = set()
        for dn, dd in [(1, 0), (0, 1), (1, 1), (2, 1), (-1, 1), (1, 2), (1, -1)]:
            cand = f"{num // g + dn} : {den // g + dd}"
            if cand != ans and num // g + dn > 0 and den // g + dd > 0 and math.gcd(num // g + dn, den // g + dd) == 1:
                wrong.add(cand)
        self.add(QUANT, T, "Easy",
                 f"What is the ratio of the total {cols[x]} figure of {rows[a]} and {rows[b]} together to the total {cols[y]} figure of {rows[c]} and {rows[d]} together?",
                 ans, rng.sample(sorted(wrong), 3),
                 f"({data[a][x]} + {data[b][x]}) : ({data[c][y]} + {data[d][y]}) = {num} : {den} = {ans}.", **kw)
        # 2 average
        x = rng.randrange(3)
        s = sum(r[x] for r in data)
        avg = F(s, 5)
        self.add(QUANT, T, "Easy", f"What is the average {cols[x]} figure of all five {rl.lower()}{'es' if rl.endswith('h') else 's'}?",
                 avg, self.near(avg), f"Sum = {' + '.join(str(r[x]) for r in data)} = {s}; average = {s} ÷ 5 = {fmt(avg)}.", **kw)
        # 3 percent more (approx)
        order = sorted(range(5), key=lambda i: tots[i])
        hi, lo = order[rng.randint(3, 4)], order[rng.randint(0, 1)]
        pct = round((tots[hi] - tots[lo]) / tots[lo] * 100)
        self.add(QUANT, T, "Medium",
                 f"The total of {rows[hi]} (all three {'columns' if True else ''}) is approximately what percent more than the total of {rows[lo]}?",
                 f"{pct}%", [f"{pct + d}%" for d in rng.sample([-12, -8, -6, 6, 8, 12], 3)],
                 f"Totals: {rows[hi]} = {tots[hi]}, {rows[lo]} = {tots[lo]}. ({tots[hi]} − {tots[lo]}) ÷ {tots[lo]} × 100 ≈ {pct}%.", **kw)
        # 4 difference of column totals
        x, y = rng.sample(range(3), 2)
        sx, sy = sum(r[x] for r in data), sum(r[y] for r in data)
        diff = abs(sx - sy)
        if diff == 0:
            x, y = 0, 1
            sx, sy = sum(r[0] for r in data), sum(r[1] for r in data)
            diff = abs(sx - sy)
        self.add(QUANT, T, "Medium",
                 f"What is the difference between the total {cols[x]} figure and the total {cols[y]} figure of all five {rl.lower()}{'es' if rl.endswith('h') else 's'} together?",
                 diff, self.near(diff, unit=20) if diff > 60 else [diff + 20, diff + 40, diff + 60],
                 f"Total {cols[x]} = {sx}; total {cols[y]} = {sy}; difference = {diff}.", **kw)
        # 5 percent of
        a, b = rng.sample(range(5), 2)
        x, y = rng.sample(range(3), 2)
        p = F(data[a][x] * 100, data[b][y])
        pv = round(float(p), 2)
        self.add(QUANT, T, "Hard",
                 f"The {cols[x]} figure of {rows[a]} is approximately what percent of the {cols[y]} figure of {rows[b]}?",
                 f"{round(pv)}%", [f"{round(pv) + d}%" for d in rng.sample([-15, -10, -5, 5, 10, 15], 3)],
                 f"{data[a][x]} ÷ {data[b][y]} × 100 ≈ {fmt(pv)}%" + (f" ≈ {round(pv)}%." if fmt(pv) != str(round(pv)) else "."), **kw)

    def di_bar(self, ctx_i):
        rng = self.rng
        title, rl, rows, series, unit = self.BAR_CTX[ctx_i]
        for _ in range(1000):
            s1 = [rng.choice(range(200, 650, 25)) for _ in rows]
            s2 = [v - rng.choice(range(25, min(200, v // 2), 25)) for v in s1]
            gaps = [a - b for a, b in zip(s1, s2)]
            if gaps.count(max(gaps)) == 1 and len(set(s1)) == 5:
                break
        table = dict(caption=f"Bar graph data: {title}", headers=[rl] + series,
                     rows=[[r, str(a), str(b)] for r, a, b in zip(rows, s1, s2)])
        passage = (f"The following bar graph data shows the {title[0].lower() + title[1:]} over five "
                   f"{rl.lower()}s" + ("" if "(" in title else f" (values in {unit})") + ". Study it carefully and answer the questions.")
        T = "Data Interpretation – Bar Graph"
        st = "Bar Graph DI"
        kw = dict(passage=passage, table=table, set_title=st)
        gi = gaps.index(max(gaps))
        self.add(QUANT, T, "Easy", f"In which {rl.lower()} was the difference between {series[0]} and {series[1]} the maximum?",
                 rows[gi], self.pick(rows, rows[gi]),
                 "Differences: " + ", ".join(f"{r} {g}" for r, g in zip(rows, gaps)) + f". Maximum in {rows[gi]}.", **kw)
        i, j = sorted(rng.sample(range(5), 2))
        ch = F(s1[j] - s1[i], s1[i]) * 100
        word = "increase" if ch > 0 else "decrease"
        v = round(abs(float(ch)), 2)
        self.add(QUANT, T, "Medium", f"What is the approximate percentage {word} in {series[0]} from {rows[i]} to {rows[j]}?",
                 f"{round(v)}%", [f"{round(v) + d}%" for d in rng.sample([-9, -6, -4, 4, 6, 9], 3)],
                 f"|{s1[j]} − {s1[i]}| ÷ {s1[i]} × 100 ≈ {fmt(v)}% ≈ {round(v)}%.", **kw)
        avg = F(sum(s2), 5)
        self.add(QUANT, T, "Easy", f"What is the average {series[1]} figure over all five {rl.lower()}s?",
                 avg, self.near(avg), f"({' + '.join(map(str, s2))}) ÷ 5 = {sum(s2)} ÷ 5 = {fmt(avg)}.", **kw)
        a, b = rng.sample(range(5), 2)
        c, d = rng.sample(range(5), 2)
        num, den = s1[a] + s1[b], s2[c] + s2[d]
        g = math.gcd(num, den)
        ans = f"{num // g} : {den // g}"
        wrong = set()
        for dn, dd in [(1, 0), (0, 1), (1, 1), (2, 1), (-1, 1), (1, 2), (1, -1), (3, 2)]:
            x, y = num // g + dn, den // g + dd
            if x > 0 and y > 0 and math.gcd(x, y) == 1 and f"{x} : {y}" != ans:
                wrong.add(f"{x} : {y}")
        self.add(QUANT, T, "Medium",
                 f"What is the ratio of the total {series[0]} in {rows[a]} and {rows[b]} to the total {series[1]} in {rows[c]} and {rows[d]}?",
                 ans, rng.sample(sorted(wrong), 3), f"({s1[a]} + {s1[b]}) : ({s2[c]} + {s2[d]}) = {num} : {den} = {ans}.", **kw)
        tot1, tot2 = sum(s1), sum(s2)
        p = F(tot2 * 100, tot1)
        pv = round(float(p), 2)
        self.add(QUANT, T, "Hard",
                 f"The total {series[1]} over all five {rl.lower()}s is approximately what percent of the total {series[0]}?",
                 f"{round(pv)}%", [f"{round(pv) + d}%" for d in rng.sample([-12, -7, -4, 4, 7, 12], 3)],
                 f"{tot2} ÷ {tot1} × 100 ≈ {fmt(pv)}% ≈ {round(pv)}%.", **kw)

    # ── Arithmetic (10) ─────────────────────────────────────────────────
    def arithmetic(self, count=10):
        rng = self.rng
        fns = [self._a_profit, self._a_train, self._a_ages, self._a_cisi, self._a_work, self._a_salary,
               self._a_boat, self._a_mixture, self._a_average, self._a_partner, self._a_pipes, self._a_si,
               self._a_mensuration, self._a_probability, self._a_income]
        for f in rng.sample(fns, count):
            for _ in range(200):
                r = f(rng)
                if r:
                    break
            topic, diff, text, ans, dist, why = r
            self.add(QUANT, f"Arithmetic – {topic}", diff, text, ans, dist, why)

    def _a_profit(self, rng):
        cp = rng.choice(range(400, 2400, 100))
        m, d = rng.choice([20, 25, 30, 40, 50]), rng.choice([10, 12, 15, 20, 25])
        mp = F(cp) * (100 + m) / 100
        sp = mp * (100 - d) / 100
        pr = sp - cp
        if pr <= 0 or sp.denominator != 1 or mp.denominator != 1:
            return None
        return ("Profit, Loss & Discount", "Medium",
                f"A shopkeeper marks an article {m}% above its cost price and then allows a discount of {d}% on the "
                f"marked price. If he earns a profit of ₹{fmt(pr)}, what is the cost price of the article?",
                f"₹{cp}", [f"₹{cp + k}" for k in rng.sample([-200, -100, 100, 200, 300], 3)],
                f"Let CP = 100: MP = {100 + m}, SP = {100 + m} × {(100 - d) / 100:g} = {fmt(F(100 + m) * (100 - d) / 100)}, "
                f"profit = {fmt(F(100 + m) * (100 - d) / 100 - 100)}% of CP. CP = {fmt(pr)} ÷ {fmt((F(100 + m) * (100 - d) / 100 - 100) / 100)} = ₹{cp}.")

    def _a_train(self, rng):
        v = rng.choice([36, 54, 72, 90, 108])
        ms = v * 5 // 18
        L = rng.choice(range(120, 400, 20))
        t = rng.randint(15, 40)
        P = ms * t - L
        if P < 100 or P > 600:
            return None
        return ("Speed, Time & Distance", "Medium",
                f"A train {L} m long, running at {v} km/h, crosses a platform completely in {t} seconds. What is the length of the platform?",
                f"{P} m", [f"{P + k} m" for k in rng.sample([-60, -40, -20, 20, 40, 60], 3)],
                f"{v} km/h = {v} × 5/18 = {ms} m/s. Distance in {t} s = {ms * t} m = train + platform, so platform = {ms * t} − {L} = {P} m.")

    def _a_ages(self, rng):
        a, b = rng.choice([(3, 4), (4, 5), (5, 7), (2, 3), (5, 6), (7, 9)])
        k, n = rng.randint(4, 9), rng.choice([4, 5, 6, 8, 10])
        A, B = a * k, b * k
        g = math.gcd(A + n, B + n)
        c, d = (A + n) // g, (B + n) // g
        if (c, d) == (a, b) or c > 20:
            return None
        return ("Ages", "Medium",
                f"The present ages of P and Q are in the ratio {a} : {b}. After {n} years, the ratio of their ages will be "
                f"{c} : {d}. What is the present age of Q?",
                f"{B} years", [f"{B + x} years" for x in rng.sample([-6, -4, -2, 2, 4, 6], 3)],
                f"Let ages be {a}x and {b}x. ({a}x + {n}) : ({b}x + {n}) = {c} : {d} → {d}({a}x + {n}) = {c}({b}x + {n}) "
                f"→ x = {k}. Q = {b} × {k} = {B} years.")

    def _a_cisi(self, rng):
        r = rng.choice([5, 8, 10, 12, 15, 20])
        P = rng.choice(range(2000, 20000, 500))
        diff = F(P * r * r, 10000)
        if diff.denominator != 1:
            return None
        return ("Simple & Compound Interest", "Medium",
                f"The difference between the compound interest (compounded annually) and the simple interest on a sum for "
                f"2 years at {r}% per annum is ₹{fmt(diff)}. What is the sum?",
                f"₹{fmt(P)}", [f"₹{fmt(P + k)}" for k in rng.sample([-1000, -500, 500, 1000, 1500], 3)],
                f"For 2 years, CI − SI = P × (r/100)² → {fmt(diff)} = P × ({r}/100)² → P = ₹{fmt(P)}.")

    def _a_work(self, rng):
        a, b = rng.sample([10, 12, 15, 18, 20, 24, 30, 36], 2)
        x = rng.randint(2, 5)
        done = F(x, a) + F(x, b)
        if done >= 1:
            return None
        rest = (1 - done) * a
        if rest.denominator != 1:
            return None
        total = x + rest
        return ("Time & Work", "Medium",
                f"A can complete a piece of work in {a} days and B can complete it in {b} days. They work together for {x} "
                f"days, after which B leaves. In how many days in total will the work be completed?",
                f"{fmt(total)} days", [f"{fmt(total + k)} days" for k in rng.sample([-2, -1, 1, 2, 3], 3)],
                f"In {x} days together they finish {x}/{a} + {x}/{b} = {done.numerator}/{done.denominator} of the work. "
                f"A finishes the remaining {1 - done} in {fmt(rest)} days. Total = {x} + {fmt(rest)} = {fmt(total)} days.")

    def _a_salary(self, rng):
        S = rng.choice(range(20000, 80000, 2000))
        p1, p2, p3 = rng.choice([20, 25, 30]), rng.choice([20, 25, 40, 50]), rng.choice([10, 20, 25])
        r1 = F(S) * (100 - p1) / 100
        r2 = r1 * (100 - p2) / 100
        sav = r2 * (100 - p3) / 100
        if sav.denominator != 1:
            return None
        return ("Percentage", "Easy",
                f"Ravi spends {p1}% of his monthly salary on rent, {p2}% of the remaining on food and {p3}% of what is then "
                f"left on travel. He saves the rest, which is ₹{fmt(sav)}. What is his monthly salary?",
                f"₹{fmt(S)}", [f"₹{fmt(S + k)}" for k in rng.sample([-4000, -2000, 2000, 4000, 6000], 3)],
                f"Saving = S × {(100 - p1) / 100:g} × {(100 - p2) / 100:g} × {(100 - p3) / 100:g} = {fmt(sav)} → S = ₹{fmt(S)}.")

    def _a_boat(self, rng):
        b, s = rng.randint(8, 20), rng.randint(2, 6)
        t1, t2 = rng.randint(2, 6), rng.randint(2, 6)
        D1, D2 = (b + s) * t1, (b - s) * t2
        return ("Boats & Streams", "Easy",
                f"A boat covers {D1} km downstream in {t1} hours and {D2} km upstream in {t2} hours. What is the speed of "
                f"the boat in still water?",
                f"{b} km/h", [f"{b + k} km/h" for k in rng.sample([-3, -2, -1, 1, 2, 3], 3)],
                f"Downstream speed = {D1} ÷ {t1} = {b + s} km/h; upstream speed = {D2} ÷ {t2} = {b - s} km/h. "
                f"Boat speed = ({b + s} + {b - s}) ÷ 2 = {b} km/h.")

    def _a_mixture(self, rng):
        m, w = rng.choice([(3, 1), (4, 1), (5, 3), (7, 3), (5, 2), (3, 2)])
        T = (m + w) * rng.randint(6, 16)
        x = rng.choice([5, 8, 10, 12, 15, 20])
        if x >= T // 2:
            return None
        milk = F(m * T, m + w)
        water = F(w * T, m + w)
        milk2 = milk - milk * x / T
        water2 = water - water * x / T + x
        if milk2.denominator != 1 or water2.denominator != 1:
            return None
        g = math.gcd(int(milk2), int(water2))
        ans = f"{int(milk2) // g} : {int(water2) // g}"
        a, b = int(milk2) // g, int(water2) // g
        cands = [(a + 1, b), (a, b + 1), (m, w + 1), (a - 1, b + 1), (a + 2, b + 1), (a + 1, b + 2), (m, w)]
        wrong = [f"{p} : {q}" for p, q in dict.fromkeys(cands)
                 if p > 0 and q > 0 and p != q and math.gcd(p, q) == 1 and f"{p} : {q}" != ans][:3]
        if len(wrong) < 3:
            return None
        return ("Mixture & Alligation", "Hard",
                f"A container has {T} litres of a mixture of milk and water in the ratio {m} : {w}. {x} litres of the "
                f"mixture is taken out and replaced with {x} litres of water. What is the new ratio of milk to water?",
                ans, wrong,
                f"Milk = {fmt(milk)} L, water = {fmt(water)} L. Removing {x} L takes out milk and water in ratio {m} : {w}: "
                f"milk left {fmt(milk2)} L, water = {fmt(water - water * x / T)} + {x} = {fmt(water2)} L. Ratio = {ans}.")

    def _a_average(self, rng):
        n = rng.randint(8, 15)
        A = rng.randint(30, 70)
        B = A + rng.choice([-3, -2, -1, 1, 2, 3])
        X = n * A - (n - 1) * B
        if X <= 0:
            return None
        return ("Average", "Medium",
                f"The average of {n} numbers is {A}. If one number is removed, the average of the remaining numbers becomes "
                f"{B}. What is the number that was removed?",
                X, self.near(X),
                f"Sum of {n} numbers = {n} × {A} = {n * A}; sum of {n - 1} numbers = {n - 1} × {B} = {(n - 1) * B}. "
                f"Removed number = {n * A} − {(n - 1) * B} = {X}.")

    def _a_partner(self, rng):
        x, y = rng.choice(range(20000, 80000, 5000)), rng.choice(range(20000, 80000, 5000))
        m = rng.choice([2, 3, 4, 6])
        sa, sb = x * 12, y * (12 - m)
        g = math.gcd(sa, sb)
        ra, rb = sa // g, sb // g
        if ra + rb > 40:
            return None
        P = (ra + rb) * rng.choice([500, 600, 800, 1000, 1200])
        share = F(P * rb, ra + rb)
        return ("Partnership", "Hard",
                f"A starts a business with ₹{fmt(x)}. After {m} months, B joins with ₹{fmt(y)}. At the end of the year, the "
                f"total profit is ₹{fmt(P)}. What is B's share of the profit?",
                f"₹{fmt(share)}", [f"₹{fmt(share + k)}" for k in rng.sample([-1000, -500, 500, 1000, 1500], 3) if share + k > 0][:3],
                f"Ratio of capital × time = {fmt(x)} × 12 : {fmt(y)} × {12 - m} = {ra} : {rb}. "
                f"B's share = {fmt(P)} × {rb}/{ra + rb} = ₹{fmt(share)}.")

    def _a_pipes(self, rng):
        a, b, c = rng.choice([(10, 15, 30), (12, 15, 20), (12, 24, 16), (20, 30, 60), (6, 12, 8), (15, 20, 12), (10, 12, 15)])
        rate = F(1, a) + F(1, b) - F(1, c)
        if rate <= 0:
            return None
        t = 1 / rate
        if t.denominator != 1:
            return None
        return ("Pipes & Cisterns", "Medium",
                f"Pipes A and B can fill a tank in {a} hours and {b} hours respectively, while pipe C can empty the full tank "
                f"in {c} hours. If all three pipes are opened together, in how many hours will the empty tank be filled?",
                f"{fmt(t)} hours", [f"{fmt(t + k)} hours" for k in rng.sample([-2, -1, 1, 2, 3], 3) if t + k > 0][:3],
                f"Net rate = 1/{a} + 1/{b} − 1/{c} = {rate.numerator}/{rate.denominator} per hour, so time = {fmt(t)} hours.")

    def _a_si(self, rng):
        P = rng.choice(range(4000, 20000, 1000))
        r = rng.choice([4, 5, 6, 8, 10, 12])
        t1, t2 = rng.sample([2, 3, 4, 5, 6], 2)
        t1, t2 = min(t1, t2), max(t1, t2)
        A1, A2 = P + P * r * t1 // 100, P + P * r * t2 // 100
        if (P * r * t1) % 100 or (P * r * t2) % 100:
            return None
        return ("Simple Interest", "Easy",
                f"A sum of money amounts to ₹{fmt(A1)} in {t1} years and to ₹{fmt(A2)} in {t2} years at simple interest. "
                f"What is the rate of interest per annum?",
                f"{r}%", [f"{r + k}%" for k in rng.sample([-2, -1, 1, 2, 3], 3) if r + k > 0][:3],
                f"Interest for {t2 - t1} years = {fmt(A2)} − {fmt(A1)} = {fmt(A2 - A1)}, so one year's interest = {fmt((A2 - A1) // (t2 - t1))}. "
                f"Principal = {fmt(A1)} − {t1} × {fmt((A2 - A1) // (t2 - t1))} = {fmt(P)}. Rate = {fmt((A2 - A1) // (t2 - t1))} ÷ {fmt(P)} × 100 = {r}%.")

    def _a_mensuration(self, rng):
        r = rng.choice([7, 14, 21, 28, 35])
        C = F(44 * r, 7)
        side = C / 4
        area = side * side
        return ("Mensuration", "Medium",
                f"The perimeter of a square is equal to the circumference of a circle of radius {r} cm. What is the area of "
                f"the square? (Use π = 22/7)",
                f"{fmt(area)} cm²", [f"{fmt(area + k)} cm²" for k in rng.sample([-44, -22, 22, 44, 66], 3)],
                f"Circumference = 2 × 22/7 × {r} = {fmt(C)} cm. Side of square = {fmt(C)} ÷ 4 = {fmt(side)} cm; area = {fmt(area)} cm².")

    def _a_probability(self, rng):
        r, g, b = rng.randint(2, 6), rng.randint(2, 6), rng.randint(2, 6)
        n = r + g + b
        tot = n * (n - 1) // 2
        same = r * (r - 1) // 2 + g * (g - 1) // 2 + b * (b - 1) // 2
        p = F(same, tot)
        alts = {F(same + 1, tot), F(same, tot + n), F(r * (r - 1) // 2, tot), F(same - 1, tot) if same > 1 else F(1, n)}
        alts = [mixed(a) for a in alts if a != p]
        if len(set(alts)) < 3:
            return None
        return ("Probability", "Hard",
                f"A bag contains {r} red, {g} green and {b} blue balls. Two balls are drawn at random. What is the "
                f"probability that both balls are of the same colour?",
                mixed(p), rng.sample(sorted(set(alts)), 3),
                f"Total ways = {n}C2 = {tot}. Same colour = {r}C2 + {g}C2 + {b}C2 = {same}. Probability = {same}/{tot}" + ("." if mixed(p) == f"{same}/{tot}" else f" = {mixed(p)}."))

    def _a_income(self, rng):
        a, b, c, d = rng.choice([(5, 4, 3, 2), (7, 5, 5, 3), (4, 3, 3, 2), (9, 7, 7, 5), (6, 5, 4, 3), (8, 5, 5, 2)])
        # a - b == c - d  =>  equal savings with the same multiplier k
        assert a - b == c - d
        k = rng.choice(range(1000, 6000, 500))
        S = (a - c) * k
        return ("Ratio & Proportion", "Medium",
                f"The incomes of A and B are in the ratio {a} : {b} and their expenditures are in the ratio {c} : {d}. "
                f"If each of them saves ₹{fmt(S)}, what is A's income?",
                f"₹{fmt(a * k)}", [f"₹{fmt(a * k + x)}" for x in rng.sample([-2000, -1000, 1000, 2000, 3000], 3)],
                f"Let incomes be {a}x, {b}x and expenditures {c}y, {d}y. {a}x − {c}y = {b}x − {d}y gives x = y "
                f"(as {a} − {b} = {c} − {d}), so ({a} − {c})x = {fmt(S)} → x = {fmt(k)}. A's income = {a} × {fmt(k)} = ₹{fmt(a * k)}.")


# ════════════════════════════════════════════════════════════════════════
#  Set plans
# ════════════════════════════════════════════════════════════════════════
NAME_POOL = ["Aman", "Bhavna", "Chirag", "Divya", "Esha", "Farhan", "Gita", "Harsh", "Isha", "Jatin", "Kiran",
             "Lata", "Mohit", "Nisha", "Om", "Pooja", "Rahul", "Sneha", "Tarun", "Usha", "Varun", "Yamini"]
LETTER_POOL = list("ABCDEFGHJKLMNOPQRSTUVWXYZ")
ATTRS = {
    "box": ["Red", "Blue", "Green", "Yellow", "White", "Black", "Pink", "Orange", "Grey", "Brown"],
    "floor": ["Apple", "Mango", "Banana", "Guava", "Papaya", "Cherry", "Grapes", "Litchi", "Orange", "Kiwi"],
    "day": ["Pune", "Delhi", "Agra", "Surat", "Patna", "Indore", "Jaipur", "Kochi", "Ranchi", "Nagpur"],
    "month": ["Red", "Blue", "Green", "Yellow", "White", "Black", "Pink", "Violet", "Orange", "Brown"],
    "row": ["Cricket", "Hockey", "Tennis", "Chess", "Kabaddi", "Football", "Badminton", "Carrom", "Golf", "Boxing"],
}

PLANS = {
    2: dict(seed=2026_0202, p1="day", p2="square", p3="box", cmp="height", table=0, bar=0),
    3: dict(seed=2026_0303, p1="floor", p2="circle", p3="month", cmp="marks", table=1, bar=1),
    4: dict(seed=2026_0404, p1="box", p2="row", p3="day", cmp="weight", table=2, bar=2),
    5: dict(seed=2026_0505, p1="month", p2="square", p3="floor", cmp="height", table=3, bar=3),
    6: dict(seed=2026_0606, p1="row", p2="circle", p3="box", cmp="marks", table=4, bar=5),
}


def build(set_no):
    plan = PLANS[set_no]
    b = SetBuilder(set_no, plan["seed"])
    rng = b.rng

    def people(k, letters=False):
        return sorted(rng.sample(LETTER_POOL if letters else NAME_POOL, k))

    def linear(kind):
        ppl = people(7, letters=(kind == "box"))
        b.linear_puzzle(kind, ppl, rng.sample(ATTRS[kind], 7))

    def seat(kind):
        b.seating_puzzle(people(8, letters=True), square=(kind == "square"))

    def puzzle(kind):
        (seat if kind in ("square", "circle") else linear)(kind)

    # Reasoning (same order as Set 1)
    b.inequalities(4)
    b.syllogisms(4)
    puzzle(plan["p1"])
    b.alnum_series()
    puzzle(plan["p2"])
    b.coding()
    puzzle(plan["p3"])
    b.direction()
    b.comparison(people(6), plan["cmp"])
    b.blood()
    b.number_based()
    # Numerical Ability
    b.simplification(8)
    b.approximation(7)
    b.number_series()
    b.di_table(plan["table"])
    b.di_bar(plan["bar"])
    b.arithmetic(10)

    qs = b.questions
    assert len(qs) == 80, len(qs)
    assert sum(q["subject"] == REASONING for q in qs) == 40, sum(q["subject"] == REASONING for q in qs)
    for i, q in enumerate(qs, 1):
        q["id"] = f"rrb-oa-s{set_no}-q{i}"
        assert len(q["options"]) == 4 and len(set(q["options"])) == 4, q
        assert 0 <= q["answer"] < 4
    return qs


if __name__ == "__main__":
    import sys
    for s in (map(int, sys.argv[1:]) if len(sys.argv) > 1 else PLANS):
        qs = build(s)
        from collections import Counter
        print(f"Set {s}: {len(qs)} questions; answers", Counter("ABCD"[q['answer']] for q in qs),
              "difficulty", Counter(q["difficulty"] for q in qs))
