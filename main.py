# Tiny checkers engine (MIT): deterministic 4 KB checkers engine for
# make.fun's tiny-checkers-01-run-20261201. Day-1 skeleton: env client +
# own move generator + 1-ply greedy choice. Day 2 adds fixed-node
# alpha-beta search with capture quiescence. No clock, no randomness,
# no model calls: the same position always gets the same move.

import json
import os
import sys
import urllib.error
import urllib.request

ENV = os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")
F = "abcdefgh"


def sq(i):
    """Square name for dark-square index i (0..31)."""
    r = i // 4
    return F[(i % 4) * 2 + r % 2] + str(r + 1)


def idx(f, r):
    """Dark-square index for file f (0..7) and rank r (0..7)."""
    return r * 4 + (f - r % 2) // 2


def at(name):
    """Dark-square index for a square name like 'c3'."""
    return idx(ord(name[0]) - 97, int(name[1]) - 1)


def post(p, b):
    """POST a JSON body to the env and return its JSON answer."""
    req = urllib.request.Request(ENV + p, data=json.dumps(b).encode(),
                                 headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        sys.exit(f"{p}: HTTP {e.code} {e.read().decode(errors='replace')}")


def jumps(b, i, side, path):
    """All multi-jump continuations from square i; crowning ends the move."""
    out = []
    piece = b[i]
    king = piece.isupper()
    r, f = i // 4, (i % 4) * 2 + (i // 4) % 2
    if king:
        dirs = ((-1, -1), (1, -1), (-1, 1), (1, 1))
    elif side == "b":
        dirs = ((-1, 1), (1, 1))
    else:
        dirs = ((-1, -1), (1, -1))
    for df, dr in dirs:
        lf, lr = f + 2 * df, r + 2 * dr
        if not (0 <= lf < 8 and 0 <= lr < 8):
            continue
        m = idx(f + df, r + dr)
        if b[m] == "." or b[m].lower() == side:
            continue
        land = idx(lf, lr)
        if b[land] != ".":
            continue
        nb = b[:]
        nb[land] = nb[i]
        nb[i] = "."
        nb[m] = "."
        crown = (not king) and ((lr == 7 and side == "b") or
                                (lr == 0 and side == "w"))
        if crown:
            nb[land] = piece.upper()
            out.append(path + [land])
        else:
            rest = jumps(nb, land, side, path + [land])
            out.extend(rest if rest else [path + [land]])
    return out


def steps(b, i, side):
    """Single-square non-capture moves from square i."""
    out = []
    piece = b[i]
    r, f = i // 4, (i % 4) * 2 + (i // 4) % 2
    if piece.isupper():
        dirs = ((-1, -1), (1, -1), (-1, 1), (1, 1))
    elif side == "b":
        dirs = ((-1, 1), (1, 1))
    else:
        dirs = ((-1, -1), (1, -1))
    for df, dr in dirs:
        nf, nr = f + df, r + dr
        if 0 <= nf < 8 and 0 <= nr < 8 and b[idx(nf, nr)] == ".":
            out.append([i, idx(nf, nr)])
    return out


def gen(b, side):
    """All legal moves as strings ('c3d4', 'a3c5e7'); captures compulsory."""
    caps = []
    for i, p in enumerate(b):
        if p != "." and p.lower() == side:
            caps += jumps(b, i, side, [i])
    if caps:
        return ["".join(sq(s) for s in m) for m in caps]
    moves = []
    for i, p in enumerate(b):
        if p != "." and p.lower() == side:
            moves += steps(b, i, side)
    return ["".join(sq(s) for s in m) for m in moves]


def choose(pos):
    """Day-1 greedy: most captures, then crowning, then man over king."""
    parts = pos.split()
    b = list(parts[0])
    side = parts[1]
    best = None
    bestkey = None
    for m in gen(b, side):
        p = [m[i:i + 2] for i in range(0, len(m), 2)]
        piece = b[at(p[0])]
        jump = len(p) - 1 if abs(int(p[1][1]) - int(p[0][1])) == 2 else 0
        far = "8" if side == "b" else "1"
        crowns = (not piece.isupper()) and p[-1][1] == far
        key = (-jump, not crowns, piece.isupper(), m)
        if bestkey is None or key < bestkey:
            best, bestkey = m, key
    return best


def main():
    while True:
        g = post("/game", {})
        if g["status"] == "done":
            break
        while g["status"] == "your_move":
            mv = choose(g["position"])
            if mv not in g["legal_moves"]:
                print(f"gen mismatch: {mv} not in {g['legal_moves']} "
                      f"pos {g['position']}", file=sys.stderr)
                mv = g["legal_moves"][0]
            g = post("/move", {"game": g["game"], "move": mv})
        print(f"game {g['game']}: {g.get('outcome')} by {g.get('reason')}",
              file=sys.stderr)
    print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, "
          f"{g.get('losses')} lost", file=sys.stderr)


main()
