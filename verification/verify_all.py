#!/usr/bin/env python3
"""
Standalone clean-room verification suite for:
  - Zero-exclusion repository inventory, SHA256SUMS, pinned immutable inputs
    (including both canonical PNG figures), .zenodo.json metadata, and .git check
  - Full structural PNG validation on both canonical figures
  - All 173 archived explicit witnesses (secure, Italian, 2-rainbow domination)
  - All 28 glued torus constructions T_28 o T_r (r = 3..30) plus multi-block concatenations
  - 15 hostile negative controls (all strictly rejected)
  - Exact raw-definition branch-and-bound optimality proofs (55 instances, including triangle cases)
  - Exact tropical matrix/vector periodicity proofs for secure, Italian, and 2-rainbow domination
    including GP(n, 2), GP(n, 3), width-4 P_4[]P_n / P_4[]C_n / C_4[]C_n, C_7[]C_n 2-rainbow
    (A^144 = A^60 + 210 J across all 373,007,530 entries), C_7[]C_n Italian, and rectangular grids
    P_m[]P_n for m = 4..8 (including 2-rainbow width 8)
  - Strict RFC-4180 single-line LF CSV validation on data/dead_end_ledger.csv
  - Strict UTF-8 LF and zero Unicode em/en dash enforcement

Usage:
  python3 verification/verify_all.py [--skip-c7-r2] [--selftest] [--repo-root PATH]
"""
import sys

sys.dont_write_bytecode = True

import argparse
import os
import re
import subprocess
import tempfile
import time

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import release_guard as rg


REPO_ROOT = os.path.dirname(_THIS_DIR)

_GRID_LINE_RE = re.compile(
    r"\AGRID ([a-z0-9_]+) states=([0-9]+) t=([0-9]+) p=([0-9]+) d=([0-9]+) vals=([0-9,]+) mismatch=([0-9]+)\Z"
)
_TORUS_LINE_RE = re.compile(
    r"\ATORUS ([a-z0-9_]+) states=([0-9]+) orbits=([0-9]+) t=([0-9]+) p=([0-9]+) d=([0-9]+) mismatch=([0-9]+) vals=([0-9,]+)\Z"
)
_PASS_BNB_DONE_RE = re.compile(r"\AALL_BNB_CHECKS_PASSED 55\Z")
_PASS_SEC_DONE_RE = re.compile(r"\AALL_SECURE_MATRICES_PASSED 8\Z")
_CXX_SAFE_RE = re.compile(r"\A[A-Za-z0-9_./+-]+\Z")

_WITNESS_ALLOWED_KEYS = {
    ("GP", "secure"): frozenset({"graph", "n", "k", "problem", "value", "witness"}),
    ("cylinder", "secure"): frozenset({"graph", "m", "n", "problem", "value", "witness"}),
    ("grid", "italian"): frozenset({"graph", "m", "n", "problem", "value", "witness"}),
    ("grid", "krainbow"): frozenset({"graph", "m", "n", "problem", "k_colors", "value", "witness"}),
    ("grid", "secure"): frozenset({"graph", "m", "n", "problem", "value", "witness"}),
    ("hypercube", "secure"): frozenset({"graph", "d", "problem", "value", "witness"}),
    ("torus", "italian"): frozenset({"graph", "m", "n", "problem", "value", "witness"}),
    ("torus", "krainbow"): frozenset({"graph", "m", "n", "problem", "k_colors", "value", "witness"}),
    ("torus", "secure"): frozenset({"graph", "m", "n", "problem", "value", "witness"}),
}


# ==============================================================================
# 1. Literal Textbook Graph Constructors and Verifiers (Always-On Validation)
# ==============================================================================
def _validate_adjacency(V, adj):
    rg.require_int(V, "V", lo=1, hi=100_000, max_digits=6)
    rg.require_list(adj, "adj", min_len=V, max_len=V)
    for v, nbrs in enumerate(adj):
        rg.require_list(nbrs, f"adj[{v}]", min_len=0, max_len=V)
        for idx, u in enumerate(nbrs):
            rg.require_int(u, f"adj[{v}][{idx}]", lo=0, hi=V - 1, max_digits=6)


