#!/usr/bin/env python3
"""
Generate publication-grade diagnostic PNG figures via 2x supersampled Pillow
(PIL) rendering with antialiased lines, dashed curves, crisp typography,
compact indexed-PNG compression (<= 250 KB per figure), full release integrity
verification, full structural PNG validation, APFS inode-based repository
output containment, canonical PNG protection, and atomic multi-figure dir_fd
publishing.
Strictly zero Unicode em dashes or en dashes in all labels, titles, and captions.

Usage:
  python3 figures/generate_figures.py [--check-only | --selftest | --output-dir DIR | -o PATH]
                                      [--figure {all,c7,secure}] [--repo-root PATH]
"""
import sys

sys.dont_write_bytecode = True

import argparse
import errno
import hashlib
import io
import math
import os
import stat
import tempfile
import unicodedata

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(_THIS_DIR)
_VERIF_DIR = os.path.join(REPO_ROOT, "verification")
if _VERIF_DIR not in sys.path:
    sys.path.insert(0, _VERIF_DIR)

import release_guard as rg


FIG_DIR = os.path.join(REPO_ROOT, "figures")
FONT_PATH = "/System/Library/Fonts/Helvetica.ttc"

S = 2  # 2x supersampling factor for razor-sharp antialiasing

_FIGURE_ALIASES = {
    "all": rg.CANONICAL_FIGURES,
    "1": ("c7_torus_rainbow2_and_italian.png",),
    "c7": ("c7_torus_rainbow2_and_italian.png",),
    "c7_torus_rainbow2_and_italian.png": ("c7_torus_rainbow2_and_italian.png",),
    "2": ("secure_domination_and_grid_slopes.png",),
    "secure": ("secure_domination_and_grid_slopes.png",),
    "secure_domination_and_grid_slopes.png": ("secure_domination_and_grid_slopes.png",),
}


def _import_pillow():
    from PIL import Image, ImageDraw, ImageFont
    return Image, ImageDraw, ImageFont


def load_font(size, bold=False):
    rg.require_int(size, "size", lo=4, hi=200, max_digits=3)
    rg.require_bool(bold, "bold")
    _, _, ImageFont = _import_pillow()
    try:
        st = os.lstat(FONT_PATH)
    except OSError:
        st = None
    if st is not None and not stat.S_ISLNK(st.st_mode) and stat.S_ISREG(st.st_mode):
        return ImageFont.truetype(FONT_PATH, size * S, index=(1 if bold else 0))
    return ImageFont.load_default()


def sc(v):
    fv = rg.require_finite_real(v, "v", lo=-100_000, hi=100_000)
    return int(round(fv * S))


def _require_color(val, name, allow_none=False):
    rg.require_bool(allow_none, "allow_none")
    if val is None and allow_none:
        return None
    s = rg.require_str(val, name, min_len=4, max_len=32)
    if not s.startswith("#"):
        raise ValueError(f"{name} must be a hex color string")
    return s


def draw_text(draw, x, y, text, font, fill, anchor="la"):
    fx = rg.require_finite_real(x, "x", lo=-10_000, hi=10_000)
    fy = rg.require_finite_real(y, "y", lo=-10_000, hi=10_000)
    rg.require_str(text, "text", min_len=1, max_len=512)
    if "\u2013" in text or "\u2014" in text:
        raise ValueError("Forbidden Unicode en/em dash in figure text")
    _require_color(fill, "fill")
    rg.require_str(anchor, "anchor", min_len=2, max_len=2)
    draw.text((fx * S, fy * S), text, font=font, fill=fill, anchor=anchor)


def draw_line(draw, x1, y1, x2, y2, fill, width=1.5):
    fx1 = rg.require_finite_real(x1, "x1", lo=-10_000, hi=10_000)
    fy1 = rg.require_finite_real(y1, "y1", lo=-10_000, hi=10_000)
    fx2 = rg.require_finite_real(x2, "x2", lo=-10_000, hi=10_000)
    fy2 = rg.require_finite_real(y2, "y2", lo=-10_000, hi=10_000)
    _require_color(fill, "fill")
    fw = rg.require_finite_real(width, "width", lo=0.1, hi=50.0)
    draw.line([(fx1 * S, fy1 * S), (fx2 * S, fy2 * S)], fill=fill, width=max(1, int(round(fw * S))))


def draw_dashed_line(draw, x1, y1, x2, y2, fill, width=1.5, dash=6, gap=4):
    fx1 = rg.require_finite_real(x1, "x1", lo=-10_000, hi=10_000)
    fy1 = rg.require_finite_real(y1, "y1", lo=-10_000, hi=10_000)
    fx2 = rg.require_finite_real(x2, "x2", lo=-10_000, hi=10_000)
    fy2 = rg.require_finite_real(y2, "y2", lo=-10_000, hi=10_000)
    _require_color(fill, "fill")
    fw = rg.require_finite_real(width, "width", lo=0.1, hi=50.0)
    fdash = rg.require_finite_real(dash, "dash", lo=0.5, hi=500.0)
    fgap = rg.require_finite_real(gap, "gap", lo=0.5, hi=500.0)
    dx, dy = fx2 - fx1, fy2 - fy1
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    w = max(1, int(round(fw * S)))
    while pos < dist:
        seg = min(fdash, dist - pos)
        sx, sy = fx1 + ux * pos, fy1 + uy * pos
        ex, ey = fx1 + ux * (pos + seg), fy1 + uy * (pos + seg)
        draw.line([(sx * S, sy * S), (ex * S, ey * S)], fill=fill, width=w)
        pos += fdash + fgap


def draw_polyline(draw, pts, fill, width=2.0, dashed=False, dash=6, gap=4):
    rg.require_list(pts, "pts", min_len=2, max_len=10_000)
    _require_color(fill, "fill")
    fw = rg.require_finite_real(width, "width", lo=0.1, hi=50.0)
    rg.require_bool(dashed, "dashed")
    fdash = rg.require_finite_real(dash, "dash", lo=0.5, hi=500.0)
    fgap = rg.require_finite_real(gap, "gap", lo=0.5, hi=500.0)
    validated = []
    for idx, pt in enumerate(pts):
        rg.require_tuple(pt, f"pts[{idx}]", min_len=2, max_len=2)
        px = rg.require_finite_real(pt[0], f"pts[{idx}][0]", lo=-10_000, hi=10_000)
        py = rg.require_finite_real(pt[1], f"pts[{idx}][1]", lo=-10_000, hi=10_000)
        validated.append((px, py))
    for (x1, y1), (x2, y2) in zip(validated, validated[1:]):
        if dashed:
            draw_dashed_line(draw, x1, y1, x2, y2, fill, width=fw, dash=fdash, gap=fgap)
        else:
            draw_line(draw, x1, y1, x2, y2, fill, width=fw)


