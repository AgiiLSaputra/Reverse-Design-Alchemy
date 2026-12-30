# reverse-design-alchemy 2.9.0

Skill untuk membuat tampilan web dari referensi desain (screenshot atau gambar) atau dari brief teks.

**Intinya: konsepnya sama dengan referensi, isinya dari proyekmu, bukan jiplakan.**

## Apa yang dilakukan
- Membedah referensi: susunan tiap section, warna, sudut, bayangan, gambar (termasuk yang kecil), dan font.
- Menerjemahkan konsep itu ke isi proyekmu, ditambah variasi desain sendiri.
- Membuat semua halaman yang diminta dengan gaya yang seragam.
- Menghapus background foto bila slot di referensi tanpa latar.
- Mengenali satu foto yang dipecah ke beberapa bingkai, subjek yang menyembul dari bingkai, dan card beda warna yang sebenarnya contoh efek hover atau terpilih.
- Mengatur animasi, form, penekanan kata, serta foto yang bisa diklik atau digeser.

## Dua mode kerja
- **Mode referensi:** kamu memberi gambar, bentuk desainnya diturunkan dari yang terlihat.
- **Mode brief-first:** tanpa gambar, desain dirancang dari kebutuhan proyek.

## Cara kerja
1. Mengumpulkan bahan dan memahami permintaan.
2. Membedah referensi (atau menyusun rencana desain dari brief).
3. Mencatat hasilnya di `TEMA.md` dan `.tema/token.json`.
4. Menyusun rencana isi dan inovasi.
5. Membangun halaman pertama, lalu memotret dan memeriksanya.
6. Membangun halaman lainnya.
7. Memeriksa konsistensi sebelum dinyatakan selesai.

Prinsipnya: diukur, bukan ditebak, dan diperiksa sebelum diklaim selesai.

## Isi folder
| Nama | Isi |
|---|---|
| `SKILL.md` | Aturan dan alur utama |
| `references/` | Panduan per topik, dibaca saat diperlukan |
| `scripts/` | Script Python untuk mengukur dan memeriksa |
| `assets/` | CSS dan JavaScript siap pakai |

## Kebutuhan
- AI yang bisa melihat gambar dan menjalankan perintah.
- Python 3 dengan Pillow, numpy, scipy, dan Playwright + Chromium.
- Opsional: rembg (hapus latar yang rumit), CairoSVG (pratinjau SVG), internet (mencocokkan font).

Kalau ada yang tidak tersedia, lihat `references/agen.md`.

## Pasang
Dari folder ini:

    python scripts/pasang.py                       # untuk semua project
    python scripts/pasang.py --proyek <folder>     # satu project saja
    python -m pip install -r requirements.txt
    python -m playwright install chromium
    python scripts/cek_siap.py

Di Linux/macOS pakai `python3` kalau `python` tidak ada.

## Cara pakai
Buka project, taruh gambar di `referensi/`, lalu minta:

> Pakai skill reverse-design-alchemy, buat halaman dari referensi ini.

## Batasan
Yang dibuat hanya tampilan (front end) dengan data contoh. Login, database, dan pembayaran belum berfungsi.