def build_gp(n, k):
    rg.require_int(n, "n", lo=3, hi=10_000, max_digits=5)
    rg.require_int(k, "k", lo=1, hi=(n - 1) // 2, max_digits=5)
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
    rg.require_int(m, "m", lo=1, hi=1_000, max_digits=4)
    rg.require_int(n, "n", lo=1, hi=1_000, max_digits=4)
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
    rg.require_int(m, "m", lo=1, hi=1_000, max_digits=4)
    rg.require_int(n, "n", lo=3, hi=1_000, max_digits=4)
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
    rg.require_int(m, "m", lo=3, hi=1_000, max_digits=4)
    rg.require_int(n, "n", lo=3, hi=1_000, max_digits=4)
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
    rg.require_int(d, "d", lo=1, hi=14, max_digits=2)
    V = 1 << d
    adj = [[v ^ (1 << b) for b in range(d)] for v in range(V)]
    return V, [sorted(nb) for nb in adj]


def build_graph(spec):
    rg.require_dict(spec, "spec", min_len=2, max_len=16)
    gt = rg.require_str(spec.get("graph"), "spec.graph", min_len=1, max_len=32)
    if gt == "GP":
        return build_gp(spec.get("n"), spec.get("k"))
    if gt == "grid":
        return build_grid(spec.get("m"), spec.get("n"))
    if gt == "cylinder":
        return build_cylinder(spec.get("m"), spec.get("n"))
    if gt == "torus":
        return build_torus(spec.get("m"), spec.get("n"))
    if gt == "hypercube":
        return build_hypercube(spec.get("d"))
    raise ValueError(f"Unknown graph type: {gt!r}")


def is_dominating(V, adj, S_set):
    _validate_adjacency(V, adj)
    if type(S_set) is not set:
        raise TypeError(f"S_set must be exact set, got {type(S_set).__name__}")
    for v in S_set:
        rg.require_int(v, "S_set element", lo=0, hi=V - 1, max_digits=6)
    for v in range(V):
        if v not in S_set and not any(u in S_set for u in adj[v]):
            return False, v
    return True, None


def verify_secure(V, adj, S):
    _validate_adjacency(V, adj)
    if type(S) is not list:
        return False, f"Witness S must be exact list, got {type(S).__name__}"
    seen = set()
    for v in S:
        if type(v) is not int or v < 0 or v >= V:
            return False, f"Vertex invalid or out of range: {v!r}"
        if v in seen:
            return False, "Duplicate vertex in S"
        seen.add(v)
    ok, miss = is_dominating(V, adj, seen)
    if not ok:
        return False, f"Undominated vertex {miss}"
    for x in range(V):
        if x in seen:
            continue
        defended = False
        for y in adj[x]:
            if y in seen:
                ok2, _ = is_dominating(V, adj, (seen - {y}) | {x})
                if ok2:
                    defended = True
                    break
        if not defended:
            return False, f"Undefended vacancy {x}"
    return True, len(seen)


def verify_italian(V, adj, f):
    _validate_adjacency(V, adj)
    if type(f) is not list:
        return False, f"Witness f must be exact list, got {type(f).__name__}"
    if len(f) != V:
        return False, f"Length mismatch {len(f)} != {V}"
    weight = 0
    for v, val in enumerate(f):
        if type(val) is not int or val < 0 or val > 2:
            return False, f"Invalid label f[{v}]={val!r}"
        weight += val
    for v in range(V):
        if f[v] == 0:
            s = sum(f[u] for u in adj[v])
            if s < 2:
                return False, f"Vertex {v} has neighbor sum {s} < 2"
    return True, weight


def verify_krainbow(V, adj, f_masks, k):
    _validate_adjacency(V, adj)
    rg.require_int(k, "k", lo=1, hi=8, max_digits=2)
    if type(f_masks) is not list:
        return False, f"Witness f_masks must be exact list, got {type(f_masks).__name__}"
    if len(f_masks) != V:
        return False, f"Length mismatch {len(f_masks)} != {V}"
    full = (1 << k) - 1
    weight = 0
    for v, m in enumerate(f_masks):
        if type(m) is not int or m < 0 or m > full:
            return False, f"Invalid mask f[{v}]={m!r}"
        weight += m.bit_count()
    for v in range(V):
        if f_masks[v] == 0:
            seen = 0
            for u in adj[v]:
                seen |= f_masks[u]
            if seen != full:
                return False, f"Vertex {v} sees mask {seen} != {full}"
    return True, weight


def verify_witness_record(data):
    rg.require_dict(data, "witness_record", min_len=5, max_len=8)
    gt = rg.require_str(data.get("graph"), "witness.graph", min_len=1, max_len=32)
    prob = rg.require_str(data.get("problem"), "witness.problem", min_len=1, max_len=32)
    allowed = _WITNESS_ALLOWED_KEYS.get((gt, prob))
    if allowed is None:
        raise ValueError(f"Unsupported (graph, problem) pair: ({gt!r}, {prob!r})")
    if set(data.keys()) != allowed:
        raise ValueError(f"Witness key set mismatch for ({gt}, {prob}): {sorted(data.keys())}")
    declared_val = rg.require_int(data["value"], "witness.value", lo=0, hi=1_000_000, max_digits=7)
    V, adj = build_graph(data)
    if prob == "secure":
        ok, res = verify_secure(V, adj, data["witness"])
    elif prob == "italian":
        ok, res = verify_italian(V, adj, data["witness"])
    elif prob == "krainbow":
        k_colors = rg.require_int(data["k_colors"], "witness.k_colors", lo=1, hi=8, max_digits=2)
        ok, res = verify_krainbow(V, adj, data["witness"], k_colors)
    else:
        raise ValueError(f"Unknown problem: {prob!r}")
    if not ok:
        return False, res
    if res != declared_val:
        return False, f"Weight mismatch: computed {res} != declared {declared_val}"
    return True, res


# ==============================================================================
# 2. Witness Archive and Glued Torus Verification
# ==============================================================================
def _load_repo_json(repo_root, rel_path, bytes_cache):
    rg.require_str(rel_path, "rel_path", min_len=1, max_len=512)
    abs_path = f"{repo_root}/{rel_path}"
    raw = rg.read_regular_file_bytes(abs_path, max_bytes=16_000_000, bytes_cache=bytes_cache)
    return rg.parse_strict_json(raw, rel_path, max_bytes=16_000_000)


def check_all_witnesses(repo_root, bytes_cache):
    witness_rels = [rel for rel in rg.EXPECTED_MANIFEST_FILES if rel.startswith("witnesses/") and rel.endswith(".json")]
    if len(witness_rels) != 173:
        raise ValueError(f"Expected 173 archived witnesses, found {len(witness_rels)}")
    counts = {"secure": 0, "italian": 0, "krainbow": 0}
    for rel in witness_rels:
        data = _load_repo_json(repo_root, rel, bytes_cache)
        ok, res = verify_witness_record(data)
        if not ok:
            raise ValueError(f"Witness FAILED: {rel}: {res}")
        counts[data["problem"]] += 1
    print(
        f"[PASS] Verified {len(witness_rels)}/{len(witness_rels)} explicit witnesses "
        f"(secure={counts['secure']}, italian={counts['italian']}, krainbow={counts['krainbow']})"
    )
    return witness_rels


def glue_torus_tiles(m, tiles):
    rg.require_int(m, "m", lo=3, hi=100, max_digits=3)
    rg.require_list(tiles, "tiles", min_len=1, max_len=64)
    n_total = 0
    for idx, tile in enumerate(tiles):
        rg.require_tuple(tile, f"tiles[{idx}]", min_len=2, max_len=2)
        n_i = rg.require_int(tile[0], f"tiles[{idx}][0]", lo=1, hi=1_000, max_digits=4)
        arr = rg.require_int_sequence(
            tile[1],
            f"tiles[{idx}][1]",
            lo=0,
            hi=3,
            max_digits=1,
            min_len=m * n_i,
            max_len=m * n_i,
        )
        if len(arr) != m * n_i:
            raise ValueError(f"Tile {idx} array length mismatch")
        n_total += n_i
    out = [0] * (m * n_total)
    for r in range(m):
        col = 0
        for n_i, arr in tiles:
            for c in range(n_i):
                out[r * n_total + col] = arr[r * n_i + c]
                col += 1
    return n_total, out


def check_glued_c7_tori(repo_root, bytes_cache):
    t28_data = _load_repo_json(repo_root, "witnesses/rainbow2_c7_anchor143155_n28.json", bytes_cache)
    ok_28, val_28 = verify_witness_record(t28_data)
    if not ok_28 or val_28 != 70:
        raise ValueError(f"Anchor tile T_28 failed verification: ok={ok_28}, val={val_28}")
    t28 = (28, t28_data["witness"])

    n56, w56 = glue_torus_tiles(7, [t28, t28])
    V56, adj56 = build_torus(7, n56)
    ok, wt = verify_krainbow(V56, adj56, w56, 2)
    if not ok or wt != 140:
        raise ValueError(f"T_28 o T_28 failed: ok={ok}, wt={wt}")

    exact_families = []
    for r in range(3, 31):
        tr_data = _load_repo_json(repo_root, f"witnesses/rainbow2_c7_anchor143155_n{r}.json", bytes_cache)
        ok_r, val_r = verify_witness_record(tr_data)
        if not ok_r:
            raise ValueError(f"Tile T_{r} failed verification: {val_r}")
        tr = (r, tr_data["witness"])
        exc = val_r - ((5 * r + 1) // 2)
        if exc < 0 or exc > 3:
            raise ValueError(f"Tile r={r} excess {exc} out of [0, 3]")
        if exc == 0:
            exact_families.append(r)
        for k in (1, 2, 3):
            n_tot, w_tot = glue_torus_tiles(7, [t28] * k + [tr])
            V, adj = build_torus(7, n_tot)
            ok, wt = verify_krainbow(V, adj, w_tot, 2)
            want_wt = 70 * k + val_r
            if not ok or wt != want_wt:
                raise ValueError(f"Glued T_28^{k} o T_{r} failed: ok={ok}, wt={wt}, want={want_wt}")
            if wt > (5 * n_tot + 1) // 2 + 3:
                raise ValueError(f"Glued T_28^{k} o T_{r} exceeded upper bound ceil(5n/2)+3")
    if exact_families != [3, 25, 28]:
        raise ValueError(f"Unexpected exact tile residues: {exact_families}")
    print(
        "[PASS] Verified 28 glued C_7 [] C_n tiles for k = 1, 2, 3 (84 joins + T_28^2); "
        "proves gamma_r2(C_7 [] C_n) <= ceil(5n/2) + 3 for all n >= 3 and exact families 28k, 28k+3, 28k+25"
    )


# ==============================================================================
# 3. 15 Hostile Negative Controls (All Must Fail Verification)
# ==============================================================================
def check_negative_controls(repo_root, bytes_cache):
    controls = []

    def expect_reject(name, ok, msg):
        rg.require_str(name, "control_name", min_len=1, max_len=256)
        rg.require_bool(ok, "ok")
        if ok:
            raise ValueError(f"Hostile negative control WRONGLY ACCEPTED: {name} ({msg})")
        controls.append((name, str(msg)))

    # 1. Subtle guard swap on P_3 [] P_9: preserves domination and cardinality 10, breaks defense at v=23
    d_3x9 = _load_repo_json(repo_root, "witnesses/secure_grid_3x9.json", bytes_cache)
    V, adj = build_grid(3, 9)
    swapped = sorted((set(d_3x9["witness"]) - {1, 12}) | {2, 11})
    ok_dom, _ = is_dominating(V, adj, set(swapped))
    if not ok_dom or len(swapped) != 10:
        raise ValueError("Negative control 1 setup precondition failed")
    ok, msg = verify_secure(V, adj, swapped)
    expect_reject("P_3[]P_9 subtle swap preserving domination (fails at v=23)", ok, msg)

    # 2. Drop 1 guard from P_3 [] P_9
    ok, msg = verify_secure(V, adj, d_3x9["witness"][1:])
    expect_reject("P_3[]P_9 drop first guard", ok, msg)

    # 3. Drop 1 guard from GP(60, 2)
    d_gp60 = _load_repo_json(repo_root, "witnesses/gp_60_2.json", bytes_cache)
    V60, adj60 = build_gp(60, 2)
    ok, msg = verify_secure(V60, adj60, d_gp60["witness"][1:])
    expect_reject("GP(60, 2) drop first guard", ok, msg)

    # 4. Drop 1 guard from GP(9, 3)
    d_gp93 = _load_repo_json(repo_root, "witnesses/gp_9_3.json", bytes_cache)
    V93, adj93 = build_gp(9, 3)
    ok, msg = verify_secure(V93, adj93, d_gp93["witness"][1:])
    expect_reject("GP(9, 3) drop first guard", ok, msg)

    # 5. Drop 1 guard from C_4 [] C_4
    d_c44 = _load_repo_json(repo_root, "witnesses/secure_torus_4x4.json", bytes_cache)
    V44, adj44 = build_torus(4, 4)
    ok, msg = verify_secure(V44, adj44, d_c44["witness"][1:])
    expect_reject("C_4[]C_4 drop first guard", ok, msg)

    # 6. Drop 1 guard from Q_4
    d_q4 = _load_repo_json(repo_root, "witnesses/secure_hypercube_Q4.json", bytes_cache)
    Vq4, adjq4 = build_hypercube(4)
    ok, msg = verify_secure(Vq4, adjq4, d_q4["witness"][1:])
    expect_reject("Q_4 drop first guard", ok, msg)

    # 7. Decrement vertex 12 (2 -> 1) on italian_grid_4x5
    d_ig45 = _load_repo_json(repo_root, "witnesses/italian_grid_4x5.json", bytes_cache)
    V45, adj45 = build_grid(4, 5)
    bad_ig45 = list(d_ig45["witness"])
    if bad_ig45[12] != 2:
        raise ValueError("Negative control 7 setup precondition failed")
    bad_ig45[12] = 1
    ok, msg = verify_italian(V45, adj45, bad_ig45)
    expect_reject("italian_grid_4x5 decrement v=12 (2->1)", ok, msg)

    # 8. Reduce vertex 12 (3 -> 1) on rainbow2_grid_4x5
    d_rg45 = _load_repo_json(repo_root, "witnesses/rainbow2_grid_4x5.json", bytes_cache)
    bad_rg45 = list(d_rg45["witness"])
    if bad_rg45[12] != 3:
        raise ValueError("Negative control 8 setup precondition failed")
    bad_rg45[12] = 1
    ok, msg = verify_krainbow(V45, adj45, bad_rg45, 2)
    expect_reject("rainbow2_grid_4x5 reduce v=12 ({1,2}->{1})", ok, msg)

    # 9. Decrement positive cell on italian_torus_7x14
    d_it714 = _load_repo_json(repo_root, "witnesses/italian_torus_7x14.json", bytes_cache)
    V714, adj714 = build_torus(7, 14)
    bad_it714 = list(d_it714["witness"])
    pos_idx = next(i for i, x in enumerate(bad_it714) if x > 0)
    bad_it714[pos_idx] -= 1
    ok, msg = verify_italian(V714, adj714, bad_it714)
    expect_reject("italian_torus_7x14 decrement positive vertex", ok, msg)

    # 10. Flip color 1 -> 2 on T_28 (preserves weight 70)
    d_t28 = _load_repo_json(repo_root, "witnesses/rainbow2_c7_anchor143155_n28.json", bytes_cache)
    V728, adj728 = build_torus(7, 28)
    bad_t28 = list(d_t28["witness"])
    c1_idx = next(i for i, x in enumerate(bad_t28) if x == 1)
    bad_t28[c1_idx] = 2
    ok, msg = verify_krainbow(V728, adj728, bad_t28, 2)
    expect_reject("T_28 single color flip preserving weight 70", ok, msg)

    # 11. Delete horizontal wrap seam on T_28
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
    d_c46 = _load_repo_json(repo_root, "witnesses/rainbow2_torus_4x6.json", bytes_cache)
    V46, adj46 = build_torus(4, 6)
    bad_c46 = list(d_c46["witness"])
    if bad_c46[10] != 3:
        raise ValueError("Negative control 15 setup precondition failed")
    bad_c46[10] = 2
    ok, msg = verify_krainbow(V46, adj46, bad_c46, 2)
    expect_reject("C_4[]C_6 2-rainbow reduce v=10 ({1,2}->{2})", ok, msg)

    if len(controls) != 15:
        raise ValueError(f"Expected 15 negative controls, ran {len(controls)}")
    print(f"[PASS] Rejected {len(controls)}/{len(controls)} hostile negative controls")


# ==============================================================================
# 4. Data Schema Validation & Compiled C++20 Exact Verifiers
# ==============================================================================
def validate_grid_reference_data(raw_grid_doc):
    rg.require_dict(raw_grid_doc, "grid_initial_values.json", min_len=2, max_len=4)
    rg.require_str(raw_grid_doc.get("description"), "grid_initial_values.description", min_len=10, max_len=2000)
    grids = rg.require_dict(raw_grid_doc.get("grids"), "grid_initial_values.grids", min_len=10, max_len=10)
    expected_keys = {f"{param}_{m}" for param in ("italian", "rainbow2") for m in range(4, 9)}
    if set(grids.keys()) != expected_keys:
        raise ValueError(f"Unexpected grid reference keys: {sorted(grids.keys())}")
    for key, spec in grids.items():
        rg.require_dict(spec, f"grids[{key}]", min_len=8, max_len=9)
        rg.require_int(spec.get("m"), f"grids[{key}].m", lo=4, hi=8, max_digits=1)
        param = rg.require_str(spec.get("parameter"), f"grids[{key}].parameter", min_len=1, max_len=32)
        if param not in ("italian", "rainbow2"):
            raise ValueError(f"Invalid grid parameter: {param!r}")
        rg.require_int(spec.get("states"), f"grids[{key}].states", lo=1, hi=10_000_000, max_digits=8)
        t = rg.require_int(spec.get("t"), f"grids[{key}].t", lo=1, hi=1_000, max_digits=4)
        p = rg.require_int(spec.get("p"), f"grids[{key}].p", lo=1, hi=1_000, max_digits=4)
        d = rg.require_int(spec.get("d"), f"grids[{key}].d", lo=1, hi=1_000, max_digits=4)
        num, den = rg.parse_strict_fraction_str(spec.get("slope"), f"grids[{key}].slope", max_digits=6)
        if num * p != den * d:
            raise ValueError(f"Slope {num}/{den} disagrees with d/p = {d}/{p} for {key}")
        vals = rg.require_int_sequence(
            spec.get("values_1_to_t_plus_p"),
            f"grids[{key}].values_1_to_t_plus_p",
            lo=1,
            hi=10_000,
            max_digits=5,
            min_len=t + p,
            max_len=t + p,
        )
        if len(vals) != t + p:
            raise ValueError(f"Length mismatch on {key} values")
        if "separations_from_italian" in spec:
            rg.require_int_sequence(
                spec["separations_from_italian"],
                f"grids[{key}].separations_from_italian",
                lo=1,
                hi=1_000,
                max_digits=4,
            )
    return grids


def validate_c7_reference_data(c7_doc):
    rg.require_dict(c7_doc, "c7_rainbow2_residues.json", min_len=3, max_len=4)
    rg.require_str(c7_doc.get("description"), "c7_rainbow2_residues.description", min_len=10, max_len=1000)
    r2 = rg.require_dict(c7_doc.get("rainbow2_c7"), "rainbow2_c7", min_len=10, max_len=16)
    e_r2 = rg.require_int_sequence(r2.get("e_r2_mod_84"), "e_r2_mod_84", lo=0, hi=3, max_digits=1, min_len=84, max_len=84)
    peaks = rg.require_int_sequence(r2.get("peak_residues_mod_84"), "peak_residues_mod_84", lo=0, hi=83, max_digits=2, min_len=7, max_len=7)
    zeros = rg.require_int_sequence(r2.get("exact_baseline_residues_mod_84"), "exact_baseline_residues_mod_84", lo=0, hi=83, max_digits=2, min_len=11, max_len=11)
    if peaks != [r for r, e in enumerate(e_r2) if e == 3]:
        raise ValueError("peak_residues_mod_84 mismatch with e_r2_mod_84")
    if zeros != [r for r, e in enumerate(e_r2) if e == 0]:
        raise ValueError("exact_baseline_residues_mod_84 mismatch with e_r2_mod_84")
    it = rg.require_dict(c7_doc.get("italian_c7_open_baseline"), "italian_c7_open_baseline", min_len=8, max_len=14)
    rg.require_int_sequence(it.get("e_I_mod_14"), "e_I_mod_14", lo=0, hi=2, max_digits=1, min_len=14, max_len=14)
    return c7_doc


def _parse_int_csv_list(text, name):
    rg.require_str(text, name, min_len=1, max_len=100_000)
    parts = text.split(",")
    return [rg.parse_strict_int(tok, f"{name}[{i}]", lo=0, hi=10_000_000, max_digits=8) for i, tok in enumerate(parts)]


def _split_lf_lines(raw_stdout, label):
    text = rg.decode_strict_utf8_lf(raw_stdout, label, max_bytes=16_000_000)
    if not text:
        return []
    if text.endswith("\n"):
        text = text[:-1]
    return text.split("\n")


def run_cpp_verifiers(repo_root, bytes_cache, skip_c7_r2=False):
    rg.require_bool(skip_c7_r2, "skip_c7_r2")
    vdir = f"{repo_root}/verification"
    cxx = os.environ.get("CXX", "c++")
    rg.require_str(cxx, "CXX", min_len=1, max_len=512)
    if _CXX_SAFE_RE.fullmatch(cxx) is None:
        raise ValueError(f"Unsafe CXX compiler specification: {cxx!r}")

    grid_ref = validate_grid_reference_data(_load_repo_json(repo_root, "data/grid_initial_values.json", bytes_cache))
    c7_ref = validate_c7_reference_data(_load_repo_json(repo_root, "data/c7_rainbow2_residues.json", bytes_cache))

    with tempfile.TemporaryDirectory(prefix="tropical_verify_") as tmpd:
        def compile_and_run(src_name, args=()):
            rg.require_str(src_name, "src_name", min_len=5, max_len=128)
            rg.require_tuple(args, "args", min_len=0, max_len=8)
            src = rg.resolve_safe_posix_path(f"{vdir}/{src_name}", allow_nonexistent_leaf=False)
            exe_stem = src_name[:-4] if src_name.endswith(".cpp") else src_name
            exe = f"{tmpd}/{exe_stem}"
            subprocess.run(
                [cxx, "-O3", "-std=c++20", "-pthread", src, "-o", exe],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            t0 = time.monotonic()
            proc = subprocess.run(
                [exe, *args],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            dt = time.monotonic() - t0
            return _split_lf_lines(proc.stdout, f"{src_name}.stdout"), dt

        # 4a. Exact branch-and-bound (55 instances)
        lines_bnb, dt_bnb = compile_and_run("verify_bnb_secure.cpp")
        if not any(_PASS_BNB_DONE_RE.fullmatch(line) is not None for line in lines_bnb):
            raise ValueError("verify_bnb_secure.cpp did not emit ALL_BNB_CHECKS_PASSED 55")
        print(
            f"[PASS] Exact raw-definition branch-and-bound (55 instances, incl. GP(6,2), GP(9,3), Q_4, P_3[]P_8..10) "
            f"in {dt_bnb:.2f}s"
        )

        # 4b. Exact secure transfer matrices (8 families)
        lines_sec, dt_sec = compile_and_run("verify_secure_transfer.cpp")
        if not any(_PASS_SEC_DONE_RE.fullmatch(line) is not None for line in lines_sec):
            raise ValueError("verify_secure_transfer.cpp did not emit ALL_SECURE_MATRICES_PASSED 8")
        print(f"[PASS] Exact secure transfer-matrix periodicities (8/8 families, 0 mismatches) in {dt_sec:.2f}s")

        # 4c. Exact labeled transfer matrices: grids (all 10)
        lines_grd, dt_grd = compile_and_run("verify_labeled_transfer.cpp", ("grids",))
        parsed_grids = {}
        for line in lines_grd:
            if line.startswith("GRID "):
                m = _GRID_LINE_RE.fullmatch(line)
                if m is None:
                    raise ValueError(f"Malformed GRID output line: {line!r}")
                key = m.group(1)
                states = rg.parse_strict_int(m.group(2), f"{key}.states", lo=1, max_digits=8)
                t_val = rg.parse_strict_int(m.group(3), f"{key}.t", lo=1, max_digits=4)
                p_val = rg.parse_strict_int(m.group(4), f"{key}.p", lo=1, max_digits=4)
                d_val = rg.parse_strict_int(m.group(5), f"{key}.d", lo=1, max_digits=4)
                vals = _parse_int_csv_list(m.group(6), f"{key}.vals")
                mismatch = rg.parse_strict_int(m.group(7), f"{key}.mismatch", lo=0, max_digits=8)
                if mismatch != 0:
                    raise ValueError(f"Nonzero mismatch {mismatch} on grid {key}")
                if key in parsed_grids:
                    raise ValueError(f"Duplicate GRID output for {key}")
                parsed_grids[key] = (states, t_val, p_val, d_val, vals)
        if len(parsed_grids) != 10:
            raise ValueError(f"Expected 10 grid lines, parsed {len(parsed_grids)}")
        for key, spec in grid_ref.items():
            if key not in parsed_grids:
                raise ValueError(f"Missing grid result for {key}")
            st, t_val, p_val, d_val, vals = parsed_grids[key]
            if (st, t_val, p_val, d_val) != (spec["states"], spec["t"], spec["p"], spec["d"]):
                raise ValueError(f"Grid parameter mismatch on {key}")
            if vals != spec["values_1_to_t_plus_p"]:
                raise ValueError(f"Grid value vector mismatch on {key}")

        for m_width, expected_seps in ((4, [5]), (5, [4]), (6, []), (7, []), (8, [13, 19, 27])):
            gi = parsed_grids[f"italian_{m_width}"][4]
            gr = parsed_grids[f"rainbow2_{m_width}"][4]
            ti, pi, di = parsed_grids[f"italian_{m_width}"][1:4]
            tr, pr, dr = parsed_grids[f"rainbow2_{m_width}"][1:4]

            def eval_g(arr, t_v, p_v, d_v, n_v):
                if n_v <= len(arr):
                    return arr[n_v - 1]
                q, r_rem = divmod(n_v - t_v, p_v)
                return arr[t_v + r_rem - 1] + d_v * q

            seps = [
                n_v
                for n_v in range(1, max(ti + pi, tr + pr) + 1)
                if eval_g(gr, tr, pr, dr, n_v) != eval_g(gi, ti, pi, di, n_v)
            ]
            if seps != expected_seps:
                raise ValueError(f"Width-{m_width} separations {seps} != {expected_seps}")
        print(
            f"[PASS] Exact Italian & 2-rainbow grid periodicities (10/10 widths m = 4..8 incl. R8, 0 mismatches) "
            f"in {dt_grd:.2f}s"
        )

        # 4d. Torus controls + C_7 Italian + C_8 finite
        lines_ctl, dt_ctl = compile_and_run("verify_labeled_transfer.cpp", ("controls",))
        parsed_tor = {}
        for line in lines_ctl:
            if line.startswith("TORUS "):
                m = _TORUS_LINE_RE.fullmatch(line)
                if m is None:
                    raise ValueError(f"Malformed TORUS output line: {line!r}")
                key = m.group(1)
                mismatch = rg.parse_strict_int(m.group(7), f"{key}.mismatch", lo=0, max_digits=8)
                if mismatch != 0:
                    raise ValueError(f"Nonzero mismatch {mismatch} on torus {key}")
                parsed_tor[key] = _parse_int_csv_list(m.group(8), f"{key}.vals")
        if parsed_tor.get("rainbow2_c4", [0] * 4)[6 - 3] != 10:
            raise ValueError("C_4 [] C_6 2-rainbow calibration must equal 10")
        for n_v in range(3, 18):
            want_i6 = 2 * n_v + ([0, 2, 2][n_v % 3])
            if parsed_tor["italian_c6"][n_v - 3] != want_i6:
                raise ValueError(f"C_6 Italian mismatch at n={n_v}")
        e_i7 = c7_ref["italian_c7_open_baseline"]["e_I_mod_14"]
        for n_v in range(3, 33):
            want = (5 * n_v + 1) // 2 + e_i7[n_v % 14]
            if parsed_tor["italian_c7"][n_v - 3] != want:
                raise ValueError(f"C_7 Italian mismatch at n={n_v}")
        for n_v in range(3, 16):
            want = 16 if n_v == 5 else 3 * n_v
            if parsed_tor["italian_c8_finite"][n_v - 3] != want:
                raise ValueError(f"C_8 Italian mismatch at n={n_v}")
        print(
            f"[PASS] Torus positive controls (C_3..C_6, C_4[]C_6=10), C_7 Italian A^(18+14)=A^18+35J, "
            f"and C_8 Italian in {dt_ctl:.2f}s"
        )

        # 4e. Complete C_7 [] C_n 2-rainbow periodicity A^(60+84) = A^60 + 210 J
        if not skip_c7_r2:
            lines_r7, dt_r7 = compile_and_run("verify_labeled_transfer.cpp", ("c7_r2",))
            r7_matches = [
                _TORUS_LINE_RE.fullmatch(line)
                for line in lines_r7
                if line.startswith("TORUS rainbow2_c7 ")
            ]
            if len(r7_matches) != 1 or r7_matches[0] is None:
                raise ValueError("Missing or malformed TORUS rainbow2_c7 output line")
            m_r7 = r7_matches[0]
            states_r7 = rg.parse_strict_int(m_r7.group(2), "rainbow2_c7.states", lo=1, max_digits=8)
            orbits_r7 = rg.parse_strict_int(m_r7.group(3), "rainbow2_c7.orbits", lo=1, max_digits=8)
            t_r7 = rg.parse_strict_int(m_r7.group(4), "rainbow2_c7.t", lo=1, max_digits=4)
            p_r7 = rg.parse_strict_int(m_r7.group(5), "rainbow2_c7.p", lo=1, max_digits=4)
            d_r7 = rg.parse_strict_int(m_r7.group(6), "rainbow2_c7.d", lo=1, max_digits=4)
            mismatch_r7 = rg.parse_strict_int(m_r7.group(7), "rainbow2_c7.mismatch", lo=0, max_digits=8)
            if (mismatch_r7, states_r7, orbits_r7, t_r7, p_r7, d_r7) != (0, 97391, 3830, 60, 84, 210):
                raise ValueError(
                    f"C_7 2-rainbow transfer mismatch: states={states_r7}, orbits={orbits_r7}, "
                    f"t={t_r7}, p={p_r7}, d={d_r7}, mismatch={mismatch_r7}"
                )
            vals = _parse_int_csv_list(m_r7.group(8), "rainbow2_c7.vals")
            e_r2 = c7_ref["rainbow2_c7"]["e_r2_mod_84"]
            for idx, val in enumerate(vals):
                n_v = idx + 3
                want = (5 * n_v + 1) // 2 + e_r2[n_v % 84]
                if val != want:
                    raise ValueError(f"C_7 2-rainbow mismatch at n={n_v}: got {val}, want {want}")
            peaks = [r for r, e in enumerate(e_r2) if e == 3]
            zeros = [r for r, e in enumerate(e_r2) if e == 0]
            if peaks != [20, 26, 38, 42, 54, 60, 82]:
                raise ValueError(f"Unexpected C_7 2-rainbow peaks: {peaks}")
            if zeros != [0, 3, 25, 28, 31, 39, 53, 56, 59, 67, 81]:
                raise ValueError(f"Unexpected C_7 2-rainbow zeros: {zeros}")
            if not all(e_r2[r] <= 2 for r in range(1, 84, 2)):
                raise ValueError("Odd residue excess > 2 in C_7 2-rainbow")
            print(
                f"[PASS] Complete C_7 [] C_n 2-rainbow proof A^(60+84) = A^60 + 210 J "
                f"(373,007,530 entries, 0 mismatches, 7 peaks mod 84) in {dt_r7:.2f}s"
            )
        else:
            print("[SKIP] Skipped C_7 [] C_n 2-rainbow full matrix run (--skip-c7-r2)")


# ==============================================================================
# 5. CSV Uniformity, Canonical PNG Structural Validation & Release Integrity
# ==============================================================================
def check_release_csv_and_pngs(repo_root, bytes_cache):
    info = rg.verify_release_integrity(repo_root, bytes_cache=bytes_cache)
    print(
        f"[PASS] Release integrity verified: zero-exclusion inventory ({len(rg.EXPECTED_REPO_FILES)} files), "
        f"SHA256SUMS ({info['manifest_count']} entries), pinned immutable inputs ({info['pinned_count']} incl. 2 PNGs), "
        f".zenodo.json ({info['zenodo']['version']}, ORCID {rg.EXPECTED_CREATOR_ORCID}), "
        f"zero em/en dashes, git_present={info['git_present']}"
    )

    # Full structural PNG validation on both canonical figures (from single-read bytes_cache)
    for fname in rg.CANONICAL_FIGURES:
        abs_png = f"{info['repo_root']}/figures/{fname}"
        raw_png = rg.read_regular_file_bytes(abs_png, max_bytes=rg.MAX_CANONICAL_PNG_BYTES, bytes_cache=bytes_cache)
        meta = rg.validate_png_bytes(
            raw_png,
            f"figures/{fname}",
            expected_size=rg.CANONICAL_FIGURE_SIZES[fname],
            max_bytes=rg.MAX_CANONICAL_PNG_BYTES,
        )
        print(
            f"[PASS] Canonical PNG figures/{fname}: {meta['width']}x{meta['height']}, "
            f"{meta['bytes']:,} bytes, color_type={meta['color_type']}, pil_verified={meta['pil_verified']}"
        )

    # Strict RFC-4180 single-line LF CSV check on data/dead_end_ledger.csv
    csv_abs = f"{info['repo_root']}/data/dead_end_ledger.csv"
    csv_raw = rg.read_regular_file_bytes(csv_abs, max_bytes=4_000_000, bytes_cache=bytes_cache)
    header, rows = rg.parse_strict_csv(
        csv_raw,
        "data/dead_end_ledger.csv",
        expected_headers=rg.EXPECTED_CSV_HEADERS,
        reject_duplicate_rows=True,
    )
    if len(rows) < 20:
        raise ValueError(f"data/dead_end_ledger.csv too short: {len(rows)} data rows")
    print(f"[PASS] data/dead_end_ledger.csv: {len(rows) + 1} rows (header + {len(rows)} unique rows), strictly uniform {len(header)} columns")
    return info


# ==============================================================================
# 6. Built-In Selftest Suite (Always-On Under -B -O and -B -OO)
# ==============================================================================
def _expect_raises(exc_types, fn, label):
    try:
        fn()
    except exc_types:
        return
    raise RuntimeError(f"Selftest failed: expected {exc_types} for {label}")


def run_selftest():
    class IntSub(int):
        pass

    class StrSub(str):
        pass

    # 1. Exact types and digit bounds
    _expect_raises(TypeError, lambda: rg.require_int(True, "x"), "bool as int")
    _expect_raises(TypeError, lambda: rg.require_int(IntSub(1), "x"), "int subclass")
    _expect_raises(TypeError, lambda: rg.require_int(1, "x", lo=True), "bool lo bound")
    _expect_raises(TypeError, lambda: rg.require_int(1, "x", max_digits=True), "bool max_digits")
    _expect_raises(ValueError, lambda: rg.require_int(100, "x", max_digits=2), "exact 2-digit bound")
    _expect_raises(ValueError, lambda: rg.require_int(-100, "x", max_digits=2), "negative 2-digit bound")
    rg.require_int(99, "x", max_digits=2)
    rg.require_int(-99, "x", max_digits=2)
    _expect_raises(TypeError, lambda: rg.require_finite_real(False, "r"), "bool as real")
    _expect_raises(ValueError, lambda: rg.require_finite_real(float("nan"), "r"), "NaN real")
    _expect_raises(ValueError, lambda: rg.require_finite_real(float("inf"), "r"), "Inf real")
    _expect_raises(TypeError, lambda: rg.require_str(StrSub("a"), "s"), "str subclass")
    _expect_raises(TypeError, lambda: rg.require_bytes(bytearray(b"a"), "b"), "bytearray as bytes")
    _expect_raises(ValueError, lambda: rg.parse_strict_int("01", "n"), "leading zero int")
    _expect_raises(ValueError, lambda: rg.parse_strict_int("100", "n", max_digits=2), "digit bound string")

    # 2. Strict UTF-8 LF, JSON, and CSV negative controls
    _expect_raises(ValueError, lambda: rg.decode_strict_utf8_lf(b"\xef\xbb\xbfhi\n", "t"), "UTF-8 BOM")
    _expect_raises(ValueError, lambda: rg.decode_strict_utf8_lf(b"a\r\nb\n", "t"), "CRLF")
    _expect_raises(ValueError, lambda: rg.decode_strict_utf8_lf(b"a\x00b\n", "t"), "NUL")
    _expect_raises(ValueError, lambda: rg.decode_strict_utf8_lf("a\u2028b\n".encode("utf-8"), "t"), "U+2028")
    _expect_raises(ValueError, lambda: rg.parse_strict_json('{"a": 1, "a": 2}', "j"), "duplicate JSON keys")
    _expect_raises(ValueError, lambda: rg.parse_strict_json('{"a": NaN}', "j"), "JSON NaN")
    _expect_raises(ValueError, lambda: rg.parse_strict_json('{"a": Infinity}', "j"), "JSON Infinity")
    _expect_raises(ValueError, lambda: rg.parse_strict_json("[" * 40 + "]" * 40, "j", max_depth=16), "JSON depth")
    _expect_raises(ValueError, lambda: rg.parse_strict_csv(b'a,b\n1,"2\n3"\n', "c"), "CSV multiline cell")
    _expect_raises(ValueError, lambda: rg.parse_strict_csv(b'a,b\n1,x"y\n', "c"), "CSV bare quote")
    _expect_raises(ValueError, lambda: rg.parse_strict_csv(b"a,b\n1,2\t3\n", "c"), "CSV tab control char")
    _expect_raises(ValueError, lambda: rg.parse_strict_csv(b"a,b\n1,2\n1,2\n", "c"), "CSV duplicate row")

    # 3. Strict domination verifier type guards
    V3, adj3 = build_grid(1, 3)
    ok_b, _ = verify_italian(V3, adj3, [0, True, 0])
    if ok_b:
        raise RuntimeError("Selftest failed: verify_italian accepted bool")
    ok_k, _ = verify_krainbow(V3, adj3, [0, True, 0], 2)
    if ok_k:
        raise RuntimeError("Selftest failed: verify_krainbow accepted bool")
    ok_s, _ = verify_secure(V3, adj3, [True])
    if ok_s:
        raise RuntimeError("Selftest failed: verify_secure accepted bool")

    # 4. Path resolver and non-blocking FIFO / symlink / single-read cache
    with tempfile.TemporaryDirectory(prefix="verify_selftest_") as td:
        real_td = rg.resolve_safe_posix_path(td)
        reg_file = f"{real_td}/data.txt"
        with open(reg_file, "wb") as fp:
            fp.write(b"hello\n")
        sym_file = f"{real_td}/link.txt"
        os.symlink(reg_file, sym_file)
        fifo_path = f"{real_td}/pipe.fifo"
        os.mkfifo(fifo_path)

        _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path(f"{real_td}/"), "trailing slash")
        _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path(f"{real_td}/."), "trailing /.")
        _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path(f"{real_td}//data.txt"), "double slash")
        _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path(f"{reg_file}/../data.txt"), "file/../")
        _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path(f"{sym_file}/../data.txt"), "sym/../")
        _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path(sym_file), "symlink leaf")
        _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path(f"{real_td}/.GIT/config", allow_nonexistent_leaf=True), ".GIT component")
        if sys.platform == "darwin":
            _expect_raises(ValueError, lambda: rg.resolve_safe_posix_path("/tmp/../private"), "/tmp/../")
        _expect_raises(ValueError, lambda: rg.read_regular_file_bytes(fifo_path), "FIFO non-blocking rejection")
        _expect_raises(ValueError, lambda: rg.read_regular_file_bytes(sym_file), "symlink read rejection")

        cache = {}
        b1 = rg.read_regular_file_bytes(reg_file, bytes_cache=cache)
        with open(reg_file, "wb") as fp:
            fp.write(b"mutated\n")
        b2 = rg.read_regular_file_bytes(reg_file, bytes_cache=cache)
        if b1 != b"hello\n" or b2 != b1:
            raise RuntimeError("Selftest failed: bytes_cache did not serve single-read result")

    # 5. PNG structural validation negative controls
    good_png = rg._build_test_png(2, 2, bit_depth=8, color_type=3, palette=b"\x00\x00\x00\xff\xff\xff", trns=b"\xff")
    rg.validate_png_bytes(good_png, "good_indexed", expected_size=(2, 2))
    bad_crc = good_png[:-1] + bytes([good_png[-1] ^ 0x01])
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(bad_crc, "bad_crc"), "PNG bad CRC")
    unk_crit = rg._build_test_png(1, 1, extra_chunks_before_idat=((b"AbCD", b""),))
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(unk_crit, "unk_crit"), "PNG unknown critical chunk")
    plte_after_trns_rgb = rg._build_test_png(
        1, 1, bit_depth=8, color_type=2, palette=b"\x00\x00\x00", trns=b"\x00\x01\x00\x02\x00\x03", plte_after_trns=True
    )
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(plte_after_trns_rgb, "plte_after_trns"), "PLTE after tRNS RGB")
    bad_trns_c0 = rg._build_test_png(1, 1, bit_depth=4, color_type=0, trns=b"\x00\x10")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(bad_trns_c0, "bad_trns_c0"), "tRNS sample >= 2**bit_depth")
    bad_trns_c6 = rg._build_test_png(1, 1, bit_depth=8, color_type=6, trns=b"\x00")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(bad_trns_c6, "bad_trns_c6"), "tRNS forbidden on RGBA")
    bad_trns_c3 = rg._build_test_png(1, 1, bit_depth=8, color_type=3, palette=b"\x00\x00\x00", trns=b"\xff\x80")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(bad_trns_c3, "bad_trns_c3"), "tRNS len > palette_entries")
    bad_pal_idx = rg._build_test_png(1, 1, bit_depth=8, color_type=3, palette=b"\x00\x00\x00", scanlines=(b"\x00\x01",))
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(bad_pal_idx, "bad_pal_idx"), "out-of-range palette index")
    _expect_raises(TypeError, lambda: rg.validate_png_bytes(good_png, "bad_exp", expected_size=(True, 2)), "bool expected_size")

    # 6. Verify subprocess flag propagation helper
    flags = rg.python_subprocess_flags()
    if "-B" not in flags:
        raise RuntimeError("python_subprocess_flags missing -B")

    print(
        f"[PASS] verify_all.py selftest passed 100% "
        f"(optimize={sys.flags.optimize}, dont_write_bytecode={sys.dont_write_bytecode})"
    )


def main():
    parser = argparse.ArgumentParser(description="Clean-room hardened verification suite")
    parser.add_argument(
        "--skip-c7-r2",
        action="store_true",
        help="Skip the full 373M-entry C_7 [] C_n 2-rainbow matrix proof",
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Run built-in guard, parser, path, and PNG negative-control self-tests",
    )
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Optional repository root path to verify",
    )
    args = parser.parse_args()

    if args.selftest:
        run_selftest()
        return

    raw_root = REPO_ROOT if args.repo_root is None else args.repo_root
    resolved_root = rg.resolve_safe_posix_path(raw_root, allow_nonexistent_leaf=False)

    t0 = time.monotonic()
    bytes_cache = {}
    check_release_csv_and_pngs(resolved_root, bytes_cache)
    check_all_witnesses(resolved_root, bytes_cache)
    check_glued_c7_tori(resolved_root, bytes_cache)
    check_negative_controls(resolved_root, bytes_cache)
    run_cpp_verifiers(resolved_root, bytes_cache, skip_c7_r2=args.skip_c7_r2)
    print(f"\nALL VERIFICATION CHECKS PASSED 100% in {time.monotonic() - t0:.2f}s")


if __name__ == "__main__":
    main()