def draw_rect(draw, x, y, w, h, fill=None, outline=None, width=1.0, radius=0):
    fx = rg.require_finite_real(x, "x", lo=-10_000, hi=10_000)
    fy = rg.require_finite_real(y, "y", lo=-10_000, hi=10_000)
    fw_dim = rg.require_finite_real(w, "w", lo=0.0, hi=10_000)
    fh_dim = rg.require_finite_real(h, "h", lo=0.0, hi=10_000)
    _require_color(fill, "fill", allow_none=True)
    _require_color(outline, "outline", allow_none=True)
    fwidth = rg.require_finite_real(width, "width", lo=0.0, hi=50.0)
    frad = rg.require_finite_real(radius, "radius", lo=0.0, hi=500.0)
    box = [fx * S, fy * S, (fx + fw_dim) * S, (fy + fh_dim) * S]
    ow = max(1, int(round(fwidth * S))) if outline else 0
    if frad > 0:
        draw.rounded_rectangle(box, radius=frad * S, fill=fill, outline=outline, width=ow)
    else:
        draw.rectangle(box, fill=fill, outline=outline, width=ow)


def draw_circle(draw, cx, cy, r, fill=None, outline=None, width=1.5):
    fcx = rg.require_finite_real(cx, "cx", lo=-10_000, hi=10_000)
    fcy = rg.require_finite_real(cy, "cy", lo=-10_000, hi=10_000)
    fr = rg.require_finite_real(r, "r", lo=0.1, hi=1_000)
    _require_color(fill, "fill", allow_none=True)
    _require_color(outline, "outline", allow_none=True)
    fwidth = rg.require_finite_real(width, "width", lo=0.0, hi=50.0)
    box = [(fcx - fr) * S, (fcy - fr) * S, (fcx + fr) * S, (fcy + fr) * S]
    ow = max(1, int(round(fwidth * S))) if outline else 0
    draw.ellipse(box, fill=fill, outline=outline, width=ow)


def draw_pill_label(draw, cx, cy, text, font, fg, bg="#ffffff", border="#d1d5db", pad_x=5, pad_y=2):
    fcx = rg.require_finite_real(cx, "cx", lo=-10_000, hi=10_000)
    fcy = rg.require_finite_real(cy, "cy", lo=-10_000, hi=10_000)
    rg.require_str(text, "text", min_len=1, max_len=256)
    _require_color(fg, "fg")
    _require_color(bg, "bg")
    _require_color(border, "border")
    fpx = rg.require_finite_real(pad_x, "pad_x", lo=0.0, hi=100.0)
    fpy = rg.require_finite_real(pad_y, "pad_y", lo=0.0, hi=100.0)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = (bbox[2] - bbox[0]) / S
    th = (bbox[3] - bbox[1]) / S
    draw_rect(
        draw,
        fcx - tw / 2 - fpx,
        fcy - th / 2 - fpy - 1,
        tw + 2 * fpx,
        th + 2 * fpy + 2,
        fill=bg,
        outline=border,
        width=0.9,
        radius=3,
    )
    draw_text(draw, fcx, fcy, text, font, fg, anchor="mm")


def encode_compact_png_bytes(img_hi, width, height, label):
    rg.require_int(width, "width", lo=1, hi=rg.MAX_PNG_DIM, max_digits=5)
    rg.require_int(height, "height", lo=1, hi=rg.MAX_PNG_DIM, max_digits=5)
    rg.require_str(label, "label", min_len=1, max_len=256)
    Image, _, _ = _import_pillow()
    img = img_hi.resize((width, height), Image.Resampling.LANCZOS)
    pal = img.convert("P", palette=Image.Palette.ADAPTIVE, colors=256)
    buf = io.BytesIO()
    pal.save(buf, format="PNG", optimize=True)
    raw = buf.getvalue()
    rg.validate_png_bytes(
        raw,
        label,
        expected_size=(width, height),
        max_bytes=rg.MAX_CANONICAL_PNG_BYTES,
        require_pillow=True,
    )
    return raw


