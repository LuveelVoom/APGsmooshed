#!/usr/bin/python

import os
import sys
import re

from lifelib.genera import rule_property, genus_list
from lifelib.autocompile import set_rules, sanirule
from lifelib.pythlib.samples import validate_symmetry

def gutter_layout(symmetry):
    """
    Layout of a gutter symmetry's soups (lifelib/soup/hashsoup.h; y grows
    down), written independently of the C++: (is_gutter, rep). is_gutter(x, y)
    says whether a cell is a gutter cell; rep(x, y) gives the cell whose state
    (x, y) copies, for as long as the gutter stays empty: (x, y) itself on the
    soup's own side. For true symmetries rep is the orbit minimum. None if the
    symmetry isn't a gutter symmetry.
    """
    def orth(w, k):
        # C1 soup on rows >= 0, rows -w..-1 empty, row y mirrored to -1-w-y and
        # shifted k right.
        def g(x, y): return -w <= y <= -1
        def r(x, y): return (x, y) if y >= 0 else (x - k, -1 - w - y)
        return (g, r)

    def diag(w, k):
        # Source side y - x < 0, diagonals 0 <= y - x < w empty, (u, v) mirrored
        # to (v - a, u + b), a + b = w - 1, b - a = k.
        a, b = (w - 1 - k) // 2, (w - 1 + k) // 2
        def g(x, y): return 0 <= y - x < w
        def r(x, y): return (x, y) if y - x < 0 else (y - b, x + a)
        return (g, r)

    def group(g, maps):
        def r(x, y): return min(f(x, y) for f in maps)
        return (g, r)

    def d4plus(w):
        m = lambda t: -1 - w - t
        return group(lambda x, y: -w <= x <= -1 or -w <= y <= -1,
                     [lambda x, y: (x, y), lambda x, y: (m(x), y),
                      lambda x, y: (x, m(y)), lambda x, y: (m(x), m(y))])

    def d8(o):
        # o = 0: centre (0, 0); o = 1: centre (-1/2, -1/2).
        n = lambda t: -o - t
        maps = []
        for sw in (False, True):
            for fx in (False, True):
                for fy in (False, True):
                    def f(x, y, sw=sw, fx=fx, fy=fy):
                        if sw: x, y = y, x
                        return (n(x) if fx else x, n(y) if fy else y)
                    maps.append(f)
        orthg = (lambda t: t == 0) if o == 0 else (lambda t: t in (-1, 0))
        return group(lambda x, y: orthg(x) or orthg(y) or x == y or x + y == -o, maps)

    m = re.match(r'^D2_\+[12]_gO([12])s([0-3])$', symmetry)
    if m:
        w, k = int(m.group(1)), int(m.group(2))
        if (w, symmetry[4]) in ((1, '1'), (2, '2')) and (w == 1 or k <= 2):
            return orth(w, k)
        return None
    table = {
        'D2_x_gD1s0': lambda: diag(1, 0),
        'D2_x_gD2s1': lambda: diag(2, 1),
        'D2_x_gD3s0': lambda: diag(3, 0),
        'D4_+1_gO1s0': lambda: d4plus(1),
        'D4_+4_gO2s0': lambda: d4plus(2),
        'D4_x1_gD1s0': lambda: group(lambda x, y: abs(x) == abs(y),
            [lambda x, y: (x, y), lambda x, y: (y, x), lambda x, y: (-y, -x), lambda x, y: (-x, -y)]),
        'D4_x4_gD1s0': lambda: group(lambda x, y: x == y or x + y == -1,
            [lambda x, y: (x, y), lambda x, y: (y, x), lambda x, y: (-1 - y, -1 - x), lambda x, y: (-1 - x, -1 - y)]),
        'D8_1_gOD1s0': lambda: d8(0),
        'D8_4_gO2D1s0': lambda: d8(1),
    }
    return table[symmetry]() if symmetry in table else None


def gutter_separates(symmetry):
    """Whether an empty gutter keeps the parts out of each other's
    neighbourhoods (a width-1 diagonal gutter doesn't: cells touch corners)."""
    return 'D1s' not in symmetry


