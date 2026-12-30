#include <algorithm>
#include <cassert>
#include <cstdint>
#include <functional>
#include <iostream>
#include <string>
#include <thread>
#include <vector>

using namespace std;
using Byte = uint8_t;

struct Arc {
    int x, y, c;
};

static inline int get_digit(int x, int i) { return (x >> (3 * i)) & 7; }

// Allowed incoming reply masks at an unoccupied frontier vertex
static constexpr int kReplyMask[4] = {31, 30, 4, 12};

static inline int msg_alphabet(int role, int to) {
    if (role < 2) return role;
    if (role == 2) return 3;
    return (role - 3 == to) ? 2 : 4;
}

static int residual_state(int left_msg, int up_msg, int down_msg) {
    int mask = 0;
    for (int h = 0; h < 5; ++h) {
        int cnt = 0;
        bool any_def = false;
        bool all_safe = true;
        for (int y : {left_msg, up_msg, down_msg, h}) {
            if (y != 0) {
                ++cnt;
                any_def |= (y == 2 || y == 3);
                all_safe &= (y < 3);
            }
        }
        if (any_def && (cnt > 1 || all_safe)) mask |= (1 << h);
    }
    for (int i = 0; i < 4; ++i) {
        if (mask == kReplyMask[i]) return i;
    }
    abort();
}

struct SecureTransfer {
    string label;
    int m, k, size;
    bool wrap, path;
    vector<Arc> edges;
    vector<int> starts, ends;

    SecureTransfer(string lbl, int width, int jump, bool vert_wrap, bool is_path)
        : label(std::move(lbl)), m(width), k(jump), size(0), wrap(vert_wrap), path(is_path) {
        int len = k ? (k + 1) : m;
        int N = 1 << (3 * len);
        int num_codes = 1;
        for (int i = 0; i < m; ++i) num_codes *= (m + 5);

        vector<vector<int>> outs(N);
        for (int code = 0; code < num_codes; ++code) {
            int r[4], a = code;
            bool ok = true;
            for (int i = 0; i < m; ++i) {
                r[i] = a % (m + 5);
                a /= (m + 5);
                if (r[i] >= 3) {
                    int target = r[i] - 3;
                    if (target < m && !(abs(target - i) == 1 || (wrap && abs(target - i) == m - 1))) {
                        ok = false;
                    }
                }
            }
            if (!ok) continue;

            int col[4][8];
            for (int i = 0; i < m; ++i) {
                int up_idx = i ? (i - 1) : (wrap ? m - 1 : -1);
                int dn_idx = (i + 1 < m) ? (i + 1) : (wrap ? 0 : -1);
                int up_msg = (up_idx < 0) ? 0 : msg_alphabet(r[up_idx], i);
                int dn_msg = (dn_idx < 0) ? 0 : msg_alphabet(r[dn_idx], i);
                int back_msg = msg_alphabet(r[i], m);
                for (int d = 0; d < 8; ++d) {
                    if (d < 4 && !(kReplyMask[d] & (1 << back_msg))) {
                        col[i][d] = -1;
                    } else if (r[i] != 0) {
                        col[i][d] = 3 + msg_alphabet(r[i], m + 1);
                    } else {
                        col[i][d] = residual_state(max(0, d - 3), up_msg, dn_msg);
                    }
                }
            }

            auto expand = [&](auto& self, int i, int x, int y) -> void {
                if (i == m) {
                    if (k > 0) {
                        int lim_z = 1 << (3 * (k - 1));
                        for (int z = 0; z < lim_z; ++z) {
                            int from = ((x & 7) << (3 * k)) + ((x >> 3) << (3 * (k - 1))) + z;
                            int to = ((y & 7) << (3 * k)) + 8 * z + (y >> 3);
                            outs[from].push_back(to);
                        }
                    } else {
                        outs[x].push_back(y);
                    }
                    return;
                }
                for (int d = 0; d < 8; ++d) {
                    if (col[i][d] >= 0) self(self, i + 1, x * 8 + d, y * 8 + col[i][d]);
                }
            };
            expand(expand, 0, 0, 0);
        }

        for (auto& v : outs) {
            sort(v.begin(), v.end());
            v.erase(unique(v.begin(), v.end()), v.end());
        }

        vector<int> active(N, 1), id_map(N, -1);
        if (!path) {
            while (true) {
                vector<int> has_in(N, 0), has_out(N, 0);
                int pruned = 0;
                for (int i = 0; i < N; ++i) {
                    if (active[i]) {
                        for (int j : outs[i]) {
                            if (active[j]) {
                                has_in[j] = 1;
                                has_out[i] = 1;
                            }
                        }
                    }
                }
                for (int i = 0; i < N; ++i) {
                    if (active[i] && !(has_in[i] && has_out[i])) {
                        active[i] = 0;
                        ++pruned;
                    }
                }
                if (pruned == 0) break;
            }
        }

        size = 0;
        for (int x = 0; x < N; ++x) {
            if (!active[x]) continue;
            id_map[x] = size++;
            if (path) {
                bool term = true;
                for (int i = 0; i < m; ++i) {
                    int dg = get_digit(x, i);
                    if (dg > 0 && dg < 4) term = false;
                }
                if (term) ends.push_back(id_map[x]);
                if (x == 0) starts.push_back(0);
            } else {
                starts.push_back(id_map[x]);
            }
        }

        for (int i = 0; i < N; ++i) {
            if (!active[i]) continue;
            for (int j : outs[i]) {
                if (!active[j]) continue;
                int cost = 0;
                if (k > 0) {
                    cost = (get_digit(j, k) >= 4) + (get_digit(j, 0) >= 4);
                } else {
                    for (int r = 0; r < m; ++r) cost += (get_digit(j, r) >= 4);
                }
                edges.push_back({id_map[i], id_map[j], cost});
            }
        }
    }

