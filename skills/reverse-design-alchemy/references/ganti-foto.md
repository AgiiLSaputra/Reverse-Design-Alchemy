# Foto yang bisa diganti: tumpuk, geser, galeri, slide

Gambar referensi diam, tetapi susunannya sering sudah memberi tahu bahwa foto bisa diganti. **Putuskan sendiri dan buat, tanpa menunggu user menyuruh.** Ini keputusan desain dari petunjuk yang terlihat, bukan kepastian; sebutkan saat menyerahkan hasil.

## Langkah
1. Setelah `slot_aset` diisi: `python SKILL_DIR/scripts/ganti_foto.py saran` (membaca tumpang tindih, deretan seukuran, dan susunan galeri dari kotak slot).
2. Lihat potongan referensi untuk petunjuk yang tidak terbaca dari kotak: titik, panah, angka `01/05`, foto mengintip di tepi, satu foto di tengah deretan lebih besar, lengkungan atau kipas foto.
3. Tulis keputusan di `ganti_foto` pada bedah.json. Tiap calon dari script wajib ada, termasuk yang `diam`.

```json
"ganti_foto": [
  {"nama": "hero", "pola": "tumpuk", "anggota": ["hero-depan", "hero-belakang"], "bukti": "dua foto saling menimpa miring"},
  {"nama": "mitra", "pola": "diam", "anggota": ["logo-1", "logo-2", "logo-3"], "alasan": "deretan logo, bukan foto isi"}
]
```
`anggota` = nama di `slot_aset` (atau `kelompok:<nama>` dari saran). Referensi tanpa calon: `[]`.

## Memilih pola
| Terlihat di referensi | pola | Yang terjadi |
|---|---|---|
| foto atau card berfoto saling menimpa, berkipas, bertumpuk | `tumpuk` | klik foto belakang: pindah ke depan. Klik atau usap foto depan: giliran berikutnya |
| beberapa foto seukuran sederet, apalagi terpotong di tepi atau ada panah | `geser` | panah, usap, keyboard. Lebih lebar dari layar: bergulir. Muat semua: fotonya berputar |
| satu besar + beberapa kecil | `galeri` | klik foto kecil: bertukar dengan yang besar |
| satu bingkai dengan titik, panah, atau penghitung | `slide` | foto di bingkai itu berganti |
| hiasan | `diam` + alasan | tidak bisa diklik |

`diam`: satu foto di banyak bingkai (`JENDELA`, **tidak pernah** ditukar), lencana atau stiker di atas foto, benda lepas di atas blob, deretan logo atau ikon, tumpukan avatar "200+ pengguna", card fitur bertulisan yang semuanya sudah tampak, grid produk beberapa baris yang tiap fotonya punya harga atau tombol sendiri.

Ragu antara `diam` dan bisa diganti: kalau isinya foto yang ingin dilihat orang (produk, tempat, karya, menu, orang dalam testimoni), buat bisa diganti.

## Membuat
Salin `SKILL_DIR/assets/ganti-foto.js` dan `ganti-foto.css` ke proyek. Letak, ukuran, miring, dan `z-index` tiap bingkai tetap ditulis persis referensi; yang berpindah hanya isinya.

```html
<div class="hero-foto" data-ganti="tumpuk" data-nama="hero" aria-label="Foto produk">
  <figure data-foto data-utama><img src="a.jpg" alt="Kursi rotan"></figure>
  <figure data-foto><img src="b.jpg" alt="Meja kayu"></figure>
</div>

<div data-ganti="geser" data-nama="menu">
  <div class="baris" data-rel><!-- overflow-x: auto -->
    <a data-foto href="/menu/a"><img src="a.jpg" alt="..."><span data-teks>Nama menu</span></a>
  </div>
</div>

<div data-ganti="slide" data-nama="sorotan">
  <figure data-foto><img src="a.jpg" alt="..."></figure>
  <template data-cadangan><img src="b.jpg" alt="..."></template>
  <div data-titik></div><!-- hanya kalau referensi punya titik -->
</div>
```
- `data-utama`: foto paling depan (tumpuk) atau yang besar (galeri). Wajib pada dua pola itu.
- `data-foto` boleh langsung di `img`: `<img data-foto data-utama src="a.jpg">`. Pakai cara ini kalau foto punya bayangan, border, atau sudut bulat sendiri; kalau ditaruh di pembungkus, `cek_wadah.py` menganggapnya card tambahan.
- `data-teks`: tulisan yang ikut pindah bersama fotonya (nama, harga). `href` juga ikut.
- `template data-cadangan`: foto tambahan yang belum punya bingkai.
- Panah: `geser` dan `slide` mendapat panah sendiri, di komputer baru tampak saat disentuh kursor. Kalau referensi menggambar panah, buat tombolnya sendiri sesuai bentuk itu dan beri `data-mundur` / `data-maju`.
- React, Vue, Svelte: panggil `window.pasangGantiFoto()` sesudah komponen terpasang.
- Gambar latar CSS juga bisa; `<picture>` jangan dipakai di dalam `data-foto`.
- Tanpa putar otomatis.

## Foto
Pakai foto berbeda di tiap bingkai. Foto proyek kurang: pakai foto contoh yang berbeda dan katakan itu ke user; jangan menduplikasi satu foto. Perlakuan slot tetap berlaku (`LEPAS` tetap tanpa latar).

## Periksa
`python SKILL_DIR/scripts/ganti_foto.py cek http://localhost:5173` (ikut dijalankan `cek_wadah.py`): klik, panah, usap, dan Enter benar-benar dicoba; foto belakang yang tertutup seluruhnya ditolak. Cek juga `--lebar 390`.

Saat menyerahkan hasil, satu kalimat, mis. "Foto bertumpuk di hero bisa diklik, deretan menu bisa digeser; kalau mau diam saja, bilang."
