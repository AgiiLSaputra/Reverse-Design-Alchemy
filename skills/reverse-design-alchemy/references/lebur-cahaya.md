# Card yang melebur dan latar bercahaya atau bergradasi

Berlaku untuk **semua** referensi: gelap, terang, pastel, atau berwarna-warni; cahaya di pojok, di tengah, atau di mana pun; gradasi selebar halaman; card yang memudar ke arah mana pun. Keduanya gagal kalau warnanya disalin sebagai hex pekat: latar hasil tidak pernah sama persis dengan latar referensi.

## Card melebur
**Tandanya:** satu sisi atau sudut card tampak jelas, sisi lain sama dengan latar sehingga tepinya tidak kelihatan; tanpa border. Arahnya bebas (bawah, atas, samping, serong, radial).

1. Cari kotak card dalam persen halaman, **pas di tepinya** (`potong.py --grid`). Beda dengan `kotak` di bedah.json yang diberi ruang.
2. `python SKILL_DIR/scripts/lebur.py kartu referensi/a.png --kartu <nama>=x,y,lebar,tinggi` (angka dari referensi yang sedang dipakai)
3. Buka `.tema/lebur/langkah.png`, salin `.tema/lebur/kartu.css`, beri **setiap** card `data-lebur="langkah"` dan `data-komponen="langkah"`. Sudut membulat ditulis sendiri.

- Jangan menambah `background-color` pekat, `border`, atau `box-shadow` di atasnya: ujung yang hilang jadi kotak lagi.
- State hover atau terpilih: naikkan alfanya atau tambah satu lapisan tembus di `::after`, jangan ganti warna pekat. Ujung bawahnya tetap memudar.
- Teks di bagian yang memudar berada langsung di atas latar (termasuk cahaya): cek keterbacaannya dengan mata.
- `PADAT`: warnanya rata dan tidak memudar, jadi bukan card melebur. Pakai warna biasa yang dicetak script. Card tembus yang rata di atas latar polos juga terbaca begini.
- `RUMIT`: berpola, berfoto, atau bentuk warnanya tidak bisa ditiru satu gradasi. Tulis CSS-nya sendiri.
- Card yang gradasinya hanya terlihat di referensi beresolusi kecil bisa meleset. Bandingkan `.tema/lebur/<nama>.png` dengan potretmu.

## Cahaya dan gradasi latar
**Tandanya:** warna latar berubah lembut tanpa tepi, di posisi mana pun. Di latar terang biasanya berupa bercak pastel.

**Salah** (garis lurus muncul di batas section):
```css
.section { position: relative; overflow: hidden; }
.section::before { content: ""; position: absolute; left: -200px; bottom: -200px; background: radial-gradient(...); }
```
**Benar:** satu lapisan untuk seluruh halaman, section transparan.

1. `python SKILL_DIR/scripts/lebur.py cahaya referensi/a.png` (`--persen` kalau ada latar mockup; `--abaikan x,y,w,h`, boleh berulang, untuk foto atau blok yang bukan latar).
2. Buka `.tema/lebur/cahaya.png`: kiri referensi, tengah tiruan, kanan piksel yang dipakai (merah = dibuang). Kiri dan tengah harus mirip; foto, teks, dan card harus merah di kanan.
3. Salin `.tema/lebur/cahaya.css`, lalu susun:
```html
<div data-halaman>
  <div data-cahaya aria-hidden="true"></div>
  <header>...</header>
  <section data-section="hero">...</section>
  <footer>...</footer>
</div>
```
4. Section, footer, dan pembungkusnya tidak diberi `background` sendiri. Warna hasil ukuran masuk ke token.json.

Script memilih sendiri caranya: `polos`, `lurus` (satu linear-gradient), `bercak` (beberapa radial-gradient), atau `gambar` (bentuk yang terlalu rumit: warna latar disimpan sebagai gambar sangat kecil di dalam CSS). Ia mencetak selisihnya dengan referensi; `BELUM TEPAT` berarti jangan mengaku sama.

- Referensi dengan beberapa blok warna (mis. atas gelap, bawah krem) menghasilkan `data-halaman="blok-1"`, `"blok-2"`, dan seterusnya: bungkus tiap kelompok section dengan blok yang sesuai.
- Warna cahaya boleh diganti mengikuti warna proyek (mis. user minta merah); letak dan kelembutannya dipertahankan. Cara `gambar` diganti warnanya dengan `filter: hue-rotate()` pada `[data-cahaya]`.
- Posisi cahaya dalam persen tinggi halaman. Di halaman pendek, hapus lapisan yang menumpuk, jangan dibuat per section.
- Blok warna yang memang disengaja (terang lalu gelap) tetap punya latar sendiri dan mengikuti `tepi_section`. Garis yang memang diminta diberi `data-tepi-sengaja` pada elemennya.

## Buktikan
`python SKILL_DIR/scripts/lebur.py cek <url>` mencari tiga hal: garis potong di latar, card yang ujungnya masih berupa kotak, dan cahaya yang hilang. Lolos script belum berarti mirip: buka `.tema/lebur/hasil-latar.png` dan potretmu di sebelah referensi.

## Ganti referensi
Acuan utama diganti dengan gambar lain: hapus folder `.tema/lebur/`, lalu ukur ulang. Ukuran dari gambar lama jangan dicampur.

## Batas
- Pola, foto, dan tekstur latar tidak ditiru; hanya warnanya.
- Blur di belakang kaca, warna saat hover, dan gerak tidak terbaca dari gambar diam.
- Kalau latar tertutup hampir seluruhnya oleh konten, bagian yang tertutup hanya perkiraan.

Script juga bisa membaca screenshot dari user: `lebur.py cek screenshot.png` menunjukkan di y berapa cahaya terpotong.
