#!/usr/bin/env python3
"""
Nice Home Living — TikTok carousel renderer.

Renders 4:3 (1080x1440) carousel slides: AI photo background + scrim gradient +
accurate Indonesian typography composited with Pillow.

Usage:  python3 scripts/render_carousel.py
Input:  content.json          (copy + per-slide layout config)
Output: output/slide-01.jpg ... slide-07.jpg
"""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1440
MARGIN = 84
PANEL_TOP = 780          # photo / cream-panel split on point slides
BOTTOM_SAFE = 132        # reserved for the note pill

FONT_DIR = os.path.join(ROOT, "assets", "fonts")
F = {
    "xb": os.path.join(FONT_DIR, "PlusJakartaSans-ExtraBold.ttf"),
    "bd": os.path.join(FONT_DIR, "PlusJakartaSans-Bold.ttf"),
    "sb": os.path.join(FONT_DIR, "PlusJakartaSans-SemiBold.ttf"),
    "md": os.path.join(FONT_DIR, "PlusJakartaSans-Medium.ttf"),
    "rg": os.path.join(FONT_DIR, "PlusJakartaSans-Regular.ttf"),
    "lt": os.path.join(FONT_DIR, "PlusJakartaSans-Light.ttf"),
}


def font(key, size):
    return ImageFont.truetype(F[key], size)


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def load_base(path, focus=0.42, panx=0.5):
    """Fill the 4:3 canvas with a cover-cropped photo.

    focus = vertical anchor of the crop (0 = top, 1 = bottom).
    panx  = horizontal anchor of the crop (0 = left, 1 = right).
    """
    im = Image.open(os.path.join(ROOT, path)).convert("RGB")
    src_ratio = im.width / im.height
    dst_ratio = W / H
    if src_ratio > dst_ratio:
        new_w = int(im.height * dst_ratio)
        left = int((im.width - new_w) * panx)
        im = im.crop((left, 0, left + new_w, im.height))
    else:
        new_h = int(im.width / dst_ratio)
        top = int((im.height - new_h) * focus)
        im = im.crop((0, top, im.width, top + new_h))
    return im.resize((W, H), Image.LANCZOS)


def vertical_scrim(size, stops):
    """Soft top->bottom gradient. stops = [(pos 0..1, alpha 0..255), ...]"""
    w, h = size
    grad = Image.new("L", (1, h))
    px = grad.load()
    stops = sorted(stops)
    for y in range(h):
        t = y / (h - 1)
        val = stops[-1][1]
        for i in range(len(stops) - 1):
            p0, a0 = stops[i]
            p1, a1 = stops[i + 1]
            if p0 <= t <= p1:
                f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                val = int(a0 + (a1 - a0) * f)
                break
        px[0, y] = val
    return grad.resize((w, h))


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def text_w(draw, s, fnt):
    return draw.textlength(s, font=fnt)


def blend_text(base, xy, text, fnt, fill, shadow_alpha=110, blur=10, offset=3):
    """Draw text with a soft blurred shadow so it reads on busy photography."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((xy[0], xy[1] + offset), text, font=fnt, fill=(0, 0, 0, shadow_alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)
    ImageDraw.Draw(base).text(xy, text, font=fnt, fill=fill)


def draw_tracked(draw, xy, text, fnt, fill, tracking=0.18):
    """Letter-spaced small-caps kicker."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + fnt.size * tracking
    return x


