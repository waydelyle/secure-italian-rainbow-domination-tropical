# Exact Tropical Matrix Formulas for Secure, 2-Rainbow, and Italian Domination on Generalized Petersen Graphs, Width-4 Grids and Cylinders, and C_7 [] C_n Tori

**Wayde Lyle**  
Independent (Isle of Man)  
ORCID: `0009-0002-3379-4540`  
Date: December 2026

---

## Abstract

We establish exact tropical (min-plus) transfer-matrix periodicity theorems for three graph domination parameters: secure domination (`gamma_s`), 2-rainbow domination (`gamma_{r2}`), and Italian / Roman `{2}` domination (`gamma_I`). Across fixed-width Cartesian products and Generalized Petersen graphs, we obtain 16 exact infinite-family formulas for which no earlier closed-form proof was located in searched open literature:

1. **Generalized Petersen graphs (`gamma_s`)**: Exact closed forms for `gamma_s(GP(n, 2))` (`n >= 5`, `A^{19+7} = A^{19} + 5J`, completing all six timed-out entries `n = 60, 65, 70, 75, 80, 85` of Burdett & Haythorpe 2020 Table 1) and `gamma_s(GP(n, 3))` (`n >= 7`, `A^{50+7} = A^{50} + 5J`), with triangle-containing base cases `GP(6, 2) = 5` and `GP(9, 3) = 7` certified independently by exact branch-and-bound.
2. **Width-4 Cartesian products (`gamma_s`)**: Exact closed forms for the grid `P_4 [] P_n` (`n >= 1`, `v^{20+3} = v^{20} + 4`), cylinder `P_4 [] C_n` (`n >= 4`, `A^{30+3} = A^{30} + 4J`), and torus `C_4 [] C_n` (`n >= 4`, `A^{14+6} = A^{14} + 8J`), calibrating `gamma_s(C_4 [] C_4) = gamma_s(Q_4) = 6`.
3. **Complete 2-rainbow domination on `C_7 [] C_n` (`gamma_{r2}`)**: Exact entrywise tropical matrix periodicity `A^{144} = A^{60} + 210 J` across all `3,830 x 97,391 = 373,007,530` orbit-reduced entries yields `gamma_{r2}(C_7 [] C_n) = ceil(5n/2) + e_{r2}(n mod 84)` for every `n >= 3`. This proves the sharp supremum `sup_{n >= 3} (gamma_{r2}(C_7 [] C_n) - ceil(5n/2)) = sup_{n >= 3} (gamma_{r2}(C_7 [] C_n) - 5n/2) = 3` is attained infinitely often at the exact 7 residue classes `20, 26, 38, 42, 54, 60, 82 (mod 84)`, reduces the worst-case additive upper-bound gap from `5` to `3`, and characterizes all 11 exact baseline residue classes mod 84 (containing `28k, 28k+3, 28k+25` and `39, 67 mod 84`). An independent DP-free constructive proof of the universal upper bound `ceil(5n/2) + 3` is provided via 28 verified glued tiles `T_{28} o T_r`.
4. **Rectangular grids `P_m [] P_n` (`m = 4, 5, 6, 7, 8`)**: Complete exact vector-periodicity formulas for both `gamma_I(P_m [] P_n)` and `gamma_{r2}(P_m [] P_n)` across all five widths (including `gamma_{r2}(P_8 [] P_n)` via `v^{65+8} = v^{65} + 25` over `659,561` states), strictly tightening the Rao & Talon (2019, `arXiv:1810.12896`) `gamma_2` upper-slope baseline and Gao, Feng, & Yang (2021) bounds at every width.

Separately, we document (i) an independent confirmation of Google DeepMind's prior correction (2026-12-05) of Theorem 24 of Haythorpe & Newcombe (`arXiv:2103.01406v2`) for `gamma_s(P_3 [] P_n)`, and (ii) an open-baseline exact computation of `gamma_I(C_7 [] C_n)` whose priority is held pending full-text inspection of Shaheen (2013). Every explicit witness (173 JSON files), glued construction (84 joins + `T_{28}^2`), branch-and-bound lower bound (55 instances), and tropical matrix identity is verified by an independent clean-room verification suite (`verification/verify_all.py`).

---

## 1. Definitions and Methodology

Let `G = (V, E)` be a finite simple undirected graph. For `v in V`, let `N(v)` denote its open neighborhood and `N[v] = N(v) union {v}` its closed neighborhood.

- **Secure domination (`gamma_s(G)`)** [Cockayne et al. 2005]: A subset `S subseteq V` is a *secure dominating set* (SDS) if `S` dominates `G` (every `v in V \ S` has a neighbor in `S`) and for every vacant `x in V \ S`, there exists an adjacent guard `y in N(x) intersect S` such that `(S \ {y}) union {x}` is still a dominating set of `G`. Then `gamma_s(G) = min |S|`.
- **Italian / Roman `{2}` domination (`gamma_I(G)`)** [Chellali et al. 2016]: A function `f: V -> {0, 1, 2}` is an *Italian dominating function* if every `v in V` with `f(v) = 0` satisfies `sum_{u in N(v)} f(u) >= 2`. Its weight is `sum_{v in V} f(v)`, and `gamma_I(G)` is the minimum weight. Every 2-dominating set (characteristic function taking values in `{0, 1}` with every 0-vertex adjacent to at least two 1-vertices) is an Italian dominating function, hence `gamma_I(G) <= gamma_2(G)`.
- **2-Rainbow domination (`gamma_{r2}(G)`)** [Bresar, Henning, & Rall 2008]: A function `f: V -> 2^{{1, 2}}` is a *2-rainbow dominating function* if every `v in V` with `f(v) = empty` satisfies `union_{u in N(v)} f(u) = {1, 2}`. Its weight is `sum_{v in V} |f(v)|`, and `gamma_{r2}(G)` is the minimum weight. Mapping each subset `f(v)` to its cardinality `|f(v)| in {0, 1, 2}` yields a valid Italian dominating function of the same weight, so `gamma_I(G) <= gamma_{r2}(G)` for every graph `G`.

