#!/usr/bin/env python3
"""
Nice Home Living — POSTER renderer (1080x1440, 4:3).

Format baru yang dioptimalkan untuk dibaca dalam <0.5 detik saat scroll:
  - foto full-bleed (tidak ada panel krem)
  - SATU baris besar saja
  - tanpa kicker, tanpa nomor, tanpa pill
  - teks maksimal ~10 kata

Alasan: data Part 3 (242 tayangan, 8,72 dtk, 10,1% selesai) menunjukkan
gambar 1 berhasil menahan orang, tapi mereka keluar di tengah karena teks
gambar 3-9 terlalu panjang. Poster membuang semua teks panjang.

Usage:  python3 scripts/render_poster.py content-<nama>.json
"""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1440
MARGIN = 78

FONT_DIR = os.path.join(ROOT, "assets", "fonts")
F = {
    "xb": os.path.join(FONT_DIR, "PlusJakartaSans-ExtraBold.ttf"),
    "bd": os.path.join(FONT_DIR, "PlusJakartaSans-Bold.ttf"),
    "sb": os.path.join(FONT_DIR, "PlusJakartaSans-SemiBold.ttf"),
    "md": os.path.join(FONT_DIR, "PlusJakartaSans-Medium.ttf"),
}


def font(key, size):
    return ImageFont.truetype(F[key], size)


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_base(path, focus=0.40, panx=0.5):
    im = Image.open(os.path.join(ROOT, path)).convert("RGB")
    sr = im.width / im.height
    dr = W / H
    if sr > dr:
        nw = int(im.height * dr)
        left = int((im.width - nw) * panx)
        im = im.crop((left, 0, left + nw, im.height))
    else:
        nh = int(im.width / dr)
        top = int((im.height - nh) * focus)
        im = im.crop((0, top, im.width, top + nh))
    return im.resize((W, H), Image.LANCZOS)


def bottom_scrim():
    """Gradient gelap dari bawah ke atas, supaya teks putih selalu terbaca."""
    sc = Image.new("L", (1, H), 0)
    px = sc.load()
    for y in range(H):
        t = y / H
        if t < 0.42:
            a = 0
        elif t < 0.62:
            a = int(((t - 0.42) / 0.20) ** 1.6 * 110)
        elif t < 0.82:
            a = int(110 + ((t - 0.62) / 0.20) ** 1.3 * 110)
        else:
            a = int(220 + ((t - 0.82) / 0.18) * 35)
        px[0, y] = min(a, 255)
    return sc.resize((W, H), Image.LANCZOS)


def top_scrim():
    sc = Image.new("L", (1, H), 0)
    px = sc.load()
    for y in range(H):
        t = y / H
        a = int(max(0, (0.20 - t) / 0.20) ** 1.5 * 120)
        px[0, y] = a
    return sc.resize((W, H), Image.LANCZOS)


def wrap_to_width(d, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_slide(data, meta, total, index):
    base = load_base(data["photo"], data.get("focus", 0.40), data.get("panx", 0.5)).convert("RGBA")
    base.alpha_composite(Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (bottom_scrim(),)))
    base.alpha_composite(Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (top_scrim(),)))

    d = ImageDraw.Draw(base)
    cream = (247, 241, 232)
    gold = hex2rgb(meta["palette"]["gold"])

    # --- merek kecil di atas (membangun pengenalan akun lintas postingan) ---
    f_brand = font("sb", 25)
    d.text((MARGIN, 62), meta["series"], font=f_brand, fill=cream + (200,))
    d.rectangle([MARGIN, 100, MARGIN + 46, 103], fill=gold + (255,))

    # --- baris utama: auto-fit, maksimal 3 baris ---
    line = data["line"]
    col_w = W - MARGIN * 2
    size = 132
    while size > 56:
        f = font("xb", size)
        lines = wrap_to_width(d, line, f, col_w)
        if len(lines) <= 3:
            break
        size -= 4
    f_main = font("xb", size)
    lines = wrap_to_width(d, line, f_main, col_w)

    sub = data.get("sub", "")
    f_sub = font("md", 33)
    sub_lines = wrap_to_width(d, sub, f_sub, col_w) if sub else []

    lead = int(size * 1.06)
    block_h = len(lines) * lead
    sub_h = (len(sub_lines) * 46 + 30) if sub_lines else 0
    rule_gap = 34
    bottom_pad = 104

    ty = H - bottom_pad - sub_h - block_h - rule_gap

    # garis emas penanda
    d.rectangle([MARGIN, ty - 40, MARGIN + 62, ty - 35], fill=gold + (255,))

    for ln in lines:
        d.text((MARGIN, ty), ln, font=f_main, fill=cream + (255,))
        ty += lead

    if sub_lines:
        ty += 26
        for ln in sub_lines:
            d.text((MARGIN, ty), ln, font=f_sub, fill=cream + (215,))
            ty += 46

    return base.convert("RGB")


def main():
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else "content.json"
    with open(os.path.join(ROOT, cfg_path), encoding="utf-8") as fh:
        cfg = json.load(fh)
    meta = cfg["meta"]
    slides = cfg["slides"]
    out_dir = os.path.join(ROOT, meta["out_dir"])
    os.makedirs(out_dir, exist_ok=True)

    for i, s in enumerate(slides, 1):
        img = render_slide(s, meta, len(slides), i)
        p = os.path.join(out_dir, f"slide-{i:02d}.jpg")
        img.save(p, quality=92, optimize=True)
        print("wrote", os.path.relpath(p, ROOT), f"{img.width}x{img.height}")


if __name__ == "__main__":
    main()