def rounded_pill(draw, xy, text, fnt, fg, bg, pad_x=26, pad_y=14, pad_l=None):
    x, y = xy
    pad_l = pad_x if pad_l is None else pad_l
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    box = (x, y, x + (r - l) + pad_l + pad_x, y + (b - t) + pad_y * 2)
    draw.rounded_rectangle(box, radius=(box[3] - box[1]) // 2, fill=bg)
    draw.text((x + pad_l - l, y + pad_y - t), text, font=fnt, fill=fg)
    return box


# ---------------------------------------------------------------- cover
def slide_cover(data, meta, total):
    cream = hex2rgb(meta["palette"]["cream"])
    gold = hex2rgb(meta["palette"]["gold"])
    base = load_base(data["photo"], data.get("focus", 0.42), data.get("panx", 0.5)).convert("RGBA")

    scrim = vertical_scrim((W, H), [(0.0, 195), (0.28, 105), (0.44, 55),
                                    (0.58, 140), (0.76, 205), (1.0, 232)])
    base.alpha_composite(Image.merge("RGBA", (
        Image.new("L", (W, H), 12), Image.new("L", (W, H), 9),
        Image.new("L", (W, H), 6), scrim)))

    d = ImageDraw.Draw(base)
    f_kick = font("sb", 25)
    draw_tracked(d, (MARGIN, 92), data["kicker"], f_kick, cream, 0.22)
    d.rectangle([MARGIN, 150, MARGIN + 62, 154], fill=gold)

    # slide counter, top right
    f_cnt = font("md", 24)
    cnt = f"01 / {total:02d}"
    d.text((W - MARGIN - text_w(d, cnt, f_cnt), 92), cnt, font=f_cnt,
           fill=cream + (215,))

    # headline, bottom-anchored, auto-fitted to width
    f_head = font("xb", 122)
    while max(text_w(d, ln, f_head) for ln in data["headline"]) > W - MARGIN * 2 and f_head.size > 70:
        f_head = font("xb", f_head.size - 2)
    line_h = int(f_head.size * 0.95)

    f_hl = font("bd", 46)
    while text_w(d, data["highlight"], f_hl) > W - MARGIN * 2 and f_hl.size > 34:
        f_hl = font("bd", f_hl.size - 1)

    footer_h = 96
    hl_line = int(f_hl.size * 1.3)
    block_bottom = H - footer_h - 46
    total_h = len(data["headline"]) * line_h + 30 + 6 + 30 + hl_line
    y = block_bottom - total_h + 24

    for ln in data["headline"]:
        blend_text(base, (MARGIN - 5, y), ln, f_head, cream, 135, 15, 4)
        y += line_h

    d = ImageDraw.Draw(base)
    y += 34
    d.rectangle([MARGIN, y, MARGIN + 96, y + 6], fill=gold)
    y += 36
    blend_text(base, (MARGIN - 2, y), data["highlight"], f_hl, gold, 120, 12, 3)

    # footer + swipe affordance
    f_foot = font("md", 27)
    d = ImageDraw.Draw(base)
    blend_text(base, (MARGIN, H - 92), data["footer"], f_foot, cream, 110, 10, 2)

    cx, cy = W - MARGIN - 22, H - 92
    d.ellipse([cx - 23, cy - 23, cx + 23, cy + 23], outline=cream + (255,), width=2)
    d.line([cx - 11, cy - 2, cx + 6, cy - 2], fill=cream + (255,), width=3)
    d.line([cx - 1, cy - 10, cx + 7, cy - 2], fill=cream + (255,), width=3)
    d.line([cx - 1, cy + 6, cx + 7, cy - 2], fill=cream + (255,), width=3)
    return base


# ---------------------------------------------------------------- point
def slide_point(data, meta, index, total):
    cream = hex2rgb(meta["palette"]["cream"])
    gold = hex2rgb(meta["palette"]["gold"])
    ink = hex2rgb(meta["palette"]["ink"])
    body_col = (44, 36, 30)

    photo = load_base(data["photo"], data.get("focus", 0.42), data.get("panx", 0.5)).convert("RGBA").crop((0, 0, W, PANEL_TOP))
    canvas = Image.new("RGBA", (W, H), cream + (255,))
    canvas.paste(photo, (0, 0))

    # soft fade from photo into the cream panel
    fade_h = 140
    fade = Image.new("RGBA", (W, fade_h))
    fp = fade.load()
    for yy in range(fade_h):
        a = int(255 * (yy / (fade_h - 1)) ** 1.7)
        for xx in range(W):
            fp[xx, yy] = cream + (a,)
    canvas.alpha_composite(fade, (0, PANEL_TOP - fade_h))

    d = ImageDraw.Draw(canvas)
    col_w = W - MARGIN * 2

    # --- note pill (measure first, reserve its space) ---
    note = data.get("note", "")
    # big_note: nominal rupiah ditampilkan lebih besar supaya kebaca di layar HP
    big = bool(data.get("big_note")) and len(note) <= 14
    f_note = font("xb", 48) if big else font("md", 26)
    pill_h = 0
    if note:
        _, nt, _, nb = d.textbbox((0, 0), note, font=f_note)
        pill_h = (nb - nt) + 30
        pill_top = H - 70 - pill_h

    # --- auto-fit headline + body into the cream panel ---
    panel_bottom = (pill_top - 34) if note else (H - 70)
    avail = panel_bottom - (PANEL_TOP + 34)

    def measure(hs, bs):
        fh = font("xb", hs)
        fb = font("rg", bs)
        hl = data["headline"]
        lines_w = max(text_w(d, ln, fh) for ln in hl)
        hh = len(hl) * int(hs * 1.17)
        bl = wrap(d, data["body"], fb, col_w)
        bh = len(bl) * int(bs * 1.44)
        return lines_w, hh, bl, bh, 22 + 5 + 32  # underline gaps

    head_size, body_size = 84, 35
    while head_size > 54:
        lines_w, hh, bl, bh, gap = measure(head_size, body_size)
        if lines_w <= col_w and hh + bh + gap <= avail:
            break
        head_size -= 2
        if head_size <= 62:
            body_size = 33
    lines_w, hh, bl, bh, gap = measure(head_size, body_size)

    f_head = font("xb", head_size)
    ty = PANEL_TOP + 34
    for ln in data["headline"]:
        d.text((MARGIN, ty), ln, font=f_head, fill=ink)
        ty += int(head_size * 1.17)

    ty += 20
    d.rectangle([MARGIN, ty, MARGIN + 64, ty + 5], fill=gold)
    ty += 34

    f_body = font("rg", body_size)
    for ln in bl:
        d.text((MARGIN, ty), ln, font=f_body, fill=body_col)
        ty += int(body_size * 1.44)

    # --- kicker pill with the step numeral, top-left ---
    f_kick = font("sb", 24)
    label = f"{data['numeral']}  ·  {data['kicker']}"
    pill_l, pill_t, pill_r, pill_b = rounded_pill(
        d, (MARGIN, 92), label, f_kick, cream + (255,), ink + (238,))

    # --- progress indicator, top-right ---
    if total > 7:
        # too many dots to stay legible -> compact counter
        f_cnt = font("sb", 26)
        cur, tot = f"{index:02d}", f"/{total:02d}"
        tot_w = text_w(d, tot, f_cnt)
        cur_w = text_w(d, cur, f_cnt)
        base_x = W - MARGIN - tot_w
        d.text((base_x, 100), cur, font=f_cnt, fill=cream + (255,))
        d.text((base_x + cur_w + 2, 100), tot, font=f_cnt, fill=cream + (150,))
        d.line([base_x - 20, 116, base_x - 8, 116], fill=gold + (255,), width=3)
    else:
        dot_x = W - MARGIN - (total - 1) * 22
        for i in range(total):
            active = (i + 1) == index
            if active:
                d.ellipse([dot_x - 4, 104, dot_x + 16, 124], fill=(0, 0, 0, 90))
                d.ellipse([dot_x - 2, 106, dot_x + 14, 122], fill=gold)
            else:
                d.ellipse([dot_x + 1, 108, dot_x + 15, 122], fill=(0, 0, 0, 80))
                d.ellipse([dot_x + 3, 110, dot_x + 13, 120], fill=cream + (185,))
            dot_x += 22

    # --- note pill, pinned bottom ---
    if note:
        box = rounded_pill(d, (MARGIN, pill_top), note, f_note,
                           cream + (255,), (26, 20, 15, 240), pad_l=58)
        dot_r = 8 if big else 5
        cy = (box[1] + box[3]) // 2
        d.ellipse([box[0] + 26, cy - dot_r, box[0] + 26 + dot_r * 2, cy + dot_r], fill=gold)
    return canvas


# ---------------------------------------------------------------- cta
def slide_cta(data, meta, total):
    cream = hex2rgb(meta["palette"]["cream"])
    gold = hex2rgb(meta["palette"]["gold"])
    ink = hex2rgb(meta["palette"]["ink"])
    base = load_base(data["photo"], data.get("focus", 0.42), data.get("panx", 0.5)).convert("RGBA")
    scrim = vertical_scrim((W, H), [(0.0, 175), (0.30, 150), (0.58, 175), (1.0, 220)])
    base.alpha_composite(Image.merge("RGBA", (
        Image.new("L", (W, H), 14), Image.new("L", (W, H), 11),
        Image.new("L", (W, H), 8), scrim)))
    d = ImageDraw.Draw(base)

    f_kick = font("sb", 25)
    draw_tracked(d, (MARGIN, 96), data["kicker"], f_kick, gold, 0.22)

    f_cnt = font("md", 24)
    cnt = f"{total:02d} / {total:02d}"
    d.text((W - MARGIN - text_w(d, cnt, f_cnt), 96), cnt, font=f_cnt,
           fill=cream + (200,))

    f_head = font("xb", 96)
    while max(text_w(d, ln, f_head) for ln in data["headline"]) > W - MARGIN * 2 and f_head.size > 60:
        f_head = font("xb", f_head.size - 2)

    y = 330
    for ln in data["headline"]:
        blend_text(base, (MARGIN - 5, y), ln, f_head, cream, 135, 15, 4)
        y += int(f_head.size * 1.08)

    d = ImageDraw.Draw(base)
    y += 30
    d.rectangle([MARGIN, y, MARGIN + 96, y + 6], fill=gold)
    y += 38
    f_body = font("rg", 37)
    for ln in wrap(d, data["body"], f_body, W - MARGIN * 2 - 40):
        blend_text(base, (MARGIN, y), ln, f_body, cream, 115, 11, 2)
        y += 54

    f_foot = font("bd", 30)
    rounded_pill(d, (MARGIN, H - 176), data["footer"], f_foot,
                 ink, gold + (255,), 34, 20)
    return base


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "content.json"
    with open(os.path.join(ROOT, src)) as fh:
        cfg = json.load(fh)
    meta = cfg["meta"]
    slides = cfg["slides"]
    total = len(slides)
    out = os.path.join(ROOT, meta.get("out_dir", "output"))
    os.makedirs(out, exist_ok=True)

    for i, s in enumerate(slides, start=1):
        if s["type"] == "cover":
            img = slide_cover(s, meta, total)
        elif s["type"] == "cta":
            img = slide_cta(s, meta, total)
        else:
            img = slide_point(s, meta, i, total)
        p = os.path.join(out, f"slide-{i:02d}.jpg")
        img.convert("RGB").save(p, "JPEG", quality=94, subsampling=0)
        print("wrote", os.path.relpath(p, ROOT), f"{img.width}x{img.height}")


if __name__ == "__main__":
    main()
