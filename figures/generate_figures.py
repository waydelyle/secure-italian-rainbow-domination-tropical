#!/usr/bin/env python3
"""
Generate publication-grade diagnostic PNG figures in figures/ via 2x supersampled
Pillow (PIL) rendering with antialiased lines, dashed curves, crisp typography,
and compact indexed-PNG compression (<= 250 KB per figure).
Strictly zero Unicode em dashes or en dashes in all labels, titles, and captions.
"""
import json
import math
import os
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(REPO_ROOT, "figures")
FONT_PATH = "/System/Library/Fonts/Helvetica.ttc"

S = 2  # 2x supersampling factor for razor-sharp antialiasing


def load_font(size, bold=False):
    return ImageFont.truetype(FONT_PATH, size * S, index=(1 if bold else 0))


def sc(v):
    return int(round(v * S))


def draw_text(draw, x, y, text, font, fill, anchor="la"):
    draw.text((x * S, y * S), text, font=font, fill=fill, anchor=anchor)


def draw_line(draw, x1, y1, x2, y2, fill, width=1.5):
    draw.line([(x1 * S, y1 * S), (x2 * S, y2 * S)], fill=fill, width=max(1, int(round(width * S))))


def draw_dashed_line(draw, x1, y1, x2, y2, fill, width=1.5, dash=6, gap=4):
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    w = max(1, int(round(width * S)))
    while pos < dist:
        seg = min(dash, dist - pos)
        sx, sy = x1 + ux * pos, y1 + uy * pos
        ex, ey = x1 + ux * (pos + seg), y1 + uy * (pos + seg)
        draw.line([(sx * S, sy * S), (ex * S, ey * S)], fill=fill, width=w)
        pos += dash + gap


def draw_polyline(draw, pts, fill, width=2.0, dashed=False, dash=6, gap=4):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if dashed:
            draw_dashed_line(draw, x1, y1, x2, y2, fill, width=width, dash=dash, gap=gap)
        else:
            draw_line(draw, x1, y1, x2, y2, fill, width=width)


def draw_rect(draw, x, y, w, h, fill=None, outline=None, width=1.0, radius=0):
    box = [x * S, y * S, (x + w) * S, (y + h) * S]
    ow = max(1, int(round(width * S))) if outline else 0
    if radius > 0:
        draw.rounded_rectangle(box, radius=radius * S, fill=fill, outline=outline, width=ow)
    else:
        draw.rectangle(box, fill=fill, outline=outline, width=ow)


