#!/usr/bin/env python3
"""
Checks mkparams.gutter_report (which transitions can fill the gutter of
D2_+1_gO1s0/1/2 soups).

1. Known answers (no dependencies).
2. If casim is found (CASIM env var, or ../casim next to this repo): simulates
   gutter soups in fixed and random isotropic rules (some with B0), records the
   transitions that change a gutter cell in the generation the gutter first
   breaks, and checks them against the report: none outside it, all B
   transitions of a non-B0 rule seen at generation 0, and the two halves
   mirror images (shifted by k) for as long as the gutter is intact.

Usage: python3 tests/gutter_check.py   (from the repo top level or anywhere)
"""
import sys, random, os
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO); os.chdir(REPO)
from mkparams import gutter_report

KNOWN = {
    ("b3s23", 0): [], ("b3s23", 1): ["B3n", "B3y"], ("b3s23", 2): ["B3c", "B3q", "B3r"],
    ("b36s23", 0): ["B6i"],
    ("b2-as12", 0): ["B2c", "B2i"], ("b2-as12", 1): ["B2k", "B2n"], ("b2-as12", 2): ["B2i", "B2k", "B2n"],
    ("b3-qr4k5cek6cs23-a4er56aek", 0): [], ("b3-qr4k5cek6cs23-a4er56aek", 2): ["B3c", "B5e"],
    # every transition a gutter cell can see (upstream hashsoup.h comments,
    # except that s0 can't see 6c)
    ("b12345678s", 0): ["B2c", "B2i", "B4c", "B4i", "B6i"],
    ("b12345678s", 1): ["B1c", "B2k", "B2n", "B3n", "B3y", "B4y", "B4z", "B5r", "B6i"],
    ("b12345678s", 2): ["B1c", "B1e", "B2a", "B2i", "B2k", "B2n", "B3c", "B3q", "B3r",
                         "B4c", "B4n", "B4y", "B4z", "B5e", "B5r", "B6i"],
    # Generations: births only
    ("g4b2-as12", 1): ["B2k", "B2n"], ("g3b36s23", 0): ["B6i"],
}
bad = 0
for (rule, k), want in sorted(KNOWN.items()):
    got = gutter_report(rule, "D2_+1_gO1s%d" % k)
    ok = got == (True, want)
    bad += not ok
    print("%s known %s s%d %s" % ("OK " if ok else "BAD", rule, k, got))
for rule, sym, want in [("b3s23", "D2_+1", None), ("b3s23", "iD2_+1_gO1s0", (False, [])),
                        ("r2b5t7s5t8", "D2_+1_gO1s0", (False, [])),
                        ("b012345678s8", "D2_+1_gO1s0", (False, []))]:
    got = gutter_report(rule, sym)
    ok = got == want
    bad += not ok
    print("%s known %s %s %s" % ("OK " if ok else "BAD", rule, sym, got))

casim_dir = os.environ.get("CASIM", os.path.join(os.path.dirname(REPO), "casim"))
if not os.path.exists(os.path.join(casim_dir, "casim.py")):
    print("casim not found (set CASIM=dir): simulation check skipped")
    print("FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
import numpy as np
sys.path.insert(0, casim_dir)
import casim as C
from lifelib.genera.isotropic import tab2str

def cname(idx, c):
    m = idx & ~16; n = bin(m).count('1')
    if n in (0, 8): return f"{'S' if c else 'B'}{n}"
    for L, orb in C.HENSEL[n]:
        if m in orb: return f"{'S' if c else 'B'}{n}{L}"

def true_grid(p, X0, Y0, W, H):
    g = np.full((H, W), p.bg, np.uint8)
    x0, y0, w, h = p.bbox
    for yy in range(h):
        for xx in range(w):
            X, Y = x0 + xx - X0, y0 + yy - Y0
            if 0 <= X < W and 0 <= Y < H: g[Y, X] = p.cells[yy, xx] ^ p.bg
    return g

def run(rule, k, rng, soups, gens, dens):
    fired, fired0, mirror_ok = set(), set(), True
    R = C.Rule(rule)
    for _ in range(soups):
        A = (rng.random((16, 16)) < dens).astype(np.uint8)
        coords = [(x, y) for y in range(16) for x in range(16) if A[y, x]]
        coords += [(x + k, -2 - y) for y in range(16) for x in range(16) if A[y, x]]
        p = C.Pattern.from_coords(coords, R, background="literal") if coords else C.Pattern(R, background="literal")
        M = gens + 4
        X0, Y0, W, H = -M, -18 - M, 16 + k + 2 * M, 34 + 2 * M
        g = true_grid(p, X0, Y0, W, H)
        for t in range(gens):
            q = p.copy(); q.step(1)
            g2 = true_grid(q, X0, Y0, W, H)
            bgn = q.bg
            gy = -1 - Y0
            broke = False
            for X in range(1, W - 1):
                n = g[gy-1:gy+2, X-1:X+2].flatten()
                idx = int(sum(int(b) << (8 - i) for i, b in enumerate(n)))
                if g2[gy, X] != bgn:
                    broke = True
                    nm = cname(idx, n[4]); fired.add(nm)
                    if t == 0: fired0.add(nm)
            if broke: break
            # gutter intact: (x, -2-j) == (x-k, j)
            for j in range(0, 16 + gens):
                a = g2[-2 - j - Y0, k:]; b = g2[j - Y0, :W - k]
                if not np.array_equal(a, b): mirror_ok = False
            p, g = q, g2
    return fired, fired0, mirror_ok

rng = np.random.default_rng(1)
rules = ["b3s23", "b36s23", "b2-as12", "b3-qr4k5cek6cs23-a4er56aek", "b2ce3s23", "b1c2k3n4y5r6is"]
# random isotropic rules, some with B0, written by lifelib's own canonicaliser
pr = random.Random(7)
for i in range(14):
    # make isotropic: copy value across orbits using casim's tables
    tab = [0] * 512
    for c in (0, 1):
        tab[0 | c << 4] = int(pr.random() < (0.3 if i % 3 == 0 and c == 0 else 0.0 if c == 0 else 0.5))
        tab[0b111101111 | c << 4] = int(pr.random() < 0.5)
        for n in range(1, 8):
            for L, orb in C.HENSEL[n]:
                v = int(pr.random() < 0.3)
                for m in orb: tab[m | c << 4] = v
    rules.append(tab2str(tab, False))
for rule in rules:
    for k in (0, 1, 2):
        sym = f"D2_+1_gO1s{k}"
        checked, pred = gutter_report(rule, sym)
        if not checked:
            print("SKIP %s s%d (not analysed)" % (rule, k))
            continue
        fired, fired0, mok = set(), set(), True
        for dens in (0.15, 0.5, 0.75):
            f2, f02, mok2 = run(rule, k, rng, 12, 12, dens)
            fired |= f2; fired0 |= f02; mok = mok and mok2
        b0 = rule.startswith("b0")
        pB = {x for x in pred if x[0] == 'B'}
        ok = checked and fired <= set(pred) and (b0 or fired0 == pB) and mok
        if not ok: bad += 1
        print(f"{'OK ' if ok else 'BAD'} {rule:32s} s{k} pred={pred} fired-extra={sorted(fired - set(pred))} gen0-missing={sorted(pB - fired0) if not b0 else '-'} mirror={mok}")
print("FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
