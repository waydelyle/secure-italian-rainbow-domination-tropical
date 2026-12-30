# Exact Tropical Matrix Formulas for Secure, 2-Rainbow, and Italian Domination on Generalized Petersen Graphs, Width-4 Grids and Cylinders, and C_7 [] C_n Tori

**Author**: Wayde Lyle, Independent (Isle of Man)  
**ORCID**: [0009-0002-3379-4540](https://orcid.org/0009-0002-3379-4540)  
**License**: MIT  
**Related Work**: Wayde Lyle (2026), *All-Guards Eternal Domination of Generalized Petersen Graphs P(n, 3) and P(5q, 2)*, Zenodo, [https://doi.org/10.5281/zenodo.25788753](https://doi.org/10.5281/zenodo.25788753)

---

## Overview

This repository provides exact tropical (min-plus) transfer-matrix periodicity proofs, independently verified explicit witnesses, glued torus constructions, structured prefix tables, and a clean-room C++20/Python verification suite resolving **16 exact infinite-family domination theorems** across three graph domination parameters (`gamma_s` secure domination, `gamma_{r2}` 2-rainbow domination, and `gamma_I` Italian / Roman `{2}` domination) for which no earlier closed-form proof was located in searched open literature:

1. **Secure Domination on Generalized Petersen Graphs `GP(n, 2)` and `GP(n, 3)` (2 theorems)**:
   - Exact closed form for `gamma_s(GP(n, 2))` for all `n >= 5` via `A^{19+7} = A^{19} + 5J` (`357 x 357`) plus exact branch-and-bound on the triangle case `GP(6, 2) = 5`, reproducing 11/11 entries of Burdett & Haythorpe (*Ann. Oper. Res.* 295, 2020, `arXiv:1911.02198`, Table 1) and completing all six timed-out entries `n = 60, 65, 70, 75, 80, 85` as `44, 47, 50, 54, 58, 61`.
   - Exact closed form for `gamma_s(GP(n, 3))` for all `n >= 7` via `A^{50+7} = A^{50} + 5J` (`2,769 x 2,769`) plus exact branch-and-bound on the triangle case `GP(9, 3) = 7`.
2. **Secure Domination on Width-4 Grids, Cylinders, and Tori (3 theorems)**:
   - Exact closed forms for `gamma_s(P_4 [] P_n)` (`n >= 1`, `v^{20+3} = v^{20} + 4`), `gamma_s(P_4 [] C_n)` (`n >= 4`, `A^{30+3} = A^{30} + 4J`), and `gamma_s(C_4 [] C_n)` (`n >= 4`, `A^{14+6} = A^{14} + 8J`), matching `gamma_s(C_4 [] C_4) = gamma_s(Q_4) = 6`.
3. **Complete Exact 2-Rainbow Domination on the Torus `C_7 [] C_n` (1 theorem)**:
   - Entrywise tropical matrix periodicity `A^{144} = A^{60} + 210 J` across all `3,830 x 97,391 = 373,007,530` orbit-reduced entries gives the complete exact formula `gamma_{r2}(C_7 [] C_n) = ceil(5n/2) + e_{r2}(n mod 84)` for all `n >= 3` with zero exceptions.
   - Proves the sharp supremum `sup_{n >= 3} (gamma_{r2}(C_7 [] C_n) - ceil(5n/2)) = sup_{n >= 3} (gamma_{r2}(C_7 [] C_n) - 5n/2) = 3` (attained infinitely often at the 7 exact even residue classes `n = 20, 26, 38, 42, 54, 60, 82 (mod 84)`), reducing the worst-case prior additive gap from `5` (`floor(5(n+2)/2)` of `G-briel-cyber`, Nov 2026, over the `5n/2` lower bound of Brezovnik et al., `doi:10.26493/1855-3974.3168.74d`) to `3`.
   - Establishes exact baseline equality at all 11 residue classes `0, 3, 25, 28, 31, 39, 53, 56, 59, 67, 81 (mod 84)` (containing the three period-28 families `28k, 28k+3, 28k+25` plus `39, 67 mod 84`), alongside an independent DP-free constructive proof of `gamma_{r2}(C_7 [] C_n) <= ceil(5n/2) + 3` via 28 verified glued tiles `T_{28} o T_r`.
4. **Exact Italian and 2-Rainbow Domination on Rectangular Grids `P_m [] P_n` for `m = 4..8` (10 theorems)**:
   - Exact tropical vector periodicity theorems for both `gamma_I(P_m [] P_n)` and `gamma_{r2}(P_m [] P_n)` across all five widths `m = 4, 5, 6, 7, 8` (including `gamma_{r2}(P_8 [] P_n)` via `v^{65+8} = v^{65} + 25` over `659,561` states), strictly tightening the Rao & Talon (2019, `arXiv:1810.12896`) `gamma_2` upper-slope baseline and Gao, Feng, & Yang (2021) bounds at every width, with full initial value tables in [data/grid_initial_values.json](data/grid_initial_values.json).

Two additional verified computations are included separately and NOT counted among the 16 novel theorems above:

- **Independent Confirmation of Prior Correction (`P_3 [] P_n`)**: Independent branch-and-bound and transfer-matrix confirmation of **Google DeepMind's prior correction** ([formal-papers-2021](https://github.com/google-deepmind/formal-papers-2021/tree/main/arxiv/2103.01406), commit `12b48232cb`, 2026-12-05) of Theorem 24 of Haythorpe & Newcombe (`arXiv:2103.01406v2`), giving `gamma_s(P_3 [] P_n) = 10, 10, 12` at `n = 8, 9, 10` and `n + 1` (`1 <= n <= 7` or `n = 9`), `n + 2` (`n = 8` or `n >= 10`).
- **Open-Baseline Exact Computation (`gamma_I(C_7 [] C_n)`)**: Exact periodicity `A^{18+14} = A^{18} + 35 J` gives `gamma_I(C_7 [] C_n) = ceil(5n/2) + e_I(n mod 14)` for all `n >= 3`, matching ordinary 2-domination `gamma_2(C_7 [] C_n)` for all `3 <= n <= 30`. Priority on this closed form is **held** pending full-text inspection of Shaheen (2013, *Adv. Appl. Discrete Math.* 12(1), pp. 83-108, [abstract](https://www.pphmj.com/abstract/7631.htm), full text inaccessible via HTTP 403).

---

## Diagnostic Figures

![Exact 2-Rainbow and Italian Domination on C_7 [] C_n](figures/c7_torus_rainbow2_and_italian.png)

![Exact Secure Domination and Grid Slopes](figures/secure_domination_and_grid_slopes.png)

---

## Summary of Principal Formulas

| Family | Parameter | Exact Periodicity Proof | Exact Formula / Asymptotic Slope | Status |
| --- | --- | --- | --- | --- |
| `GP(n, 2)` (`n >= 5`) | `gamma_s` | `A^{19+7} = A^{19} + 5J` (`357 x 357`) + BnB `GP(6,2)=5` | `ceil(5n/7) + 1` if `n = 4 (mod 7)` else `ceil(5n/7)` | New theorem |
| `GP(n, 3)` (`n >= 7`) | `gamma_s` | `A^{50+7} = A^{50} + 5J` (`2,769 x 2,769`) + BnB `GP(9,3)=7` | `ceil(5n/7)` if `n = 0,3,6 (mod 7)` or `n in {9,12}`, else `ceil(5n/7) + 1` | New theorem |
| `P_4 [] P_n` (`n >= 1`) | `gamma_s` | `v^{20+3} = v^{20} + 4` (`4,096` states) | `2` (`n=1`); `4n/3 + 1` (`n in {3,6,9,12}`); `floor(4n/3) + 2` otherwise | New theorem |
| `P_4 [] C_n` (`n >= 4`) | `gamma_s` | `A^{30+3} = A^{30} + 4J` (`1,836 x 1,836`) | `2 * ceil(2n/3)` | New theorem |
| `C_4 [] C_n` (`n >= 4`) | `gamma_s` | `A^{14+6} = A^{14} + 8J` (`1,510 x 1,510`) | `2 * ceil(2n/3) - 1` if `n = 5 (mod 6)` else `2 * ceil(2n/3)` | New theorem |
| `C_7 [] C_n` (`n >= 3`) | `gamma_{r2}` | `A^{60+84} = A^{60} + 210 J` (`3,830 x 97,391`) + 28 glued tiles | `ceil(5n/2) + e_{r2}(n mod 84)`, sharp `sup = 3` at 7 residues mod 84 | New theorem |
| `P_m [] P_n` (`m = 4..8`) | `gamma_I` | `v^{t+p} = v^t + d` (`(t,p,d)` in `data/grid_initial_values.json`) | Exact slopes `5/3, 2, 12/5, 11/4, 25/8` (tightening Rao & Talon 2019 `gamma_2`) | 5 new theorems |
| `P_m [] P_n` (`m = 4..8`) | `gamma_{r2}` | `v^{t+p} = v^t + d` (incl. `m=8`: `v^{65+8} = v^{65} + 25`, `659,561` states) | Exact slopes `5/3, 2, 12/5, 11/4, 25/8`; separates from `gamma_I` at `P_4[]P_5`, `P_5[]P_4`, `P_8[]P_{13,19,27}` | 5 new theorems |
| `P_3 [] P_n` (`n >= 1`) | `gamma_s` | `v^{13+1} = v^{13} + 1` (`512` states) + BnB `n=8,9,10` | `n+1` (`1 <= n <= 7` or `n = 9`), `n+2` (`n = 8` or `n >= 10`) | Independent confirmation of Google DeepMind (2026-12-05) |
| `C_7 [] C_n` (`n >= 3`) | `gamma_I` | `A^{18+14} = A^{18} + 35 J` (`1,088 x 13,298`) | `ceil(5n/2) + e_I(n mod 14)`, `e_I = [0,2,2,0,2,1,1,1,1,1,2,0,2,2]` | Open-baseline exact (priority held pending Shaheen 2013) |

---

## Repository Contents

- [paper/MANUSCRIPT.md](paper/MANUSCRIPT.md): Full technical manuscript with exact definitions, transfer-automaton proofs, complete prefix and residue tables, literature-search scope and priority qualifications, and references.
- [data/dead_end_ledger.csv](data/dead_end_ledger.csv): Structured RFC-4180 CSV ledger of all positive controls, dead ends, exact theorems, and prior-art baselines.
- [data/grid_initial_values.json](data/grid_initial_values.json): Machine-readable initial values (`n = 1 .. t + p`) for all 10 rectangular grid theorems (`gamma_I` and `gamma_{r2}` for `m = 4..8`).
- [data/c7_rainbow2_residues.json](data/c7_rainbow2_residues.json): Machine-readable 84-residue excess vector `e_{r2}(n mod 84)` and 14-residue vector `e_I(n mod 14)` for `C_7 [] C_n`.
- [witnesses/](witnesses/): 173 independently verified JSON witnesses (118 secure, 22 Italian, 33 2-rainbow, including all 28 anchor-143155 tiles `T_3..T_{30}`, `GP(6, 2)`, `GP(9, 3)`, `Q_4`, and the `C_4 [] C_6 = 10` calibration witness).
- [verification/verify_all.py](verification/verify_all.py): Clean-room end-to-end verification driver.
- [verification/verify_bnb_secure.cpp](verification/verify_bnb_secure.cpp), [verification/verify_secure_transfer.cpp](verification/verify_secure_transfer.cpp), [verification/verify_labeled_transfer.cpp](verification/verify_labeled_transfer.cpp): Portable C++20 exact verifiers (compiled into a temporary directory by `verify_all.py`).
- [figures/](figures/): Publication-grade diagnostic PNG figures and generator script [figures/generate_figures.py](figures/generate_figures.py).
- [SHA256SUMS](SHA256SUMS): Complete SHA-256 integrity manifest covering all non-manifest repository files.

---

## Reproducing All Verification Checks

Requires Python 3.9+ and a C++20 compiler (`clang++` or `g++`):

```bash
python3 verification/verify_all.py
```

This checks:
1. All **173/173** archived JSON witnesses from literal textbook definitions (upper bounds).
2. All **28 glued torus constructions** `T_{28}^k o T_r` (`k = 1, 2, 3`, `r = 3..30`) plus `T_{28} o T_{28}`.
3. **15/15 hostile negative controls** (subtle guard swaps preserving domination, single-guard removals, label decrements, single-color flips, broken wrap seams, and misaligned tile joins; all strictly rejected).
4. **55 exact raw-definition branch-and-bound instances** (including triangle cases `GP(6, 2) = 5` and `GP(9, 3) = 7`, `Q_4 = 6`, `P_3 [] P_{8,9,10}`, and width-4 products).
5. All **8 secure transfer-matrix periodicities**, all **10 rectangular grid periodicities** (`m = 4..8`, Italian and 2-rainbow), torus positive controls (including `C_4 [] C_6 = 10`), `C_7 [] C_n` Italian (`A^{18+14} = A^{18} + 35 J`), and the complete `C_7 [] C_n` 2-rainbow periodicity theorem (`A^{60+84} = A^{60} + 210 J` across all `373,007,530` orbit-reduced entries).
6. Strict RFC-4180 CSV uniformity on `data/dead_end_ledger.csv`, `.zenodo.json` validation, and integrity verification (`shasum -a 256 -c SHA256SUMS`).

For a quick smoke check without the 373M-entry `C_7 [] C_n` 2-rainbow run (~3 seconds total):

```bash
python3 verification/verify_all.py --skip-c7-r2
```
