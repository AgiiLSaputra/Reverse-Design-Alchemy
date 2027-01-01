# Hero satu foto, banyak bingkai

Berlaku untuk **semua** desain sejenis, bukan satu referensi: 2 bingkai atau lebih (kotak, miring, lengkung, lingkaran, mosaik), di hero maupun section lain.

**Tanda pengenalnya:** bahu, lengan, meja, atau garis latar di satu bingkai menyambung ke bingkai sebelahnya melewati celah. Kalau tiap kotak punya subjek dan sudut pandang sendiri, ini bukan resep ini (`BINGKAI` per kotak).

Rumusnya: **susunan dari referensi, isi dari proyek, sentuhan dari kamu.**

## Lihat judulnya dulu
Kolase selalu **membuka ke arah judul**. Sebelum apa pun, catat judul ada di sisi mana, di referensi dan di rencana hasil.

| Judul di hasil dibanding referensi | Bingkai | Foto |
|---|---|---|
| sisi sama (mis. sama-sama kiri) | apa adanya, **jangan dicermin** | subjek menghadap judul atau ke depan |
| pindah sisi | dicermin (di tiap `<path>`) | tidak dibalik; subjek tetap menghadap judul atau ke depan |

Mencerminkan supaya "kelihatan beda" adalah kesalahan, bukan inovasi. Foto yang membelakangi judul diganti, atau judulnya yang dipindah.
Lencana atau ajakan menempel di sisi dekat judul; motif di sisi luar.

## Urutan (jangan dilompati)
1. `python SKILL_DIR/scripts/bingkai.py ambil referensi/a.png --persen x,y,w,h --nama hero --teks kiri` (`--teks` = sisi judul di referensi: kiri, kanan, atas, bawah, tidak-ada; kotak hanya sekeliling kolase; hitam putih berstiker: `--abaikan-berwarna`, lencana menempel: `--abaikan x,y,w,h`).
2. Script mencetak **resep** (`.tema/bingkai/hero-resep.md`): jumlah, posisi, ukuran, celah, tone, hiasan yang tidak boleh disalin, dan syarat sentuhan. Buka juga `hero-peta.png`; **hitung bingkainya**, jumlah dan garis merah harus sama dengan referensi. Latar ramai atau bertekstur bisa membuat ukurannya salah tanpa ketahuan pemeriksa. Kalau meleset, perbaiki opsinya, jangan mengarang angka.
3. Tulis `sentuhan` di `bedah.json` **sebelum** menulis kode. `cek_bedah.py` menolak kalau kosong.
4. `bingkai.py pratinjau --nama hero --foto <file> --fokus 50,30`.
5. Bangun: SVG dari `.tema/bingkai/hero.svg`, sentuhan sebagai elemen saudara.
6. `bingkai.py banding <url>` sampai lolos, lalu potret dan lihat sendiri.

Menyerahkan ke agent lain: kirim isi resep apa adanya, bukan ringkasanmu.

## Memilih sentuhan
Tanyakan: **benda, alur, atau data apa yang hanya ada di proyek ini?** Bentuk sentuhan dari jawabannya.

| Proyek | motif | lencana | garis / tipografi |
|---|---|---|---|
| kedai kopi | biji kopi kecil di sudut | cap bulat gelas berisi jam buka | uap yang mengalir di belakang bingkai |
| sewa motor | penanda lokasi | tiket sewa harian | rute putus-putus antar bingkai |
| studio desain | kursor dan titik jangkar | label warna berisi layanan | garis seleksi bergeser di belakang satu bingkai |

Tabel ini contoh cara berpikir, bukan daftar untuk disalin. Pilihan yang sama di tiap proyek berarti belum berinovasi.

- Minimal 2 jenis berbeda dari `motif`, `lencana`, `garis`, `tipografi`. `bentuk` dan `gerak` boleh ditambah. Mencerminkan bingkai bukan sentuhan.
- Secukupnya: 2 atau 3 sentuhan yang berarti lebih baik daripada ramai.
- Lingkaran polos, bintang empat ujung, atau garis miring tanpa arti proyek bukan sentuhan.
- Kalau referensi punya lencana atau kilau, perannya boleh dipertahankan, wujud dan isinya diganti.
- Warna dari token. Gerak mati saat `prefers-reduced-motion`. Di ponsel tidak boleh membuat geser samping.

## Kerangka kode
```html
<div class="hero-foto">
  <svg class="hiasan belakang" data-sentuhan="rute" aria-hidden="true">...</svg>
  <!-- tempel isi .tema/bingkai/hero.svg di sini (elemen data-slot="hero") -->
  <svg class="hiasan tiket" data-sentuhan="tiket" aria-hidden="true">...</svg>
</div>
```
```css
.hero-foto { position: relative; isolation: isolate; }
.hero-foto > [data-slot] { display: block; }
.hiasan { position: absolute; pointer-events: none; }
.hiasan.belakang { inset: 0; width: 100%; height: 100%; z-index: -1; }
.hiasan.tiket { left: -4%; bottom: 8%; width: 24%; }
```

## Bedah.json
```json
{"nama": "hero", "perlakuan": "JENDELA", "kotak": "51,21,35,18", "kandidat": [3, 4, 5, 6], "arah_hadap": "depan",
 "sentuhan": [
   {"nama": "rute", "jenis": "garis", "dari_proyek": "rute sewa antar kota", "beda": "referensi tidak punya garis"},
   {"nama": "tiket", "jenis": "lencana", "dari_proyek": "tiket sewa harian motor", "beda": "tiket persegi, bukan cap bergerigi"}
 ]}
```

## Kapan tidak wajib
Hanya kalau user memintanya: `"mirip_persis": true` (bedah.json), atau `"tanpa_sentuhan": "<kalimat user>"` pada slot. Jangan diisi sendiri supaya lolos.

## Batas pemeriksa
Script memastikan arah bingkai sesuai posisi judul, sentuhannya ada, tampak, di luar foto, tidak menutupi banyak, dan foto tidak dibalik lewat CSS/SVG. Script **tidak bisa** menilai bagus-tidaknya, apakah benar beda dari referensi, arah pandang subjek (`arah_hadap` hanya pengakuanmu, jadi lihat fotonya), apakah file fotonya sendiri sudah terbalik, atau apakah wajah terbelah celah. Lihat potretnya.
