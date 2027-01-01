# Form ikut tema

Form adalah bagian dari desain, bukan kotak tempelan. Kalau tema sudah diambil dari referensi, orang harus bisa menebak form itu milik website ini walaupun dipotong sendirian.

**Ciri form template, hindari** kecuali referensinya memang begitu: card putih di tengah layar berisi isian abu-abu bertumpuk; bulatan radio, kotak centang, dan dropdown bawaan; fokus biru bawaan; placeholder sebagai label; tombol "Submit" atau "Kirim" selebar card; layar berhasil berupa centang hijau.

## 1. Baca tema, pilih gaya isian (`data-form`)
| Referensi | data-form |
|---|---|
| bidang warna rata, tanpa garis | `bidang` |
| editorial, serif, garis pemisah | `garis` |
| serba membulat, ceria | `pil` (pilihan jadi keping bulat) |
| garis tebal, bayangan keras | `tebal` |
| gelap, bercahaya, kaca | `kaca` |
| kotak tegas atau sudut kecil | `kotak` |

Salin `assets/form.css` dan `form.js`, lalu isi variabelnya dari token.json:
```css
[data-form] { --f-aksen: #…; --f-kontras: #…; --f-latar: #…; --f-garis: #…; --f-tebal: …; --f-sudut: …; --f-bayang: …; --f-galat: #…; }
```
Warna pesan salah masukkan ke `warna` di token.json. Sudut, border, bayangan, dan huruf sama dengan komponen lain; tombol kirim adalah tombol utama referensi.

## 2. Pilih susunan dari isinya
| Isi | Susunan |
|---|---|
| reservasi atau pesan singkat | kalimat isian (`.f-kalimat`): "Saya mau datang [hari] untuk [orang]" |
| pesanan, pendaftaran dengan pilihan | `.f-belah`: form di satu sisi, ringkasan hidup (`data-ringkas`) berbentuk nota, tiket, atau label produk di sisi lain |
| kontak, masuk, daftar | `.f-belah` dengan foto atau benda lepas yang keluar dari bidangnya |
| panjang (lebih dari 6 isian) | bertahap (`data-langkah`, `data-lanjut`, `data-kembali`, `data-kemajuan`) |
| di dalam halaman, sesudah konten | blok warna selebar layar dengan bentuk tepi dan motif referensi |

## 3. Beri sentuhan (minimal 2, ditulis di `data-sentuhan`)
| nama | Wujud di halaman |
|---|---|
| `aset` | `<img data-aset>` minimal 120px: foto proyek, benda tanpa latar (hapus_latar.py), atau ilustrasi sewarna tema |
| `motif` | `data-motif`: coretan, bentuk, atau pola khas referensi, digambar ulang (SVG/CSS) |
| `penekanan` | satu kata judul dengan `data-tekan` seperti di referensi |
| `pilihan` | `.f-pilihan`: keping; boleh berisi ikon atau foto kecil |
| `ringkasan` | `data-ringkas="<name isian>"`, mis. nota pesanan yang terisi sendiri |
| `langkah` | penunjuk tahap bergaya tema |
| `bentuk` | `data-bentuk`: bidang dengan bentuk tepi atau sudut khas (lengkung, miring, sobekan tiket) |

```html
<form data-form="pil" data-sentuhan="aset pilihan ringkasan">
  <div class="f-baris"><label for="nama">Nama pemesan</label><input id="nama" name="nama" required></div>
  <fieldset><legend>Rasa</legend><div class="f-pilihan">
    <label><input type="radio" name="rasa" value="Cokelat" required><span>Cokelat</span></label></div></fieldset>
  <p>Pesananmu: <b data-ringkas="rasa" data-kosong="belum dipilih"></b></p>
  <button type="submit">Pesan kue</button>
  <div data-sukses hidden><!-- aset + pesan sewarna tema --></div>
</form>
```

## Aset
Pakai aset proyek dulu. Tidak ada: gambar bentuk atau motif sendiri, atau minta foto ke user. Foto dan ilustrasi referensi tidak disalin. Jangan memaksakan gambar kalau mengganggu pengisian; di ponsel gambar mengecil atau pindah ke bawah judul.

## Tetap enak diisi
Label selalu tampak, isian minimal 44px dan huruf 16px, `type` dan `autocomplete` tepat, isian seperlunya. Jangan mengarang harga, kuota, atau testimoni di sekitar form. Data belum dikirim ke mana pun: layar berhasil tidak boleh menyatakan "terkirim", dan katakan itu ke user. Form tidak diberi animasi masuk. Warna blok dipasang pada `data-section`, bukan div pembungkus (`cek_wadah.py` menganggapnya card), kecuali referensi punya card: daftarkan seperti card lain.

Form mungil (satu isian, atau di footer) cukup ikut tema, tanpa kewajiban sentuhan.

Halaman admin atau kerja (`data-sidebar`): tetap ikut tema, tanpa kewajiban sentuhan; data dan aksi didahulukan.

## Periksa
`python SKILL_DIR/scripts/form.py cek <url>` (ikut dijalankan `cek_wadah.py`), lalu **lihat potretnya**: script tidak bisa menilai indah atau tidak. Periksa juga keping pilihan yang belum dipilih masih terlihat bisa diklik.
