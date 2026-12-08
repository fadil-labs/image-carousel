#!/usr/bin/env python3
"""
Buat PDF satu file per part dari slide carousel, plus satu halaman caption.

Formats:
  slide-01.jpg ... 1080x1440 (4:3)
  CAPTION.txt          teks caption, dipecah otomatis ke halaman A4

Usage:
  python3 scripts/make_pdf.py --all
  python3 scripts/make_pdf.py --part 2
"""
import argparse
import glob
import os
import re
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PARTS = {
    1: {"dir": "output", "out": "download/NiceHomeLiving-Part1-Rumah-Kelihatan-Mahal.pdf",
        "title": "PART 1 — Rumah Kelihatan Mahal (Padahal Budget Pas-Pasan)",
        "caption": "CAPTION-HASHTAG.md"},
    8: {"dir": "output/part8", "out": "download/NiceHomeLiving-Part8-Baru-Pindah-Kos.pdf",
        "title": "PART 8 — Baru Pindah Kos? Jangan Beli Dekorasi Dulu",
        "caption": "PART8-BARU-PINDAH-KOS.md"},
    7: {"dir": "output/part7", "out": "download/NiceHomeLiving-Part7-Pencahayaan-Berlapis.pdf",
        "title": "PART 7 — Lampu Plafon Bukan Jawaban buat Semua Hal",
        "caption": "PART7-PENCAHAYAAN-BERLAPIS.md"},
    6: {"dir": "output/part6", "out": "download/NiceHomeLiving-Part6-Kamar-3x3-Rp300Rb.pdf",
        "title": "PART 6 — Kamar 3x3 Jadi Estetik dengan Rp300 Ribu",
        "caption": "PART6-KAMAR-3X3-RP300RB.md"},
    5: {"dir": "output/part5", "out": "download/NiceHomeLiving-Part5-Barang-Nggak-Worth-It.pdf",
        "title": "PART 5 — 7 Barang Dekorasi yang Nggak Worth It Dibeli",
        "caption": "PART5-BARANG-NGGAK-WORTH-IT.md"},
    4: {"dir": "output/part4", "out": "download/NiceHomeLiving-Part4-Kamar-Kos-Tanpa-Bor.pdf",
        "title": "PART 4 — Kamar Kos Estetik Tanpa Bor & Paku",
        "caption": "PART4-KAMAR-KOS.md"},
    3: {"dir": "output/part3", "out": "download/NiceHomeLiving-Part3-Ruang-Sempit-Terasa-Luas.pdf",
        "title": "PART 3 — Ruang Sempit Terasa Luas, Tanpa Bongkar Dinding",
        "caption": "PART3-RUANG-SEMPIT.md"},
    2: {"dir": "output/part2", "out": "download/NiceHomeLiving-Part2-7-Kesalahan-Dekorasi.pdf",
        "title": "PART 2 — 7 Kesalahan Dekorasi yang Bikin Rumah Terlihat Murahan",
        "caption": "PART2-KESALAHAN-DEKORASI.md"},
}

A4 = (1240, 1754)          # A4 @150dpi, portrait
MARGIN = 80
CREAM = (247, 241, 232)
INK = (23, 18, 14)
BODY = (44, 36, 30)
GOLD = (185, 132, 78)

FONT_DIR = os.path.join(ROOT, "assets", "fonts")


def f(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, f"PlusJakartaSans-{name}.ttf"), size)


def wrap(draw, text, font, max_w):
    out, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return out


EMOJI_RE = re.compile(
    "[" "\U0001F000-\U0001FAFF" "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF" "\U0000FE0F" "\U00002B00-\U00002BFF" "]+",
    flags=re.UNICODE)


def strip_emoji(text):
    """Font PDF tidak punya glyph emoji -> kotak kosong. Emoji hanya
    dihapus di PDF; file .txt/.md tetap menyimpannya untuk TikTok."""
    return EMOJI_RE.sub("", text)


def caption_pages(caption_text, part_title):
    """Render caption onto A4 pages, returns list of PIL images."""
    caption_text = strip_emoji(caption_text)
    body_f, head_f, small_f = f("Regular", 26), f("ExtraBold", 44), f("Medium", 20)
    max_w = A4[0] - MARGIN * 2

    pages, img = [], None
    d = None

    def new_page():
        im = Image.new("RGB", A4, CREAM)
        dr = ImageDraw.Draw(im)
        dr.text((MARGIN, MARGIN), part_title, font=small_f, fill=GOLD)
        return im, dr

    def start_body():
        im, dr = new_page()
        y = MARGIN + 70
        dr.text((MARGIN, y), "CAPTION", font=head_f, fill=INK)
        return im, dr, y + 90

    img, d, y = start_body()
    line_h = 42
    for raw in caption_text.splitlines():
        if not raw.strip():
            y += line_h * 0.55
            continue
        for line in wrap(d, raw, body_f, max_w):
            if y > A4[1] - MARGIN - line_h:
                pages.append(img)
                img, d = new_page()
                y = MARGIN
            d.text((MARGIN, y), line, font=body_f, fill=BODY)
            y += line_h
    pages.append(img)
    return pages


def build(no, cfg):
    slides = sorted(glob.glob(os.path.join(ROOT, cfg["dir"], "slide-*.jpg")))
    if not slides:
        raise SystemExit(f"Tidak ada slide di {cfg['dir']}")

    imgs = []
    for p in slides:
        im = Image.open(p).convert("RGB")
        im.thumbnail(A4, Image.LANCZOS)
        page = Image.new("RGB", A4, CREAM)
        page.paste(im, ((A4[0] - im.width) // 2, (A4[1] - im.height) // 2))
        imgs.append(page)

    # halaman caption: ambil blok caption utama dari dokumen
    caption = ""
    doc = os.path.join(ROOT, cfg["caption"])
    if os.path.exists(doc):
        text = open(doc, encoding="utf-8").read()
        for marker in ("## ✅ CAPTION UTAMA", "## 3. Caption"):
            if marker in text:
                m = re.search(r"```[a-z]*\n(.*?)```", text.split(marker, 1)[1], re.S)
                if m:
                    caption = m.group(1).strip()
                    break
    if caption:
        imgs += caption_pages(caption, cfg["title"])

    out = os.path.join(ROOT, cfg["out"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    imgs[0].save(out, "PDF", save_all=True, append_images=imgs[1:],
                 resolution=150.0, quality=88)
    print(f"  {len(slides)} slide -> {os.path.relpath(out, ROOT)} "
          f"({os.path.getsize(out)/1048576:.1f} MB, {len(imgs)} halaman)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, choices=sorted(PARTS))
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    targets = PARTS.items() if a.all else [(a.part, PARTS[a.part])] if a.part else []
    if not targets:
        ap.error("pakai --part N atau --all")
    for no, cfg in targets:
        build(no, cfg)


if __name__ == "__main__":
    main()
