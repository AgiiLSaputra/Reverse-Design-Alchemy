# Inovasi tanpa menambah card

Inovasi datang dari **susunan, huruf, gerak, dan perilaku**. Jumlah card tetap mengikuti referensi: section tanpa card di referensi tetap tanpa card.

## Analisis kecocokan tiap section
Sebelum menulis kode, isi satu baris per section di TEMA.md:

| Section | Referensi melakukan apa | Bentuk isi proyek | Pembaca mau apa | Dua pilihan | Dipilih dan alasannya |
|---|---|---|---|---|---|

Pilihan diambil dari sumbu di bawah, dan alasannya harus menyebut isi proyek. "Biar modern" bukan alasan.

## Sumbu inovasi (tidak ada yang butuh kotak baru)
- **Posisi:** tukar sisi, geser garis dasar, tidak simetris, judul menimpa gambar, gambar menyeberang batas section, kolom sempit melawan kolom lebar.
- **Huruf:** beda ukuran yang tegas antara judul dan isi, angka atau harga raksasa, campuran berat dalam satu judul, huruf garis luar, rata kiri yang konsisten.
- **Arah teks:** label tegak di tepi (`writing-mode: vertical-rl`), judul berlapis, teks mengikuti lengkung (SVG `textPath`). Vertikal hanya untuk label pendek.
- **Panggung gambar:** ukuran sangat besar, terpotong tepi layar dengan sengaja, berderet tumpang tindih, bayangan lantai.
- **Gerak** (batas dan caranya di animasi.md): satu koreografi masuk di hero; gambar bereaksi saat hover; deretan yang bisa digeser; perubahan yang mengikuti gulir. Hover 150-250ms, masuk 400-700ms sekali saja.
- **Perilaku:** pilihan di satu deretan mengganti gambar besar; harga berubah sesuai ukuran; sorotan berpindah mengikuti fokus.
- **Irama:** section padat lalu lega, tepi miring atau lengkung, satu blok warna penuh sebagai jeda.

## Titik awal per peran section
| Peran | Coba |
|---|---|
| hero | gambar besar keluar bingkai + judul bertingkat; atau judul raksasa di belakang benda lepas |
| deretan kategori | benda lepas + label, penanda terpilih bergerak; geser di ponsel. Tanpa card |
| promo / sorotan | ikut jumlah card referensi; bedakan lewat posisi gambar, skala harga, hover |
| cerita / keunggulan | teks dan gambar berselang arah, angka besar bila memang urutan |
| ajakan (banner) | blok selebar halaman, satu kalimat besar, benda menyeberang tepi atas |
| daftar panjang | baris dengan garis pemisah, harga rata kanan, pratinjau saat hover |
| galeri / video | satu besar + beberapa kecil, tanpa bingkai tambahan |
| footer | kolom teks polos, wordmark besar |

Satu halaman punya **satu** gestur andalan; section lain lebih tenang.

## Tanda desain buatan AI yang generik
Hindari, kecuali referensi memang memakainya:
- tiga card kembar berikon di atas; semua isi dibungkus kotak membulat berbayangan lembut; card di dalam card
- hero rata tengah dengan gumpalan gradasi; gradasi ungu-biru; kaca tanpa apa pun di belakangnya
- pil kecil "Baru" di atas setiap judul; label huruf besar berjarak di tiap section; nomor 01/02/03 untuk hal yang tidak berurutan
- semua elemen muncul memudar dari bawah; emoji sebagai ikon; lencana menutupi produk
- judul seperti "Rasakan Pengalaman Terbaik"; dua section berurutan dengan kerangka yang sama

## Tanpa referensi (brief-first)
1. Satu kalimat tesis visual dari dunia proyek (benda, gerak, atau tempatnya).
2. Tiga ciri pembeda, mis. "harga sebesar judul", "benda selalu terpotong tepi kanan", "garis pemisah, bukan card".
3. Palet dengan peran (latar, teks, satu aksen kuat) dan dua font yang kontras.
4. Peta section: kerangka tiap section berbeda dari tetangganya.
5. Card hanya kalau isinya memang satuan terpisah yang bisa diklik atau dibandingkan. Catat namanya di `"wadah"` pada token.json; `cek_wadah.py` menolak sisanya.
6. Uji tukar: kalau halaman masih cocok setelah nama proyek diganti, arahnya terlalu umum. Ulangi dari tesis.