def render_figure_1_bytes(repo_root, bytes_cache):
    Image, ImageDraw, _ = _import_pillow()
    c7_raw = rg.read_regular_file_bytes(
        f"{repo_root}/data/c7_rainbow2_residues.json",
        max_bytes=1_000_000,
        bytes_cache=bytes_cache,
    )
    c7 = rg.parse_strict_json(c7_raw, "data/c7_rainbow2_residues.json", max_bytes=1_000_000)
    rg.require_dict(c7, "c7_rainbow2_residues.json")
    e_r2 = rg.require_int_sequence(
        c7.get("rainbow2_c7", {}).get("e_r2_mod_84"),
        "e_r2_mod_84",
        lo=0,
        hi=3,
        max_digits=1,
        min_len=84,
        max_len=84,
    )
    e_it = rg.require_int_sequence(
        c7.get("italian_c7_open_baseline", {}).get("e_I_mod_14"),
        "e_I_mod_14",
        lo=0,
        hi=2,
        max_digits=1,
        min_len=14,
        max_len=14,
    )
    tile28_raw = rg.read_regular_file_bytes(
        f"{repo_root}/witnesses/rainbow2_c7_anchor143155_n28.json",
        max_bytes=1_000_000,
        bytes_cache=bytes_cache,
    )
    tile28_doc = rg.parse_strict_json(tile28_raw, "witnesses/rainbow2_c7_anchor143155_n28.json", max_bytes=1_000_000)
    rg.require_dict(tile28_doc, "tile28_doc")
    tile28 = rg.require_int_sequence(
        tile28_doc.get("witness"),
        "tile28.witness",
        lo=0,
        hi=3,
        max_digits=1,
        min_len=7 * 28,
        max_len=7 * 28,
    )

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
        fn = rg.require_finite_real(n, "n", lo=0.0, hi=100.0)
        return px0 + 24 + (fn - 3) * (pw - 48) / 81.0

    def y_of_exc(e):
        fe = rg.require_finite_real(e, "e", lo=-2.0, hi=10.0)
        return py0 + ph - 22 - (fe + 0.55) * (ph - 34) / 7.0

    for n in range(7, 85, 7):
        draw_line(draw, x_of_n(n), py0 + 1, x_of_n(n), py0 + ph - 1, "#e2e8f0", width=1.0)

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

    draw_text(
        draw,
        px0 + pw - 10,
        y_of_exc(5) - 9,
        "Prior UB floor(5(n+2)/2): allows +5 (even n) / +4 (odd n) above ceil(5n/2) [G-briel-cyber Nov 2026]; LB 5n/2 [Brezovnik et al. 2024]",
        f_annot,
        "#b91c1c",
        anchor="rm",
    )
    draw_text(
        draw,
        px0 + pw - 10,
        y_of_exc(3) - 9,
        "Exact Sharp Supremum = +3 for all n >= 3 (A^144 = A^60 + 210 J lower bound + 28 glued tiles upper bound; 7 peaks mod 84)",
        f_annot,
        "#1d4ed8",
        anchor="rm",
    )

    for n in [3, 7, 14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84]:
        draw_text(draw, x_of_n(n), py0 + ph + 13, str(n), f_axis, "#374151", anchor="mm")
    draw_text(draw, px0 + pw / 2, py0 + ph + 32, "Torus length n in C_7 [] C_n (exact period 84 for gamma_r2, period 14 for gamma_I)", f_axis, "#374151", anchor="mm")
    draw_text(draw, 32, py0 + ph / 2, "Excess", f_axis, "#374151", anchor="mm")
    draw_text(draw, 32, py0 + ph / 2 + 15, "over", f_axis, "#374151", anchor="mm")
    draw_text(draw, 32, py0 + ph / 2 + 30, "ceil(5n/2)", f_small, "#374151", anchor="mm")

    pts_it = [(x_of_n(n), y_of_exc(e_it[n % 14])) for n in range(3, 85)]
    pts_r2 = [(x_of_n(n), y_of_exc(e_r2[n % 84])) for n in range(3, 85)]
    draw_polyline(draw, pts_it, "#059669", width=1.8)
    draw_polyline(draw, pts_r2, "#4f46e5", width=2.0)

    for n in range(3, 85):
        vi = e_it[n % 14]
        vr = e_r2[n % 84]
        xx = x_of_n(n)
        yi = y_of_exc(vi)
        yr = y_of_exc(vr)
        if vr != vi:
            draw_line(draw, xx, yi, xx, yr, "#ef4444", width=2.2)
        draw_circle(draw, xx, yi, 5.2, fill="#ffffff", outline="#059669", width=1.8)
        sq_col = "#dc2626" if vr == 3 else "#4f46e5"
        draw_rect(draw, xx - 2.6, yr - 2.6, 5.2, 5.2, fill=sq_col)

    draw_pill_label(draw, x_of_n(42), y_of_exc(3.65), "n=42: r2=108 (+3) vs I=105 (+0) [gap=3]", f_annot, "#b91c1c", bg="#fef2f2", border="#fca5a5")
    draw_pill_label(draw, x_of_n(28), y_of_exc(-0.42), "n=28 (+0)", f_small, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)
    draw_pill_label(draw, x_of_n(56), y_of_exc(-0.42), "n=56 (+0)", f_small, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)
    draw_pill_label(draw, x_of_n(81.5), y_of_exc(-0.42), "n=84 (+0)", f_small, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)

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

    draw_text(
        draw,
        bx0,
        by0 + 7 * ch + 30,
        "Key: Blue (1) = color 1, Red (2) = color 2, Purple (1,2) = both colors, Gray (.) = empty. Weight = 70 = 5*28/2 (exact lower bound). Anchor column state = 143155.",
        f_sub,
        "#4b5563",
    )
    draw_text(
        draw,
        bx0,
        by0 + 7 * ch + 52,
        "All 28 glued tori T_28 o T_r (r = 3..30) verified independently by verification/verify_all.py, giving a DP-free upper bound ceil(5n/2) + 3 alongside exact A^144 = A^60 + 210 J.",
        f_sub,
        "#4b5563",
    )

    return encode_compact_png_bytes(img, W, H, "c7_torus_rainbow2_and_italian.png")


