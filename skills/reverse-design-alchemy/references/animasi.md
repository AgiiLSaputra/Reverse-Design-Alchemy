# Animasi masuk: kapan dipakai, kapan tidak

Gerak dipakai untuk mengarahkan mata ke isi yang pantas diperhatikan. Kalau semua bergerak, tidak ada yang menonjol dan halaman terasa template. **Putuskan tiap section**, tanpa menunggu disuruh. "Diam" adalah keputusan yang sah dan sering kali tepat.

## Langkah
1. Tentukan rasa gerak dari karakter proyek, tulis sekali di `<html data-gerak="...">`: `tenang` (keuangan, kesehatan, instansi, mewah), `sedang`, `lincah` (makanan, anak, acara).
2. Sesudah halaman jadi: `python SKILL_DIR/scripts/animasi.py saran <url>`. Itu usulan dari isi; kamu yang memutuskan dengan melihat potretnya.
3. Salin `assets/animasi.js` dan `animasi.css`, tandai di HTML. Tiap `data-section` wajib punya `data-anim`/`data-urut` di dalamnya, atau `data-diam="alasan"` pada section itu.
4. `python SKILL_DIR/scripts/animasi.py cek <url>` sampai lolos.

```html
<section data-section="hero"><h1 data-anim="naik">...</h1><img data-anim="tumbuh" data-tunda="150" ...></section>
<section data-section="menu"><div class="grid" data-urut="tumbuh">card, card, card</div></section>
<section data-section="harga" data-diam="tabel harga harus langsung terbaca">...</section>
```

## Yang cocok
| Isi | Gerak | Alasan |
|---|---|---|
| judul dan ajakan di pembuka | `naik`, satu kali | urutan baca jelas |
| foto produk, benda lepas | `tumbuh` | benda terasa hadir |
| foto pemandangan, editorial | `tirai` | membuka seperti halaman majalah |
| teks dan gambar berdampingan | `samping-kiri` / `samping-kanan` dari sisinya sendiri; satu sisi saja yang bergerak | arah sesuai letak |
| deretan card atau item sejenis | `data-urut` pada wadahnya | dibaca bergantian |
| angka pencapaian yang asli | `hitung` | angkanya jadi perhatian |
| coretan atau garis motif (SVG) | `garis` | motif referensi terasa digambar |
| blok besar pada karakter tenang | `muncul` | halus |

## Tidak diberi animasi masuk
- menu, header navigasi, footer;
- form dan isiannya (umpan balik fokus dan pesan salah boleh, itu bukan animasi masuk);
- tabel, harga yang dibandingkan, keranjang, checkout, peringatan, dialog;
- layar kerja atau admin (ada `data-sidebar`): seluruhnya diam;
- bacaan panjang, syarat dan ketentuan;
- lapisan latar (`data-cahaya`), tiap bingkai foto ganti (`data-foto`), tiap bingkai `JENDELA` (gerakkan seluruh kolasenya kalau perlu);
- deretan logo atau ikon kecil pendukung.

## Batas
Maksimal 3 jenis gerak per halaman, 2 per section, 9 benda per section. Dari 4 section ke atas minimal satu diam. Tidak semua section bergerak sama. Sekali jalan, tanpa berulang. Semua angka ini diperiksa script.

Isi selalu tampak kalau JavaScript mati, "kurangi gerak" aktif, atau dicetak. Jangan menulis `opacity: 0` sendiri untuk menyiapkan animasi. React, Vue, Svelte: panggil `window.pasangAnimasi()` sesudah komponen terpasang.
