#!/usr/bin/env python3
"""
Package one carousel part into a single downloadable ZIP.

Inside each ZIP:
  slide-01.jpg … slide-09.jpg   (4:3, 1080x1440, urut sesuai posting)
  CAPTION.txt                   (caption + hashtag siap copy-paste)
  CARA-POSTING.txt              (urutan upload & catatan)

Usage:
  python3 scripts/pack_part.py --part 1
  python3 scripts/pack_part.py --part 2
  python3 scripts/pack_part.py --all
"""
import argparse
import glob
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PARTS = {
    1: {
        "name": "Part1-Rumah-Kelihatan-Mahal",
        "dir": "output",
        "pattern": "slide-*.jpg",
        "caption": "CAPTION-HASHTAG.md",
        "zip": "download/NiceHomeLiving-Part1-Rumah-Kelihatan-Mahal.zip",
        "doc": "NICE-HOME-LIVING-CAROUSEL.md",
    },
    8: {
        "name": "Part8-Baru-Pindah-Kos",
        "dir": "output/part8",
        "pattern": "slide-*.jpg",
        "caption": "PART8-BARU-PINDAH-KOS.md",
        "zip": "download/NiceHomeLiving-Part8-Baru-Pindah-Kos.zip",
        "doc": "PART8-BARU-PINDAH-KOS.md",
    },
    7: {
        "name": "Part7-Pencahayaan-Berlapis",
        "dir": "output/part7",
        "pattern": "slide-*.jpg",
        "caption": "PART7-PENCAHAYAAN-BERLAPIS.md",
        "zip": "download/NiceHomeLiving-Part7-Pencahayaan-Berlapis.zip",
        "doc": "PART7-PENCAHAYAAN-BERLAPIS.md",
    },
    6: {
        "name": "Part6-Kamar-3x3-Rp300Rb",
        "dir": "output/part6",
        "pattern": "slide-*.jpg",
        "caption": "PART6-KAMAR-3X3-RP300RB.md",
        "zip": "download/NiceHomeLiving-Part6-Kamar-3x3-Rp300Rb.zip",
        "doc": "PART6-KAMAR-3X3-RP300RB.md",
    },
    5: {
        "name": "Part5-Barang-Nggak-Worth-It",
        "dir": "output/part5",
        "pattern": "slide-*.jpg",
        "caption": "PART5-BARANG-NGGAK-WORTH-IT.md",
        "zip": "download/NiceHomeLiving-Part5-Barang-Nggak-Worth-It.zip",
        "doc": "PART5-BARANG-NGGAK-WORTH-IT.md",
    },
    4: {
        "name": "Part4-Kamar-Kos-Tanpa-Bor",
        "dir": "output/part4",
        "pattern": "slide-*.jpg",
        "caption": "PART4-KAMAR-KOS.md",
        "zip": "download/NiceHomeLiving-Part4-Kamar-Kos-Tanpa-Bor.zip",
        "doc": "PART4-KAMAR-KOS.md",
    },
    3: {
        "name": "Part3-Ruang-Sempit-Terasa-Luas",
        "dir": "output/part3",
        "pattern": "slide-*.jpg",
        "caption": "PART3-RUANG-SEMPIT.md",
        "zip": "download/NiceHomeLiving-Part3-Ruang-Sempit-Terasa-Luas.zip",
        "doc": "PART3-RUANG-SEMPIT.md",
    },
    2: {
        "name": "Part2-7-Kesalahan-Dekorasi",
        "dir": "output/part2",
        "pattern": "slide-*.jpg",
        "caption": "PART2-KESALAHAN-DEKORASI.md",
        "zip": "download/NiceHomeLiving-Part2-7-Kesalahan-Dekorasi.zip",
        "doc": "PART2-KESALAHAN-DEKORASI.md",
    },
}

CAPTION_HINT = """Cara ambil caption:
Buka file CAPTION.txt di folder ini. Isinya caption + hashtag yang sudah siap
copy-paste ke TikTok. Jangan tambah hashtag lain.
"""


def extract_caption(md_path):
    """Pull the first code block under the main-caption heading."""
    with open(md_path, encoding="utf-8") as fh:
        text = fh.read()
    # prefer an explicitly labelled main caption block
    for marker in ("## ✅ CAPTION UTAMA", "## 3. Caption", "## 3. Caption (siap copy-paste)"):
        if marker in text:
            block = text.split(marker, 1)[1]
            m = re.search(r"```[a-z]*\n(.*?)```", block, re.S)
            if m:
                return m.group(1).strip()
    m = re.search(r"```[a-z]*\n(.*?)```", text, re.S)
    return m.group(1).strip() if m else ""


def build(part_no, cfg, full=False):
    slides = sorted(glob.glob(os.path.join(ROOT, cfg["dir"], cfg["pattern"])))
    if not slides:
        raise SystemExit(f"Tidak ada slide di {cfg['dir']}")

    out_zip = os.path.join(ROOT, cfg["zip"])
    os.makedirs(os.path.dirname(out_zip), exist_ok=True)

    caption = extract_caption(os.path.join(ROOT, cfg["caption"]))
    posting = (
        f"{cfg['name']}\n"
        f"{'=' * len(cfg['name'])}\n\n"
        f"Jumlah slide : {len(slides)}\n"
        f"Ukuran       : 1080 x 1440 px (rasio 4:3)\n\n"
        "URUTAN UPLOAD\n"
        "-------------\n"
        "Upload slide-01.jpg lebih dulu, lalu 02, 03, dan seterusnya.\n"
        "Nomor di nama file = urutan di carousel TikTok. Jangan diacak.\n\n"
        "SETELAH UPLOAD\n"
        "--------------\n"
        "1. Tempel caption dari CAPTION.txt\n"
        "2. Tambahkan audio yang sedang naik (soft piano / cozy lo-fi)\n"
        "3. Sematkan komentar pertama dari bagian 'Komentar pin' di dokumen\n"
        "4. Jangan edit caption dalam 60 menit pertama\n\n"
        f"{CAPTION_HINT}"
    )

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        # isi utama: gambar berurutan + caption lengkap dengan hashtag
        for p in slides:
            z.write(p, os.path.basename(p))
        z.writestr("CAPTION.txt", caption + "\n")
        if full:
            z.writestr("CARA-POSTING.txt", posting)
            doc = os.path.join(ROOT, cfg["doc"])
            if os.path.exists(doc):
                z.write(doc, "STRATEGI-DAN-SUMBER.md")

    mb = os.path.getsize(out_zip) / (1024 * 1024)
    print(f"  {len(slides)} slide + caption -> {os.path.relpath(out_zip, ROOT)}  ({mb:.1f} MB)")
    return out_zip


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, choices=sorted(PARTS))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--full", action="store_true",
                    help="ikutkan CARA-POSTING.txt + dokumen strategi")
    args = ap.parse_args()

    targets = PARTS.items() if args.all else [(args.part, PARTS[args.part])] if args.part else []
    if not targets:
        ap.error("pakai --part N atau --all")

    print("Membuat ZIP per part:")
    for no, cfg in targets:
        build(no, cfg, full=args.full)


if __name__ == "__main__":
    main()