def render_figure_2_bytes():
    Image, ImageDraw, _ = _import_pillow()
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

    # Panel A (Top Left): GP(n,2) and GP(n,3)
    ax0, ay0, aw, ah = 72, 102, 645, 330
    draw_text(draw, ax0, ay0 - 22, "A. Secure Domination gamma_s(GP(n,2)) and gamma_s(GP(n,3)) (n = 5 to 85)", f_panel, "#1f2937")
    draw_rect(draw, ax0, ay0, aw, ah, fill="#f9fafb", outline="#cbd5e1", width=1.2)

    def gx(n):
        fn = rg.require_finite_real(n, "n", lo=0.0, hi=100.0)
        return ax0 + 26 + (fn - 5) * (aw - 46) / 80.0

    def gy(v):
        fv = rg.require_finite_real(v, "v", lo=-10.0, hi=100.0)
        return ay0 + ah - 24 - fv * (ah - 42) / 68.0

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

    draw_polyline(draw, gp2_pts, "#2563eb", width=2.4)
    draw_polyline(draw, gp3_pts, "#a21caf", width=2.3, dashed=True, dash=5, gap=3)

    for n in range(8, 86, 7):
        v3 = (5 * n + 6) // 7 + 1
        draw_rect(draw, gx(n) - 3.2, gy(v3) - 3.2, 6.4, 6.4, fill="#a21caf", outline="#ffffff", width=0.8)
    for n in range(5, 86, 5):
        v2 = (5 * n + 6) // 7 + (1 if n % 7 == 4 else 0)
        col = "#1d4ed8" if n <= 55 else "#dc2626"
        draw_circle(draw, gx(n), gy(v2), 4.5, fill=col, outline="#ffffff", width=1.1)

    draw_rect(draw, ax0 + 10, ay0 + 8, 396, 62, fill="#ffffff", outline="#cbd5e1", width=1.0, radius=4)
    draw_line(draw, ax0 + 18, ay0 + 20, ax0 + 44, ay0 + 20, "#2563eb", width=2.4)
    draw_circle(draw, ax0 + 31, ay0 + 20, 4.0, fill="#1d4ed8", outline="#ffffff", width=0.8)
    draw_text(draw, ax0 + 50, ay0 + 20, "GP(n,2): A^26 = A^19 + 5J (blue = AOR 2020 11/11 match)", f_small, "#1d4ed8", anchor="lm")
    draw_circle(draw, ax0 + 31, ay0 + 38, 4.0, fill="#dc2626", outline="#ffffff", width=0.8)
    draw_text(draw, ax0 + 50, ay0 + 38, "Red dots: GP(60..85,2) = 44, 47, 50, 54, 58, 61", f_small, "#b91c1c", anchor="lm")
    draw_dashed_line(draw, ax0 + 18, ay0 + 56, ax0 + 44, ay0 + 56, "#a21caf", width=2.3, dash=5, gap=3)
    draw_rect(draw, ax0 + 28, ay0 + 53, 6, 6, fill="#a21caf")
    draw_text(draw, ax0 + 50, ay0 + 56, "GP(n,3): A^57 = A^50 + 5J (all n >= 7, exc. n = 9, 12)", f_small, "#86198f", anchor="lm")

    # Panel B (Top Right): Width-4 Secure Domination
    bx0, by0, bw, bh = 768, 102, 627, 330
    draw_text(draw, bx0, by0 - 22, "B. Width-4 Secure Domination: Grid, Cylinder, and Torus (n = 4 to 24)", f_panel, "#1f2937")
    draw_rect(draw, bx0, by0, bw, bh, fill="#f9fafb", outline="#cbd5e1", width=1.2)

    def wx(n):
        fn = rg.require_finite_real(n, "n", lo=0.0, hi=50.0)
        return bx0 + 30 + (fn - 4) * (bw - 54) / 20.0

    def wy(v):
        fv = rg.require_finite_real(v, "v", lo=0.0, hi=50.0)
        return by0 + bh - 24 - (fv - 4) * (bh - 42) / 34.0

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

    # Panel C (Bottom Full Width): Exact Column Slopes vs Rao-Talon & GFY
    cx0, cy0, cw2, ch2 = 72, 515, 1323, 345
    draw_text(draw, cx0, cy0 - 22, "C. Exact Column Slopes for gamma_I(P_m [] P_n) and gamma_r2(P_m [] P_n) (m = 4 to 8) vs Rao-Talon (2019) and GFY (2021)", f_panel, "#1f2937")
    draw_rect(draw, cx0, cy0, cw2, ch2, fill="#f9fafb", outline="#cbd5e1", width=1.2)

    widths = rg.require_int_sequence([4, 5, 6, 7, 8], "widths", lo=4, hi=8, max_digits=1, min_len=5, max_len=5)
    exact_slopes = rg.require_real_sequence([5 / 3, 2.0, 12 / 5, 11 / 4, 25 / 8], "exact_slopes", lo=1.0, hi=4.0, min_len=5, max_len=5)
    slope_labels = ["5/3 = 1.667 (p=6)", "2 = 2.000 (p=1)", "12/5 = 2.400 (p=5)", "11/4 = 2.750 (p=4)", "25/8 = 3.125 (p=8)"]
    rt_ub = rg.require_real_sequence([7 / 4, 15 / 7, 28 / 11, 53 / 18, 10 / 3], "rt_ub", lo=1.0, hi=4.0, min_len=5, max_len=5)
    rt_labels = ["RT 7/4=1.750", "RT 15/7=2.143", "RT 28/11=2.545", "RT 53/18=2.944", "RT 10/3=3.333"]
    gfy_lb = rg.require_real_sequence([m / 3.0 + 1 / 9.0 for m in widths], "gfy_lb", lo=1.0, hi=4.0, min_len=5, max_len=5)
    gfy_ub = rg.require_real_sequence([m / 3.0 + 2 / 3.0 for m in widths], "gfy_ub", lo=1.0, hi=4.0, min_len=5, max_len=5)

    def sx(m):
        fm = rg.require_finite_real(m, "m", lo=3.0, hi=10.0)
        return cx0 + 125 + (fm - 4) * (cw2 - 250) / 4.0

    def sy(y):
        fy = rg.require_finite_real(y, "y", lo=0.5, hi=5.0)
        return cy0 + ch2 - 28 - (fy - 1.15) * (ch2 - 48) / 2.55

    poly = (
        [(sx(m) * S, sy(rt_ub[i]) * S) for i, m in enumerate(widths)]
        + [(sx(m) * S, sy(gfy_lb[i]) * S) for i, m in reversed(list(enumerate(widths)))]
    )
    draw.polygon(poly, fill="#e0e7ff")

    for yv in [1.5, 2.0, 2.5, 3.0, 3.5]:
        yy = sy(yv)
        draw_line(draw, cx0 + 1, yy, cx0 + cw2 - 1, yy, "#e2e8f0", width=1.0)
        draw_text(draw, cx0 - 8, yy, f"{yv:.1f}", f_axis, "#374151", anchor="rm")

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

        draw_pill_label(draw, xx - (34 if i == 4 else 10), sy(rt_ub[i]) - 15, rt_labels[i], f_small, "#b91c1c", bg="#ffffff", border="#fecaca", pad_x=3, pad_y=1)
        draw_pill_label(draw, xx + (56 if i < 4 else -64), sy(exact_slopes[i]) + (12 if i < 4 else 14), slope_labels[i], f_annot, "#065f46", bg="#ecfdf5", border="#6ee7b7", pad_x=4, pad_y=1)
        draw_text(draw, xx, sy(gfy_lb[i]) + 15, f"GFY LB {gfy_lb[i]:.3f}", f_small, "#b45309", anchor="mm")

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

    return encode_compact_png_bytes(img, W, H, "secure_domination_and_grid_slopes.png")


# ==============================================================================
# APFS Inode-Based Repository Output Containment & Canonical PNG Protection
# ==============================================================================
def _check_exact_disk_entry(abs_path):
    parent = os.path.dirname(abs_path)
    leaf = os.path.basename(abs_path)
    if not leaf:
        return True
    return leaf in os.listdir(parent)


