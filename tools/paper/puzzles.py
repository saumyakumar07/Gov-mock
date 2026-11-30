"""
Puzzle engine for the generated practice sets.

A puzzle is a set of items (persons, plus optionally one attribute group such
as colours or subjects) that are each assigned a distinct position. Clues are
predicates over positions. Clues are drawn at random from statements that are
TRUE for a random hidden arrangement, and kept only while they add information,
until a brute-force backtracking search proves that exactly ONE arrangement
satisfies them. Every question is then read off that unique arrangement.
"""

from collections import defaultdict


class Engine:
    """Backtracking solution counter over permutation groups."""

    def __init__(self, n, groups, fixed=None):
        # groups: list of lists of item names; every group is a permutation of 0..n-1
        # fixed: {item: allowed positions} (used to break rotational symmetry)
        self.n = n
        self.groups = groups
        self.items = [it for g in groups for it in g]
        self.group_of = {it: gi for gi, g in enumerate(groups) for it in g}
        self.fixed = fixed or {}
        self.idx = {it: i for i, it in enumerate(self.items)}

    def count(self, clues, cap=2):
        by_last = defaultdict(list)
        for its, fn in clues:
            last = max(its, key=self.idx.get)
            by_last[last].append((its, fn))
        pos = {}
        used = [set() for _ in self.groups]
        found = [0]
        items = self.items

        def rec(k):
            if found[0] >= cap:
                return
            if k == len(items):
                found[0] += 1
                return
            it = items[k]
            g = self.group_of[it]
            dom = self.fixed.get(it, range(self.n))
            for v in dom:
                if v in used[g]:
                    continue
                pos[it] = v
                if all(fn(*[pos[x] for x in its]) for its, fn in by_last[it]):
                    used[g].add(v)
                    rec(k + 1)
                    used[g].discard(v)
                del pos[it]

        rec(0)
        return found[0]


def select_clues(engine, pool, rng, anchors=(), max_keep=12, caps=None):
    """pool: list of dicts {its, fn, text, kind} TRUE in the hidden solution.
    Returns a list of clues giving a unique solution."""
    caps = dict(caps or {})
    chosen = list(anchors)
    used_kind = defaultdict(int)
    for c in chosen:
        used_kind[c["kind"]] += 1
    pool = pool[:]
    rng.shuffle(pool)

    def cl(cs):
        return [(c["its"], c["fn"]) for c in cs]

    for c in pool:
        if engine.count(cl(chosen)) == 1:
            break
        if used_kind[c["kind"]] >= caps.get(c["kind"], 99):
            continue
        # skip clues already implied by the chosen ones
        neg = (c["its"], (lambda f: (lambda *a: not f(*a)))(c["fn"]))
        if engine.count(cl(chosen) + [neg], cap=1) == 0:
            continue
        chosen.append(c)
        used_kind[c["kind"]] += 1
    if engine.count(cl(chosen)) != 1:
        return None
    # prune redundant clues (keep anchors) while the list is long
    i = len(chosen) - 1
    while i >= len(anchors) and len(chosen) > max_keep:
        trial = chosen[:i] + chosen[i + 1:]
        if engine.count(cl(trial)) == 1:
            chosen = trial
        i -= 1
    assert engine.count(cl(chosen)) == 1
    return chosen


def solve_unique(engine, clues):
    """Return the single solution as {item: pos}."""
    sols = []
    by = [(c["its"], c["fn"]) for c in clues]
    # simple re-run that records the solution
    n = engine.n
    items = engine.items
    pos = {}
    used = [set() for _ in engine.groups]
    by_last = defaultdict(list)
    for its, fn in by:
        by_last[max(its, key=engine.idx.get)].append((its, fn))

    def rec(k):
        if k == len(items):
            sols.append(dict(pos))
            return
        it = items[k]
        g = engine.group_of[it]
        for v in engine.fixed.get(it, range(n)):
            if v in used[g]:
                continue
            pos[it] = v
            if all(fn(*[pos[x] for x in its]) for its, fn in by_last[it]):
                used[g].add(v)
                rec(k + 1)
                used[g].discard(v)
            del pos[it]

    rec(0)
    assert len(sols) == 1, len(sols)
    return sols[0]