### 1.1 Tropical (Min-Plus) Transfer-Matrix Induction

For a family of graphs indexed by length `n` with a finite cut-state space `Q` and one-column min-plus transition matrix `A in (Z_{>= 0} union {+inf})^{|Q| x |Q|}` (where `(A otimes B)_{ij} = min_k (A_{ik} + B_{kj})`):

- **Path families (grids `P_m [] P_n`)**: Starting from the empty left-boundary vector `v^{(0)}`, let `v^{(n)} = v^{(0)} otimes A^n`. If there exist integers `t >= 1`, `p >= 1`, and `d >= 0` such that entrywise across all `|Q|` states,
  ```text
  v^{(t + p)} = v^{(t)} + d * 1
  ```
  (with identical `+inf` support), then because min-plus multiplication commutes with adding a uniform constant `d`, induction immediately yields `v^{(n + p)} = v^{(n)} + d * 1` for all `n >= t`. Minimizing over terminal states proves `f(n + p) = f(n) + d` for every `n >= t`.
- **Cyclic families (`P_m [] C_n`, `C_m [] C_n`, `GP(n, k)`)**: Closing the strip cyclically evaluates `min_{s in Q} (A^n)_{s, s}`. If entrywise across all reachable pairs `(s, u)` (or across all orbit-representative starts `s in Q / Aut` and all destinations `u in Q`, where `Aut` commutes with `A`),
  ```text
  A^{t + p} = A^t + d * J
  ```
  (with identical `+inf` support), then by induction `A^{n + p} = A^n + d * J` for every `n >= t`, and taking minimum diagonals proves `f(n + p) = f(n) + d` for every `n >= t`.

Crucially, we distinguish throughout between:
- **Explicit witness verification (upper bounds)**: checking a concrete JSON assignment on the literal graph adjacency list certifies `gamma(G) <= weight`.
- **Optimality certificates (lower bounds and all-`n` induction)**: exact raw-definition branch-and-bound (`verification/verify_bnb_secure.cpp`) certifies small-`n` lower bounds (including triangle-containing cases), and exact integer tropical matrix/vector equality certifies exact values for all `n` simultaneously.

### 1.2 Secure Domination Local-Certificate Automaton (Triangle-Free Proof)

For a guard `v in S`, let `P(v) = {w in V \ S : N(w) intersect S = {v}}` be the set of *external private neighbors* of `v`. Moving `v` to an adjacent vacancy `u in N(v) \ S` leaves `v` dominated by `u`; a vertex loses coverage if and only if it belongs to `P(v) \ N[u]`.

**Lemma (Triangle-free characterization).** If `G` is triangle-free, then no two distinct neighbors of `v` are adjacent, so `N(v) intersect N(u) = empty` for every `u in N(v)`. Consequently, guard `v` can validly defend adjacent vacancy `u` if and only if `P(v) subseteq {u}`.

Every guard `v in S` therefore falls into one of three local roles:
1. *General defender* (`P(v) = empty`): can defend any adjacent vacancy.
2. *Exclusive defender toward a specific incident edge `e = {v, u}`* (`P(v) subseteq {u}`): may defend `u`, and forbids private neighbors on all incident edges other than `e`.
3. *Idle guard* (`|P(v)| >= 2` or unrestricted): defends no vacancy.

At each vacant vertex `u`, the local test is: `u` has at least one adjacent guard promising defense toward `u`, and if `u` has only one adjacent guard `v`, then `v` must promise *exclusive* defense toward `u` (or general defense, which also forbids other private neighbors). Encoding the incoming reply toward an unoccupied frontier vertex over the 5-letter neighbor alphabet `{absent, idle, exclusive-here, general, exclusive-elsewhere}` yields exactly 4 distinct allowed-reply states (`masks 31, 30, 4, 12`) plus 4 guard output messages, giving 8 states per frontier wire (`512` states at width 3, `4,096` states at width 4, and `8^{k+1}` raw states for `GP(n, k)` storing `k` pending inner-ring messages plus 1 outer-ring message). Pruning states without both incoming and outgoing arcs cannot eliminate any closed walk.

**Triangle-containing exceptions.** For Cartesian products with cyclic factors of length at least 4, every graph is bipartite and hence triangle-free. For Generalized Petersen graphs `GP(n, k)` (`n > 2k`), the only triangles arise from inner 3-cycles when `n = 3k` (specifically `GP(6, 2)` and `GP(9, 3)`). Both triangle cases are therefore certified independently from the literal definition by exact branch-and-bound (`verification/verify_bnb_secure.cpp`), without relying on the triangle-free lemma.

### 1.3 Italian and 2-Rainbow Frontier Automaton