def gutter_report(rulestring, symmetry):
    """
    Returns None if the symmetry has no gutter, else (checked, breaking): the
    Hensel transitions that can change a gutter cell while every gutter cell
    still equals the background, sorted. A gutter cell's neighbourhood is
    constrained by the layout (gutter cells dead, mirrored cells equal); every
    such neighbourhood within 12 cells of the centre is tried, which covers
    the centre of crossed gutters and, by translation along each gutter, every
    other position. checked is False for rules or inflated symmetries this
    doesn't analyse.
    """
    stripped = symmetry.lstrip('i')
    layout = gutter_layout(stripped)
    if layout is None:
        return None
    if stripped != symmetry:
        return (False, [])
    is_gutter, rep = layout

    from lifelib.genera import obtain_genus
    from lifelib.genera.isotropic import str2tab, squarelord
    genus = obtain_genus(rulestring)
    rule = rulestring
    if genus in ('generations', 'isogeny'):
        # Generations: only state-1 cells count and gutter cells start in
        # state 0, so births alone decide; strip the 'g<n>' prefix.
        rule = re.sub('^g[0-9]+', '', rulestring)
    elif genus not in ('b3s23life', 'lifelike', 'isotropic', 'isotropic_other'):
        return (False, [])
    try:
        table = str2tab(rule, hexagonal=False)
    except Exception:
        return (False, [])
    if table[0] and table[511]:
        # B0 with S8: Golly runs these on a live background, but lifelib
        # builds B0 rules through CAViewer's emulation, not checked here.
        return (False, [])

    # str2tab indexes neighbourhoods in Golly MAP order: NW 256, N 128, NE 64,
    # W 32, C 16, E 8, SW 4, S 2, SE 1 (checked against casim's Hensel table).
    lord = squarelord()
    def tname(idx):
        n = bin(idx & ~16).count('1')
        return str(n) + ('' if n in (0, 8) else lord[idx])

    # Distinct neighbourhood shapes: tuple over the 9 cells of None (gutter)
    # or a variable number.
    shapes = set()
    R = 12
    for y in range(-R, R + 1):
        for x in range(-R, R + 1):
            if not is_gutter(x, y):
                continue
            ids, shape = {}, []
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    c = (x + dx, y + dy)
                    if is_gutter(*c):
                        shape.append(None)
                    else:
                        shape.append(ids.setdefault(rep(*c), len(ids)))
            shapes.add(tuple(shape))

    breaking = set()
    # Background bit b (B0 rules without S8 strobe, starting dead): the
    # gutter must follow the background, i.e. table[gutter config] == table[all-b].
    seen = set()
    b = 0
    while b not in seen:
        seen.add(b)
        bgnext = table[511 if b else 0]
        for shape in shapes:
            nv = max([v for v in shape if v is not None] + [-1]) + 1
            for bits in range(1 << nv):
                idx = 0
                for v in shape:
                    idx = (idx << 1) | (b if v is None else (((bits >> v) & 1) ^ b))
                if table[idx] != bgnext:
                    breaking.add(('S' if b else 'B') + tname(idx))
        b = bgnext
    return (True, sorted(breaking))


