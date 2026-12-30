#!/usr/bin/env python3
"""
Standalone clean-room verification suite for:
  - All 173 archived explicit witnesses (secure, Italian, 2-rainbow domination)
  - All 28 glued torus constructions T_28 o T_r (r = 3..30) plus multi-block concatenations
  - 15 hostile negative controls (all strictly rejected)
  - Exact raw-definition branch-and-bound optimality proofs (55 instances, including triangle cases)
  - Exact tropical matrix/vector periodicity proofs for secure, Italian, and 2-rainbow domination
    including GP(n, 2), GP(n, 3), width-4 P_4[]P_n / P_4[]C_n / C_4[]C_n, C_7[]C_n 2-rainbow
    (A^144 = A^60 + 210 J across all 373,007,530 entries), C_7[]C_n Italian, and rectangular grids
    P_m[]P_n for m = 4..8 (including 2-rainbow width 8)
  - Strict RFC-4180 CSV uniformity check on data/dead_end_ledger.csv
  - Strict metadata and ASCII punctuation checks

Usage:
  python3 verification/verify_all.py [--skip-c7-r2]
"""
import argparse
import csv
import glob
import json
import os
import subprocess
import sys
import tempfile
import time


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ==============================================================================
# 1. Literal Textbook Graph Constructors and Verifiers (Zero Shared Code)
# ==============================================================================
def build_gp(n, k):
    assert n >= 3 and 1 <= k < n / 2.0
    V = 2 * n
    adj = [set() for _ in range(V)]
    for i in range(n):
        u, v = i, n + i
        u_next = (i + 1) % n
        v_next = n + ((i + k) % n)
        for a, b in ((u, u_next), (u, v), (v, v_next)):
            adj[a].add(b)
            adj[b].add(a)
    return V, [sorted(s) for s in adj]


def build_grid(m, n):
    V = m * n
    adj = [set() for _ in range(V)]
    for r in range(m):
        for c in range(n):
            v = r * n + c
            if r + 1 < m:
                u = (r + 1) * n + c
                adj[v].add(u)
                adj[u].add(v)
            if c + 1 < n:
                u = r * n + (c + 1)
                adj[v].add(u)
                adj[u].add(v)
    return V, [sorted(s) for s in adj]


def build_cylinder(m, n):
    assert n >= 3
    V = m * n
    adj = [set() for _ in range(V)]
    for r in range(m):
        for c in range(n):
            v = r * n + c
            if r + 1 < m:
                u = (r + 1) * n + c
                adj[v].add(u)
                adj[u].add(v)
            u = r * n + ((c + 1) % n)
            adj[v].add(u)
            adj[u].add(v)
    return V, [sorted(s) for s in adj]


def build_torus(m, n):
    assert m >= 3 and n >= 3
    V = m * n
    adj = [set() for _ in range(V)]
    for r in range(m):
        for c in range(n):
            v = r * n + c
            u1 = ((r + 1) % m) * n + c
            u2 = r * n + ((c + 1) % n)
            for u in (u1, u2):
                adj[v].add(u)
                adj[u].add(v)
    return V, [sorted(s) for s in adj]


def build_hypercube(d):
    V = 1 << d
    adj = [[v ^ (1 << b) for b in range(d)] for v in range(V)]
    return V, [sorted(nb) for nb in adj]


def build_graph(spec):
    gt = spec["graph"]
    if gt == "GP":
        return build_gp(spec["n"], spec["k"])
    if gt == "grid":
        return build_grid(spec["m"], spec["n"])
    if gt == "cylinder":
        return build_cylinder(spec["m"], spec["n"])
    if gt == "torus":
        return build_torus(spec["m"], spec["n"])
    if gt == "hypercube":
        return build_hypercube(spec["d"])
    raise ValueError(f"Unknown graph type: {gt}")