At a vertical cut across `m` rows, each nonzero vertex retains its label (`{1, 2}` for Italian; `{1, 2, 3}` as bitmasks for 2-rainbow), while each zero vertex stores its exact residual requirement after accounting for its left neighbor and both vertical neighbors (`{0, 1, 2}` for Italian -> base `5`; subsets of `{1, 2}` for 2-rainbow -> base `7`). Advancing one row at a time via `m` sparse layers updates vertical contacts (including row `m - 1` to row `0` on tori) and enforces satisfaction of each departing vertex's residual requirement. Dihedral symmetry (`D_m`) and, for 2-rainbow, global color-swap symmetry (`Z_2`) commute with the transition matrix `A`, allowing exact reduction of starting rows to canonical orbit representatives while retaining all valid destination states.

---

## 2. Result 1: Exact Secure Domination on Generalized Petersen Graphs `GP(n, 2)` and `GP(n, 3)`

In Burdett & Haythorpe (*Annals of Operations Research* 295, 2020, pp. 561-573; `arXiv:1911.02198`, Table 1), integer programming solved `gamma_s(GP(n, 2))` for `n = 5, 10, ..., 55` and timed out (`-`) on all six entries `n = 60, 65, 70, 75, 80, 85`. Our related work on all-guards eternal domination treats `P(n, 3)` and `P(5q, 2)` [Lyle 2026, `doi:10.5281/zenodo.25788753`]; here we resolve the single-move secure domination parameter `gamma_s` completely for both `k = 2` and `k = 3`.

**Phase 1 Positive Controls.** Our exact transfer automaton reproduces:
- `GP(n, 1) = P_2 [] C_n`: `A^{12+8} = A^{12} + 6J` (`48 x 48`), matching Haythorpe & Newcombe (`arXiv:2103.01406v2`) for all `n >= 4`.
- `GP(n, 2)` for `n = 5, 10, ..., 55`: `4, 8, 11, 15, 19, 22, 25, 29, 33, 36, 40` (11/11 exact match with Burdett & Haythorpe Table 1).

### Theorem 2.1 (`gamma_s(GP(n, 2))` for all `n >= 5`)
For every integer `n >= 5`:
```text
gamma_s(GP(n, 2)) = ceil(5n / 7) + 1   if n = 4 (mod 7),
                    ceil(5n / 7)       otherwise.
```

*Proof.* For `n = 6` (the unique triangle-containing graph in this family), exact branch-and-bound proves `k = 4` is `UNSAT` (86 search nodes) and finds a valid 5-guard SDS (`witnesses/gp_6_2.json`), giving `gamma_s(GP(6, 2)) = 5 = ceil(30/7)`. For all triangle-free `n >= 5` (`n != 6`), the pruned transfer matrix over all `357` active states satisfies the exact entrywise integer identity `A^{19+7} = A^{19} + 5J` (`0` mismatches across all `357^2` entries), and direct diagonal evaluation over `5 <= n <= 26` matches the stated formula identically. Since `ceil(5(n+7)/7) = ceil(5n/7) + 5`, induction completes the proof for all `n >= 5`.

**Completion of all six timed-out rows of Burdett & Haythorpe (2020) Table 1:**

| `n` | `n mod 7` | `ceil(5n/7)` | Exact `gamma_s(GP(n, 2))` | Verified Witness |
| ---: | ---: | ---: | ---: | --- |
| 60 | 4 | 43 | **44** | `witnesses/gp_60_2.json` |
| 65 | 2 | 47 | **47** | `witnesses/gp_65_2.json` |
| 70 | 0 | 50 | **50** | `witnesses/gp_70_2.json` |
| 75 | 5 | 54 | **54** | `witnesses/gp_75_2.json` |
| 80 | 3 | 58 | **58** | `witnesses/gp_80_2.json` |
| 85 | 1 | 61 | **61** | `witnesses/gp_85_2.json` |

### Theorem 2.2 (`gamma_s(GP(n, 3))` for all `n >= 7`)
For every integer `n >= 7`:
```text
gamma_s(GP(n, 3)) = ceil(5n / 7)       if n = 0, 3, 6 (mod 7) or n in {9, 12},
                    ceil(5n / 7) + 1   if n = 1, 2, 4, 5 (mod 7) and n not in {9, 12}.
```

*Proof.* For `n = 9` (the unique triangle-containing graph in this family), exact branch-and-bound proves `k = 6` is `UNSAT` (620 search nodes) and finds a valid 7-guard SDS (`witnesses/gp_9_3.json`), giving `gamma_s(GP(9, 3)) = 7 = ceil(45/7)`. Note also that for the non-exceptional small lengths `n = 8` (`8 = 1 mod 7`) and `n = 11` (`11 = 4 mod 7`), both exact branch-and-bound and the transfer matrix give `gamma_s(GP(8, 3)) = 7 = ceil(40/7) + 1` and `gamma_s(GP(11, 3)) = 9 = ceil(55/7) + 1`, while `n = 12` (`12 = 5 mod 7`) drops by 1 to `9 = ceil(60/7)`. Over all `2,769` active states, exact entrywise periodicity holds at `A^{50+7} = A^{50} + 5J` (`0` mismatches across all `2,769^2` entries), and all diagonals for `7 <= n <= 57` match the stated formula. Induction extends the result to all `n >= 7`.

---

## 3. Result 2: Exact Secure Domination on Width-4 Grids, Cylinders, and Tori

Haythorpe & Newcombe (`arXiv:2103.01406v2`, *Discrete Applied Mathematics* 309, 2022) treated Cartesian products with factor `P_2` and `P_3` (our positive control reproduces `P_3 [] C_n` via `A^{15+3} = A^{15} + 3J`). Extending to width 4 resolves all three families completely:

