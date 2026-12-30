#include <bit>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>

using namespace std;
using Mask = uint64_t;

static Mask closed_nbr[64];
static Mask all_verts;
static Mask solution_mask;
static uint64_t visited_nodes;

static inline Mask bit_of(int v) { return 1ULL << v; }
static inline void add_edge(int u, int v) {
    closed_nbr[u] |= bit_of(v);
    closed_nbr[v] |= bit_of(u);
}

// Raw textbook secure domination branch-and-bound:
// S is a secure dominating set iff every vacant u has an adjacent guard v in S
// such that (S \ {v}) union {u} still dominates G.
static bool search_sds(Mask s, Mask avail, int rem) {
    ++visited_nodes;
    Mask best_choice = ~0ULL;
    Mask disjoint_pack = 0;
    int lb = 0;

    for (Mask vacant = all_verts ^ s; vacant; vacant &= vacant - 1) {
        int u = countr_zero(vacant);
        Mask req = closed_nbr[u] & ~s;
        for (Mask guards = closed_nbr[u] & s; guards; guards &= guards - 1) {
            int v = countr_zero(guards);
            Mask after_move = (s ^ bit_of(v)) | bit_of(u);
            Mask repair = 0;
            for (Mask zmask = closed_nbr[v]; zmask; zmask &= zmask - 1) {
                Mask cover = closed_nbr[countr_zero(zmask)];
                if ((cover & after_move) == 0) {
                    repair = cover;
                    break;
                }
            }
            if (repair == 0) {
                req = 0;
                break;
            }
            req |= repair;
        }
        if (req == 0) continue;
        req &= avail;
        if (req == 0 || rem == 0) return false;
        if ((disjoint_pack & req) == 0) {
            disjoint_pack |= req;
            if (++lb > rem) return false;
        }
        if (popcount(best_choice) > popcount(req)) best_choice = req;
    }

    if (best_choice == ~0ULL) {
        solution_mask = s;
        return true;
    }
    for (; best_choice; best_choice &= best_choice - 1) {
        Mask pick = best_choice & -best_choice;
        avail ^= pick;
        if (search_sds(s | pick, avail, rem - 1)) return true;
    }
    return false;
}

static void verify_instance(const string& fam, int m, int n, int expected_opt) {
    int N = (fam == "gp") ? (2 * n) : (fam == "cube" ? 16 : m * n);
    assert(N <= 60);
    all_verts = bit_of(N) - 1;
    for (int i = 0; i < N; ++i) closed_nbr[i] = bit_of(i);

    for (int i = 0; i < N; ++i) {
        if (fam == "gp") {
            if (i < n) {
                add_edge(i, (i + 1) % n);
                add_edge(i, i + n);
                add_edge(i + n, n + (i + m) % n);
            }
        } else if (fam == "cube") {
            for (int b = 1; b < 16; b <<= 1) add_edge(i, i ^ b);
        } else {
            if (i % n < n - 1) add_edge(i, i + 1);
            else if (fam != "grid") add_edge(i, i - n + 1);
            if (i + n < N) add_edge(i, i + n);
            else if (fam == "tor") add_edge(i, i + n - N);
        }
    }

    for (int k = expected_opt - 1; k <= expected_opt; ++k) {
        visited_nodes = 0;
        bool sat = false;
        if (fam == "tor" || fam == "cube" || fam == "gp") {
            sat = search_sds(1ULL, all_verts ^ 1ULL, k - 1);
            if (!sat && fam == "gp") {
                sat = search_sds(bit_of(n), all_verts ^ bit_of(n), k - 1);
            }
        } else {
            sat = search_sds(0ULL, all_verts, k);
        }
        bool should_sat = (k == expected_opt);
        if (sat != should_sat) {
            cerr << "FAIL " << fam << " " << m << " " << n << " k=" << k
                 << " got=" << sat << " expected=" << should_sat << "\n";
            exit(1);
        }
    }
    cout << "PASS_BNB " << fam << " " << m << " " << n << " opt=" << expected_opt << "\n";
}

int main() {
    // Independent confirmation of P_3 [] P_n (including n = 8, 9, 10)
    for (int n = 1; n <= 11; ++n) {
        int opt = n + 1 + ((n == 8 || n >= 10) ? 1 : 0);
        verify_instance("grid", 3, n, opt);
    }
    // Q_4 calibration
    verify_instance("cube", 4, 4, 6);
    // GP(n, 2) including triangle case GP(6, 2) = 5
    for (int n = 5; n <= 16; ++n) {
        int opt = (5 * n + 6) / 7 + ((n % 7 == 4) ? 1 : 0);
        verify_instance("gp", 2, n, opt);
    }
    // GP(n, 3) including triangle case GP(9, 3) = 7 and exceptions 9, 12
    for (int n = 7; n <= 16; ++n) {
        int r = n % 7;
        int opt = (5 * n + 6) / 7 + (((r == 1 || r == 2 || r == 4 || r == 5) && n != 9 && n != 12) ? 1 : 0);
        verify_instance("gp", 3, n, opt);
    }
    // Width-4 grids, cylinders, tori
    for (int n = 1; n <= 9; ++n) {
        int gopt = (n == 1) ? 2 : (4 * n / 3 + 2 - ((n % 3 == 0) ? 1 : 0));
        verify_instance("grid", 4, n, gopt);
        if (n >= 4) {
            int copt = 2 * ((2 * n + 2) / 3);
            int topt = copt - ((n % 6 == 5) ? 1 : 0);
            verify_instance("cyl", 4, n, copt);
            verify_instance("tor", 4, n, topt);
        }
    }
    cout << "ALL_BNB_CHECKS_PASSED 55\n";
    return 0;
}
