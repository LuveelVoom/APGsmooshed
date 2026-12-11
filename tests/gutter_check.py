#!/usr/bin/env python3
"""
Checks the gutter symmetries: the soups lifelib/soup/hashsoup.h makes and the
transitions mkparams.gutter_report says can fill the gutter.

1. Known answers (no dependencies), from a separate hand enumeration.
2. If casim is found (CASIM env var, or ../casim next to this repo) and a C++
   compiler works ($CXX, default c++): builds tests/gutter_dump.cpp, takes real
   soups of every gutter symmetry, and checks in fixed and random isotropic
   rules (one with B0) that
   - at generation 0 the gutter is empty and every cell equals the cell
     mkparams.gutter_layout says it copies (C++ soups vs Python layout);
   - while the gutter is intact that relation keeps holding;
   - the transitions that change a gutter cell in the generation the gutter
     first breaks are all in the report;
   - for rules without B0, every reported transition happens at generation 0
     in some soup.

Usage: python3 tests/gutter_check.py   (about a minute with casim)
"""
import sys, random, os, subprocess, tempfile
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO); os.chdir(REPO)
from mkparams import gutter_report, gutter_layout

SYMS = ["D2_+1_gO1s0", "D2_+1_gO1s1", "D2_+1_gO1s2", "D2_+1_gO1s3",
        "D2_+2_gO2s0", "D2_+2_gO2s1", "D2_+2_gO2s2",
        "D2_x_gD1s0", "D2_x_gD2s1", "D2_x_gD3s0",
        "D4_+1_gO1s0", "D4_+4_gO2s0", "D4_x1_gD1s0", "D4_x4_gD1s0",
        "D8_1_gOD1s0", "D8_4_gO2D1s0"]

ALL = "b12345678s"   # every birth: the report is then every reachable transition
KNOWN = {
    ("b3s23", "D2_+1_gO1s0"): [], ("b3s23", "D2_+1_gO1s1"): ["B3n", "B3y"],
    ("b3s23", "D2_+1_gO1s2"): ["B3c", "B3q", "B3r"],
    ("b36s23", "D2_+1_gO1s0"): ["B6i"],
    ("b2-as12", "D2_+1_gO1s0"): ["B2c", "B2i"], ("b2-as12", "D2_+1_gO1s1"): ["B2k", "B2n"],
    ("b2-as12", "D2_+1_gO1s2"): ["B2i", "B2k", "B2n"],
    ("b3-qr4k5cek6cs23-a4er56aek", "D2_+1_gO1s0"): [],
    ("b3-qr4k5cek6cs23-a4er56aek", "D2_+1_gO1s2"): ["B3c", "B5e"],
    # upstream hashsoup.h comments, except that s0 can't see 6c
    (ALL, "D2_+1_gO1s0"): ["B2c", "B2i", "B4c", "B4i", "B6i"],
    (ALL, "D2_+1_gO1s1"): ["B1c", "B2k", "B2n", "B3n", "B3y", "B4y", "B4z", "B5r", "B6i"],
    (ALL, "D2_+1_gO1s2"): ["B1c", "B1e", "B2a", "B2i", "B2k", "B2n", "B3c", "B3q", "B3r",
                           "B4c", "B4n", "B4y", "B4z", "B5e", "B5r", "B6i"],
    # rows of a skew >= 3 gutter are unrelated: anything with W and E dead
    (ALL, "D2_+1_gO1s3"): ["B1c", "B1e", "B2a", "B2c", "B2i", "B2k", "B2n", "B3c", "B3i",
                           "B3n", "B3q", "B3r", "B3y", "B4c", "B4i", "B4n", "B4t", "B4y",
                           "B4z", "B5e", "B5r", "B6i"],
    # width >= 2: a gutter cell sees one live row
    (ALL, "D2_+2_gO2s1"): ["B1c", "B1e", "B2a", "B2c", "B3i"],
    (ALL, "D2_x_gD1s0"): ["B2e", "B2n", "B4e", "B4w", "B6n"],
    # centres of crossed gutters add nothing new (4c resp. 4e)
    (ALL, "D4_+1_gO1s0"): ["B2c", "B2i", "B4c", "B4i", "B6i"],
    (ALL, "D4_x1_gD1s0"): ["B2e", "B2n", "B4e", "B4w", "B6n"],
    ("g4b2-as12", "D2_+1_gO1s1"): ["B2k", "B2n"], ("g3b36s23", "D2_+1_gO1s0"): ["B6i"],
}
bad = 0
for (rule, sym), want in sorted(KNOWN.items()):
    got = gutter_report(rule, sym)
    ok = got == (True, want)
    bad += not ok
    print("%s known %s %s %s" % ("OK " if ok else "BAD", rule, sym, got))
for rule, sym, want in [("b3s23", "D2_+1", None), ("b3s23", "D2_+2_gO2s3", None),
                        ("b3s23", "D2_+1_gO2s0", None),
                        ("b3s23", "iD2_+1_gO1s0", (False, [])), ("b3s23", "iD8_1_gOD1s0", (False, [])),
                        ("r2b5t7s5t8", "D2_+1_gO1s0", (False, [])),
                        ("b012345678s8", "D2_+1_gO1s0", (False, []))]:
    got = gutter_report(rule, sym)
    ok = got == want
    bad += not ok
    print("%s known %s %s %s" % ("OK " if ok else "BAD", rule, sym, got))