### Theorem 3.1 (Width-4 Grid `P_4 [] P_n`, all `n >= 1`)
```text
gamma_s(P_4 [] P_n) = 2                 if n = 1,
                      4n / 3 + 1        if n in {3, 6, 9, 12},
                      floor(4n / 3) + 2 for all other n >= 2.
```
*Proof.* Over all `4,096` states, exact vector periodicity holds at `v^{20+3} = v^{20} + 4 * 1` (`0` mismatches; `2,260` entries remain unreachable). Direct evaluation for `1 <= n <= 23` matches the stated formula (and exact branch-and-bound independently confirms `1 <= n <= 9`), and induction proves `gamma_s(P_4 [] P_{n+3}) = gamma_s(P_4 [] P_n) + 4` for all `n >= 20`.

### Theorem 3.2 (Width-4 Cylinder `P_4 [] C_n`, all `n >= 4`)
```text
gamma_s(P_4 [] C_n) = 2 * ceil(2n / 3)    for all n >= 4.
```
*Proof.* Over all `1,836` pruned active states, exact entrywise periodicity holds at `A^{30+3} = A^{30} + 4J` (`0` mismatches across all `1,836^2` entries), and all diagonals for `4 <= n <= 33` equal `2 * ceil(2n/3)` (independently confirmed for `4 <= n <= 9` by exact branch-and-bound).

### Theorem 3.3 (Width-4 Torus `C_4 [] C_n`, all `n >= 4`)
```text
gamma_s(C_4 [] C_n) = 2 * ceil(2n / 3) - 1   if n = 5 (mod 6),
                      2 * ceil(2n / 3)       otherwise.
```
*Proof.* Over all `1,510` pruned active states, exact entrywise periodicity holds at `A^{14+6} = A^{14} + 8J` (`0` mismatches across all `1,510^2` entries), and all diagonals for `4 <= n <= 20` match the formula (independently confirmed for `4 <= n <= 9` by exact branch-and-bound). At `n = 4`, the 2-bit Gray code gives `C_4 [] C_4 ~= Q_4` (the 4-dimensional hypercube), confirming `gamma_s(Q_4) = 6` (`k = 5` proved `UNSAT` in 264 nodes; 6-guard witness in `witnesses/secure_hypercube_Q4.json`), in agreement with Burdett & Haythorpe (2020) Table 1.

---

## 4. Result 3: Complete Exact 2-Rainbow Domination on the Torus `C_7 [] C_n`

### 4.1 Prior Baselines and Positive Controls

- **Lower bound `5n/2`**: Brezovnik, Rupnik Poklukar, & Zerovnik (`arXiv:2409.18510`, *Ars Mathematica Contemporanea*, `doi:10.26493/1855-3974.3168.74d`) established `gamma_{r2}(C_7 [] C_n) >= 5n/2` (hence `>= ceil(5n/2)` by integrality) alongside the upper bound `3n` for `6 | n`, and discussed algebraic transfer-matrix methods in Section 5 (pp. 14-15).
- **Nov 2026 additive upper bound and periodicity existence**: `G-briel-cyber/torus-rainbow-domination` (Nov 2026) proved `ceil(5n/2) <= gamma_{r2}(C_7 [] C_n) <= floor(5(n+2)/2)`, showed equality `gamma_{r2}(C_7 [] C_{84k}) = 210k`, and gave a proof of eventual periodicity for fixed width `m`, while leaving both the explicit period and the exact supremum open. Note carefully the baseline harmonization: relative to `ceil(5n/2)`, the prior upper bound `floor(5(n+2)/2) = floor(5n/2) + 5` allows excess up to `5` on even `n` and `4` on odd `n`; relative to `5n/2`, it allows `5` on even `n` and `4.5` on odd `n`. Thus the worst-case additive gap above both `ceil(5n/2)` and `5n/2` was `5`.
- **Width-6 resolution (`C_6 [] C_n`)**: `hxr531713-spec/two-rainbow-domination-lean` (Dec 2026) established `gamma_{r2}(C_6 [] C_n)` for `n >= 6` and `gamma_I(C_6 [] C_n) = 2n + {0, 2, 2} (n mod 3)`. Our solver reproduces `C_6 [] C_n` (`A^{15+6} = A^{15} + 12J` for `gamma_{r2}`; `A^{14+3} = A^{14} + 6J` for `gamma_I`) as well as `C_3 [] C_n`, `C_4 [] C_n`, and `C_5 [] C_n` (`(24,6,6)`, `(32,8,12)`, `(48,60,120)`).
- **Calibration qualification on `C_4 [] C_6`**: Both our transfer matrix and direct exhaustive search (`witnesses/rainbow2_torus_4x6.json`, with red at `{0, 2, 10, 13, 16}` and blue at `{7, 10, 13, 21, 23}` in row-major order, both colors at `10` and `13`) yield `gamma_{r2}(C_4 [] C_6) = 10` in both orientations, whereas direct substitution into the summary display on page 4 of `arXiv:2409.18510` evaluates to `11`. All other `C_4 [] C_n` lengths (`n >= 4`) agree with that display.

### 4.2 Complete Exact Period-84 Formula for `gamma_{r2}(C_7 [] C_n)`

An initial period-28 test (`A^{32+28} = A^{32} + 70 J`) failed in `69,964,987` orbit-reduced entries (logged in `data/dead_end_ledger.csv`), motivating a full period-84 investigation.

