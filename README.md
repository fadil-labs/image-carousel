# image-carousel

Konten TikTok image carousel — seri **Nice Home Living**.

Output terbaru: lihat `NICE-HOME-LIVING-CAROUSEL.md` (konsep, riset, caption, hashtag)
dan folder `output/` untuk 7 slide 4:3 (1080×1440).

```bash
python3 scripts/render_carousel.py                    # Part 1 -> output/
python3 scripts/render_carousel.py content-part2.json # Part 2 -> output/part2/
python3 scripts/pack_part.py --all                    # bungkus jadi 1 ZIP per part
python3 scripts/make_pdf.py --all                     # versi PDF (mudah dibuka/diunduh)
```

**Download sekali klik:** buka `download/index.html` — tiap part satu ZIP
(isinya semua slide berurutan + caption + panduan upload).

Butuh `pillow`.
