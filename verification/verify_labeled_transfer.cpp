#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>
#include <thread>
#include <vector>

using namespace std;
using Byte = uint8_t;

static constexpr int kBatch = 48;

struct LabeledAutomaton {
    int m, q, base, lim = 1, max_layer = 0;
    int pow_base[10];
    bool ring, color;
    // Packed transitions: bit 0 marks first outgoing arc of a source state,
    // bits 1..2 store arc weight, bits 3..31 store destination index.
    vector<vector<uint32_t>> layers;
    vector<int> cut, starts, terminal;

    inline int get_d(int x, int i) const { return (x / pow_base[i]) % base; }
    inline int val_of(int d) const { return max(0, d - q + 1); }
    inline int req_of(int d) const { return (d < q) ? d : 0; }
    inline int sub_req(int d, int z) const { return color ? (d & ~z) : max(0, d - z); }
    inline int wt_of(int z) const { return color ? (z == 3 ? 2 : (z != 0)) : z; }

    int apply_contact(int x, int a, int b) const {
        int u = get_d(x, a), v = get_d(x, b);
        return x + (sub_req(req_of(u), val_of(v)) - req_of(u)) * pow_base[a]
                 + (sub_req(req_of(v), val_of(u)) - req_of(v)) * pow_base[b];
    }

    bool is_valid(int x) const {
        for (int i = 0; i < m; ++i) {
            int r = q - 1;
            if (i > 0 || ring) r = sub_req(r, val_of(get_d(x, (i + m - 1) % m)));
            if (i + 1 < m || ring) r = sub_req(r, val_of(get_d(x, (i + 1) % m)));
            if (sub_req(req_of(get_d(x, i)), r) != 0) return false;
        }
        return true;
    }

    int canonical_orbit(int x) const {
        int best = x;
        for (int shift = 0; shift < m; ++shift) {
            for (int dir : {-1, 1}) {
                for (int swap_col = 0; swap_col <= (color ? 1 : 0); ++swap_col) {
                    int y = 0;
                    for (int i = 0; i < m; ++i) {
                        int d = get_d(x, (shift + dir * i + m) % m);
                        if (swap_col && (d == 1 || d == 2 || d == 4 || d == 5)) {
                            d += (d == 1 || d == 4) ? 1 : -1;
                        }
                        y += pow_base[i] * d;
                    }
                    best = min(best, y);
                }
            }
        }
        return best;
    }

    LabeledAutomaton(int width, bool is_rainbow, bool is_torus)
        : m(width), q(is_rainbow ? 4 : 3), base(2 * q - 1), ring(is_torus), color(is_rainbow) {
        for (int i = 0; i < m; ++i) {
            pow_base[i] = lim;
            lim *= base;
        }
        for (int x = 0; x < lim; ++x) {
            if (!is_valid(x)) continue;
            if (ring && canonical_orbit(x) == x) starts.push_back((int)cut.size());
            bool ok = true;
            for (int i = 0; i < m; ++i) ok &= (req_of(get_d(x, i)) == 0);
            if (ok) terminal.push_back((int)cut.size());
            cut.push_back(x);
        }

        vector<int> input = cut;
        vector<int> idx(lim, -1);
        max_layer = (int)cut.size();
        for (int i = 0; i < m; ++i) {
            vector<int> out;
            fill(idx.begin(), idx.end(), -1);
            if (i + 1 == m) {
                out = cut;
                for (int j = 0; j < (int)out.size(); ++j) idx[out[j]] = j;
            }
            layers.emplace_back();
            auto& edges = layers.back();
            edges.reserve(input.size() * 4);
            for (int a = 0; a < (int)input.size(); ++a) {
                int x = input[a];
                int d = get_d(x, i);
                bool first = true;
                for (int z = 0; z < q; ++z) {
                    if (sub_req(req_of(d), z) != 0) continue;
                    int nd = z ? (q - 1 + z) : sub_req(q - 1, val_of(d));
                    int y = x + (nd - d) * pow_base[i];
                    if (i > 0) y = apply_contact(y, i, i - 1);
                    if (i + 1 == m && ring) y = apply_contact(y, i, 0);
                    if (idx[y] < 0) {
                        assert(i + 1 < m);
                        idx[y] = (int)out.size();
                        out.push_back(y);
                    }
                    edges.push_back(((uint32_t)idx[y] << 3) | ((uint32_t)wt_of(z) << 1) | (uint32_t)(first ? 1 : 0));
                    first = false;
                }
            }
            edges.shrink_to_fit();
            max_layer = max(max_layer, (int)out.size());
            input.swap(out);
        }
    }