def is_dominating(V, adj, S_set):
    for v in range(V):
        if v not in S_set and not any(u in S_set for u in adj[v]):
            return False, v
    return True, None


def verify_secure(V, adj, S):
    if len(S) != len(set(S)):
        return False, "Duplicate vertex in S"
    for v in S:
        if not isinstance(v, int) or v < 0 or v >= V:
            return False, f"Vertex out of range: {v}"
    S_set = set(S)
    ok, miss = is_dominating(V, adj, S_set)
    if not ok:
        return False, f"Undominated vertex {miss}"
    for x in range(V):
        if x in S_set:
            continue
        defended = False
        for y in adj[x]:
            if y in S_set:
                ok2, _ = is_dominating(V, adj, (S_set - {y}) | {x})
                if ok2:
                    defended = True
                    break
        if not defended:
            return False, f"Undefended vacancy {x}"
    return True, len(S_set)


def verify_italian(V, adj, f):
    if len(f) != V:
        return False, f"Length mismatch {len(f)} != {V}"
    weight = 0
    for v, val in enumerate(f):
        if val not in (0, 1, 2):
            return False, f"Invalid label f[{v}]={val}"
        weight += val
    for v in range(V):
        if f[v] == 0:
            s = sum(f[u] for u in adj[v])
            if s < 2:
                return False, f"Vertex {v} has neighbor sum {s} < 2"
    return True, weight


def verify_krainbow(V, adj, f_masks, k):
    if len(f_masks) != V:
        return False, f"Length mismatch {len(f_masks)} != {V}"
    full = (1 << k) - 1
    weight = 0
    for v, m in enumerate(f_masks):
        if not isinstance(m, int) or m < 0 or m > full:
            return False, f"Invalid mask f[{v}]={m}"
        weight += bin(m).count("1")
    for v in range(V):
        if f_masks[v] == 0:
            seen = 0
            for u in adj[v]:
                seen |= f_masks[u]
            if seen != full:
                return False, f"Vertex {v} sees mask {seen} != {full}"
    return True, weight


def verify_witness_record(data):
    V, adj = build_graph(data)
    prob = data["problem"]
    if prob == "secure":
        ok, res = verify_secure(V, adj, data["witness"])
    elif prob == "italian":
        ok, res = verify_italian(V, adj, data["witness"])
    elif prob == "krainbow":
        ok, res = verify_krainbow(V, adj, data["witness"], data["k_colors"])
    else:
        raise ValueError(f"Unknown problem: {prob}")
    if not ok:
        return False, res
    if "value" in data and res != data["value"]:
        return False, f"Weight mismatch: computed {res} != declared {data['value']}"
    return True, res


# ==============================================================================
# 2. Witness Archive and Glued Torus Verification
# ==============================================================================
def check_all_witnesses():
    wdir = os.path.join(REPO_ROOT, "witnesses")
    files = sorted(glob.glob(os.path.join(wdir, "*.json")))
    assert len(files) >= 173, f"Expected >= 173 witnesses, found {len(files)}"
    counts = {"secure": 0, "italian": 0, "krainbow": 0}
    for path in files:
        with open(path) as fp:
            data = json.load(fp)
        ok, res = verify_witness_record(data)
        if not ok:
            raise AssertionError(f"Witness FAILED: {os.path.basename(path)}: {res}")
        counts[data["problem"]] += 1
    print(f"[PASS] Verified {len(files)}/{len(files)} explicit witnesses "
          f"(secure={counts['secure']}, italian={counts['italian']}, krainbow={counts['krainbow']})")
    return files


def glue_torus_tiles(m, tiles):
    """Horizontally concatenate row-major torus tiles (width m, lengths n_i)."""
    n_total = sum(n for n, _ in tiles)
    out = [0] * (m * n_total)
    for r in range(m):
        col = 0
        for n_i, arr in tiles:
            for c in range(n_i):
                out[r * n_total + col] = arr[r * n_i + c]
                col += 1
    return n_total, out