def draw_circle(draw, cx, cy, r, fill=None, outline=None, width=1.5):
    box = [(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S]
    ow = max(1, int(round(width * S))) if outline else 0
    draw.ellipse(box, fill=fill, outline=outline, width=ow)


def draw_pill_label(draw, cx, cy, text, font, fg, bg="#ffffff", border="#d1d5db", pad_x=5, pad_y=2):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = (bbox[2] - bbox[0]) / S
    th = (bbox[3] - bbox[1]) / S
    draw_rect(draw, cx - tw / 2 - pad_x, cy - th / 2 - pad_y - 1, tw + 2 * pad_x, th + 2 * pad_y + 2,
              fill=bg, outline=border, width=0.9, radius=3)
    draw_text(draw, cx, cy, text, font, fg, anchor="mm")


def save_compact_png(img_hi, out_path, width, height):
    img = img_hi.resize((width, height), Image.Resampling.LANCZOS)
    pal = img.convert("P", palette=Image.Palette.ADAPTIVE, colors=256)
    pal.save(out_path, format="PNG", optimize=True)
    sz = os.path.getsize(out_path)
    print(f"Generated {out_path} ({width}x{height}, {sz:,} bytes)")
    assert sz <= 250_000, f"Figure exceeds 250 KB limit: {sz} bytes"


def build_figure_1():
    c7 = json.load(open(os.path.join(REPO_ROOT, "data", "c7_rainbow2_residues.json")))
    e_r2 = c7["rainbow2_c7"]["e_r2_mod_84"]
    e_it = c7["italian_c7_open_baseline"]["e_I_mod_14"]
    tile28 = json.load(open(os.path.join(REPO_ROOT, "witnesses", "rainbow2_c7_anchor143155_n28.json")))["witness"]

    W, H = 1440, 960
    img = Image.new("RGB", (W * S, H * S), "#ffffff")
    draw = ImageDraw.Draw(img)

    f_title = load_font(21, bold=True)
    f_sub = load_font(13)
    f_panel = load_font(15, bold=True)
    f_axis = load_font(12)
    f_small = load_font(11)
    f_annot = load_font(11, bold=True)
    f_cell = load_font(13, bold=True)

    draw_text(draw, 40, 22, "Exact 2-Rainbow (Period 84) and Italian (Period 14) Domination on the Torus C_7 [] C_n", f_title, "#111827")
    draw_text(draw, 40, 48, "Exact matrix identity A^144 = A^60 + 210 J proves sharp 2-rainbow supremum +3 over ceil(5n/2) (and 5n/2), reducing worst-case gap from 5 to 3", f_sub, "#4b5563")

    # Panel A
    px0, py0, pw, ph = 85, 102, 1310, 385
    draw_text(draw, px0, py0 - 22, "A. Exact Excess over Lower Bound ceil(5n/2) for One Full Period (n = 3 to 84): gamma_r2 vs gamma_I", f_panel, "#1f2937")
    draw_rect(draw, px0, py0, pw, ph, fill="#f9fafb", outline="#cbd5e1", width=1.2)

    def x_of_n(n):
        return px0 + 24 + (n - 3) * (pw - 48) / 81.0

    def y_of_exc(e):
        # Range: -0.55 to +6.45 so legend sits cleanly in top strip above +5
        return py0 + ph - 22 - (e + 0.55) * (ph - 34) / 7.0

    # Vertical grid lines every 7
    for n in range(7, 85, 7):
        draw_line(draw, x_of_n(n), py0 + 1, x_of_n(n), py0 + ph - 1, "#e2e8f0", width=1.0)

    # Horizontal grid lines
    for e in range(0, 6):
        yy = y_of_exc(e)
        if e == 5:
            draw_dashed_line(draw, px0 + 1, yy, px0 + pw - 1, yy, "#dc2626", width=1.7, dash=7, gap=4)
        elif e == 3:
            draw_dashed_line(draw, px0 + 1, yy, px0 + pw - 1, yy, "#2563eb", width=1.7, dash=7, gap=4)
        elif e == 0:
            draw_line(draw, px0 + 1, yy, px0 + pw - 1, yy, "#94a3b8", width=1.2)
        else:
            draw_dashed_line(draw, px0 + 1, yy, px0 + pw - 1, yy, "#cbd5e1", width=1.0, dash=3, gap=3)
        draw_text(draw, px0 - 10, yy, f"+{e}", f_axis, "#374151", anchor="rm")

    # Bound labels placed cleanly right-aligned just above +5 and +3 lines
    draw_text(draw, px0 + pw - 10, y_of_exc(5) - 9,
              "Prior UB floor(5(n+2)/2): allows +5 (even n) / +4 (odd n) above ceil(5n/2) [G-briel-cyber Nov 2026]; LB 5n/2 [Brezovnik et al. 2024]",
              f_annot, "#b91c1c", anchor="rm")
    draw_text(draw, px0 + pw - 10, y_of_exc(3) - 9,
              "Exact Sharp Supremum = +3 for all n >= 3 (A^144 = A^60 + 210 J lower bound + 28 glued tiles upper bound; 7 peaks mod 84)",
              f_annot, "#1d4ed8", anchor="rm")

    # X ticks and axis label
    for n in [3, 7, 14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84]:
        draw_text(draw, x_of_n(n), py0 + ph + 13, str(n), f_axis, "#374151", anchor="mm")
    draw_text(draw, px0 + pw / 2, py0 + ph + 32, "Torus length n in C_7 [] C_n (exact period 84 for gamma_r2, period 14 for gamma_I)", f_axis, "#374151", anchor="mm")
    draw_text(draw, 32, py0 + ph / 2, "Excess", f_axis, "#374151", anchor="mm")
    draw_text(draw, 32, py0 + ph / 2 + 15, "over", f_axis, "#374151", anchor="mm")
    draw_text(draw, 32, py0 + ph / 2 + 30, "ceil(5n/2)", f_small, "#374151", anchor="mm")

    # Connecting curves
    pts_it = [(x_of_n(n), y_of_exc(e_it[n % 14])) for n in range(3, 85)]
    pts_r2 = [(x_of_n(n), y_of_exc(e_r2[n % 84])) for n in range(3, 85)]
    draw_polyline(draw, pts_it, "#059669", width=1.8)
    draw_polyline(draw, pts_r2, "#4f46e5", width=2.0)

    # Vertical red gap bars and non-obscuring markers
    for n in range(3, 85):
        vi = e_it[n % 14]
        vr = e_r2[n % 84]
        xx = x_of_n(n)
        yi = y_of_exc(vi)
        yr = y_of_exc(vr)
        if vr != vi:
            draw_line(draw, xx, yi, xx, yr, "#ef4444", width=2.2)
        # Green outer ring for Italian
        draw_circle(draw, xx, yi, 5.2, fill="#ffffff", outline="#059669", width=1.8)
        # Indigo/red solid square for 2-rainbow
        sq_col = "#dc2626" if vr == 3 else "#4f46e5"
        draw_rect(draw, xx - 2.6, yr - 2.6, 5.2, 5.2, fill=sq_col)

    # Clean pill callouts (zero overlap!)
    draw_pill_label(draw, x_of_n(42), y_of_exc(3.65), "n=42: r2=108 (+3) vs I=105 (+0) [gap=3]", f_annot, "#b91c1c", bg="#fef2f2", border="#fca5a5")
    draw_pill_label(draw, x_of_n(28), y_of_exc(-0.42), "n=28 (+0)", f_small, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)
    draw_pill_label(draw, x_of_n(56), y_of_exc(-0.42), "n=56 (+0)", f_small, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)
    draw_pill_label(draw, x_of_n(81.5), y_of_exc(-0.42), "n=84 (+0)", f_small, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)

    # Legend in clean white header band inside Panel A
    lx, ly = px0 + 12, py0 + 8
    draw_rect(draw, lx, ly, 920, 28, fill="#ffffff", outline="#cbd5e1", width=1.0, radius=4)
    draw_line(draw, lx + 12, ly + 14, lx + 34, ly + 14, "#059669", width=2.0)
    draw_circle(draw, lx + 23, ly + 14, 4.5, fill="#ffffff", outline="#059669", width=1.8)
    draw_text(draw, lx + 42, ly + 14, "Italian gamma_I (period 14, open-baseline exact; priority held pending Shaheen 2013)", f_small, "#1f2937", anchor="lm")
    draw_line(draw, lx + 505, ly + 14, lx + 527, ly + 14, "#4f46e5", width=2.2)
    draw_rect(draw, lx + 513, ly + 11, 6, 6, fill="#4f46e5")
    draw_text(draw, lx + 535, ly + 14, "2-Rainbow gamma_r2 (period 84)", f_small, "#1f2937", anchor="lm")
    draw_rect(draw, lx + 728, ly + 11, 6, 6, fill="#dc2626")
    draw_text(draw, lx + 740, ly + 14, "7 sharp +3 peaks (mod 84)", f_small, "#b91c1c", anchor="lm")

    # Panel B: Explicit 7 x 28 Weight-70 2-Rainbow Periodic Tile
    bx0, by0 = 85, 585
    cw, ch = 46, 36
    draw_text(draw, bx0, by0 - 22, "B. Explicit Independently Verified 7 x 28 Weight-70 2-Rainbow Periodic Tile (Proves gamma_r2(C_7 [] C_(28k)) = 70k for all k >= 1)", f_panel, "#1f2937")
    color_map = {
        0: ("#f3f4f6", "#9ca3af", "."),
        1: ("#dbeafe", "#1d4ed8", "1"),
        2: ("#fee2e2", "#b91c1c", "2"),
        3: ("#ede9fe", "#6d28d9", "1,2"),
    }
    for r in range(7):
        draw_text(draw, bx0 - 12, by0 + r * ch + ch / 2, f"r={r}", f_small, "#374151", anchor="rm")
        for c in range(28):
            val = tile28[r * 28 + c]
            bg, fg, lbl = color_map[val]
            x = bx0 + c * cw
            y = by0 + r * ch
            draw_rect(draw, x, y, cw - 3, ch - 3, fill=bg, outline=fg, width=(1.5 if val else 0.7), radius=4)
            draw_text(draw, x + (cw - 3) / 2, y + (ch - 3) / 2, lbl, f_cell, fg, anchor="mm")
    for c in range(28):
        draw_text(draw, bx0 + c * cw + (cw - 3) / 2, by0 + 7 * ch + 11, str(c), f_small, "#4b5563", anchor="mm")

    draw_text(draw, bx0, by0 + 7 * ch + 30,
              "Key: Blue (1) = color 1, Red (2) = color 2, Purple (1,2) = both colors, Gray (.) = empty. Weight = 70 = 5*28/2 (exact lower bound). Anchor column state = 143155.",
              f_sub, "#4b5563")
    draw_text(draw, bx0, by0 + 7 * ch + 52,
              "All 28 glued tori T_28 o T_r (r = 3..30) verified independently by verification/verify_all.py, giving a DP-free upper bound ceil(5n/2) + 3 alongside exact A^144 = A^60 + 210 J.",
              f_sub, "#4b5563")

    save_compact_png(img, os.path.join(FIG_DIR, "c7_torus_rainbow2_and_italian.png"), W, H)


def build_figure_2():
    W, H = 1440, 935
    img = Image.new("RGB", (W * S, H * S), "#ffffff")
    draw = ImageDraw.Draw(img)

    f_title = load_font(21, bold=True)
    f_sub = load_font(13)
    f_panel = load_font(15, bold=True)
    f_axis = load_font(12)
    f_small = load_font(11)
    f_annot = load_font(11, bold=True)

    draw_text(draw, 40, 22, "Exact Secure Domination (GP(n,2), GP(n,3), Width-4 Products) and Rectangular Grid Slopes", f_title, "#111827")
    draw_text(draw, 40, 48, "Completing Burdett & Haythorpe (AOR 2020) Table 1, solving width-4 products, and tightening Rao & Talon (2019) and Gao-Feng-Yang (2021)", f_sub, "#4b5563")

    # ==========================================================================
    # Panel A (Top Left): GP(n,2) and GP(n,3)
    # ==========================================================================
    ax0, ay0, aw, ah = 72, 102, 645, 330
    draw_text(draw, ax0, ay0 - 22, "A. Secure Domination gamma_s(GP(n,2)) and gamma_s(GP(n,3)) (n = 5 to 85)", f_panel, "#1f2937")
    draw_rect(draw, ax0, ay0, aw, ah, fill="#f9fafb", outline="#cbd5e1", width=1.2)

    def gx(n):
        return ax0 + 26 + (n - 5) * (aw - 46) / 80.0

    def gy(v):
        return ay0 + ah - 24 - v * (ah - 42) / 68.0

    x60 = gx(60)
    draw_rect(draw, x60, ay0 + 1, ax0 + aw - x60 - 1, ah - 2, fill="#fef3c7")
    draw_dashed_line(draw, x60, ay0 + 1, x60, ay0 + ah - 1, "#d97706", width=1.6, dash=5, gap=3)
    draw_text(draw, x60 + 8, ay0 + 16, "AOR 2020 Timeout (-)", f_annot, "#b45309")
    draw_text(draw, x60 + 8, ay0 + 32, "Solved exactly for all n", f_small, "#92400e")

    for v in range(0, 65, 10):
        yy = gy(v)
        draw_line(draw, ax0 + 1, yy, ax0 + aw - 1, yy, "#e2e8f0", width=1.0)
        draw_text(draw, ax0 - 8, yy, str(v), f_axis, "#374151", anchor="rm")
    for n in range(5, 86, 10):
        draw_text(draw, gx(n), ay0 + ah + 13, str(n), f_axis, "#374151", anchor="mm")
    draw_text(draw, ax0 + aw / 2, ay0 + ah + 32, "Order parameter n in GP(n, k)", f_axis, "#374151", anchor="mm")

    gp2_pts, gp3_pts = [], []
    for n in range(5, 86):
        v2 = (5 * n + 6) // 7 + (1 if n % 7 == 4 else 0)
        gp2_pts.append((gx(n), gy(v2)))
        if n >= 7:
            bump = (n % 7 in (1, 2, 4, 5)) and (n not in (9, 12))
            v3 = (5 * n + 6) // 7 + (1 if bump else 0)
            gp3_pts.append((gx(n), gy(v3)))

    # Crisp blue curve for GP(n,2) and crisp dashed magenta-purple curve for GP(n,3)
    draw_polyline(draw, gp2_pts, "#2563eb", width=2.4)
    draw_polyline(draw, gp3_pts, "#a21caf", width=2.3, dashed=True, dash=5, gap=3)

    for n in range(8, 86, 7):
        v3 = (5 * n + 6) // 7 + 1
        draw_rect(draw, gx(n) - 3.2, gy(v3) - 3.2, 6.4, 6.4, fill="#a21caf", outline="#ffffff", width=0.8)
    for n in range(5, 86, 5):
        v2 = (5 * n + 6) // 7 + (1 if n % 7 == 4 else 0)
        col = "#1d4ed8" if n <= 55 else "#dc2626"
        draw_circle(draw, gx(n), gy(v2), 4.5, fill=col, outline="#ffffff", width=1.1)

    # Legend Panel A
    draw_rect(draw, ax0 + 10, ay0 + 8, 396, 62, fill="#ffffff", outline="#cbd5e1", width=1.0, radius=4)
    draw_line(draw, ax0 + 18, ay0 + 20, ax0 + 44, ay0 + 20, "#2563eb", width=2.4)
    draw_circle(draw, ax0 + 31, ay0 + 20, 4.0, fill="#1d4ed8", outline="#ffffff", width=0.8)
    draw_text(draw, ax0 + 50, ay0 + 20, "GP(n,2): A^26 = A^19 + 5J (blue = AOR 2020 11/11 match)", f_small, "#1d4ed8", anchor="lm")
    draw_circle(draw, ax0 + 31, ay0 + 38, 4.0, fill="#dc2626", outline="#ffffff", width=0.8)
    draw_text(draw, ax0 + 50, ay0 + 38, "Red dots: GP(60..85,2) = 44, 47, 50, 54, 58, 61", f_small, "#b91c1c", anchor="lm")
    draw_dashed_line(draw, ax0 + 18, ay0 + 56, ax0 + 44, ay0 + 56, "#a21caf", width=2.3, dash=5, gap=3)
    draw_rect(draw, ax0 + 28, ay0 + 53, 6, 6, fill="#a21caf")
    draw_text(draw, ax0 + 50, ay0 + 56, "GP(n,3): A^57 = A^50 + 5J (all n >= 7, exc. n = 9, 12)", f_small, "#86198f", anchor="lm")

    # ==========================================================================
    # Panel B (Top Right): Width-4 Secure Domination
    # ==========================================================================
    bx0, by0, bw, bh = 768, 102, 627, 330
    draw_text(draw, bx0, by0 - 22, "B. Width-4 Secure Domination: Grid, Cylinder, and Torus (n = 4 to 24)", f_panel, "#1f2937")
    draw_rect(draw, bx0, by0, bw, bh, fill="#f9fafb", outline="#cbd5e1", width=1.2)

    def wx(n):
        return bx0 + 30 + (n - 4) * (bw - 54) / 20.0

    def wy(v):
        return by0 + bh - 24 - (v - 4) * (bh - 42) / 34.0

    for v in range(6, 38, 6):
        yy = wy(v)
        draw_line(draw, bx0 + 1, yy, bx0 + bw - 1, yy, "#e2e8f0", width=1.0)
        draw_text(draw, bx0 - 8, yy, str(v), f_axis, "#374151", anchor="rm")
    for n in range(4, 25, 2):
        xx = wx(n)
        draw_line(draw, xx, by0 + 1, xx, by0 + bh - 1, "#edf2f7", width=1.0)
        draw_text(draw, xx, by0 + bh + 13, str(n), f_axis, "#374151", anchor="mm")
    draw_text(draw, bx0 + bw / 2, by0 + bh + 32, "Length n (asymptotic slope 4/3 for all three width-4 families)", f_axis, "#374151", anchor="mm")

    p4_pts, cyl4_pts, tor4_pts = [], [], []
    for n in range(4, 25):
        vg = (4 * n) // 3 + (1 if n in (3, 6, 9, 12) else 2)
        vc = 2 * ((2 * n + 2) // 3)
        vt = vc - (1 if n % 6 == 5 else 0)
        p4_pts.append((wx(n), wy(vg)))
        cyl4_pts.append((wx(n), wy(vc)))
        tor4_pts.append((wx(n), wy(vt)))

    draw_polyline(draw, p4_pts, "#2563eb", width=2.2)
    draw_polyline(draw, cyl4_pts, "#059669", width=2.2)
    draw_polyline(draw, tor4_pts, "#dc2626", width=2.0, dashed=True, dash=5, gap=3)

    for n in range(4, 25):
        vg = (4 * n) // 3 + (1 if n in (3, 6, 9, 12) else 2)
        vc = 2 * ((2 * n + 2) // 3)
        vt = vc - (1 if n % 6 == 5 else 0)
        draw_rect(draw, wx(n) - 3.0, wy(vg) - 3.0, 6.0, 6.0, fill="#2563eb")
        draw_circle(draw, wx(n), wy(vc), 4.8, fill="#ffffff", outline="#059669", width=1.8)
        draw_circle(draw, wx(n), wy(vt), 2.7, fill="#dc2626")

    draw_pill_label(draw, wx(7.3), wy(5.3), "C_4[]C_4 = Q_4 = 6", f_annot, "#b91c1c", bg="#fef2f2", border="#fca5a5")
    draw_pill_label(draw, wx(18.5), wy(20.2), "n=17: torus 23 (-1)", f_small, "#b91c1c", bg="#fef2f2", border="#fca5a5")

    # Legend Panel B
    draw_rect(draw, bx0 + 10, by0 + 8, 392, 62, fill="#ffffff", outline="#cbd5e1", width=1.0, radius=4)
    draw_line(draw, bx0 + 18, by0 + 20, bx0 + 44, by0 + 20, "#2563eb", width=2.2)
    draw_rect(draw, bx0 + 28, by0 + 17, 6, 6, fill="#2563eb")
    draw_text(draw, bx0 + 50, by0 + 20, "Grid P_4 [] P_n: v^23 = v^20 + 4 (dips at n = 3, 6, 9, 12)", f_small, "#1d4ed8", anchor="lm")
    draw_line(draw, bx0 + 18, by0 + 38, bx0 + 44, by0 + 38, "#059669", width=2.2)
    draw_circle(draw, bx0 + 31, by0 + 38, 4.3, fill="#ffffff", outline="#059669", width=1.8)
    draw_text(draw, bx0 + 50, by0 + 38, "Cylinder P_4 [] C_n: A^33 = A^30 + 4J (2*ceil(2n/3))", f_small, "#065f46", anchor="lm")
    draw_dashed_line(draw, bx0 + 18, by0 + 56, bx0 + 44, by0 + 56, "#dc2626", width=2.0, dash=5, gap=3)
    draw_circle(draw, bx0 + 31, by0 + 56, 2.8, fill="#dc2626")
    draw_text(draw, bx0 + 50, by0 + 56, "Torus C_4 [] C_n: A^20 = A^14 + 8J (-1 at n = 5 mod 6)", f_small, "#b91c1c", anchor="lm")

    # ==========================================================================
    # Panel C (Bottom Full Width): Exact Column Slopes vs Rao-Talon & GFY
    # ==========================================================================
    cx0, cy0, cw2, ch2 = 72, 515, 1323, 345
    draw_text(draw, cx0, cy0 - 22, "C. Exact Column Slopes for gamma_I(P_m [] P_n) and gamma_r2(P_m [] P_n) (m = 4 to 8) vs Rao-Talon (2019) and GFY (2021)", f_panel, "#1f2937")
    draw_rect(draw, cx0, cy0, cw2, ch2, fill="#f9fafb", outline="#cbd5e1", width=1.2)

    widths = [4, 5, 6, 7, 8]
    exact_slopes = [5 / 3, 2.0, 12 / 5, 11 / 4, 25 / 8]
    slope_labels = ["5/3 = 1.667 (p=6)", "2 = 2.000 (p=1)", "12/5 = 2.400 (p=5)", "11/4 = 2.750 (p=4)", "25/8 = 3.125 (p=8)"]
    rt_ub = [7 / 4, 15 / 7, 28 / 11, 53 / 18, 10 / 3]
    rt_labels = ["RT 7/4=1.750", "RT 15/7=2.143", "RT 28/11=2.545", "RT 53/18=2.944", "RT 10/3=3.333"]
    gfy_lb = [m / 3.0 + 1 / 9.0 for m in widths]
    gfy_ub = [m / 3.0 + 2 / 3.0 for m in widths]

    def sx(m):
        return cx0 + 125 + (m - 4) * (cw2 - 250) / 4.0

    def sy(y):
        return cy0 + ch2 - 28 - (y - 1.15) * (ch2 - 48) / 2.55

    # Shaded feasible band between GFY LB and Rao-Talon gamma_2 UB
    poly = [(sx(m) * S, sy(rt_ub[i]) * S) for i, m in enumerate(widths)] + \
           [(sx(m) * S, sy(gfy_lb[i]) * S) for i, m in reversed(list(enumerate(widths)))]
    draw.polygon(poly, fill="#e0e7ff")

    for yv in [1.5, 2.0, 2.5, 3.0, 3.5]:
        yy = sy(yv)
        draw_line(draw, cx0 + 1, yy, cx0 + cw2 - 1, yy, "#e2e8f0", width=1.0)
        draw_text(draw, cx0 - 8, yy, f"{yv:.1f}", f_axis, "#374151", anchor="rm")

    # Connecting curves (ALL rendered in true color!)
    draw_polyline(draw, [(sx(m), sy(gfy_ub[i])) for i, m in enumerate(widths)], "#94a3b8", width=1.8, dashed=True, dash=3, gap=3)
    draw_polyline(draw, [(sx(m), sy(rt_ub[i])) for i, m in enumerate(widths)], "#dc2626", width=2.2, dashed=True, dash=7, gap=4)
    draw_polyline(draw, [(sx(m), sy(gfy_lb[i])) for i, m in enumerate(widths)], "#d97706", width=2.0, dashed=True, dash=6, gap=4)
    draw_polyline(draw, [(sx(m), sy(exact_slopes[i])) for i, m in enumerate(widths)], "#059669", width=3.2)

    for i, m in enumerate(widths):
        xx = sx(m)
        draw_text(draw, xx, cy0 + ch2 + 14, f"m = {m} (P_{m} [] P_n)", f_axis, "#374151", anchor="mm")
        draw_circle(draw, xx, sy(rt_ub[i]), 4.4, fill="#dc2626", outline="#ffffff", width=0.9)
        draw_circle(draw, xx, sy(gfy_lb[i]), 4.0, fill="#d97706", outline="#ffffff", width=0.9)
        draw_circle(draw, xx, sy(exact_slopes[i]), 6.2, fill="#059669", outline="#ffffff", width=1.6)

        # Carefully spaced pill/text labels so ZERO labels overlap lines or each other
        draw_pill_label(draw, xx - (34 if i == 4 else 10), sy(rt_ub[i]) - 15,
                        rt_labels[i], f_small, "#b91c1c", bg="#ffffff", border="#fecaca", pad_x=3, pad_y=1)
        draw_pill_label(draw, xx + (56 if i < 4 else -64), sy(exact_slopes[i]) + (12 if i < 4 else 14),
                        slope_labels[i], f_annot, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)
        draw_text(draw, xx, sy(gfy_lb[i]) + 15, f"GFY LB {gfy_lb[i]:.3f}", f_small, "#b45309", anchor="mm")

    # Legend Panel C (top left, zero collision)
    draw_rect(draw, cx0 + 14, cy0 + 10, 560, 74, fill="#ffffff", outline="#cbd5e1", width=1.0, radius=4)
    draw_line(draw, cx0 + 24, cy0 + 24, cx0 + 54, cy0 + 24, "#059669", width=3.2)
    draw_circle(draw, cx0 + 39, cy0 + 24, 4.8, fill="#059669", outline="#ffffff", width=1.0)
    draw_text(draw, cx0 + 62, cy0 + 24, "Exact slope for BOTH gamma_I and gamma_r2 (m = 4..8)", f_annot, "#065f46", anchor="lm")
    draw_dashed_line(draw, cx0 + 24, cy0 + 46, cx0 + 54, cy0 + 46, "#dc2626", width=2.2, dash=7, gap=4)
    draw_circle(draw, cx0 + 39, cy0 + 46, 3.8, fill="#dc2626")
    draw_text(draw, cx0 + 62, cy0 + 46, "Rao & Talon (2019, arXiv:1810.12896) exact gamma_2 UB (gamma_I <= gamma_2)", f_small, "#b91c1c", anchor="lm")
    draw_dashed_line(draw, cx0 + 24, cy0 + 68, cx0 + 54, cy0 + 68, "#d97706", width=2.0, dash=6, gap=4)
    draw_text(draw, cx0 + 62, cy0 + 68, "Gao, Feng, & Yang (2021) LB m/3 + 1/9 (dotted gray: looser GFY UB m/3 + 2/3)", f_small, "#92400e", anchor="lm")

    draw_text(draw, cx0, H - 22, "All 173 witnesses, 55 exact BnB lower bounds, and all tropical matrix identities verified independently by verification/verify_all.py.", f_sub, "#4b5563")

    save_compact_png(img, os.path.join(FIG_DIR, "secure_domination_and_grid_slopes.png"), W, H)


if __name__ == "__main__":
    build_figure_1()
    build_figure_2()
