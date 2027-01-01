# Mencocokkan font

Font **diukur**, tidak ditebak dari ingatan. `cocok_font.py` menulis teks referensi dengan ratusan font Google (`references/daftar-font.json`), lalu menilai bentuk, tepi, tebal, dan jarak hurufnya.

## Jalankan untuk tiap peran
```
python SKILL_DIR/scripts/cocok_font.py cari --peran judul --ref referensi/a.png --persen 14,17,50,8 --teks "Explore The"
python SKILL_DIR/scripts/cocok_font.py cari --peran isi   --ref referensi/a.png --persen 14,40,30,3 --teks "teks yang ada di kotak itu"
```
`judul` dan `isi` wajib. Tambah `aksen` (kata bertulisan tangan atau italic), `angka`, atau peran lain kalau hurufnya berbeda.

Supaya hasilnya benar:
- Kotak berisi **satu baris**, satu jenis huruf, satu warna. Ikon, garis hiasan, dan kata berfont lain jangan ikut.
- `--teks` disalin **persis dari referensi**, huruf besar-kecil ikut. Bukan judul proyek.
- Pilih baris terbesar dan terpanjang yang ada. Huruf di bawah ~20px tidak bisa dipastikan; minta gambar beresolusi lebih besar.
- Latar foto atau ramai: tambahkan `--warna "#rrggbb"` (warna hurufnya).
- Jangan membatasi `--gaya` kecuali kategorinya sudah pasti.

## Baca hasilnya
1. Buka `.tema/font/<peran>-huruf.png`: harus hanya huruf yang dimaksud. Kalau kotor, perbaiki kotak lalu ulangi.
2. Buka `.tema/font/<peran>-banding.png`: merah dan biru menandai yang tidak berimpit.
3. Pakai peringkat 1. Kalau setelah dibandingkan huruf khasnya (a, g, R, t, ujung huruf) nomor lain jelas lebih pas:
   `cocok_font.py pilih --peran judul --font "<nama>" --alasan "<huruf atau ciri yang cocok>"`
   Font yang kamu curigai tidak muncul: ulangi `cari` dengan `--font "<nama>"` supaya ikut diukur.
4. Keyakinan `rendah`: kemungkinan font berbayar atau lettering buatan tangan. Pakai yang terdekat, **katakan ke user** bahwa itu pengganti, dan minta file fontnya kalau punya (`--berkas` atau `--folder-font`). `sedang` juga disebut sebagai "mirip", bukan "sama".

Peran yang tidak ada di referensi: `cocok_font.py tanpa --peran isi --font "<pilihan>" --alasan "<kenapa>"`.

## Terapkan
Salin font, berat, dan `letter-spacing` dari baris "Terpilih" ke CSS variable, muat font itu dari Google Fonts, dan tulis namanya di `"font"` pada token.json. `cek_daftar.py` menolak kalau pencocokan belum dijalankan; `cek_konsisten.py` menolak kalau `h1` memakai font lain. User meminta font tertentu: permintaan user menang, catat dengan `tanpa --peran judul --font "<nama>" --alasan "diminta user ..."`.