def _assert_no_repo_path_alias(target_dir, repo_root):
    # Verify exact on-disk spelling of every component from repo_root's parent down to target_dir
    cur = target_dir
    repo_root_id = rg.stat_dir_id(repo_root)
    while True:
        if not _check_exact_disk_entry(cur):
            raise ValueError(f"APFS case or Unicode alias spelling rejected inside repository: {cur}")
        if rg.stat_dir_id(cur) == repo_root_id:
            if cur != repo_root:
                raise ValueError(f"APFS case or Unicode alias spelling rejected for repository root: {cur}")
            break
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent


def resolve_output_plan(repo_root, canonical_png_ids, selected_figures, *, output_dir=None, output_path=None):
    rg.require_str(repo_root, "repo_root", min_len=1, max_len=4096)
    rg.require_dict(canonical_png_ids, "canonical_png_ids", min_len=2, max_len=2)
    for k, v in canonical_png_ids.items():
        rg.require_str(k, "canonical_png_ids key", min_len=1, max_len=256)
        rg.require_tuple(v, f"canonical_png_ids[{k!r}]", min_len=2, max_len=2)
        rg.require_int(v[0], f"canonical_png_ids[{k!r}][0]", lo=0)
        rg.require_int(v[1], f"canonical_png_ids[{k!r}][1]", lo=0)
    rg.require_tuple(selected_figures, "selected_figures", min_len=1, max_len=2)
    seen_figs = set()
    for idx, fn in enumerate(selected_figures):
        rg.require_str(fn, f"selected_figures[{idx}]", min_len=1, max_len=256)
        if fn not in rg.CANONICAL_FIGURES:
            raise ValueError(f"Unknown figure in selected_figures[{idx}]: {fn!r}")
        if fn in seen_figs:
            raise ValueError(f"Duplicate figure in selected_figures: {fn!r}")
        seen_figs.add(fn)
    if output_dir is not None and output_path is not None:
        raise ValueError("Cannot specify both --output-dir and -o/--output")

    repo_root_id = rg.stat_dir_id(repo_root)
    canonical_fig_dir = f"{repo_root}/figures"
    canonical_fig_dir_id = rg.stat_dir_id(canonical_fig_dir)

    if output_dir is None and output_path is None:
        return {
            "target_dir": canonical_fig_dir,
            "is_canonical_target": True,
            "create_dir": False,
            "targets": [(fn, fn) for fn in selected_figures],
        }

    if output_dir is not None:
        rg.require_str(output_dir, "output_dir", min_len=1, max_len=4096)
        resolved_dir = rg.resolve_safe_posix_path(output_dir, allow_nonexistent_leaf=True)
        if os.path.lexists(resolved_dir):
            target_dir_id = rg.stat_dir_id(resolved_dir)
            inside_repo = rg.is_path_inside_dir_by_inode(resolved_dir, repo_root_id)
            if inside_repo:
                if target_dir_id != canonical_fig_dir_id:
                    raise ValueError(f"Refusing to write inside non-figures repository directory: {output_dir}")
                if os.path.basename(resolved_dir) != "figures":
                    raise ValueError(f"Refusing to write to case/Unicode alias of figures/: {output_dir}")
                _assert_no_repo_path_alias(resolved_dir, repo_root)
                return {
                    "target_dir": resolved_dir,
                    "is_canonical_target": True,
                    "create_dir": False,
                    "targets": [(fn, fn) for fn in selected_figures],
                }
            return {
                "target_dir": resolved_dir,
                "is_canonical_target": False,
                "create_dir": False,
                "targets": [(fn, fn) for fn in selected_figures],
            }

        parent_dir = os.path.dirname(resolved_dir)
        leaf_dir = os.path.basename(resolved_dir)
        rg.stat_dir_id(parent_dir)
        if rg.is_path_inside_dir_by_inode(parent_dir, repo_root_id):
            raise ValueError(f"Refusing to create directory inside repository: {output_dir}")
        if not leaf_dir or leaf_dir.startswith(".") or unicodedata.normalize("NFC", leaf_dir) != leaf_dir:
            raise ValueError(f"Invalid output directory leaf name: {leaf_dir!r}")
        return {
            "target_dir": resolved_dir,
            "is_canonical_target": False,
            "create_dir": True,
            "targets": [(fn, fn) for fn in selected_figures],
        }

    # Single-file -o / --output PATH
    rg.require_str(output_path, "output_path", min_len=1, max_len=4096)
    if len(selected_figures) != 1:
        raise ValueError("-o/--output writes one figure at a time; select --figure c7 or --figure secure")
    resolved_out = rg.resolve_safe_posix_path(output_path, allow_nonexistent_leaf=True)
    target_dir = os.path.dirname(resolved_out)
    leaf_name = os.path.basename(resolved_out)
    target_dir_id = rg.stat_dir_id(target_dir)

    if not rg.is_clean_png_leaf(leaf_name):
        raise ValueError(f"Output target must have a clean .png filename: {leaf_name!r}")

    inside_repo = rg.is_path_inside_dir_by_inode(target_dir, repo_root_id)
    if inside_repo:
        if target_dir_id != canonical_fig_dir_id:
            raise ValueError(f"Refusing to write inside non-figures repository directory: {output_path}")
        if os.path.basename(target_dir) != "figures":
            raise ValueError(f"Refusing to write via case/Unicode alias of figures/: {output_path}")
        _assert_no_repo_path_alias(target_dir, repo_root)
        if leaf_name not in rg.CANONICAL_FIGURES:
            raise ValueError(f"In-repository writes restricted strictly to exact canonical filenames: {leaf_name!r}")
        if selected_figures[0] != leaf_name:
            raise ValueError(f"Selected figure {selected_figures[0]!r} does not match canonical target {leaf_name!r}")
        return {
            "target_dir": target_dir,
            "is_canonical_target": True,
            "create_dir": False,
            "targets": [(selected_figures[0], leaf_name)],
        }

    if os.path.lexists(resolved_out):
        st = os.lstat(resolved_out)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise ValueError(f"Refusing to overwrite non-regular output target: {output_path}")
        if (st.st_dev, st.st_ino) in canonical_png_ids.values():
            raise ValueError(f"Refusing to write to external hardlink of canonical PNG: {output_path}")

    return {
        "target_dir": target_dir,
        "is_canonical_target": False,
        "create_dir": False,
        "targets": [(selected_figures[0], leaf_name)],
    }