for sym in SYMS:
    if gutter_layout(sym) is None:
        bad += 1; print("BAD no layout for", sym)

casim_dir = os.environ.get("CASIM", os.path.join(os.path.dirname(REPO), "casim"))
if not os.path.exists(os.path.join(casim_dir, "casim.py")):
    print("casim not found (set CASIM=dir): simulation check skipped")
    print("FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
import numpy as np
sys.path.insert(0, casim_dir)
import casim as C
from lifelib.genera.isotropic import tab2str

tmp = tempfile.mkdtemp()
dump = os.path.join(tmp, "gutter_dump")
subprocess.check_call([os.environ.get("CXX", "c++"), "-std=c++11", "-O1", "-w", "-I", ".",
                       "tests/gutter_dump.cpp", "-o", dump])

def soups(sym, n):
    out = subprocess.check_output([dump, sym, "gutter_check_", str(n)]).decode()
    return [[tuple(map(int, c.split(","))) for c in line.split()] for line in out.splitlines()]

def cname(idx, c):
    m = idx & ~16; n = bin(m).count('1')
    if n in (0, 8): return "%s%d" % ("S" if c else "B", n)
    for L, orb in C.HENSEL[n]:
        if m in orb: return "%s%d%s" % ("S" if c else "B", n, L)

M = 52            # window [-M, M]^2: soups reach about 35 from the centre, plus 12 generations
GENS = 12
W = 2 * M + 1

def window(p):
    g = np.full((W, W), p.bg, np.uint8)
    x0, y0, w, h = p.bbox
    if w:
        xs, xe = max(x0, -M), min(x0 + w, M + 1)
        ys, ye = max(y0, -M), min(y0 + h, M + 1)
        g[ys + M:ye + M, xs + M:xe + M] = p.cells[ys - y0:ye - y0, xs - x0:xe - x0] ^ p.bg
    return g

def masks(sym):
    is_gutter, rep = gutter_layout(sym)
    gut = np.zeros((W, W), bool)
    src, dst = [], []
    for y in range(-M + 1, M):
        for x in range(-M + 1, M):
            if is_gutter(x, y):
                gut[y + M, x + M] = True
            else:
                rx, ry = rep(x, y)
                if (rx, ry) != (x, y) and -M <= rx <= M and -M <= ry <= M:
                    src.append((y + M, x + M)); dst.append((ry + M, rx + M))
    gut[0, :] = gut[-1, :] = gut[:, 0] = gut[:, -1] = False
    src = tuple(np.array(src).T); dst = tuple(np.array(dst).T)
    return gut, src, dst

WEIGHTS = np.array([256, 128, 64, 32, 16, 8, 4, 2, 1])
def neigh_idx(g, ys, xs):
    idx = np.zeros(len(ys), int); k = 0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            idx += g[ys + dy, xs + dx].astype(int) * WEIGHTS[k]; k += 1
    return idx

def run(rule, sym, soup_list, gut, src, dst):
    R = C.Rule(rule)
    fired, fired0, rel_ok, start_ok = set(), set(), True, True
    gy, gx = np.nonzero(gut)
    for cells in soup_list:
        p = C.Pattern.from_coords(cells, R, background="literal") if cells else C.Pattern(R, background="literal")
        g = window(p)
        if g[gut].any() or not np.array_equal(g[src], g[dst]):
            start_ok = False
        for t in range(GENS):
            q = p.copy(); q.step(1)
            g2 = window(q)
            hit = g2[gy, gx] != q.bg
            if hit.any():
                ys, xs = gy[hit], gx[hit]
                for idx, c in zip(neigh_idx(g, ys, xs), g[ys, xs]):
                    nm = cname(int(idx), int(c)); fired.add(nm)
                    if t == 0: fired0.add(nm)
                break
            if not np.array_equal(g2[src], g2[dst]):
                rel_ok = False
            p, g = q, g2
    return fired, fired0, rel_ok, start_ok

rules = ["b3s23", "b36s23", "b2-as12", "b3-qr4k5cek6cs23-a4er56aek", "b1c2k3n4y5r6is", ALL]
pr = random.Random(7)
for i in range(6):
    tab = [0] * 512
    for c in (0, 1):
        tab[0 | c << 4] = int(i == 0 and c == 0)     # one B0 rule (without S8)
        tab[0b111101111 | c << 4] = 0 if i == 0 else int(pr.random() < 0.5)
        for n in range(1, 8):
            for L, orb in C.HENSEL[n]:
                v = int(pr.random() < 0.3)
                for m in orb: tab[m | c << 4] = v
    rules.append(tab2str(tab, False))

NSOUPS = 40
for sym in SYMS:
    gut, src, dst = masks(sym)
    soup_list = soups(sym, NSOUPS)
    for rule in rules:
        checked, pred = gutter_report(rule, sym)
        if not checked:
            print("SKIP %s %s (not analysed)" % (rule, sym)); continue
        fired, fired0, rel_ok, start_ok = run(rule, sym, soup_list, gut, src, dst)
        b0 = rule.startswith("b0")
        pB = set(x for x in pred if x[0] == 'B')
        ok = start_ok and rel_ok and fired <= set(pred) and (b0 or fired0 == pB)
        bad += not ok
        print("%s %s %s soups=%s relation=%s extra=%s gen0-missing=%s" % (
            "OK " if ok else "BAD", sym, rule, start_ok, rel_ok,
            sorted(fired - set(pred)), sorted(pB - fired0) if not b0 else "-"))

print("FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
