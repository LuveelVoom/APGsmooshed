#!/usr/bin/python

import os
import sys
import re

from lifelib.genera import rule_property, genus_list
from lifelib.autocompile import set_rules, sanirule
from lifelib.pythlib.samples import validate_symmetry

def gutter_report(rulestring, symmetry):
    """
    Gutter symmetries D2_+1_gO1s<k> (lifelib/soup/hashsoup.h; y grows down):
    a 16x16 C1 soup on rows 0..15, an empty row -1 (the gutter), and the soup
    reflected top-to-bottom on rows -17..-2, shifted k cells right. A gutter
    cell then has W and E dead, and its N-side row is its S-side row shifted
    k cells right. Both halves evolve as mirror images of each other (shifted by
    k) for as long as every gutter cell stays equal to the background.

    Returns None if the symmetry has no gutter, else (checked, breaking): the
    Hensel transitions that can change a gutter cell, sorted; checked is False
    for rules or inflated symmetries this doesn't analyse.
    """
    m = re.match(r'^(i*)D2_\+1_gO1s([012])$', symmetry)
    if m is None:
        return None
    if m.group(1):
        return (False, [])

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

    k = int(m.group(2))
    xs = sorted(set([-1, 0, 1, -1 - k, -k, 1 - k]))
    breaking = set()
    # Background bit b (B0 rules without S8 strobe, starting dead): the
    # gutter row must follow the background, i.e. table[gutter config] == table[all-b].
    seen = set()
    b = 0
    while b not in seen:
        seen.add(b)
        bgnext = table[511 if b else 0]
        for bits in range(1 << len(xs)):
            # Gutter cell (0, -1). A[x]: cell (x, 0), just below the gutter
            # (bits are relative to the background); cell (x, -2) just above
            # it is the mirror image of A[x - k].
            A = dict((x, ((bits >> i) & 1) ^ b) for (i, x) in enumerate(xs))
            idx = (A[-1 - k] << 8) | (A[-k] << 7) | (A[1 - k] << 6) | \
                  (b << 5) | (b << 4) | (b << 3) | \
                  (A[-1] << 2) | (A[0] << 1) | A[1]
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
            print("Gutter: \033[1;33m%s can fill the gutter\033[0m (%s); after that the halves interact%s." % (
                ', '.join(breaking), rulestring,
                " and the soup is an ordinary D2_+1 soup" if symmetry.endswith('s0') else " and are no longer mirror images"))
        else:
            print("Gutter: \033[1;33mstays empty in %s\033[0m, so the two halves never interact: each soup evolves as two separate copies of its 16x16 half." % rulestring)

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