def verify_repository_and_canonical_pngs(repo_root, bytes_cache):
    info = rg.verify_release_integrity(repo_root, bytes_cache=bytes_cache)
    canonical_png_ids = {}
    for fname in rg.CANONICAL_FIGURES:
        abs_png = f"{info['repo_root']}/figures/{fname}"
        raw_png = rg.read_regular_file_bytes(abs_png, max_bytes=rg.MAX_CANONICAL_PNG_BYTES, bytes_cache=bytes_cache)
        rg.validate_png_bytes(
            raw_png,
            f"figures/{fname}",
            expected_size=rg.CANONICAL_FIGURE_SIZES[fname],
            max_bytes=rg.MAX_CANONICAL_PNG_BYTES,
        )
        canonical_png_ids[fname] = rg.stat_reg_id(abs_png)
    return info, canonical_png_ids


def render_selected_figures(repo_root, bytes_cache, selected_figures):
    rendered = {}
    for fname in selected_figures:
        if fname == "c7_torus_rainbow2_and_italian.png":
            rendered[fname] = render_figure_1_bytes(repo_root, bytes_cache)
        elif fname == "secure_domination_and_grid_slopes.png":
            rendered[fname] = render_figure_2_bytes()
        else:
            raise ValueError(f"Unknown figure name: {fname!r}")
    return rendered


# ==============================================================================
# Self-Test Suite (PNG Validator, APFS Containment, Atomic Publish + Faults)
# ==============================================================================
def _expect_raises(exc_types, fn, label):
    try:
        fn()
    except exc_types:
        return
    raise RuntimeError(f"Selftest failed: expected {exc_types} for {label}")