    vector<int> verify_periodicity(int t, int p, int d, int min_valid_n, const function<int(int)>& formula) {
        constexpr int K = 64;
        int num_batches = ((int)starts.size() + K - 1) / K;
        unsigned hw = max(1u, min(thread::hardware_concurrency(), (unsigned)num_batches));

        vector<vector<int>> batch_best(num_batches, vector<int>(t + p + 1, 255));
        vector<long long> batch_bad(num_batches, 0);

        auto worker = [&](int tid) {
            vector<Byte> a(K * size), b(K * size), saved;
            for (int bi = tid; bi < num_batches; bi += (int)hw) {
                int h = bi * K;
                int q = min(K, (int)starts.size() - h);
                fill(a.begin(), a.end(), 255);
                for (int i = 0; i < q; ++i) a[K * starts[h + i] + i] = 0;

                for (int n = 1; n <= t + p; ++n) {
                    fill(b.begin(), b.end(), 255);
                    for (const auto& e : edges) {
                        const Byte* __restrict src = &a[e.x * K];
                        Byte* __restrict dst = &b[e.y * K];
                        Byte ec = (Byte)e.c;
                        for (int j = 0; j < K; ++j) {
                            Byte s = src[j];
                            Byte add = (Byte)(s + ec);
                            Byte bv = (add < s) ? (Byte)255 : add;
                            dst[j] = (bv < dst[j]) ? bv : dst[j];
                        }
                    }
                    a.swap(b);
                    if (ends.empty()) {
                        for (int i = 0; i < q; ++i) {
                            batch_best[bi][n] = min(batch_best[bi][n], (int)a[K * starts[h + i] + i]);
                        }
                    } else {
                        for (int x : ends) {
                            batch_best[bi][n] = min(batch_best[bi][n], (int)a[K * x]);
                        }
                    }
                    if (n == t) saved = a;
                }

                long long bad = 0;
                for (int j = 0; j < size; ++j) {
                    for (int i = 0; i < q; ++i) {
                        int idx = K * j + i;
                        int expected = min(255, (int)saved[idx] + d);
                        if (expected != (int)a[idx]) ++bad;
                    }
                }
                batch_bad[bi] = bad;
            }
        };

        vector<thread> pool;
        for (unsigned tid = 0; tid < hw; ++tid) pool.emplace_back(worker, (int)tid);
        for (auto& th : pool) th.join();

        long long total_bad = 0;
        vector<int> best(t + p + 1, 255);
        for (int bi = 0; bi < num_batches; ++bi) {
            total_bad += batch_bad[bi];
            for (int n = 1; n <= t + p; ++n) best[n] = min(best[n], batch_best[bi][n]);
        }
        if (total_bad != 0) {
            cerr << "FAIL_PERIODICITY " << label << " mismatches=" << total_bad << "\n";
            exit(1);
        }
        for (int n = min_valid_n; n <= t + p; ++n) {
            int want = formula(n);
            if (best[n] != want) {
                cerr << "FAIL_FORMULA " << label << " n=" << n
                     << " got=" << best[n] << " want=" << want << "\n";
                exit(1);
            }
        }
        cout << "PASS_SECURE_MATRIX " << label << " dim=" << size
             << " t=" << t << " p=" << p << " d=" << d << " mismatch=0\n";
        return best;
    }
};

int main() {
    SecureTransfer("P3_x_Pn", 3, 0, false, true).verify_periodicity(
        13, 1, 1, 1, [](int n) { return n + 1 + ((n == 8 || n >= 10) ? 1 : 0); });

    SecureTransfer("P4_x_Pn", 4, 0, false, true).verify_periodicity(
        20, 3, 4, 1, [](int n) {
            if (n == 1) return 2;
            if (n == 3 || n == 6 || n == 9 || n == 12) return (4 * n) / 3 + 1;
            return (4 * n) / 3 + 2;
        });

    SecureTransfer("P3_x_Cn", 3, 0, false, false).verify_periodicity(
        15, 3, 3, 4, [](int n) {
            if (n == 4 || n == 7) return n + 1;
            return 3 * ((n + 2) / 3);
        });

    SecureTransfer("P4_x_Cn", 4, 0, false, false).verify_periodicity(
        30, 3, 4, 4, [](int n) { return 2 * ((2 * n + 2) / 3); });

    SecureTransfer("C4_x_Cn", 4, 0, true, false).verify_periodicity(
        14, 6, 8, 4, [](int n) {
            return 2 * ((2 * n + 2) / 3) - ((n % 6 == 5) ? 1 : 0);
        });

    SecureTransfer("GP_n_1", 2, 1, false, false).verify_periodicity(
        12, 8, 6, 4, [](int n) {
            return (n % 8 == 0) ? (3 * n) / 4 : (3 * n + 4) / 4;
        });

    SecureTransfer("GP_n_2", 2, 2, false, false).verify_periodicity(
        19, 7, 5, 5, [](int n) {
            return (5 * n + 6) / 7 + ((n % 7 == 4) ? 1 : 0);
        });

    SecureTransfer("GP_n_3", 2, 3, false, false).verify_periodicity(
        50, 7, 5, 7, [](int n) {
            int r = n % 7;
            bool bump = (r == 1 || r == 2 || r == 4 || r == 5) && (n != 9 && n != 12);
            return (5 * n + 6) / 7 + (bump ? 1 : 0);
        });

    cout << "ALL_SECURE_MATRICES_PASSED 8\n";
    return 0;
}