    void run_grid(const string& key, int t, int p, int d) const {
        const int inf = 10000000;
        vector<int> a(max_layer, inf), b(max_layer), saved;
        a[0] = 0;
        cout << "GRID " << key << " states=" << cut.size() << " t=" << t << " p=" << p << " d=" << d << " vals=";
        for (int n = 1; n <= t + p; ++n) {
            for (const auto& layer : layers) {
                fill(b.begin(), b.end(), inf);
                int src = -1;
                for (uint32_t e : layer) {
                    src += (int)(e & 1u);
                    int dst = (int)(e >> 3);
                    int c = (int)((e >> 1) & 3u);
                    int cand = a[src] + c;
                    if (cand < b[dst]) b[dst] = cand;
                }
                a.swap(b);
            }
            int opt = inf;
            for (int j : terminal) opt = min(opt, a[j]);
            if (n > 1) cout << ",";
            cout << opt;
            if (n == t) saved = a;
            if (n == t + p) {
                int bad = 0;
                for (int i = 0; i < (int)cut.size(); ++i) {
                    if (min(inf, saved[i] + d) != a[i]) ++bad;
                }
                cout << " mismatch=" << bad << "\n";
                if (bad != 0) exit(1);
            }
        }
    }

    // For tori with optional periodic shift normalization (used for C_7 [] C_n 2-rainbow over 144 steps)
    void run_torus(const string& key, int t, int p, int d, int last, bool normalize_c7 = false) const {
        int num_batches = ((int)starts.size() + kBatch - 1) / kBatch;
        unsigned hw = max(1u, min(thread::hardware_concurrency(), (unsigned)num_batches));

        vector<vector<int>> batch_opt(num_batches, vector<int>(last + 1, 1000000));
        vector<long long> batch_bad(num_batches, 0);

        auto worker = [&](int tid) {
            vector<Byte> a(max_layer * kBatch), b(max_layer * kBatch), saved(cut.size() * kBatch);
            for (int bi = tid; bi < num_batches; bi += (int)hw) {
                int h = bi * kBatch;
                int nb = min(kBatch, (int)starts.size() - h);
                fill(a.begin(), a.end(), 255);
                for (int j = 0; j < nb; ++j) a[kBatch * starts[h + j] + j] = 0;
                int offset = 0;
                int saved_offset = 0;

                for (int n = 1; n <= last; ++n) {
                    for (const auto& layer : layers) {
                        fill(b.begin(), b.end(), 255);
                        int src = -1;
                        for (uint32_t e : layer) {
                            src += (int)(e & 1u);
                            int dst = (int)(e >> 3);
                            Byte c = (Byte)((e >> 1) & 3u);
                            const Byte* __restrict sp = &a[src * kBatch];
                            Byte* __restrict dp = &b[dst * kBatch];
                            for (int k = 0; k < kBatch; ++k) {
                                Byte s = sp[k];
                                Byte add = (Byte)(s + c);
                                Byte bv = (add < s) ? (Byte)255 : add;
                                dp[k] = (bv < dp[k]) ? bv : dp[k];
                            }
                        }
                        a.swap(b);
                    }

                    if (normalize_c7) {
                        if (n >= 4) {
                            for (size_t i = 0; i < cut.size() * kBatch; ++i) {
                                if ((int)(i % kBatch) < nb) assert(a[i] < 200);
                            }
                        }
                        if (n % 7 == 0 && n > 7) {
                            for (size_t i = 0; i < cut.size() * kBatch; ++i) {
                                if (a[i] != 255) {
                                    assert(a[i] >= 17);
                                    a[i] -= 17;
                                }
                            }
                            offset += 17;
                        }
                    }

                    for (int j = 0; j < nb; ++j) {
                        Byte val = a[kBatch * starts[h + j] + j];
                        if (val < 255) {
                            batch_opt[bi][n] = min(batch_opt[bi][n], offset + (int)val);
                        }
                    }

                    if (n == t) {
                        copy_n(a.begin(), saved.size(), saved.begin());
                        saved_offset = offset;
                    }
                    if (t > 0 && p > 0 && n == t + p) {
                        int delta_stored = d - (offset - saved_offset);
                        long long bad = 0;
                        for (size_t i = 0; i < saved.size(); ++i) {
                            if ((int)(i % kBatch) >= nb) continue;
                            if (saved[i] == 255 || a[i] == 255) {
                                if (saved[i] != a[i]) ++bad;
                            } else if ((int)saved[i] + delta_stored != (int)a[i]) {
                                ++bad;
                            }
                        }
                        batch_bad[bi] = bad;
                    }
                }
            }
        };

        vector<thread> pool;
        for (unsigned tid = 0; tid < hw; ++tid) pool.emplace_back(worker, (int)tid);
        for (auto& th : pool) th.join();

        long long total_bad = 0;
        vector<int> opt(last + 1, 1000000);
        for (int bi = 0; bi < num_batches; ++bi) {
            total_bad += batch_bad[bi];
            for (int n = 3; n <= last; ++n) opt[n] = min(opt[n], batch_opt[bi][n]);
        }

        cout << "TORUS " << key << " states=" << cut.size() << " orbits=" << starts.size()
             << " t=" << t << " p=" << p << " d=" << d << " mismatch=" << total_bad << " vals=";
        for (int n = 3; n <= last; ++n) {
            if (n > 3) cout << ",";
            cout << opt[n];
        }
        cout << "\n";
        if (t > 0 && p > 0 && total_bad != 0) exit(1);
    }
};