### Theorem 4.1 (Complete Exact Formula for `gamma_{r2}(C_7 [] C_n)`, all `n >= 3`)
Over the `97,391` valid column states (`3,830` canonical `D_7 x Z_2` orbit representatives), the 2-rainbow transfer matrix `A` for `C_7 [] C_n` satisfies the exact entrywise tropical identity
```text
A^{144} = A^{60} + 210 J
```
with zero mismatches across all `3,830 x 97,391 = 373,007,530` orbit-reduced entries. Moreover, the prefix `3 <= n <= 59` agrees with its `+84` translate. Consequently, for **every** integer `n >= 3` (with zero exceptions):
```text
gamma_{r2}(C_7 [] C_n) = ceil(5n / 2) + e_{r2}(n mod 84),
```
where the 84-entry excess vector `e_{r2}(0..83)` (displayed in three 28-residue blocks) is:
```text
r =  0..27:  0 2 2 0 2 1 1 2 1 1 2 2 2 2 1 2 2 1 2 1 3 1 1 2 2 0 3 2
r = 28..55:  0 2 2 0 2 1 1 1 1 1 3 0 2 2 3 2 2 1 2 1 2 1 1 2 2 0 3 2
r = 56..83:  0 2 2 0 3 1 1 1 2 1 2 0 2 2 1 2 2 2 2 1 2 1 1 2 2 0 3 2
```

*Proof notes on arithmetic exactness.* In `verification/verify_labeled_transfer.cpp`, 48 independent orbit starts are batched in parallel. At every step divisible by 7 starting at `n = 14`, `17` is subtracted from every finite entry (asserting nonnegativity `>= 17`) and accumulated into an exact integer offset; from `n = 4` onward every active stored entry is asserted strictly below `200`, and each column adds at most `14`, guaranteeing zero `uint8_t` saturation (`< 255`) anywhere in the computation. Over 84 steps the accumulated offset change is `12 * 17 = 204`, so `A^{144} = A^{60} + 210 J` corresponds to an exact stored shift of `+6` across all `373,007,530` entries (`0` mismatches).

**Corollaries of Theorem 4.1:**
1. **Sharp universal supremum = 3 (attained infinitely often):** The maximum excess `e_{r2}(r) = 3` occurs if and only if
   ```text
   n = 20, 26, 38, 42, 54, 60, 82 (mod 84).
   ```
   Because all 7 peak residues are even and every odd residue satisfies `e_{r2}(r) <= 2` (so `gamma_{r2}(C_7 [] C_n) - 5n/2 <= 2.5` for all odd `n`), both normalized suprema equal `3`:
   ```text
   sup_{n >= 3} (gamma_{r2}(C_7 [] C_n) - ceil(5n / 2)) = sup_{n >= 3} (gamma_{r2}(C_7 [] C_n) - 5n / 2) = 3.
   ```
   This reduces the worst-case additive gap from `5` to the exact sharp value `3`.
2. **Exact baseline equality (11 residue classes mod 84):** `gamma_{r2}(C_7 [] C_n) = ceil(5n/2)` holds if and only if `n mod 84 in {0, 3, 25, 28, 31, 39, 53, 56, 59, 67, 81}`. This encompasses all three period-28 families:
   - `gamma_{r2}(C_7 [] C_{28k}) = 70k = 5n/2` for all `k >= 1` (tightening the prior `n = 84k` family by a factor of 3);
   - `gamma_{r2}(C_7 [] C_{28k + 3}) = 70k + 8 = ceil(5n/2)` for all `k >= 0`;
   - `gamma_{r2}(C_7 [] C_{28k + 25}) = 70k + 63 = ceil(5n/2)` for all `k >= 0`;
   together with the two additional period-84 families `n = 39 (mod 84)` and `n = 67 (mod 84)`.
3. **DP-free constructive upper bound via 28 glued tiles:** Anchored at column state `s* = 143155`, the explicit `7 x 28` weight-70 tile `T_{28}` (`witnesses/rainbow2_c7_anchor143155_n28.json`) and 28 residue tiles `T_r` (`r = 3..30`) satisfy `weight(T_r) <= ceil(5r/2) + 3` with exact excesses
   ```text
   r = 3..30:  0 3 1 1 2 2 1 3 2 2 2 3 2 2 2 2 1 3 1 1 2 2 0 3 2 0 2 2.
   ```
   Because 2-rainbow domination is radius-1 local and every block has length at least 3, verifying all 84 joins `T_{28}^k o T_r` (`k = 1, 2, 3`) and `T_{28} o T_{28}` directly on literal torus adjacency lists (`verification/verify_all.py`) gives a completely solver-independent proof of `gamma_{r2}(C_7 [] C_n) <= ceil(5n/2) + 3` for all `n >= 3` and of the three period-28 exact families.
4. **Separation from Italian domination:** Comparing Theorem 4.1 with Section 7 shows `gamma_{r2}(C_7 [] C_{42}) = 108` vs `gamma_I(C_7 [] C_{42}) = 105`, a gap of `3` (attained at all `n = 42 (mod 84)`).

---

## 5. Result 4: Exact Italian and 2-Rainbow Domination on Rectangular Grids `P_m [] P_n` (`m = 4..8`)

### 5.1 Baselines (Rao & Talon 2019 and Gao, Feng, & Yang 2021)