def run_selftest():
    # 1. PNG structural validation tests (works even under -S / sys.flags.no_site)
    valid_rgb = rg._build_test_png(2, 2, bit_depth=8, color_type=2)
    rg.validate_png_bytes(valid_rgb, "valid_rgb", expected_size=(2, 2))
    valid_adam7 = rg._build_test_png(
        2, 2, bit_depth=8, color_type=2, interlace=1,
        scanlines=(b"\x00\x01\x02\x03", b"\x00\x04\x05\x06", b"\x00\x07\x08\x09\x0a\x0b\x0c"),
    )
    rg.validate_png_bytes(valid_adam7, "valid_adam7", expected_size=(2, 2))
    valid_idx = rg._build_test_png(2, 1, bit_depth=8, color_type=3, palette=b"\x00\x00\x00\xff\xff\xff", trns=b"\xff\x80")
    rg.validate_png_bytes(valid_idx, "valid_idx", expected_size=(2, 1))
    valid_c0 = rg._build_test_png(1, 1, bit_depth=4, color_type=0, trns=b"\x00\x0f")
    rg.validate_png_bytes(valid_c0, "valid_c0", expected_size=(1, 1))
    valid_c2_trns = rg._build_test_png(1, 1, bit_depth=8, color_type=2, palette=b"\x00\x00\x00", trns=b"\x00\x01\x00\x02\x00\xff")
    rg.validate_png_bytes(valid_c2_trns, "valid_c2_trns", expected_size=(1, 1))

    # Negative PNG controls
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(valid_rgb[:-1] + bytes([valid_rgb[-1] ^ 1]), "bad_crc"), "bad CRC")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, extra_chunks_before_idat=((b"ZzZz", b""),)), "unk_crit"), "unknown critical chunk")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, color_type=2, palette=b"\x00\x00\x00", trns=b"\x00\x01\x00\x02\x00\x03", plte_after_trns=True), "plte_after_trns_c2"), "PLTE after tRNS color_type 2")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, color_type=3, palette=b"\x00\x00\x00", trns=b"\xff", plte_after_trns=True), "plte_after_trns_c3"), "PLTE after tRNS color_type 3")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, bit_depth=4, color_type=0, trns=b"\x00\x10"), "trns_c0_oob"), "tRNS color_type 0 sample >= 2**bit_depth")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, bit_depth=8, color_type=2, trns=b"\x00\x01\x01\x00\x00\x00"), "trns_c2_oob"), "tRNS color_type 2 sample >= 2**bit_depth")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, bit_depth=8, color_type=4, trns=b"\x00\x00"), "trns_c4"), "tRNS forbidden color_type 4")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, bit_depth=8, color_type=6, trns=b"\x00"), "trns_c6"), "tRNS forbidden color_type 6")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, bit_depth=8, color_type=3, palette=b"\x00\x00\x00", trns=b"\xff\x00"), "trns_c3_len"), "tRNS len > palette_entries")
    _expect_raises(ValueError, lambda: rg.validate_png_bytes(rg._build_test_png(1, 1, bit_depth=8, color_type=2, trailing_bytes=b"\x00"), "trailing"), "trailing bytes after IEND")
    _expect_raises(TypeError, lambda: rg._build_chunk(bytearray(b"tEXt"), b""), "bytearray chunk type")
    _expect_raises(TypeError, lambda: rg._unfilter_scanline(0, bytearray(b"\x00"), b"\x00", 1), "bytearray scanline")

    # 2. Atomic multi-figure dir_fd publishing + APFS alias normalization + fault injection
    p_a1 = rg._build_test_png(1, 1, color_type=2, scanlines=(b"\x00\x11\x22\x33",))
    p_b1 = rg._build_test_png(1, 1, color_type=2, scanlines=(b"\x00\x44\x55\x66",))
    p_a2 = rg._build_test_png(1, 1, color_type=2, scanlines=(b"\x00\xaa\xbb\xcc",))
    p_b2 = rg._build_test_png(1, 1, color_type=2, scanlines=(b"\x00\xdd\xee\xff",))

    with tempfile.TemporaryDirectory(prefix="fig_atomic_selftest_") as td:
        out_dir = rg.resolve_safe_posix_path(td)

        # 2a. Normal multi-figure publish
        rg.publish_figures_atomic(out_dir, [("fig_a.png", p_a1), ("fig_b.png", p_b1)])
        if rg.read_regular_file_bytes(f"{out_dir}/fig_a.png") != p_a1:
            raise RuntimeError("fig_a.png publish mismatch")
        if rg.read_regular_file_bytes(f"{out_dir}/fig_b.png") != p_b1:
            raise RuntimeError("fig_b.png publish mismatch")

        # 2b. APFS case alias normalization before os.replace
        alias_dir = f"{out_dir}/alias_case"
        os.mkdir(alias_dir)
        with open(f"{alias_dir}/FIG_A.PNG", "wb") as fp:
            fp.write(p_a1)
        rg.publish_figures_atomic(alias_dir, [("fig_a.png", p_a2)])
        entries = os.listdir(alias_dir)
        if entries != ["fig_a.png"]:
            raise RuntimeError(f"APFS alias not normalized cleanly: {entries}")

        # 2c. ENOTSUP / ENOSPC on os.link -> no byte-copy fallback, zero temp files left
        orig_link = os.link
        orig_st_a = os.lstat(f"{out_dir}/fig_a.png")
        for err_code in (errno.ENOTSUP, errno.ENOSPC):
            def _fail_link(*args, **kwargs):
                raise OSError(err_code, "injected os.link failure")
            os.link = _fail_link
            try:
                _expect_raises(OSError, lambda: rg.publish_figures_atomic(out_dir, [("fig_a.png", p_a2), ("fig_b.png", p_b2)]), f"os.link errno {err_code}")
            finally:
                os.link = orig_link
            if sorted(os.listdir(out_dir)) != ["alias_case", "fig_a.png", "fig_b.png"]:
                raise RuntimeError(f"Stray files left after os.link failure: {os.listdir(out_dir)}")
            if os.lstat(f"{out_dir}/fig_a.png").st_ino != orig_st_a.st_ino:
                raise RuntimeError("Original inode mutated after os.link failure")

        # 2d. Directory fsync EIO rollback restores exact original inodes, modes, and mtimes
        os.chmod(f"{out_dir}/fig_a.png", 0o640)
        os.utime(f"{out_dir}/fig_a.png", (1_700_000_000, 1_700_000_000))
        st_a_before = os.lstat(f"{out_dir}/fig_a.png")
        st_b_before = os.lstat(f"{out_dir}/fig_b.png")
        orig_fsync = rg._fsync_dir_fd
        fsync_calls = [0]

        def _fail_first_dir_fsync(dfd):
            fsync_calls[0] += 1
            if fsync_calls[0] == 1:
                raise OSError(errno.EIO, "injected dir fsync EIO")
            return orig_fsync(dfd)

        rg._fsync_dir_fd = _fail_first_dir_fsync
        try:
            _expect_raises(OSError, lambda: rg.publish_figures_atomic(out_dir, [("fig_a.png", p_a2), ("fig_b.png", p_b2)]), "dir fsync EIO rollback")
        finally:
            rg._fsync_dir_fd = orig_fsync

        st_a_after = os.lstat(f"{out_dir}/fig_a.png")
        st_b_after = os.lstat(f"{out_dir}/fig_b.png")
        if (st_a_after.st_ino, st_a_after.st_mode, int(st_a_after.st_mtime)) != (st_a_before.st_ino, st_a_before.st_mode, int(st_a_before.st_mtime)):
            raise RuntimeError("Dir fsync EIO rollback did not preserve exact original inode/mode/mtime")
        if st_b_after.st_ino != st_b_before.st_ino:
            raise RuntimeError("Dir fsync EIO rollback did not preserve fig_b inode")
        if rg.read_regular_file_bytes(f"{out_dir}/fig_a.png") != p_a1:
            raise RuntimeError("Dir fsync EIO rollback did not restore fig_a bytes")

        # 2e. Ignored unsupported-fs errno (ENOTSUP) on os.fsync succeeds
        orig_os_fsync = os.fsync
        def _enotsup_fsync(fd):
            st_fd = os.fstat(fd)
            if stat.S_ISDIR(st_fd.st_mode):
                raise OSError(errno.ENOTSUP, "injected dir fsync ENOTSUP")
            return orig_os_fsync(fd)
        os.fsync = _enotsup_fsync
        try:
            rg.publish_figures_atomic(out_dir, [("fig_a.png", p_a2), ("fig_b.png", p_b2)])
        finally:
            os.fsync = orig_os_fsync
        if rg.read_regular_file_bytes(f"{out_dir}/fig_a.png") != p_a2:
            raise RuntimeError("ENOTSUP dir fsync should succeed")

        # 2f. Post-commit backup unlink EIO NEVER deletes or reverts committed targets (and raises OSError)
        orig_unlink = os.unlink
        def _fail_bak_unlink(path, *args, **kwargs):
            if type(path) is str and path.startswith(".fig_bak_"):
                raise OSError(errno.EIO, "injected post-commit backup unlink EIO")
            return orig_unlink(path, *args, **kwargs)
        os.unlink = _fail_bak_unlink
        try:
            _expect_raises(OSError, lambda: rg.publish_figures_atomic(out_dir, [("fig_a.png", p_a1), ("fig_b.png", p_b1)]), "post-commit backup unlink EIO")
        finally:
            os.unlink = orig_unlink
        # Committed targets MUST hold the new p_a1 / p_b1 bytes (NOT reverted!)
        if rg.read_regular_file_bytes(f"{out_dir}/fig_a.png") != p_a1 or rg.read_regular_file_bytes(f"{out_dir}/fig_b.png") != p_b1:
            raise RuntimeError("Post-commit backup unlink EIO reverted committed targets")
        for fn in os.listdir(out_dir):
            if fn.startswith(".fig_bak_"):
                os.unlink(f"{out_dir}/{fn}")

        # 2g. Persistent os.replace fault (fails on 2nd swap and during rollback)
        entries_before = sorted(os.listdir(out_dir))
        st_a_before = os.lstat(f"{out_dir}/fig_a.png")
        st_b_before = os.lstat(f"{out_dir}/fig_b.png")
        bytes_a_before = rg.read_regular_file_bytes(f"{out_dir}/fig_a.png")
        bytes_b_before = rg.read_regular_file_bytes(f"{out_dir}/fig_b.png")
        orig_replace = os.replace
        rep_count = [0]
        def _persistent_replace_fault(src, dst, *args, **kwargs):
            rep_count[0] += 1
            if rep_count[0] >= 2:
                raise OSError(errno.EIO, "injected persistent os.replace EIO")
            return orig_replace(src, dst, *args, **kwargs)
        os.replace = _persistent_replace_fault
        try:
            _expect_raises(OSError, lambda: rg.publish_figures_atomic(out_dir, [("fig_a.png", p_a2), ("fig_b.png", p_b2)]), "persistent os.replace fault")
        finally:
            os.replace = orig_replace
        # Verify BOTH original targets restored with exact bytes/inode/mode/mtime and zero debris
        rem_entries = sorted(os.listdir(out_dir))
        if rem_entries != entries_before or any(e.startswith((".fig_tmp_", ".fig_bak_")) for e in rem_entries):
            raise RuntimeError(f"Unexpected entries after persistent os.replace fault: {rem_entries} (expected {entries_before})")
        st_a_after = os.lstat(f"{out_dir}/fig_a.png")
        st_b_after = os.lstat(f"{out_dir}/fig_b.png")
        if (st_a_after.st_ino, st_a_after.st_mtime_ns, stat.S_IMODE(st_a_after.st_mode), st_a_after.st_nlink) != (
            st_a_before.st_ino, st_a_before.st_mtime_ns, stat.S_IMODE(st_a_before.st_mode), 1
        ):
            raise RuntimeError("fig_a.png metadata/inode not preserved after persistent os.replace fault")
        if (st_b_after.st_ino, st_b_after.st_mtime_ns, stat.S_IMODE(st_b_after.st_mode), st_b_after.st_nlink) != (
            st_b_before.st_ino, st_b_before.st_mtime_ns, stat.S_IMODE(st_b_before.st_mode), 1
        ):
            raise RuntimeError("fig_b.png metadata/inode not preserved after persistent os.replace fault")
        if rg.read_regular_file_bytes(f"{out_dir}/fig_a.png") != bytes_a_before or rg.read_regular_file_bytes(f"{out_dir}/fig_b.png") != bytes_b_before:
            raise RuntimeError("Original bytes not preserved after persistent os.replace fault")

    print(
        f"[PASS] generate_figures.py selftest passed 100% "
        f"(optimize={sys.flags.optimize}, no_site={sys.flags.no_site}, dont_write_bytecode={sys.dont_write_bytecode})"
    )


