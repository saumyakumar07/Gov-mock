"""Brute-force checkers used to guarantee every reasoning set has exactly one
valid answer. Each checker raises AssertionError if a set is ambiguous."""

from itertools import permutations, product


def solve_linear(people, attrs, clues):
    """people/attrs placed on levels 1..n. clues: list of f(pos, att) -> bool
    where pos[person] = level and att[person] = attribute.
    Returns list of all solutions as (pos, att)."""
    n = len(people)
    sols = []
    for p in permutations(range(1, n + 1)):
        pos = dict(zip(people, p))
        # quick pre-filter: clues that only use pos are tried with att=None
        ok = True
        for c in clues:
            try:
                if not c(pos, None):
                    ok = False
                    break
            except (TypeError, AttributeError):
                pass  # clue needs attributes
        if not ok:
            continue
        for a in permutations(attrs) if attrs else [None]:
            att = dict(zip(people, a)) if attrs else None
            if all(c(pos, att) for c in clues):
                sols.append((pos, att))
    return sols


def solve_circle(people, clues):
    """8 people around a circle facing the centre. Seat index increases
    clockwise. For someone facing the centre, LEFT = clockwise (+1) and
    RIGHT = anticlockwise (-1). The first person is fixed at seat 0 to remove
    rotations."""
    n = len(people)
    sols = []
    first, rest = people[0], people[1:]
    for p in permutations(range(1, n)):
        seat = {first: 0, **dict(zip(rest, p))}
        if all(c(seat) for c in clues):
            sols.append(seat)
    return sols


def solve_order(people, clues):
    """Rank 1 = heaviest."""
    sols = []
    for p in permutations(range(1, len(people) + 1)):
        rank = dict(zip(people, p))
        if all(c(rank) for c in clues):
            sols.append(rank)
    return sols


# ── Syllogism model checker (3 terms, Venn regions, existential import) ──
def _models(terms):
    regions = list(product([0, 1], repeat=len(terms)))[1:]  # skip "in no set"
    for occ in product([0, 1], repeat=len(regions)):
        filled = [r for r, o in zip(regions, occ) if o]
        if all(any(r[i] for r in filled) for i in range(len(terms))):  # each term non-empty
            yield filled


def _holds(stmt, filled, idx):
    kind, a, b = stmt
    ia, ib = idx[a], idx[b]
    if kind == "all":
        return not any(r[ia] and not r[ib] for r in filled)
    if kind == "no":
        return not any(r[ia] and r[ib] for r in filled)
    if kind == "some":
        return any(r[ia] and r[ib] for r in filled)
    if kind == "some_not":
        return any(r[ia] and not r[ib] for r in filled)
    raise ValueError(kind)


def syllogism(terms, statements, conclusion):
    """conclusion = (kind, a, b, mode) with mode 'definite' or 'possible'."""
    idx = {t: i for i, t in enumerate(terms)}
    kind, a, b, mode = conclusion
    valid = [m for m in _models(terms) if all(_holds(s, m, idx) for s in statements)]
    assert valid, "statements are contradictory"
    if mode == "definite":
        return all(_holds((kind, a, b), m, idx) for m in valid)
    return any(_holds((kind, a, b), m, idx) for m in valid)


# ── Inequality checker ──
def inequality(variables, statements, conclusion):
    """statements: list of (x, op, y). Conclusion definitely true iff it holds
    in every integer assignment satisfying the statements."""
    ops = {
        ">": lambda x, y: x > y, "<": lambda x, y: x < y,
        ">=": lambda x, y: x >= y, "<=": lambda x, y: x <= y,
        "=": lambda x, y: x == y,
    }
    seen_valid = False
    for vals in product(range(len(variables) + 2), repeat=len(variables)):
        env = dict(zip(variables, vals))
        if all(ops[o](env[x], env[y]) for x, o, y in statements):
            seen_valid = True
            x, o, y = conclusion
            if not ops[o](env[x], env[y]):
                return False
    assert seen_valid
    return True


def coding_unique(sentences):
    """sentences: list of (words, codes). Returns the unique word->code map or
    raises if any word's code cannot be determined."""
    words = sorted({w for ws, _ in sentences for w in ws})
    codes = sorted({c for _, cs in sentences for c in cs})
    assert len(words) == len(codes)
    sols = []
    for perm in permutations(codes):
        m = dict(zip(words, perm))
        if all({m[w] for w in ws} == set(cs) for ws, cs in sentences):
            sols.append(m)
    assert len(sols) == 1, f"coding ambiguous: {len(sols)} solutions"
    return sols[0]