def main():

    if (len(sys.argv) < 3):
        print("Usage:")
        print("python mkparams.py b3s23 C1")
        exit(1)

    rulestring = sys.argv[1]
    symmetry = sys.argv[2]

    using_gpu = (len(sys.argv) > 3) and (sys.argv[3] == 'true')
    spaceinvaders = len(sys.argv) == 6

    # Use GPU-specific symmetries
    if using_gpu:
        if symmetry[0] == 'C':
            symmetry = 'G' + symmetry[1:]
        elif symmetry[0] == 'D':
            symmetry = 'H' + symmetry[1:]

    # Computing the maximum population & generations from the inputs
    if spaceinvaders:
        max_pop = int(sys.argv[4])
        max_gen = int(sys.argv[5])

    # Convert rulestrings such as 'B3/S23' into 'b3s23':
    newrule = sanirule(rulestring)
    if newrule != rulestring:
        print("Warning: \033[1;31m" + rulestring + "\033[0m interpreted as \033[1;32m" + newrule + "\033[0m")
        rulestring = newrule

    validate_symmetry(rulestring, symmetry)
    print("Valid symmetry: \033[1;32m"+symmetry+"\033[0m")

    gutter = gutter_report(rulestring, symmetry)
    if gutter is not None:
        checked, breaking = gutter
        if not checked:
            print("Gutter: not analysed for %s / %s (only uninflated soups in range-1 Life-like, isotropic and Generations rules, not B0 with S8)." % (rulestring, symmetry))
        elif breaking:
            print("Gutter: \033[1;33m%s can fill the gutter\033[0m (%s)%s." % (
                ', '.join(breaking), rulestring,
                "; the soup stays symmetric, without an empty gutter" if symmetry.endswith('s0') else "; after that the halves are no longer mirror images"))
        else:
            print("Gutter: \033[1;33mstays empty in %s\033[0m%s." % (rulestring,
                ", so the parts never interact: each evolves on its own" if gutter_separates(symmetry) else ""))

    # <sym>_smooshed_stabiliser (APGsmooshed; see CHANGES.md): set by recompile.sh.
    learned = os.environ.get('APG_LEARNED_PERIOD', '') == '1'
    if learned and (using_gpu or ('stdin' in symmetry)):
        raise ValueError("Error: _smooshed_stabiliser is only for CPU searches with generated soups, not %s" % symmetry)

    if 'ikpx2' in symmetry:
        # Check isotropic:
        g = [x for x in genus_list if x['fullname'] == 'isotropic']
        assert(len(g) == 1)
        g = g[0]
        if not re.match(g['regex'], rulestring):
            raise ValueError("Error: rule %s is not an isotropic 2-state Moore-neighbourhood rule" % rulestring)

    set_rules(rulestring)

    m = re.match('b1?2?3?4?5?6?7?8?s0?1?2?3?4?5?6?7?8?$', rulestring)

    bitplanes = rule_property(rulestring, 'bitplanes')
    family = rule_property(rulestring, 'family')

    if m is None:
        # Arbitrary rules should use the Universal Leaf Iterator:
        upattern = "apg::upattern<apg::UTile<BITPLANES + 1, BITPLANES>, 16>"
    else:
        # Special speedup for life-like rules to ensure comparable performance to v3.x:
        upattern = "apg::upattern<apg::VTile28, 28, 28>"

    with open('includes/params.h', 'w') as g:

        g.write('#define PYTHON_VERSION "%s"\n' % repr(sys.version.replace('\n', ' ')))
        g.write('#define BITPLANES %d\n' % bitplanes)
        g.write('#define SYMMETRY "%s"\n' % symmetry)
        g.write('#define SYMMETRY2 "%s"\n' % (symmetry + ("_smooshed_stabiliser" if learned else "") + ("_spaceinvaders" if (spaceinvaders and "stdin" not in symmetry) else "")))
        if learned:
            g.write('#define LEARNED_PERIOD 1\n')
        g.write('#define RULESTRING "%s"\n' % rulestring)
        g.write('#define CLASSIFIER apg::base_classifier<BITPLANES>\n')

        if symmetry in ['C1', 'G1']:
            g.write('#define C1_SYMMETRY 1\n')
        elif 'stdin' in symmetry:
            g.write('#define STDIN_SYM 1\n')

        if any(s in symmetry for s in ["64x64", "128x128", "256x256", "512x512", "_1k", "_2k", "_4k", "_8k"]):
            g.write("#define LARGE_SYMMETRY\n")

        if using_gpu:
            g.write('#define USING_GPU 1\n')
            if (rulestring == 'b3s23') or (rulestring == 'b38s23'):
                g.write('#define NEW_GPU_ALGO 1\n')
            if (symmetry in ['H2_+1', 'H4_+1', 'H4_+2', 'G2_1']):
                g.write('#define VREFLECT_ODD 1\n')
            if (symmetry in ['H2_+2', 'H4_+4', 'G2_4', 'G2_2']):
                g.write('#define VREFLECT_EVEN 1\n')
            if (symmetry in ['H4_+2', 'H4_+4', 'G2_4']):
                g.write('#define HREFLECT_EVEN 1\n')
            if (symmetry in ['H4_+1', 'G2_1', 'G2_2']):
                g.write('#define HREFLECT_ODD 1\n')
            if (symmetry in ['G2_1']):
                g.write('#define RESTRICT_C2_1 1\n')
            if (symmetry in ['G2_2']):
                g.write('#define RESTRICT_C2_2 1\n')
            if (symmetry in ['G2_4']):
                g.write('#define RESTRICT_C2_4 1\n')

        if (family >= 6):
            g.write('#define HASHLIFE_ONLY 1\n')
            g.write('#define UPATTERN apg::pattern\n')
        elif (rulestring == 'b3s23'):
            g.write('#define STANDARD_LIFE 1\n')
            g.write('#ifdef LONG_TILES\n')
            g.write('#define UPATTERN apg::upattern<apg::VTile44, 28, 44>\n')
            g.write('#define INCUBATOR apg::incubator<56, 88>\n')
            g.write('#else\n')
            g.write('#define UPATTERN apg::upattern<apg::VTile28, 28, 28>\n')
            g.write('#define INCUBATOR apg::incubator<56, 56>\n')
            g.write('#endif\n')
        else:
            g.write("#define UPATTERN %s\n" % upattern)
            if 'VTile28' in upattern:
                g.write('#define INCUBATOR apg::incubator<56, 56>\n')

        if (rulestring == 'b38s23'):
            g.write('#define PEDESTRIAN_LIFE 1\n')

        if (re.match('b36?7?8?s0?235?6?7?8?$', rulestring)):
            g.write('#define GLIDERS_EXIST 1\n')
        else:
            g.write('#define DISABLE_GLIDERS 1\n')

        if spaceinvaders:
            g.write('#define MAXPOP %s\n' % max_pop)
            g.write('#define MAXGEN %s\n' % max_gen)


if __name__ == "__main__":
    main()
    print("Success!")