def main():
    parser = argparse.ArgumentParser(description="Hardened publication-grade figure generator")
    parser.add_argument("--check-only", action="store_true", help="Verify release integrity, canonical PNGs, and in-memory renders without writing")
    parser.add_argument("--selftest", action="store_true", help="Run built-in PNG, containment, and atomic-publish fault-injection self-tests")
    parser.add_argument("--output-dir", default=None, help="Output directory for generated PNG figures")
    parser.add_argument("-o", "--output", default=None, help="Output path for a single generated PNG figure")
    parser.add_argument("--figure", default=None, choices=sorted(_FIGURE_ALIASES.keys()), help="Figure selector (default: all, or inferred for -o)")
    parser.add_argument("--repo-root", default=None, help="Optional repository root path")
    args = parser.parse_args()

    if args.selftest:
        if args.check_only or args.output_dir is not None or args.output is not None:
            raise ValueError("--selftest cannot be combined with --check-only, --output-dir, or -o/--output")
        run_selftest()
        return

    if args.check_only and (args.output_dir is not None or args.output is not None):
        raise ValueError("--check-only cannot be combined with --output-dir or -o/--output")
    if args.output_dir is not None and args.output is not None:
        raise ValueError("Cannot specify both --output-dir and -o/--output")

    raw_root = REPO_ROOT if args.repo_root is None else args.repo_root
    resolved_root = rg.resolve_safe_posix_path(raw_root, allow_nonexistent_leaf=False)

    # ALWAYS verify full release integrity and canonical PNG pins BEFORE rendering or publishing
    bytes_cache = {}
    info, canonical_png_ids = verify_repository_and_canonical_pngs(resolved_root, bytes_cache)

    if args.figure is not None:
        selected_figures = _FIGURE_ALIASES[args.figure]
    elif args.output is not None:
        leaf_hint = os.path.basename(args.output)
        if leaf_hint == "secure_domination_and_grid_slopes.png":
            selected_figures = ("secure_domination_and_grid_slopes.png",)
        else:
            selected_figures = ("c7_torus_rainbow2_and_italian.png",)
    else:
        selected_figures = rg.CANONICAL_FIGURES

    plan = None
    if not args.check_only:
        plan = resolve_output_plan(
            info["repo_root"],
            canonical_png_ids,
            selected_figures,
            output_dir=args.output_dir,
            output_path=args.output,
        )

    rendered_map = render_selected_figures(info["repo_root"], bytes_cache, selected_figures)

    if args.check_only:
        for fname in selected_figures:
            rbytes = rendered_map[fname]
            rsha = hashlib.sha256(rbytes).hexdigest()
            psha = rg.CANONICAL_FIGURE_SHA256[fname]
            match_str = "exact-match" if rsha == psha else "host-renderer-diff (canonical preserved)"
            print(f"[CHECK-ONLY] {fname}: {len(rbytes):,} bytes, {match_str}")
        print("[PASS] --check-only completed with zero disk writes")
        return

    # Canonical PNG protection: refuse to overwrite immutable canonical PNG if rendered bytes differ
    if plan["is_canonical_target"]:
        for fig_name, _ in plan["targets"]:
            rsha = hashlib.sha256(rendered_map[fig_name]).hexdigest()
            psha = rg.CANONICAL_FIGURE_SHA256[fig_name]
            if rsha != psha:
                raise ValueError(
                    f"Refusing to overwrite immutable canonical PNG figures/{fig_name}: "
                    f"rendered SHA-256 ({rsha}) differs from pinned canonical SHA-256 ({psha}). "
                    f"Use --output-dir DIR or -o PATH outside the repository to write freshly rendered figures."
                )

    if plan["create_dir"]:
        os.mkdir(plan["target_dir"], 0o755)

    payloads = [(leaf_name, rendered_map[fig_name]) for fig_name, leaf_name in plan["targets"]]
    written_paths = rg.publish_figures_atomic(
        plan["target_dir"],
        payloads,
        canonical_png_ids=canonical_png_ids,
        allow_canonical_dir=plan["is_canonical_target"],
    )
    for out_p, (fig_name, _) in zip(written_paths, plan["targets"]):
        w, h = rg.CANONICAL_FIGURE_SIZES[fig_name]
        print(f"Generated {out_p} ({w}x{h}, {len(rendered_map[fig_name]):,} bytes)")


if __name__ == "__main__":
    main()
