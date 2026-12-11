![APGsmooshed](apgsmooshed.png)

APGsmooshed
===========

apgsearch (`apgluxe`) for [Catagolue](https://catagolue.hatsya.com/), with
lifelib bundled and a set of changes on top of upstream
[apgmera](https://gitlab.com/apgoucher/apgmera):

- **Faster**, with identical results: a memo in front of the isotropic
  non-totalistic rule kernel, two-generation steps for those rules, an
  incremental hash in stabilisation detection, and a cheaper object-separation
  step in the classifier (`--no-fast-separation` turns that one off). All are
  plain C++ and help on any computer.
- **Native on ARM** (Apple silicon, 64-bit ARM Linux) for isotropic
  non-totalistic rules, with a NEON kernel. Upstream lifelib only builds for
  x86.
- **Spaceinvaders**: optional skipping of explosive soups (from
  jedlimlx/apgspaceinvaders).
- **Tooling**: an auto-restart wrapper for occasional crashes, fixed `--profile`
  builds with clang, and known-answer tests.

What changed and how it was checked is in [CHANGES.md](CHANGES.md). Upstream's
original README is kept as [README.upstream.md](README.upstream.md).

Speed on an Apple M4 Pro, `-p 10`, against the original program (x86 build
under Rosetta):

| rule | speedup |
|---|---|
| `b3-qr4k5cek6cs23-a4er56aek` / D8_1 | 4.3-4.5x |
| `b2-as12` / C1 | 4.3-4.6x |
| `b2e3aeinr4ce5c6n7c8s1c2-i3-a4acen5cen6c78` / C1 | 3.6x |
| `b3678s34678` / C1 (x86) | 2.2-3.3x |
| `b3s23` / C1 (x86) | unchanged |

The x86 code path alone (built for x86_64, measured under Rosetta, no
`--profile`) is 1.6-1.7x, 1.7-1.8x and 1.4-1.5x on the three non-totalistic
rules above, with identical census. On a Linux x86-64 Xeon (GCC 13.3, -p 2,
no `--profile`), a cheaper memo key and two-generation steps (CHANGES.md
section 2) together gave +67..80%, +58..70% and +74..94% on those rules over
the previous version, and an incremental stabilisation hash (section 6) brought
b2e to +121..139%. On the M4 Pro (arm64, -p 10) the same changes gave
about +50..130% without `--profile`, and with it +20..65% (qr4k), +38%
(b2-as12) and +97..163% (b2e), census identical (CHANGES.md section 7); the
table above predates them. The NEON kernel (section 8) adds +19..24% on qr4k
with `--profile` and is within noise on the other two.

The cheaper object separation (CHANGES.md section 3) can be turned off with
`--no-fast-separation`; that cost 24..40% on qr4k, 33..38% on b2-as12 and
18..20% on b2e (M4 Pro, -p 10, no `--profile`).


Requirements and platforms
--------------------------

You need a C++11 compiler (clang or GCC), `make`, `python3` and `bash`.

| platform | status |
|---|---|
| macOS, Apple silicon | **tested** (Apple clang 16, GCC 16). Isotropic non-totalistic rules native; other rule families built for x86 and run under Rosetta |
| macOS, Intel | x86 build, which is what upstream does; the x86 code path was tested under Rosetta |
| Linux x86-64 | **tested** (GCC 13.3, AVX-512 Xeon): kat and unit pass for the three non-totalistic rules; totalistic rules not tried (kat has no libstdc++ references for them) |
| Linux 64-bit ARM | isotropic non-totalistic rules only (other families need x86); **untested** |
| Windows | upstream's Cygwin / MSYS2 / WSL routes (see README.upstream.md); **untested** |
| NVIDIA GPU (`--cuda`) | upstream code, unchanged; **untested** |

"Isotropic non-totalistic" means rule strings with Hensel letters, such as
`b3-qr4k5cek6cs23-a4er56aek` or `b2-as12`, without B0. Totalistic rules
(`b3s23`, `b36s23`, ...), Larger than Life, Generations, B0 and hexagonal rules
use lifelib's x86 assembly kernels.

On macOS, install the command-line tools with `xcode-select --install`. On
Debian/Ubuntu: `sudo apt install build-essential python3`.


Quick start
-----------

    # build for a rule and symmetry (once per rule/symmetry)
    ./recompile.sh --rule b3-qr4k5cek6cs23-a4er56aek --symmetry D8_1 --profile

    # check the build (optional; only for rules with stored references)
    tests/kat.sh

    # search, restarting automatically if apgluxe ever crashes
    ./apgluxe-autorestart.sh -k YOURKEY -n 5000000 -p 12

Stop with Ctrl-C: apgluxe finishes and uploads the current haul, then exits, and
the wrapper doesn't restart it.


Building: `./recompile.sh [options]`
------------------------------------

| option | meaning |
|---|---|
| `--rule RULE` | rule to build for, e.g. `b3s23`, `B36/S23`, `b3-qr4k5cek6cs23-a4er56aek` (default `b3s23`) |
| `--symmetry SYM` | `C1`, `D8_1`, `D2_+1`, ... (default `C1`). `SYM_spaceinvaders` turns on spaceinvaders (below); `SYM_smooshed_stabiliser` (also `SYM_smooshed_stabiliser_spaceinvaders`) the learned stabilisation period (below) |
| `--profile` | profile-guided build: a short training haul, then a rebuild using its profile. +5..+38% on isotropic non-totalistic rules; leave it off for B3/S23 (about 8% slower) |
| `--no-fast-separation` | use upstream's object separation, which adds an island's cells to its pattern one at a time, instead of building each pattern in one go (CHANGES.md section 3). Same census, but 18..40% fewer soups/s on the isotropic non-totalistic test rules (M4 Pro) |
| `--maxpop N` | spaceinvaders: skip soups whose population exceeds N |
| `--maxgen N` | spaceinvaders: skip soups that haven't stabilised within N generations |
| `--immediate ...` | start searching when the build finishes; the rest of the line goes to apgluxe, e.g. `--immediate -k KEY -n 5000000 -p 12` |
| `--cuda`, `--mingw` | upstream GPU / Windows cross-compile options (untested here) |

Any other argument, or an option without its value, stops the script before it
changes anything.

Environment variables:
- `PROFILE_SOUPS=N` sets the `--profile` training haul size (default 20000
  soups); use 2000-5000 for slow or explosive rules.
- `CPP_COMPILER=...` / `C_COMPILER=...` choose the compiler (default `g++` /
  `gcc`, which on macOS are Apple clang).

What it does automatically:
- On x86, every rule builds natively.
- On ARM, isotropic non-totalistic rules build natively. Other rule families are
  built for x86_64 on macOS (and run under Rosetta); elsewhere the build stops
  with a message, because those kernels only exist as x86 assembly.
- On a Mac, it re-runs itself natively when the terminal runs under Rosetta.
- Without `--immediate` it only builds. The last line just checks the
  configuration ("Rule ... is correctly configured") and exits.


Searching: `./apgluxe [options]` or `./apgluxe-autorestart.sh [options]`
----------------------------------------------------------------------

| option | meaning | default |
|---|---|---|
| `-k KEY` | your Catagolue payosha256 key | `#anon` (anonymous) |
| `-n N` | soups per haul (results upload after each haul) | 10000000 |
| `-p N` | worker threads. Use about the number of performance cores plus a few (12-14 on an M4 Pro); `-p 0` runs single-threaded in interactive mode | 0 |
| `-i N` | stop after N hauls | 0 = run forever |
| `-v N` | peer-verify N other people's hauls per haul | 5 if `-p` <= 4, else 0 |
| `-L 1` | also save each haul to `log.<time>.<seed>.txt` | 0 |
| `-t 1` | test mode: one haul, nothing uploaded | off |
| `-s SEED` | fixed seed | random |
| `--rule R --symmetry S` | check that the build matches; if it doesn't, rebuild for R/S and start searching with the other options (add `--profile` to profile that build) | |
| `-u N` | GPU only | |

Running `./apgluxe` with no options asks for soups per haul and a key.

Progress lines appear every 2 seconds (upstream: every 10 seconds, and only
between batches of soups, which for slow rules was much less often).


Auto-restart: `./apgluxe-autorestart.sh [apgluxe options]`
----------------------------------------------------------

Runs apgluxe and restarts it if it crashes (segfault, bus error, illegal
instruction, abort). Only the haul in progress at the crash is lost, and each
start uses a new random seed. Crashes are logged to `apgluxe-crashes.log`. A
normal exit, Ctrl-C, or an error exit (e.g. bad options) is not restarted. Five
crashes in a row, each within 2 minutes of starting, make it give up.
Environment settings: `DELAY` (seconds before a restart, default 5),
`FAST_SECS` (120), `MAX_FAST` (5), `APGLUXE` (binary to run).


Spaceinvaders (explosive rules)
-------------------------------

    ./recompile.sh --rule b2s --symmetry C1 --maxpop 10000 --maxgen 180000

or `--symmetry C1_spaceinvaders`, which uses those default limits. Giving only
one of `--maxpop` / `--maxgen` uses the default for the other.

A soup that exceeds the population limit, or runs past the generation limit, is
skipped: it counts as searched, but none of its objects are recorded. Skipped
soups are counted per haul and shown in the progress lines and the haul summary:

    b2s/C1_spaceinvaders: 20000 soups completed (40567.951 soups/second current, 40567.951 overall), 20000 aperiodic.
    20000 soups completed (20000 aperiodic, skipped).
 Hauls upload as
`<symmetry>_spaceinvaders` (e.g. `C1_spaceinvaders`), separately from normal
hauls. Different limits upload under the same name, so keep them consistent.
The generation limit applies separately to each of the two stabilisation phases
(the fork's behaviour, kept as is).

Learned stabilisation period
----------------------------

    ./recompile.sh --rule b3-qr4k5cek6cs23-a4er56aek --symmetry C1_smooshed_stabiliser

Stabilisation first tests whether the population repeats with period 8, 12,
18, 24 or 30. Soups whose ash has another period (p42 plus c/4 ships in qr4k)
fail that test for ~20000 generations before the exact test catches them. With
`_smooshed_stabiliser`, after each 100000-soup batch the period L is set to the lcm
of the periods of oscillators and ships counted at least once per 100 soups
(added by count while L <= 1000), and stabilisation tries L after 40 ordinary
steps. The first batch is the warm-up. Changes are printed:

    Learned stabilisation period: 84 (lcm of common periods 2 4 42) after 100000 soups.

Soups/s, -p 10, M4 Pro, after the warm-up: qr4k C1 6400 -> 15700, qr4k D8_1
21500 -> 33000, b2-as12 C1 28000 -> 50000. Rules whose common periods divide
8 or 12 (most Life-like ash) are unaffected; L is then off.

The census differs from the original's in a small fraction of soups (about
0.07% for qr4k C1), because stopping earlier or later changes which late
reactions happen before the census (a ship counted as a ship, or as the debris
of a later crash). So hauls upload as `<symmetry>_smooshed_stabiliser`. Within this
mode the census doesn't depend on the thread count, as long as haul sizes are
multiples of 100000. Not available for stdin or GPU symmetries.

Sample soups of suffixed symmetries
-----------------------------------

Catagolue generates sample soups from the symmetry name in the link and
falls back to C1 soups for names it doesn't recognise, which includes every
`_smooshed_stabiliser` and `_spaceinvaders` name. For C1 hauls the links work.
For other symmetries they show the wrong soup: replace the suffixed name with
the plain symmetry, e.g.

    https://catagolue.hatsya.com/hashsoup/D8_1/<soup id>/<rule>

instead of `.../hashsoup/D8_1_smooshed_stabiliser/...`. Soup IDs are
unaffected; the search itself generates soups from the plain symmetry.

"Failed to detect periodic behaviour!" (British spelling) without spaceinvaders
is upstream's message for a soup still unsettled after 120000 generations; it is
common in rules with replicators, e.g. B36/S23 with D8_1.


Gutter symmetries
-----------------

Soups with empty rows, columns or diagonals (gutters) between mirrored
copies. All are unofficial symmetries on Catagolue. Names are
`<symmetry>_g<O|D|OD><width>s<skew>`: O for orthogonal gutters, D for
diagonal, then the gutter width and how far the copy is shifted along the
gutter (skew 0 is a true reflection, other skews a glide). y grows down; "C1
soup" is the 16x16 C1 soup with the same ID.

| symmetry | layout | transitions that can fill the gutter |
|---|---|---|
| `D2_+1_gO1s0` (upstream) | C1 soup on rows 0..15, row -1 empty, rows mirrored above | B2c, B2i, B4c, B4i, B6i |
| `D2_+1_gO1s1` (upstream) | same, copy shifted 1 right | B1c, B2k, B2n, B3n, B3y, B4y, B4z, B5r, B6i |
| `D2_+1_gO1s2` (upstream) | same, copy shifted 2 right | B1c, B1e, B2a, B2i, B2k, B2n, B3c, B3q, B3r, B4c, B4n, B4y, B4z, B5e, B5r, B6i |
| `D2_+1_gO1s3` | same, copy shifted 3 right (rows unrelated, as for any skew >= 3) | B1c, B1e, B2a, B2c, B2i, B2k, B2n, B3c, B3i, B3n, B3q, B3r, B3y, B4c, B4i, B4n, B4t, B4y, B4z, B5e, B5r, B6i |
| `D2_+2_gO2s0`, `s1`, `s2` | rows -2, -1 empty, copy shifted 0..2 | B1c, B1e, B2a, B2c, B3i |
| `D2_x_gD1s0` | C1 soup cells with y < x, diagonal y = x empty, mirrored | B2e, B2n, B4e, B4w, B6n |
| `D2_x_gD2s1` | diagonals y - x = 0, 1 empty; (x, y) copied to (y, x + 1) | B1c, B1e, B2a, B2k, B3k, B3q, B4q |
| `D2_x_gD3s0` | diagonals y - x = 0..2 empty, mirrored | B1c, B1e, B2a, B2e, B2n, B3a |
| `D4_+1_gO1s0` | C1 soup in a quadrant, middle row and column empty | as `D2_+1_gO1s0` |
| `D4_+4_gO2s0` | two middle rows and columns empty | as `D2_+2_gO2s0` |
| `D4_x1_gD1s0` | both diagonals through a cell empty, 256 cells per wedge | as `D2_x_gD1s0` |
| `D4_x4_gD1s0` | both diagonals around a cell corner empty, 240 cells per wedge | as `D2_x_gD1s0` |
| `D8_1_gOD1s0` | middle row, column and both diagonals empty, 120 cells per octant | B2c, B2e, B2i, B2n, B4c, B4e, B4i, B4w, B6i, B6n |
| `D8_4_gO2D1s0` | two middle rows and columns and both diagonals empty | B1c, B1e, B2a, B2c, B2e, B2n, B3i, B4e, B4w, B6n |

The last column is every transition a gutter cell can see; `recompile.sh`
prints which of them the rule has (for B0 rules without S8 it also follows
the strobing background). Until one of them happens, every gutter cell stays
dead and the copies stay mirror images. With skew 0 the soup is a true
reflection and stays symmetric anyway; with a skew the copies diverge once
the gutter fills. An empty gutter at least 1 wide (orthogonal) or 2 wide
(diagonal) keeps the parts from touching, so if the rule has none of the
transitions (b3s23 with `gO1s0`, for example) each part evolves on its own
and the search only finds the C1-like objects of each part. A width-1
diagonal gutter doesn't separate: cells touch corners across it.

Nothing is rejected: the soups are whatever the name defines. Not analysed:
inflated (`i...`) soups, B0 rules with S8, and rules other than range-1
Life-like, isotropic and Generations. Catagolue's sample-soup links fall back
to C1 soups for all gutter names (checked 2026-12-10 for the upstream three),
so they show only part of the soup.

Tests
-----

    tests/kat.sh [threads]   # census of a fixed no-upload haul vs stored results; incremental hash test
    tests/unit.sh            # SIMD routines and rule kernel vs stored hashes; leaf memo vs uncached kernel
    tests/gutter_check.py    # gutter soups and the transitions recompile.sh prints, vs known answers and casim

`kat.sh` has references for `b3s23`/C1, `b3678s34678`/C1, `b2-as12`/C1,
`b2e3aeinr4ce5c6n7c8s1c2-i3-a4acen5cen6c78`/C1 and
`b3-qr4k5cek6cs23-a4er56aek`/D8_1 when linked against libc++ (clang on
macOS), and for the three non-totalistic ones with libstdc++ (GCC, clang on
Linux). Why that matters is explained under "Known issues". `unit.sh` builds
the routines for the host (on x86 also the portable version, on Apple silicon
also the original asm under Rosetta) and compares them with hashes from the
original asm. `CXX=g++-16 tests/unit.sh` tests another compiler.


Known issues
------------

- **The census depends on the C++ standard library.** lifelib's object
  separation (`full_3dsep` / `get_patterns` in `lifelib/classifier.h`) walks a
  `std::unordered_map` in iteration order and merges islands greedily, so libc++
  and libstdc++ can split a few pseudo-objects differently. With 15000 soups of
  `b2-as12` it changed a handful of p3 objects; `b3-qr4k5cek6cs23-a4er56aek` and
  `b2e3...` were unaffected. This comes from upstream: changing only that map's
  hash under clang reproduces the same difference. It is left as is, because a
  fix would change results everywhere.
- apgluxe occasionally segfaulted (seen once in about 5 hours with the original
  x86 build under Rosetta); the cause wasn't found. Use the restart wrapper.
- Hauls are uploaded with version `v5.43-ll2.5.9-smooshed` (upstream's string
  plus a suffix, set in `includes/base.h`), so Catagolue can tell them apart.


Credits and licences
--------------------

apgluxe and lifelib (including the bundled cpads) are by Adam P. Goucher, MIT
licence (`LICENCE.txt`, `lifelib/LICENCE.txt`, `lifelib/cpads/LICENCE.txt`).
See README.upstream.md for upstream's credits. The spaceinvaders option is from
jedlimlx/apgspaceinvaders. `lifelib/avxlife/sse2neon.h` is sse2neon v1.8.0
(MIT, see the header).