int main(int argc, char** argv) {
    string mode = (argc > 1) ? argv[1] : "all";
    if (mode == "grids" || mode == "all") {
        LabeledAutomaton(4, false, false).run_grid("italian_4", 12, 6, 10);
        LabeledAutomaton(5, false, false).run_grid("italian_5", 23, 1, 2);
        LabeledAutomaton(6, false, false).run_grid("italian_6", 39, 5, 12);
        LabeledAutomaton(7, false, false).run_grid("italian_7", 37, 4, 11);
        LabeledAutomaton(8, false, false).run_grid("italian_8", 49, 8, 25);
        LabeledAutomaton(4, true, false).run_grid("rainbow2_4", 12, 6, 10);
        LabeledAutomaton(5, true, false).run_grid("rainbow2_5", 22, 1, 2);
        LabeledAutomaton(6, true, false).run_grid("rainbow2_6", 42, 5, 12);
        LabeledAutomaton(7, true, false).run_grid("rainbow2_7", 51, 4, 11);
        LabeledAutomaton(8, true, false).run_grid("rainbow2_8", 65, 8, 25);
    }
    if (mode == "controls" || mode == "all") {
        LabeledAutomaton(3, true, true).run_torus("rainbow2_c3", 24, 6, 6, 30);
        LabeledAutomaton(4, true, true).run_torus("rainbow2_c4", 32, 8, 12, 40);
        LabeledAutomaton(5, true, true).run_torus("rainbow2_c5", 48, 60, 120, 108);
        LabeledAutomaton(6, true, true).run_torus("rainbow2_c6", 15, 6, 12, 21);
        LabeledAutomaton(6, false, true).run_torus("italian_c6", 14, 3, 6, 17);
        LabeledAutomaton(7, false, true).run_torus("italian_c7", 18, 14, 35, 32);
        LabeledAutomaton(8, false, true).run_torus("italian_c8_finite", 0, 0, 0, 15);
    }
    if (mode == "c7_r2" || mode == "all") {
        LabeledAutomaton(7, true, true).run_torus("rainbow2_c7", 60, 84, 210, 144, true);
    }
    cout << "LABELED_TRANSFER_DONE " << mode << "\n";
    return 0;
}