For Italian domination on rectangular grids `P_m [] P_n`:
- **Gao, Feng, & Yang (2021)** [*J. Comb. Optim.*, `doi:10.1007/s10878-020-00694-x`] give general grid bounds `(mn)/3 + (m+n-4)/9 <= gamma_I(P_m [] P_n) <= (mn + 2m + 2n - 8)/3`, yielding asymptotic column-slope bounds `[m/3 + 1/9, m/3 + 2/3]`.
- **Rao & Talon (2019)** [*Discrete Math. Theor. Comput. Sci.*, `arXiv:1810.12896`] determine exact ordinary 2-domination `gamma_2(P_m [] P_n)` for all grids. Since `gamma_I(G) <= gamma_2(G)`, Rao & Talon's `gamma_2` slopes (`7/4, 15/7, 28/11, 53/18, 10/3` for `m = 4..8`) provide a strictly tighter prior upper-slope baseline for `gamma_I` at `m = 4, 5, 6, 7` (note that `gamma_2` does not bound `gamma_{r2}` in general).

### 5.2 Ten Exact Grid Periodicity Theorems (`m = 4..8`)

### Theorem 5.1 (Exact `gamma_I(P_m [] P_n)` and `gamma_{r2}(P_m [] P_n)` for `m = 4, 5, 6, 7, 8`)
For each width `m in {4, 5, 6, 7, 8}` and each parameter in `{gamma_I, gamma_{r2}}`, the transfer vector satisfies the exact entrywise identity `v^{(t + p)} = v^{(t)} + d * 1` (`0` mismatches) with parameters below. For every `n >= t`, `f(n) = f(t + ((n - t) mod p)) + d * floor((n - t) / p)`.

| Width `m` | `gamma_I`: states, `(t, p, d)` | `gamma_{r2}`: states, `(t, p, d)` | Exact Slope | GFY LB | Rao-Talon `gamma_2` UB | Exact `n` where `gamma_{r2} = gamma_I + 1` |
| ---: | --- | --- | ---: | ---: | ---: | --- |
| 4 | `287`, `(12, 6, 10)` | `933`, `(12, 6, 10)` | `5/3 = 1.6667` | `1.4444` | `7/4 = 1.7500` | `n = 5` (`9` vs `10`) |
| 5 | `1,114`, `(23, 1, 2)` | `4,811`, `(22, 1, 2)` | `2.0000` | `1.7778` | `15/7 = 2.1429` | `n = 4` (`9` vs `10`) |
| 6 | `4,324`, `(39, 5, 12)` | `24,807`, `(42, 5, 12)` | `12/5 = 2.4000` | `2.1111` | `28/11 = 2.5455` | none (`gamma_I = gamma_{r2}` for all `n >= 1`) |
| 7 | `16,784`, `(37, 4, 11)` | `127,913`, `(51, 4, 11)` | `11/4 = 2.7500` | `2.4444` | `53/18 = 2.9444` | none (`gamma_I = gamma_{r2}` for all `n >= 1`) |
| 8 | `65,149`, `(49, 8, 25)` | `659,561`, `(65, 8, 25)` | `25/8 = 3.1250` | `2.7778` | `10/3 = 3.3333` | `n in {13, 19, 27}`: `(42,43)`, `(61,62)`, `(86,87)` |

Our exact asymptotic slope strictly improves on Rao & Talon's `gamma_2` upper slope AND Gao, Feng, & Yang's lower slope at every width `m = 4, 5, 6, 7, 8`.

### 5.3 Complete Initial Values (`n = 1` through `t + p - 1`)

All sequences below are also stored in machine-readable form in `data/grid_initial_values.json` and checked directly by `verification/verify_all.py`:

- **`gamma_I(P_4 [] P_n)`** (`t=12, p=6, d=10`; `n = 1..17`): `3, 4, 6, 8, 9, 11, 13, 15, 16, 18, 20, 22, 23, 25, 26, 28, 30`.
- **`gamma_{r2}(P_4 [] P_n)`** (`t=12, p=6, d=10`; `n = 1..17`): identical except `n = 5` gives `10`.
- **`gamma_I(P_5 [] P_n)`** (`t=23, p=1, d=2`; `n = 1..23`): `3, 5, 7, 9, 10, 13, 15, 17, 18, 20, 23, 25, 26, 28, 30, 33, 34, 36, 38, 40, 42, 44, 46` (equals `2n` for all `n >= 17`).
- **`gamma_{r2}(P_5 [] P_n)`** (`t=22, p=1, d=2`; `n = 1..22`): identical except `n = 4` gives `10`.
- **`gamma_I(P_6 [] P_n) = gamma_{r2}(P_6 [] P_n)`** (`t_I=39, t_R=42, p=5, d=12`; `n = 1..46`): `4, 6, 8, 11, 13, 16, 18, 21, 23, 26, 28, 30, 33, 36, 38, 40, 43, 45, 47, 50, 53, 55, 57, 60, 62, 64, 67, 70, 72, 74, 77, 79, 81, 84, 86, 89, 91, 94, 96, 98, 101, 103, 106, 108, 110, 113`.
- **`gamma_I(P_7 [] P_n) = gamma_{r2}(P_7 [] P_n)`** (`t_I=37, t_R=51, p=4, d=11`; `n = 1..54`): `4, 7, 10, 13, 15, 18, 21, 24, 26, 30, 32, 35, 38, 41, 43, 46, 49, 52, 54, 57, 60, 63, 66, 68, 71, 74, 77, 79, 82, 85, 88, 91, 93, 96, 99, 102, 104, 107, 110, 113, 115, 118, 121, 124, 126, 129, 132, 135, 137, 140, 143, 146, 148, 151`.
- **`gamma_I(P_8 [] P_n)`** (`t=49, p=8, d=25`; `n = 1..56`): `5, 8, 11, 15, 17, 21, 24, 26, 30, 33, 36, 39, 42, 46, 49, 52, 55, 59, 61, 65, 68, 71, 74, 77, 80, 84, 86, 90, 93, 96, 99, 102, 105, 109, 112, 115, 118, 121, 124, 127, 130, 134, 137, 140, 143, 146, 149, 152, 155, 159, 162, 165, 168, 171, 174, 177`.
- **`gamma_{r2}(P_8 [] P_n)`** (`t=65, p=8, d=25`; `n = 1..72`): matches `gamma_I(P_8 [] P_n)` (extended periodically for `n >= 49`) at every length except `n = 13` (`43` vs `42`), `n = 19` (`62` vs `61`), and `n = 27` (`87` vs `86`); the periodic block `n = 65..72` is `205, 209, 212, 215, 218, 221, 224, 227`.