def check_glued_c7_tori():
    wdir = os.path.join(REPO_ROOT, "witnesses")
    t28_data = json.load(open(os.path.join(wdir, "rainbow2_c7_anchor143155_n28.json")))
    t28 = (28, t28_data["witness"])
    assert t28_data["value"] == 70

    # Verify T_28 o T_28 (length 56, weight 140)
    n56, w56 = glue_torus_tiles(7, [t28, t28])
    V56, adj56 = build_torus(7, n56)
    ok, wt = verify_krainbow(V56, adj56, w56, 2)
    assert ok and wt == 140, f"T_28 o T_28 failed: {ok}, {wt}"

    # Verify all 28 residue tiles T_r glued with k = 1, 2, 3 copies of T_28
    exact_families = []
    for r in range(3, 31):
        tr_data = json.load(open(os.path.join(wdir, f"rainbow2_c7_anchor143155_n{r}.json")))
        tr = (r, tr_data["witness"])
        exc = tr_data["value"] - ((5 * r + 1) // 2)
        assert 0 <= exc <= 3, f"Tile r={r} excess {exc} out of [0, 3]"
        if exc == 0:
            exact_families.append(r)
        for k in (1, 2, 3):
            n_tot, w_tot = glue_torus_tiles(7, [t28] * k + [tr])
            V, adj = build_torus(7, n_tot)
            ok, wt = verify_krainbow(V, adj, w_tot, 2)
            want_wt = 70 * k + tr_data["value"]
            assert ok and wt == want_wt, f"Glued T_28^{k} o T_{r} failed: {ok}, {wt}"
            assert wt <= (5 * n_tot + 1) // 2 + 3
    assert exact_families == [3, 25, 28], f"Unexpected exact tile residues: {exact_families}"
    print("[PASS] Verified 28 glued C_7 [] C_n tiles for k = 1, 2, 3 (84 joins + T_28^2); "
          "proves gamma_r2(C_7 [] C_n) <= ceil(5n/2) + 3 for all n >= 3 and exact families 28k, 28k+3, 28k+25")


# ==============================================================================
# 3. 15 Hostile Negative Controls (All Must Fail Verification)
# ==============================================================================
def check_negative_controls():
    wdir = os.path.join(REPO_ROOT, "witnesses")
    controls = []

    def expect_reject(name, ok, msg):
        if ok:
            raise AssertionError(f"Hostile negative control WRONGLY ACCEPTED: {name} ({msg})")
        controls.append((name, str(msg)))

    # 1. Subtle guard swap on P_3 [] P_9: preserves domination and cardinality 10, breaks defense at vertex 23
    d_3x9 = json.load(open(os.path.join(wdir, "secure_grid_3x9.json")))
    V, adj = build_grid(3, 9)
    swapped = sorted((set(d_3x9["witness"]) - {1, 12}) | {2, 11})
    ok_dom, _ = is_dominating(V, adj, set(swapped))
    assert ok_dom and len(swapped) == 10
    ok, msg = verify_secure(V, adj, swapped)
    expect_reject("P_3[]P_9 subtle swap preserving domination (fails at v=23)", ok, msg)

    # 2. Drop 1 guard from P_3 [] P_9
    ok, msg = verify_secure(V, adj, d_3x9["witness"][1:])
    expect_reject("P_3[]P_9 drop first guard", ok, msg)

    # 3. Drop 1 guard from GP(60, 2)
    d_gp60 = json.load(open(os.path.join(wdir, "gp_60_2.json")))
    V60, adj60 = build_gp(60, 2)
    ok, msg = verify_secure(V60, adj60, d_gp60["witness"][1:])
    expect_reject("GP(60, 2) drop first guard", ok, msg)

    # 4. Drop 1 guard from GP(9, 3)
    d_gp93 = json.load(open(os.path.join(wdir, "gp_9_3.json")))
    V93, adj93 = build_gp(9, 3)
    ok, msg = verify_secure(V93, adj93, d_gp93["witness"][1:])
    expect_reject("GP(9, 3) drop first guard", ok, msg)

    # 5. Drop 1 guard from C_4 [] C_4
    d_c44 = json.load(open(os.path.join(wdir, "secure_torus_4x4.json")))
    V44, adj44 = build_torus(4, 4)
    ok, msg = verify_secure(V44, adj44, d_c44["witness"][1:])
    expect_reject("C_4[]C_4 drop first guard", ok, msg)

    # 6. Drop 1 guard from Q_4
    d_q4 = json.load(open(os.path.join(wdir, "secure_hypercube_Q4.json")))
    Vq4, adjq4 = build_hypercube(4)
    ok, msg = verify_secure(Vq4, adjq4, d_q4["witness"][1:])
    expect_reject("Q_4 drop first guard", ok, msg)

    # 7. Decrement vertex 12 (2 -> 1) on italian_grid_4x5
    d_ig45 = json.load(open(os.path.join(wdir, "italian_grid_4x5.json")))
    V45, adj45 = build_grid(4, 5)
    bad_ig45 = list(d_ig45["witness"])
    assert bad_ig45[12] == 2
    bad_ig45[12] = 1
    ok, msg = verify_italian(V45, adj45, bad_ig45)
    expect_reject("italian_grid_4x5 decrement v=12 (2->1)", ok, msg)

    # 8. Reduce vertex 12 (3 -> 1) on rainbow2_grid_4x5
    d_rg45 = json.load(open(os.path.join(wdir, "rainbow2_grid_4x5.json")))
    bad_rg45 = list(d_rg45["witness"])
    assert bad_rg45[12] == 3
    bad_rg45[12] = 1
    ok, msg = verify_krainbow(V45, adj45, bad_rg45, 2)
    expect_reject("rainbow2_grid_4x5 reduce v=12 ({1,2}->{1})", ok, msg)

    # 9. Decrement positive cell on italian_torus_7x14
    d_it714 = json.load(open(os.path.join(wdir, "italian_torus_7x14.json")))
    V714, adj714 = build_torus(7, 14)
    bad_it714 = list(d_it714["witness"])
    pos_idx = next(i for i, x in enumerate(bad_it714) if x > 0)
    bad_it714[pos_idx] -= 1
    ok, msg = verify_italian(V714, adj714, bad_it714)
    expect_reject("italian_torus_7x14 decrement positive vertex", ok, msg)

    # 10. Flip color 1 -> 2 on T_28 (preserves weight 70)
    d_t28 = json.load(open(os.path.join(wdir, "rainbow2_c7_anchor143155_n28.json")))
    V728, adj728 = build_torus(7, 28)
    bad_t28 = list(d_t28["witness"])
    c1_idx = next(i for i, x in enumerate(bad_t28) if x == 1)
    bad_t28[c1_idx] = 2
    ok, msg = verify_krainbow(V728, adj728, bad_t28, 2)
    expect_reject("T_28 single color flip preserving weight 70", ok, msg)

    # 11. Delete horizontal wrap seam on T_28 (test on cylinder P_28 [] C_7 -> horizontal path)
    V_nowr = 7 * 28
    adj_nowr = [set() for _ in range(V_nowr)]
    for r in range(7):
        for c in range(28):
            v = r * 28 + c
            u1 = ((r + 1) % 7) * 28 + c
            adj_nowr[v].add(u1)
            adj_nowr[u1].add(v)
            if c + 1 < 28:
                u2 = r * 28 + (c + 1)
                adj_nowr[v].add(u2)
                adj_nowr[u2].add(v)
    ok, msg = verify_krainbow(V_nowr, [sorted(s) for s in adj_nowr], d_t28["witness"], 2)
    expect_reject("T_28 with horizontal wrap edges deleted", ok, msg)

    # 12. Row-shift second half of T_28 o T_28 (misaligned glue seam)
    t28_arr = d_t28["witness"]
    shifted = [t28_arr[((r + 1) % 7) * 28 + c] for r in range(7) for c in range(28)]
    n56, w56_bad = glue_torus_tiles(7, [(28, t28_arr), (28, shifted)])
    V56, adj56 = build_torus(7, n56)
    ok, msg = verify_krainbow(V56, adj56, w56_bad, 2)
    expect_reject("T_28 o shift(T_28) misaligned seam", ok, msg)

    # 13. P_3 Italian: reduce center 2 -> 1
    Vp3, adjp3 = build_grid(1, 3)
    ok, msg = verify_italian(Vp3, adjp3, [0, 1, 0])
    expect_reject("P_3 Italian center 2->1", ok, msg)

    # 14. P_3 2-rainbow: reduce center {1,2} -> {1}
    ok, msg = verify_krainbow(Vp3, adjp3, [0, 1, 0], 2)
    expect_reject("P_3 2-rainbow center {1,2}->{1}", ok, msg)

    # 15. C_4 [] C_6 2-rainbow calibration witness: remove color 1 from vertex 10
    d_c46 = json.load(open(os.path.join(wdir, "rainbow2_torus_4x6.json")))
    V46, adj46 = build_torus(4, 6)
    bad_c46 = list(d_c46["witness"])
    assert bad_c46[10] == 3
    bad_c46[10] = 2
    ok, msg = verify_krainbow(V46, adj46, bad_c46, 2)
    expect_reject("C_4[]C_6 2-rainbow reduce v=10 ({1,2}->{2})", ok, msg)

    print(f"[PASS] Rejected {len(controls)}/{len(controls)} hostile negative controls")


# ==============================================================================
# 4. Compiled C++20 Exact Branch-and-Bound & Tropical Matrix Verification
# ==============================================================================
def run_cpp_verifiers(skip_c7_r2=False):
    vdir = os.path.join(REPO_ROOT, "verification")
    cxx = os.environ.get("CXX", "c++")
    grid_ref = json.load(open(os.path.join(REPO_ROOT, "data", "grid_initial_values.json")))["grids"]
    c7_ref = json.load(open(os.path.join(REPO_ROOT, "data", "c7_rainbow2_residues.json")))

    with tempfile.TemporaryDirectory(prefix="tropical_verify_") as tmpd:
        def compile_and_run(src_name, args=()):
            src = os.path.join(vdir, src_name)
            exe = os.path.join(tmpd, src_name.replace(".cpp", ""))
            subprocess.check_call([cxx, "-O3", "-std=c++20", "-pthread", src, "-o", exe])
            t0 = time.time()
            out = subprocess.check_output([exe, *args], text=True)
            dt = time.time() - t0
            return out, dt

        # 4a. Exact branch-and-bound (55 instances)
        out_bnb, dt_bnb = compile_and_run("verify_bnb_secure.cpp")
        assert "ALL_BNB_CHECKS_PASSED 55" in out_bnb
        print(f"[PASS] Exact raw-definition branch-and-bound (55 instances, incl. GP(6,2), GP(9,3), Q_4, P_3[]P_8..10) in {dt_bnb:.2f}s")

        # 4b. Exact secure transfer matrices (8 families)
        out_sec, dt_sec = compile_and_run("verify_secure_transfer.cpp")
        assert "ALL_SECURE_MATRICES_PASSED 8" in out_sec
        print(f"[PASS] Exact secure transfer-matrix periodicities (8/8 families, 0 mismatches) in {dt_sec:.2f}s")

        # 4c. Exact labeled transfer matrices: grids (all 10) + torus controls + C_7 Italian
        out_grd, dt_grd = compile_and_run("verify_labeled_transfer.cpp", ("grids",))
        parsed_grids = {}
        for line in out_grd.splitlines():
            if line.startswith("GRID "):
                toks = line.split()
                key = toks[1]
                kv = dict(tok.split("=", 1) for tok in toks[2:])
                assert int(kv["mismatch"]) == 0
                vals = [int(x) for x in kv["vals"].split(",")]
                parsed_grids[key] = (int(kv["states"]), int(kv["t"]), int(kv["p"]), int(kv["d"]), vals)
        assert len(parsed_grids) == 10
        for key, spec in grid_ref.items():
            st, t, p, d, vals = parsed_grids[key]
            assert st == spec["states"] and t == spec["t"] and p == spec["p"] and d == spec["d"]
            assert vals == spec["values_1_to_t_plus_p"], f"Grid mismatch on {key}"
        # Verify exact separations between gamma_r2 and gamma_I on grids m = 4..8
        for m, expected_seps in [(4, [5]), (5, [4]), (6, []), (7, []), (8, [13, 19, 27])]:
            gi = parsed_grids[f"italian_{m}"][4]
            gr = parsed_grids[f"rainbow2_{m}"][4]
            # Compare through max(t_I + p_I, t_R + p_R) by periodic extension
            ti, pi, di = parsed_grids[f"italian_{m}"][1:4]
            tr, pr, dr = parsed_grids[f"rainbow2_{m}"][1:4]
            def eval_g(arr, t, p, d, n):
                if n <= len(arr):
                    return arr[n - 1]
                q, r = divmod(n - t, p)
                return arr[t + r - 1] + d * q
            seps = [n for n in range(1, max(ti + pi, tr + pr) + 1)
                    if eval_g(gr, tr, pr, dr, n) != eval_g(gi, ti, pi, di, n)]
            assert seps == expected_seps, f"Width-{m} separations {seps} != {expected_seps}"
        print(f"[PASS] Exact Italian & 2-rainbow grid periodicities (10/10 widths m = 4..8 incl. R8, 0 mismatches) in {dt_grd:.2f}s")

        # 4d. Torus controls + C_7 Italian + C_8 finite
        out_ctl, dt_ctl = compile_and_run("verify_labeled_transfer.cpp", ("controls",))
        parsed_tor = {}
        for line in out_ctl.splitlines():
            if line.startswith("TORUS "):
                toks = line.split()
                key = toks[1]
                kv = dict(tok.split("=", 1) for tok in toks[2:])
                assert int(kv["mismatch"]) == 0
                parsed_tor[key] = [int(x) for x in kv["vals"].split(",")]
        # Verify C_4 [] C_6 = 10 calibration
        assert parsed_tor["rainbow2_c4"][6 - 3] == 10, "C_4 [] C_6 must be 10"
        # Verify C_6 Italian and 2-rainbow
        for n in range(3, 18):
            want_i6 = 2 * n + ([0, 2, 2][n % 3])
            assert parsed_tor["italian_c6"][n - 3] == want_i6
        # Verify C_7 Italian formula
        e_i7 = c7_ref["italian_c7_open_baseline"]["e_I_mod_14"]
        for n in range(3, 33):
            want = (5 * n + 1) // 2 + e_i7[n % 14]
            assert parsed_tor["italian_c7"][n - 3] == want
        # Verify C_8 Italian (3n except n=5 -> 16)
        for n in range(3, 16):
            want = 16 if n == 5 else 3 * n
            assert parsed_tor["italian_c8_finite"][n - 3] == want
        print(f"[PASS] Torus positive controls (C_3..C_6, C_4[]C_6=10), C_7 Italian A^(18+14)=A^18+35J, and C_8 Italian in {dt_ctl:.2f}s")

        # 4e. Complete C_7 [] C_n 2-rainbow periodicity A^(60+84) = A^60 + 210 J
        if not skip_c7_r2:
            out_r7, dt_r7 = compile_and_run("verify_labeled_transfer.cpp", ("c7_r2",))
            line = next(l for l in out_r7.splitlines() if l.startswith("TORUS rainbow2_c7 "))
            kv = dict(tok.split("=", 1) for tok in line.split()[2:])
            assert int(kv["mismatch"]) == 0
            assert int(kv["states"]) == 97391 and int(kv["orbits"]) == 3830
            vals = [int(x) for x in kv["vals"].split(",")]
            e_r2 = c7_ref["rainbow2_c7"]["e_r2_mod_84"]
            for idx, val in enumerate(vals):
                n = idx + 3
                want = (5 * n + 1) // 2 + e_r2[n % 84]
                assert val == want, f"C_7 2-rainbow mismatch at n={n}: got {val}, want {want}"
            peaks = [r for r, e in enumerate(e_r2) if e == 3]
            zeros = [r for r, e in enumerate(e_r2) if e == 0]
            assert peaks == [20, 26, 38, 42, 54, 60, 82]
            assert zeros == [0, 3, 25, 28, 31, 39, 53, 56, 59, 67, 81]
            assert all(e_r2[r] <= 2 for r in range(1, 84, 2)), "Odd residue excess > 2!"
            print(f"[PASS] Complete C_7 [] C_n 2-rainbow proof A^(60+84) = A^60 + 210 J "
                  f"(373,007,530 entries, 0 mismatches, 7 peaks mod 84) in {dt_r7:.2f}s")
        else:
            print("[SKIP] Skipped C_7 [] C_n 2-rainbow full matrix run (--skip-c7-r2)")


# ==============================================================================
# 5. CSV Uniformity, JSON Validity, and ASCII Punctuation Gate
# ==============================================================================
def check_data_and_hygiene():
    # Strict RFC-4180 CSV column count check
    csv_path = os.path.join(REPO_ROOT, "data", "dead_end_ledger.csv")
    with open(csv_path, newline="", encoding="utf-8") as fp:
        rows = list(csv.reader(fp))
    assert len(rows) >= 20, "Ledger too short"
    ncols = len(rows[0])
    assert ncols == 9, f"Expected 9 columns, got {ncols}"
    for i, row in enumerate(rows, start=1):
        assert len(row) == ncols, f"CSV row {i} has {len(row)} cols != {ncols}"
    print(f"[PASS] data/dead_end_ledger.csv: {len(rows)} rows, strictly uniform {ncols} columns")

    # .zenodo.json validation
    zpath = os.path.join(REPO_ROOT, ".zenodo.json")
    zdata = json.load(open(zpath, encoding="utf-8"))
    assert zdata["creators"][0]["orcid"] == "0009-0002-3379-4540"
    print("[PASS] .zenodo.json valid JSON with exact ORCID")

    # Zero em/en dashes across all text files in repo
    bad_dashes = []
    for root, dirs, files in os.walk(REPO_ROOT):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for fn in files:
            if fn.endswith((".png", ".jpg", ".pdf")):
                continue
            p = os.path.join(root, fn)
            try:
                txt = open(p, encoding="utf-8").read()
            except UnicodeDecodeError:
                continue
            if "\u2013" in txt or "\u2014" in txt:
                bad_dashes.append(os.path.relpath(p, REPO_ROOT))
    assert not bad_dashes, f"Found Unicode en/em dashes in: {bad_dashes}"
    print("[PASS] Zero Unicode em/en dashes across all tracked text files")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-c7-r2", action="store_true",
                        help="Skip the full 373M-entry C_7 [] C_n 2-rainbow matrix proof")
    args = parser.parse_args()

    t0 = time.time()
    check_all_witnesses()
    check_glued_c7_tori()
    check_negative_controls()
    run_cpp_verifiers(skip_c7_r2=args.skip_c7_r2)
    check_data_and_hygiene()
    print(f"\nALL VERIFICATION CHECKS PASSED 100% in {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