---

## 6. Independent Confirmation of Prior Correction: `gamma_s(P_3 [] P_n)`

In **Theorem 24** of Haythorpe & Newcombe (`arXiv:2103.01406v2`; journal publication *Discrete Applied Mathematics* 309, 2022, pp. 32-45, internal journal numbering not inspected in full; `P_3 [] C_n` is Theorem 32 in `arXiv:2103.01406v2`), the published statement gives `gamma_s(P_3 [] P_n) = n + 1` for `2 <= n <= 8` or `n = 10`, and `n + 2` for `n = 9` or `n >= 11`.

**Prior Credit:** This boundary error at `n in {8, 9, 10}` and the complete corrected formula for all `n >= 2` were previously established and formally verified in Lean 4 by **Google DeepMind** in [https://github.com/google-deepmind/formal-papers-2021/tree/main/arxiv/2103.01406](https://github.com/google-deepmind/formal-papers-2021/tree/main/arxiv/2103.01406) (`README` Section 4 and `P3PathExact.lean`, commit `12b48232cb`, dated 2026-12-05). This result is therefore NOT counted among the 16 novel theorems of this work.

For completeness, our independent transfer-matrix (`v^{13+1} = v^{13} + 1 * 1` over `512` states) and exact branch-and-bound computations confirm Google DeepMind's corrected formula (and extend it trivially to `n = 1`, where `gamma_s(P_3 [] P_1) = 2`):
```text
gamma_s(P_3 [] P_n) = n + 1   if 1 <= n <= 7 or n = 9,
                      n + 2   if n = 8 or n >= 10.
```
Specifically:
- `n = 8`: `k = 9` proved `UNSAT` (6,032 search nodes), witness of size `10` in `witnesses/secure_grid_3x8.json`.
- `n = 9`: `k = 9` proved `UNSAT` (2,009 search nodes), explicit 10-guard SDS `S = {1, 4, 7, 9, 12, 14, 17, 19, 22, 25}` in `witnesses/secure_grid_3x9.json`.
- `n = 10`: `k = 11` proved `UNSAT` (26,407 search nodes), witness of size `12` in `witnesses/secure_grid_3x10.json`.

---

## 7. Open-Baseline Exact Computation: `gamma_I(C_7 [] C_n)` (Priority Held)

Our exact transfer-matrix computation for Italian domination on `C_7 [] C_n` (`1,088` canonical `D_7` orbits x `13,298` valid states) verifies `A^{18+14} = A^{18} + 35 J` (`0` mismatches), yielding for every `n >= 3`:
```text
gamma_I(C_7 [] C_n) = ceil(5n / 2) + e_I(n mod 14),
e_I(0..13) = [0, 2, 2, 0, 2, 1, 1, 1, 1, 1, 2, 0, 2, 2].
```

**Priority Status (Held):** Direct computation shows that `gamma_I(C_7 [] C_n) = gamma_2(C_7 [] C_n)` (ordinary 2-domination) for every `3 <= n <= 30`. **Shaheen (2013)**, *"On the 2-domination number of Cartesian product of two cycles"*, *Advances and Applications in Discrete Mathematics* 12(1), pp. 83-108 ([abstract](https://www.pphmj.com/abstract/7631.htm); see also Shaheen 2009, `doi:10.1080/00207160701690284`), is indexed as treating `gamma_2(C_m [] C_n)` up to `m = 7`, but the full text returned HTTP 403 and could not be inspected. Because `gamma_I <= gamma_2`, we explicitly **hold any priority claim** on the `gamma_I(C_7 [] C_n)` closed form and exclude it from our count of 16 novel theorems. If Shaheen's `C_7` formula matches, the upper bound follows from Shaheen (2013) while the transfer-matrix calculation establishes the matching Italian lower bound across all `n >= 3`.

*(Footnote on `C_8 [] C_n`: Finite exact computation for `3 <= n <= 15` yields `gamma_I(C_8 [] C_n) = 3n` except `gamma_I(C_8 [] C_5) = 16`. Since Brezovnik et al. (`arXiv:2409.18510`, p. 3) adopt the convention `m <= n`, `C_8 [] C_5` transposes to `C_5 [] C_8 = 16` and lies outside the ordered domain of the width-8 row.)*

---

## 8. Verification Protocol and Literature-Search Scope

### 8.1 Clean-Room Verification Suite

Running `python3 verification/verify_all.py` executes five independent verification layers:
1. **173/173 explicit witnesses** verified from literal textbook definitions (zero shared code with any solver).
2. **84 glued torus joins `T_{28}^k o T_r`** (`k = 1, 2, 3`, `r = 3..30`) plus `T_{28} o T_{28}`.
3. **15 hostile negative controls** (all strictly rejected), including a targeted swap on `P_3 [] P_9` (`{1, 12} -> {2, 11}`) that preserves both ordinary domination and cardinality 10 while failing secure defense solely at vacancy 23.
4. **55 exact branch-and-bound optimality proofs** (`verification/verify_bnb_secure.cpp`), independently certifying both `UNSAT` at `opt - 1` and `SAT` at `opt`.
5. **Exact integer tropical matrix/vector checks** (`verification/verify_secure_transfer.cpp` and `verification/verify_labeled_transfer.cpp`), certifying 0 mismatches across all 8 secure families, all 10 rectangular grids (`m = 4..8`), all torus positive controls, `C_7 [] C_n` Italian, and `C_7 [] C_n` 2-rainbow (`A^{144} = A^{60} + 210 J`).

### 8.2 Priority Qualifications and Literature-Search Boundaries

Where this paper states that no earlier closed-form proof was located in searched open literature, that statement reflects searches of arXiv, GitHub, zbMATH, Semantic Scholar, OEIS, and Zenodo conducted through December 2026, subject to explicit limits: OpenAlex queries and many Crossref title queries were rate-limited (HTTP 429); HAL was not searched directly; and paywalled full texts not inspected in full include Shaheen (2013, 2009), the *Discrete Applied Mathematics* 309 journal PDF (arXiv v2 was read directly), Cockayne et al. (2005, *Utilitas Mathematica* 67), Gao, Feng, & Yang (2021), Gao, Wang, Liu, & Yang (2020, `doi:10.3390/math8040465`), Repolusk & Zerovnik (2018, *Ars Combin.* 137), and Zerovnik (2025, `doi:10.1007/s40314-025-03201-2`).

---

## References

1. B. Bresar, M. A. Henning, and D. F. Rall, *Rainbow domination in graphs*, Taiwanese J. Math. 12(1) (2008), 213-225.
2. S. Brezovnik, D. Rupnik Poklukar, and J. Zerovnik, *2-Rainbow domination of Cartesian product of cycles*, Ars Mathematica Contemporanea (2024), `doi:10.26493/1855-3974.3168.74d`, `arXiv:2409.18510`.
3. R. Burdett and M. Haythorpe, *Computing the secure domination number of graphs*, Annals of Operations Research 295 (2020), 561-573, `arXiv:1911.02198`.
4. M. Chellali, T. W. Haynes, S. T. Hedetniemi, and A. A. McRae, *Roman `{2}`-domination*, Discrete Applied Mathematics 204 (2016), 22-28.
5. E. J. Cockayne, P. J. P. Grobler, W. R. Grundlingh, J. Munganga, and J. H. van Vuuren, *Protection of a graph*, Utilitas Mathematica 67 (2005), 19-32.
6. H. Gao, X. Feng, and Y. Yang, *Italian domination in grid graphs*, Journal of Combinatorial Optimization 41 (2021), `doi:10.1007/s10878-020-00694-x`.
7. H. Gao, K. Wang, X. Liu, and Y. Yang, *Italian domination on Cartesian products of cycles*, Mathematics 8(4) (2020), 465, `doi:10.3390/math8040465`.
8. `G-briel-cyber`, *torus-rainbow-domination* (Nov 2026), [https://github.com/G-briel-cyber/torus-rainbow-domination](https://github.com/G-briel-cyber/torus-rainbow-domination).
9. Google DeepMind, *formal-papers-2021 / arxiv / 2103.01406* (commit `12b48232cb`, Dec 5, 2026), [https://github.com/google-deepmind/formal-papers-2021/tree/main/arxiv/2103.01406](https://github.com/google-deepmind/formal-papers-2021/tree/main/arxiv/2103.01406).
10. M. Haythorpe and A. Newcombe, *Secure domination in Cartesian products of paths and cycles*, Discrete Applied Mathematics 309 (2022), 32-45, `doi:10.1016/j.dam.2021.11.008`, `arXiv:2103.01406v2`.
11. `hxr531713-spec`, *two-rainbow-domination-lean* (Dec 2026), [https://github.com/hxr531713-spec/two-rainbow-domination-lean](https://github.com/hxr531713-spec/two-rainbow-domination-lean).
12. W. Lyle, *All-Guards Eternal Domination of Generalized Petersen Graphs P(n, 3) and P(5q, 2)*, Zenodo (2026), [https://doi.org/10.5281/zenodo.25788753](https://doi.org/10.5281/zenodo.25788753).
13. M. Rao and A. Talon, *The 2-domination and Roman domination numbers of grid graphs*, Discrete Mathematics & Theoretical Computer Science 21(1) (2019), `arXiv:1810.12896`.
14. R. Shaheen, *On the 2-domination number of Cartesian product of two cycles*, Advances and Applications in Discrete Mathematics 12(1) (2013), 83-108, [https://www.pphmj.com/abstract/7631.htm](https://www.pphmj.com/abstract/7631.htm) (see also `doi:10.1080/00207160701690284`).
15. J. Zerovnik, *2-Rainbow domination on cylinders*, Computational and Applied Mathematics (2025), `doi:10.1007/s40314-025-03201-2`.
