---
name: reverse-design-alchemy
description: 'Rekayasa balik desain dari referensi atau brief: komposisi per section, semua gambar termasuk yang kecil, mana foto tanpa latar (background dihapus otomatis) dan mana yang berlatar, satu foto yang terpotong beberapa bingkai (split image mask / hero kolase, plus sentuhan desain sendiri agar tidak jiplakan), subjek yang menyembul dari kotak/lingkaran (pop-out), card berwarna beda yang sebenarnya contoh hover/focus/terpilih, card bergradasi yang melebur ke latar, cahaya/glow latar yang menyambung antar section, font dicocokkan lewat pengukuran, penekanan kata (blok, jajar genjang, stabilo, coretan) mengikuti desain, lalu UI khas yang inovasinya lewat tata letak, huruf, dan gerak tanpa card tambahan atau tampilan generik buatan AI. Gunakan saat user memberi referensi, menyebut gaya desain, meminta halaman serasi, desain dari nol, beberapa halaman, atau redesign. Foto bertumpuk/berjejer otomatis bisa diklik atau digeser. Animasi masuk hanya di tempat yang cocok; form ikut tema.'
license: MIT
compatibility: 'Agent apa pun yang bisa membaca SKILL.md. Alur penuh butuh model yang bisa melihat gambar, bisa menjalankan perintah, Python 3 (Pillow, numpy, scipy), serta Playwright + Chromium. Opsional: rembg (hapus latar rumit), CairoSVG (preview SVG), internet (cocokkan font). Kalau ada yang tidak tersedia, ikuti references/agen.md.'
metadata:
  version: "2.9.0"
---

# Reverse Design Alchemy

**Konsepnya sama dengan referensi. Isinya dari proyek. Bukan jiplakan.**

Skill punya dua mode kerja:
- **Mode referensi:** bila user memberi screenshot/gambar, bentuk komposisi, proporsi, alur section, treatment gambar, dan ciri visual wajib diturunkan dari yang benar-benar terlihat. Jangan menggantinya dengan template favoritmu.
- **Mode brief-first:** bila user tidak memberi gambar, tetap rancang dari kebutuhan proyek dan arahan user. Buat satu arah desain yang jelas, alasan untuk tiap keputusan, dan ciri khas yang bukan kumpulan tren UI. Jangan meminta screenshot sebagai syarat.

Satu referensi cukup untuk semua halaman: pelajari bentuk desainnya sekali, wujudkan di halaman utama, lalu **halaman utama itu yang jadi acuan** semua halaman lain. Jangan minta referensi tambahan untuk halaman lain. Referensi menjawab "kelihatan dan tersusun seperti apa"; "isinya apa" dijawab oleh proyek user, dan kamu wajib menyumbang ide tanpa diminta.

Anggap user **bukan anak desain**. Putuskan sendiri hal-hal desain, tunjukkan hasilnya, lalu perbaiki dari komentarnya. Bicara dengan bahasa sehari-hari.

Skill ini membuat **tampilan** (front end) dengan data contoh. Login, database, dan pembayaran belum berfungsi; katakan ini saat menyerahkan hasil. Kalau user minta backend, itu pekerjaan terpisah setelah tampilan disetujui.

`SKILL_DIR` di bawah = folder tempat file SKILL.md ini berada.

## Jalan di agent mana pun
Skill ini tidak terikat satu agent atau model. Sebelum mulai:
- **Baca file ini sampai baris terakhir.** File ini panjang; kalau alat bacamu memotong, baca lanjutannya per bagian.
- `python` di semua contoh berarti Python 3 yang tersedia (`python`, `python3`, atau `py -3` di Windows). Kalau path `SKILL_DIR` berspasi, beri tanda kutip.
- Dari folder project, jalankan sekali `python "SKILL_DIR/scripts/cek_siap.py"` untuk tahu apa yang tersedia.
- **Tidak bisa melihat gambar, menjalankan perintah, membuka browser, mengakses internet, atau memakai alat tanya:** baca `SKILL_DIR/references/agen.md` dan pakai jalur cadangannya. Jangan berpura-pura sudah melihat gambar atau menjalankan script. Yang tidak diperiksa script dilaporkan "belum diperiksa", bukan "lolos".

## Aturan yang paling sering dilanggar
1. **Card mengikuti referensi.** Section yang di referensi tanpa card tetap tanpa card, termasuk saat berinovasi (references/inovasi.md).
2. **Perlakuan foto mengikuti slot referensi.** Slot tanpa latar: hapus latar aset proyek tanpa menunggu disuruh, dan taruh tanpa kotak. Slot berbingkai: latar dipertahankan. Kolase kotak besar-kecil yang isinya menyambung adalah **satu foto** (`JENDELA`), bukan beberapa foto plus garis. Subjek tanpa latar yang menyembul dari kotak atau lingkaran adalah `TIMBUL`, bukan ilustrasi 3D (references/aset.md).
3. **Satu item yang tampil beda dari saudaranya adalah contoh hover/focus/terpilih**, bukan jenis card baru (references/state.md).
4. **Font diukur, bukan ditebak.** Jalankan `cocok_font.py` untuk judul, isi, dan huruf aksen sebelum menulis CSS. Jangan memilih font dari ingatan (references/font.md).
5. **Penekanan kata mengikuti desain, tanpa bawaan.** Kotak latar, jajar genjang, stabilo, lingkaran, huruf lain, atau garis bawah, sesuai bentuk di referensi (references/penekanan.md).

**Hero atau kolase satu foto banyak bingkai:** baca `SKILL_DIR/references/hero-jendela.md` **sebelum menulis kode**. Jalankan `bingkai.py ambil`, ikuti resep yang dicetaknya, arahkan kolase ke posisi judul (jangan asal dicermin), dan tambahkan minimal 2 sentuhan desainmu sendiri. Jangan menebak bentuk hero dari ingatan.

6. **Card yang memudar tetap memudar.** Card yang di referensi terang di satu sisi lalu hilang ke latar memakai warna **tembus** hasil `lebur.py kartu`, bukan hex pekat. Warnanya otomatis mengikuti latar hasil.
7. **Cahaya latar milik halaman, bukan milik section.** Glow atau gradasi di posisi mana pun, di latar gelap maupun terang, dibuat di satu lapisan sehalaman (`lebur.py cahaya`) dan section dibiarkan transparan. Jangan menaruh `radial-gradient` di tiap section: cahayanya terpotong jadi garis lurus (references/lebur-cahaya.md).
8. **Foto bertumpuk atau berjejer bisa diganti, tanpa disuruh.** Tumpukan bisa diklik, deretan bisa digeser, foto kecil mengganti foto besar. Kenali dengan `ganti_foto.py saran` dan mata, catat di `ganti_foto` pada bedah.json, pakai `assets/ganti-foto.js` (references/ganti-foto.md). Hiasan dan `JENDELA` tetap diam.
9. **Animasi masuk diputuskan per section, tidak semuanya bergerak.** Tiap `data-section` punya `data-anim`/`data-urut`, atau `data-diam="alasan"`. Menu, form, tabel, footer, bacaan panjang, dan layar kerja diam (references/animasi.md).
10. **Form ikut tema, bukan bawaan browser atau template.** Gaya isian dan susunan diambil dari referensi, dengan aset atau motif (references/form.md).

Aturan 9-10 diperiksa `animasi.py cek` dan `form.py cek` (ikut dijalankan `cek_wadah.py`). Aturan 8 diperiksa `cek_bedah.py` dan `ganti_foto.py cek` (ikut dijalankan `cek_wadah.py`). Aturan 6-7 diperiksa `lebur.py cek` (ikut dijalankan `cek_wadah.py`). Aturan 1-3 diperiksa `cek_bedah.py`, `cek_state.py`, dan `cek_wadah.py`; aturan 4-5 oleh `cek_daftar.py` dan `cek_konsisten.py`. Belum selesai selama salah satunya BELUM LOLOS.

## Kebebasan desain
Konsep dan tema diambil penuh dari referensi. Urutan yang menang:
1. Permintaan user.
2. Apa yang ada di referensi. Nomor, label pil, gradasi, header besar, ilustrasi, panah, coretan, elemen yang saling menimpa atau keluar bingkai: kalau ada di referensi, **boleh dan sebaiknya dipakai**.
3. Inovasimu, sebagai variasi di dalam konsep referensi.

Tabel dan saran di file ini titik awal, bukan larangan. Yang tetap wajib:
- teks terbaca dan tombol bisa diklik, di desktop dan ponsel;
- tidak ada yang rusak (gambar, link, geser samping) dan semua halaman yang diminta jadi;
- merek, logo, teks, foto, dan ilustrasi referensi tidak disalin;
- testimoni, rating, jumlah pengguna, dan fakta lain tidak dikarang;
- bentuk sidebar panel admin ditanyakan dulu.

## Arti inovasi: konsepnya sama, bukan jiplakan
Taruh hasil di sebelah referensi. Orang awam harus bisa bilang "ini satu konsep", tetapi tidak bilang "ini jiplakan".

| Harus sama (konsep) | Harus beda (inovasi) |
|---|---|
| komposisi tiap section: apa yang besar, di sisi mana, apa menimpa apa | subjek, ilustrasi, foto, teks, dan data, dari dunia proyek |
| skala judul, subjek, dan card terhadap halaman | wujud motif (referensi jalan liburan, hasil jalan kota dengan penanda lokasi) |
| alur antar section: bentuk tepi, irama gelap dan terang, elemen penyeberang | detail: arah dicermin, jumlah card, urutan section, interaksi, ide andalan |
| gaya gambar (ilustrasi tetap ilustrasi) dan kepadatan hiasan | |

Hero ilustrasi besar yang berubah jadi foto dalam kotak, atau panel bertumpuk yang jadi deretan card biasa, berarti **konsepnya hilang**. Susunan, gambar, dan detail yang sama persis dengan teks diganti berarti **jiplakan**.

## Batas folder skill dan folder proyek
- Saat skill **dipakai untuk mengerjakan website**, jangan membuat, mengubah, atau menghapus file di dalam `SKILL_DIR` (SKILL.md, scripts, references). Kalau script gagal, laporkan; jangan mengubah skill diam-diam. Semua hasil proyek disimpan di folder project: `TEMA.md` di akar project, sisanya di `.tema/`. Jalankan script dari akar folder project.
- **Pengecualian:** bila pemilik skill secara eksplisit meminta skill ini diperbarui, dia sedang meminta perubahan pada `SKILL_DIR`. Dalam tugas itu, edit file skill/script/reference yang relevan, uji hasilnya, dan jangan menerapkan larangan baca-saja di atas.

## Aturan wajib: semua halaman yang diminta harus jadi
Skill ini untuk membuat **banyak halaman dari satu referensi**. Referensi berupa satu jenis halaman bukan alasan untuk hanya membuat jenis itu.

1. Sebelum menulis kode, catat **setiap** halaman yang diminta (dari pesan user dan PRD) di tabel Rencana isi dan di `"halaman"` pada `.tema/token.json`.
2. Dua halaman atau lebih diminta: **bangun semuanya dalam giliran ini**. Jangan berhenti setelah halaman pertama untuk minta komentar atau izin lanjut. Satu pengecualian: kalau ada panel admin dan bentuk sidebarnya belum dijawab, tanyakan itu **sebelum** menulis kode (lihat Panel admin).
3. "Semua halaman", "lengkap", atau "fullstack" tanpa daftar: tentukan sendiri daftarnya dari kebutuhan proyek, mencakup halaman memperkenalkan, menjelajah, dan mengurus yang relevan, lalu bangun semuanya.
4. Belum selesai selama masih ada halaman di daftar yang belum ada, masih kosong, atau hanya bertuliskan "segera hadir". Halaman tidak boleh dihapus dari daftar supaya lolos cek.
5. Kalau benar-benar terpaksa berhenti, sebutkan halaman mana yang sudah jadi dan mana yang belum. Jangan bilang selesai.

## Alur
1. Kumpulkan bahan dan pahami permintaan. Ada panel admin: tanyakan bentuk sidebarnya.
2. Mode referensi: analisis screenshot dan bedah per elemen. Mode brief-first: tetapkan tesis visual dan rencana komposisi dari kebutuhan proyek.
3. Tulis TEMA.md dan `.tema/token.json`.
4. Susun rencana isi dan inovasi.
5. Bangun halaman pertama, cocokkan temanya dengan referensi, dan periksa sendiri.
6. Bangun semua halaman lain yang diminta, lalu tunjukkan hasilnya.
7. Periksa konsistensi sebelum bilang selesai.

## 1. Kumpulkan bahan
- Gambar referensi (biasanya di `referensi/`), permintaan, PRD, fitur, aset.
- Tanya hanya dua hal: proyeknya tentang apa (kalau tidak tahu), dan bentuk sidebar panel admin (**wajib** kalau ada panel admin, lihat Panel admin). Hal lain putuskan sendiri dan sebutkan asumsinya.
- Referensi lebih dari satu dan bentrok: pilih satu acuan utama, sebutkan yang mana dan alasannya. User boleh mengganti.
- `TEMA.md` sudah ada dan tidak ada referensi baru: pakai itu, lompat ke langkah 4. Kalau belum ada `.tema/bedah.json` (proyek dari versi lama), buat dulu sekali (lihat Bedah per elemen).
- Kalau user memberi gambar referensi tetapi gambarnya tidak bisa dibuka/dilihat, katakan terus terang dan jangan mengarang detailnya. Jika user memang tidak memberi gambar, pakai **Mode brief-first**; jangan berhenti hanya karena tidak ada screenshot.

### Susun dari isinya
Untuk tiap halaman atau tampilan, jawab: apa yang ditampilkan, dan user mau apa dengannya?

| Isinya | Susunan awal |
|---|---|
| Memperkenalkan sesuatu | hero, nilai, bukti yang benar ada, ajakan |
| Kumpulan item bergambar | grid, daftar baris, galeri bebas, atau kartu—pilih dari kepadatan dan struktur referensi |
| Banyak data dibandingkan | tabel, baris perbandingan, atau panel berdampingan dengan pencarian dan aksi |
| Angka dan tren | grafik dengan judul yang menjelaskan, ringkasan |
| Satu item | gambar, informasi, aksi utama |
| Mengisi sesuatu | form bertahap, ringkasan, konfirmasi |
| Milik pengguna | profil, riwayat, pengaturan |
| Mengelola | navigasi, aksi utama di dekat judul, data utama mudah dipindai tanpa menambah kotak dekoratif |

Tabel ini titik awal. Kalau tidak ada yang cocok, susun dari kebutuhan user. Sertakan keadaan memuat, kosong, dan error yang relevan. Kalau user hanya minta satu komponen, buat itu saja.

Untuk **Mode brief-first**, lewati analisis screenshot, `lembar.py`, `tepi.py`, `foto.py`, `ukur.py`, `cocok_font.py`, dan `cek_bedah.py`. Font dipilih dari karakter proyek dengan alasan, dan penekanan kata dipilih lewat tabel di penekanan.md. Tetap buat TEMA.md, peta aset, keputusan layout, token, dan alasan desain. Labeli pilihan yang berasal dari brief sebagai `ARAHAN`, keputusan hasil pertimbangan sebagai `REKOMENDASI`, dan hal yang belum punya dasar sebagai `TEBAKAN`. Jangan membuat-buat `bedah.json` seolah-olah ada referensi.

### Konsep dibawa ke halaman utama
Halaman utama (dan halaman yang diberi referensi khusus) memakai konsep tiap section referensi, **walaupun bidang proyeknya beda**. Terjemahkan peran visualnya, bukan memindahkan bentuk generik. Kalau referensi punya hero ilustrasi besar, pertahankan gestur ilustrasinya; kalau referensi memakai tipografi dan ruang kosong tanpa card, hasil juga jangan diberi card. Halaman lain mengikuti halaman pertama, lihat langkah 6.

- Tiap konsep di `konsep_section` muncul di hasil. Yang benar-benar tidak berguna bagi proyek boleh dilepas dengan alasan.
- Urutan section boleh disesuaikan dengan cerita proyek. Section tambahan boleh, dengan konsep yang sama.
- **Jangan menambahkan card jika referensi tidak menggunakan card.** Jangan mengubah teks, gambar kecil, daftar, atau area berwarna menjadi card hanya karena lebih mudah dibuat. Pertahankan bentuk aslinya: teks bebas, baris, grid tanpa panel, pemisah garis, blok full-bleed, komposisi foto, atau ruang kosong.
- **Permintaan user menang.** "Mirip persis" berarti ikuti sedekat mungkin, yang beda hanya isinya. "Ambil warnanya saja" berarti hanya warna.
- Kalau ada beberapa referensi, gaya tetap dari satu acuan utama.
- Nama merek, logo, teks, foto, dan ilustrasi referensi tidak disalin.
- Beri tahu user dalam satu kalimat: konsep apa yang dipertahankan dan apa yang dibuat beda.

### Menerjemahkan gaya ke jenis halaman lain
Bawa warna, font, sudut, border, bayangan, tekstur, gaya ikon, dan **bentuk tepi antar blok warna**. Susunannya ikuti isi halaman tujuan. Pindahkan komponen berdasarkan **perannya**: komponen penonjol isi tetap jadi penonjol isi, tombol utama tetap untuk aksi utama, label kecil tetap jadi penanda.

Di layar kerja hiasan biasanya lebih tenang supaya data terbaca, tetapi ciri referensi tetap kelihatan (bentuk, motif, ilustrasi di header atau keadaan kosong). Sebaliknya, judul dan ornamen diperbesar dari token yang ada. Bagian yang tidak ada padanannya di referensi diturunkan dari token dan diberi label TEBAKAN. Referensi yang bukan website boleh; bagian tebakannya lebih banyak, jadi bilang begitu.

## 2. Analisis
1. Lihat gambar utuh dulu, lalu pecah jadi potongan yang diperbesar:
   `python SKILL_DIR/scripts/lembar.py referensi/a.png --sisi 360 --maks 80 --skala 5` (tambahkan `--persen` kalau ada latar mockup).
   **Buka peta dan semua potongan**, satu per satu. Jangan hanya melihat thumbnail utuh. Catat juga elemen kecil: foto mini, avatar, thumbnail produk, logo, ikon, stiker, badge, label, panah, dekorasi, dan teks kecil. Jika satu detail belum jelas, potong lokasi itu lagi dengan `potong.py --persen ... --skala 5` sampai bentuknya dapat dikenali. Jangan menyimpulkan bahwa area kecil itu card hanya karena detailnya belum terbaca.
   Untuk setiap potongan, catat di Daftar periksa (TEMA.md): motif dan coretan, ikon, aset foto, perlakuan foto (tone, crop, bingkai, subjek keluar bingkai, lapisan), border, bayangan, tekstur latar, tombol, dan badge. Catat yang terlihat; bagian kabur diberi `tidak jelas`, bukan ditebak.
2. **Temukan semua gambar, termasuk yang kecil:** `python SKILL_DIR/scripts/deteksi_aset.py referensi/a.png`. Buka semua lembarnya, baca `SKILL_DIR/references/aset.md`, tetapkan perlakuan tiap slot, dan pilah setiap nomor ke `slot_aset` atau `bukan_aset`.
3. **Kelompokkan deretan sejenis** (card, menu, tab) dan cari anggota yang tampil beda. Baca `SKILL_DIR/references/state.md`, isi `kelompok`.
   Sesudah `slot_aset` terisi: `python SKILL_DIR/scripts/ganti_foto.py saran`, lalu putuskan mana foto yang bisa diklik atau digeser (references/ganti-foto.md). Jangan menunggu user menyuruh.
4. Tentukan batas halaman di referensi. Latar presentasi mockup (mis. abu-abu di sekeliling desain) bukan bagian desain.
5. **Klasifikasikan struktur sebelum memberi nama komponen.** Untuk tiap section dan kelompok elemen, bedakan: section selebar halaman, blok warna, komposisi editorial, baris/list, grid tanpa panel, card, gambar bebas, elemen overlay, dan dekorasi. Card bukan sinonim untuk semua kotak atau kelompok konten. Area warna yang menempel ke tepi halaman bukan card. Thumbnail bukan card. Warna mencolok bukan bukti bahwa elemen itu card.
6. Untuk tiap section, bandingkan tepi kiri dan kanannya dengan tepi halaman tadi:
   - menempel di kedua tepi = **selebar halaman**, walaupun sudutnya membulat atau punya border
   - ada jarak di kedua sisi **dan** section punya bidang permukaan tersendiri (warna/border/bayangan) = kemungkinan **card**. Jika hanya isi dibatasi `max-width` sementara latarnya menyatu dengan halaman, itu bukan card.
   Catat juga sudut mana yang membulat (atas, bawah, semua, tidak ada). Kalau ragu, potong dan perbesar tepinya.
   Lalu cari bentuk tepi di tiap pergantian warna:
   `python SKILL_DIR/scripts/tepi.py referensi/a.png`
   Lihat potongannya dan catat di `tepi_section` (references/bedah.md). Bentuk tepi ikut tema walaupun urutan section beda: blok gelap yang di referensi membulat atau miring **tidak boleh** jadi kotak bertepi lurus di hasil.
7. Buat grid bantu supaya koordinat komponen tidak asal:
   `python SKILL_DIR/scripts/potong.py referensi/a.png --grid`
8. Tentukan kotak tiap komponen yang benar-benar ada dalam persen (`x,y,lebar,tinggi`): button, input, navigasi, badge, tabel, gambar, dan card bila memang card. Sisakan sedikit latar di keempat sisi komponen.
9. Potong dan lihat hasilnya:
   `python SKILL_DIR/scripts/potong.py referensi/a.png --persen 10,20,30,18 --nama detail-kecil --skala 5`
10. Kalau potongan meleset, perbaiki kotaknya sebelum mengukur.
11. Ukur dari gambar asli, bukan dari potongan yang sudah diperbesar:
   `python SKILL_DIR/scripts/ukur.py referensi/a.png --persen 10,20,30,18`
12. Cocokkan angka dengan yang kamu lihat. Kalau bertentangan, atau script menulis `null`, jangan pakai angkanya. Beri label TEBAKAN. Kaca, blur, gradien, tekstur, dan bayangan keras (offset pekat) sering salah terukur.
13. **Cocokkan font.** Baca `SKILL_DIR/references/font.md`, lalu jalankan untuk tiap peran (`judul` dan `isi` wajib, `aksen` kalau ada huruf lain), dengan teks disalin persis dari referensi:
    `python SKILL_DIR/scripts/cocok_font.py cari --peran judul --ref referensi/a.png --persen 14,17,50,8 --teks "<tulisan satu baris di kotak itu>"`
    Buka `.tema/font/<peran>-huruf.png` dan `-banding.png`. Pakai peringkat 1 (font, berat, dan letter-spacing), atau ganti dengan `pilih` beserta alasannya. Keyakinan `sedang` atau `rendah` disampaikan ke user sebagai font pengganti yang mirip. Lanjut tanpa menunggu. Kalau script gagal (mis. tanpa internet), katakan font belum dicocokkan; jangan mengaku sama.
14. **Skala dan jarak.** Ukur judul, teks isi, jarak antar section, dan padding sebagai persen lebar halaman:
    `python SKILL_DIR/scripts/skala.py referensi/a.png --halaman 10,7,49,93 --kotak judul=15,12,40,5 --kotak teks=12,21,18,3 --rapatkan judul --rapatkan teks --jarak judul:teks`
    Pakai `--padding luar:dalam` untuk padding. Kotak `--rapatkan` harus berlatar polos; ukur satu baris saja untuk ukuran huruf. Angka ini tinggi huruf yang terlihat, bukan `font-size`: samakan tampilannya, jangan salin angkanya mentah.

### Bedah setiap foto
Potongan lembar bisa membelah foto, jadi tiap foto di referensi dilihat utuh lagi. Tentukan kotaknya (bantu dengan `potong.py --grid`), lalu:

`python SKILL_DIR/scripts/foto.py referensi/a.png --foto hero=10,12,40,30 --foto profil=60,50,20,18`

Buka semua berkas di `buka_semua` (utuh beserta sekelilingnya, lalu bagian yang diperbesar). Isi satu baris per foto di tabel Daftar periksa foto:
- **Warna dan tone:** hitam putih atau berwarna, terang, kontras, hangat atau dingin, butiran. Angka script hanya petunjuk; kalau bertentangan dengan yang terlihat, yang terlihat menang.
- **Sambungan (kalau bingkainya lebih dari satu):** ikuti bahu, lengan, dan garis latar melewati tiap celah. Menyambung berarti satu foto (`JENDELA`); ambil bentuknya dengan `bingkai.py ambil` dan ikuti resepnya (references/hero-jendela.md).
- **Bentuk potongan:** kotak, sudut membulat, lingkaran, pil, bentuk bebas, atau latar dihapus.
- **Bingkai dan bayangan:** tebal, warna, dan arah.
- **Lapisan di atasnya:** gradien, blok warna, stiker, coretan, teks.
- **Posisi subjek:** letak di bingkai, jarak pandang (dekat atau jauh), bagian yang keluar bingkai.
- **Arah cahaya:** dari mana, keras atau lembut.

Yang tidak ada ditulis `tidak ada`; yang tidak bisa dipastikan `tidak jelas`, jangan dikarang. Foto dan orangnya tidak disalin, yang diambil perlakuannya: terapkan pada foto milik user dengan CSS (`filter`, `mix-blend-mode`, `border-radius`, `clip-path`). Kalau fotonya belum ada, pakai tempat bertanda dengan rasio yang sama.

### State interaksi dan bedah per elemen
Baca `SKILL_DIR/references/bedah.md` dan isi `.tema/bedah.json`: header, navigasi, hero, jenis card yang benar-benar berbeda, button, input, badge, footer, judul section, ikon, gambar, serta `konsep_section` (dengan `wadah`), `slot_aset`, dan `kelompok`. Catat bentuk, warna, sudut, border, bayangan, anatomi, posisi, dan state.

Referensi statis memamerkan state lewat satu item yang tampil lain, biasanya tanpa kursor. **Terapkan sebagai state pada komponen yang sama**; jangan menunggu bukti kursor, dan jangan jadikan card kedua atau warna tetap. Aturan memutuskan `sorot`, `terpilih`, atau `varian` ada di `SKILL_DIR/references/state.md`.

Istilahnya jangan tertukar: `hover` (pointer di atas), `focus-visible` (fokus keyboard), `active/pressed` (sedang ditekan), `selected/current` (tetap terpilih), `expanded/open`, `disabled`.

`python SKILL_DIR/scripts/cek_bedah.py`

Warna yang tidak ditemukan di kotaknya berarti kamu menebak: ukur ulang. Buka `.tema/bedah/*.png` untuk memastikan kotaknya tepat.

### Material permukaan: padat, kaca, atau transparan
Periksa setiap permukaan yang benar-benar memiliki bidang latar (card, chip, bar, navigasi, atau panel) ketika berada di atas foto, warna, atau bentuk. Jangan memaksa semua elemen menjadi card. Perbesar dengan `potong.py ... --skala 5`, lalu tentukan:
- **Padat:** yang ada di belakangnya tidak terlihat sama sekali.
- **Kaca:** warna atau bentuk di belakangnya masih tembus tetapi kabur, biasanya bergaris tepi tipis yang terang.
- **Transparan:** tembus dan tetap tajam.
- **Lebur:** tanpa garis tepi, tembus dan memudar sampai tidak terlihat di satu sisi. Ukur dengan `lebur.py kartu`, bukan `ukur.py` atau `ruang.py`.

Tulis hasilnya di kolom Lapisan di atasnya dan di bagian Komponen TEMA.md. Kalau kaca, isi `"kaca": true` di token.json dan beri elemennya `data-kaca`. Warna dan arah gradasinya **diukur dari referensi** (`ruang.py ukur`, lihat ruang-kaca.md); di latar terang polos, putih tembus saja tampak sebagai putih polos. Contoh di bawah hanya untuk kaca di atas foto yang memang putih rata:

```css
background: rgba(255, 255, 255, 0.6);   /* 0.55-0.75; di atas 0.85 sudah tampak padat */
-webkit-backdrop-filter: blur(14px) saturate(1.4);
backdrop-filter: blur(14px) saturate(1.4);
border: 1px solid rgba(255, 255, 255, 0.7);
```
Kaca hanya terlihat kalau di belakangnya ada foto atau warna. Induk yang memakai `opacity` di bawah 1 atau `filter` membuat blur tidak menjangkau foto di luar induk itu. Card boleh menimpa foto seperti di referensi, asal wajah tidak tertutup. Teks di atas kaca memakai warna teks utama, bukan abu muda, dan harus tetap terbaca di bagian foto yang paling ramai.

**Card melayang, miring, mengorbit, atau permukaannya bergradasi/berkaca** (kesan 3D): baca `SKILL_DIR/references/ruang-kaca.md` **sebelum menulis kode**, lalu ukur dengan `ruang.py`. Card putih datar bukan pengganti kaca bergradasi. Jawab di `bedah.json`: `"ruang": "ada"` atau `"tidak"`.

### Card melebur dan cahaya latar
Lihat potongan yang diperbesar: apakah satu sisi atau sudut card (arah mana pun) **hilang** ke latar, dan apakah warna latar berubah lembut (cahaya, bercak pastel, gradasi), baik di referensi gelap maupun terang? Kalau ya untuk salah satunya, baca `SKILL_DIR/references/lebur-cahaya.md` **sebelum menulis kode**, lalu:

`python SKILL_DIR/scripts/lebur.py cahaya referensi/a.png`
`python SKILL_DIR/scripts/lebur.py kartu referensi/a.png --kartu <nama-komponen>=x,y,w,h`

Di `bedah.json`: `"cahaya": "ada"` atau `"tidak"`, dan `"material": "lebur"` pada card yang memudar.

### Peta aset proyek
Inventaris aset proyek sebelum memasang gambar:

`python SKILL_DIR/scripts/inventaris_aset.py public src/assets assets images`

Sebut hanya folder yang benar-benar ada; kalau tidak ada aset lokal, catat itu dan lanjutkan. Buka semua `.tema/aset/lembar-aset-*.png`, dan periksa pemakaian aset di JSX/TSX/HTML/CSS supaya tidak ada yang terlewat.

Lalu pasangkan tiap aset dengan slot referensi (`SKILL_DIR/references/aset.md`). **Slot yang menentukan, bukan nama atau format file:**
- slot `LEPAS`/`LEPAS_ALAS`/`TIMBUL`/`TEMBUS` dan file masih berlatar: jalankan `python SKILL_DIR/scripts/hapus_latar.py <file>`, buka `*-cek.png`, pakai hasilnya. Tidak perlu bertanya; file asli tidak tersentuh.
- slot `BINGKAI`/`LATAR`/`JENDELA`: latar dipertahankan.
- Mode brief-first: tentukan perlakuan tiap slot sendiri saat merancang, dengan aturan yang sama.

## 3. Tulis TEMA.md
Tiap nilai diberi label:
- `DIUKUR` dari script dan cocok dengan pengamatan
- `TERLIHAT` jelas di gambar (sebut bagian mananya)
- `TEBAKAN` diturunkan karena tidak ada di referensi

```markdown
# Tema: <nama>
Acuan utama: referensi/a.png

## Rencana isi
| Halaman | Section | Kebutuhan pembaca yang dijawab | Bentuk | Asal (referensi atau baru) | Pembuka halaman |
|---|---|---|---|---|---|

## Daftar periksa referensi
| No. potongan | Detail gaya yang terlihat | Di hasil: sama, beda, atau sengaja tidak dipakai | Alasan atau perbaikan |
|---|---|---|---|

## Daftar periksa foto
| Foto | Warna dan tone | Bentuk potongan | Bingkai dan bayangan | Lapisan di atasnya | Posisi subjek | Arah cahaya | Di hasil | Alasan atau perbaikan |
|---|---|---|---|---|---|---|---|---|

## Peta aset
| ID/file | Slot dan perlakuan | Ukuran dan rasio | Keadaan file | Tindakan (pakai, hapus latar, minta foto) | Lokasi pakai | Crop/posisi |
|---|---|---|---|---|---|---|---|

## State interaksi referensi
| Elemen | Normal | Hover | Focus-visible | Active/pressed | Selected/current | Expanded/open | Disabled | Bukti dan keyakinan |
|---|---|---|---|---|---|---|---|---|

## Keputusan layout per section
| Section | Struktur asli | Hierarki visual | Pola yang dipakai | Perubahan saat mobile | Interaksi | Alasan |
|---|---|---|---|---|---|---|

## Arahan gambar
Tempat gambar di hasil beserta subjek, bingkai, rasio, dan perlakuannya (references/arahan-gambar.md).

## Identitas desain
Inilah yang membuat halaman apa pun terasa satu proyek:
- bentuk dasar (mis. pil, kotak tajam, sudut campur) dan dipakai di elemen apa
- komposisi (simetris atau tidak, cara elemen saling menimpa, lega atau padat)
- cara memberi penekanan (warna aksen, blok, ukuran huruf)
- cara memperlakukan gambar (potongan, bingkai, latar)

## Konsep per section
| Konsep referensi | Tetap sama | Isi dari proyek | Dibuat beda |
|---|---|---|---|

## Penerapan per jenis halaman
| Jenis halaman | Hiasan | Yang tetap | Yang disesuaikan |
|---|---|---|---|
| Halaman utama | penuh | identitas desain | komposisi mengikuti cerita proyek |
| Halaman pendukung (tentang, kontak) | sedang | identitas desain | tanpa hero, isi langsung terlihat |
| Menjelajah (katalog, daftar, detail) | sedang | identitas desain | isi lebih rapat, hiasan di judul dan tepi |
| Mengurus (admin, akun, form) | sedikit | identitas desain | data dan aksi didahulukan |

## Karakter
2-3 kalimat: apa yang membuat desain ini terasa khas. Sebut 3 ciri yang wajib ada.

## Bentuk section
| Section | Lebar | Sudut membulat | Latar dan border | Label |
|---|---|---|---|---|
| Header/hero | penuh / panel / card / komposisi bebas | ... | ... | TERLIHAT |

## Skala dan jarak
Ukuran judul, teks isi, jarak antar section, dan padding dalam persen lebar halaman, beserta nilai CSS-nya (pakai `clamp()`, teks isi tetap terbaca di ponsel).

## Motif khas
Coretan, panah, garis miring, stiker, elemen yang saling menimpa, pita berjalan. Untuk tiap motif: bentuk persis (arah, sudut, jumlah garis), ukuran relatif terhadap judul, tempat menempel, dan apa yang ditimpa. Tandai mana yang wajib di semua halaman. Motif boleh menimpa, keluar bingkai, atau menyeberang section seperti di referensi, asal teks tetap terbaca, tombol bisa diklik, dan wajah tidak tertutup.

## Token
Warna (latar, permukaan, teks, aksen, border), font, skala ukuran, spasi,
sudut, border, bayangan, tekstur, ikon, gerak. Tulis sebagai CSS variable.

## Komponen dan state
Hanya komponen yang benar-benar dibutuhkan. Catat button, permukaan/card bila ada, input, navigasi, tabel/list, badge, modal, keadaan kosong/error, serta state `hover`, `focus-visible`, `active`, `selected`, `expanded`, dan `disabled`. Jangan menambah entri card jika yang terlihat hanya state dari komponen yang sama.

## Ikon
viewBox, tebal garis, ujung dan sambungan garis, isi atau garis, daftar ikon.

## Suara teks
3 kata sifat, sapaan (kamu/Anda), contoh judul, tombol, dan pesan kosong.

## Font
Tiap peran: font, berat, letter-spacing, skor, dan keyakinan dari `.tema/font.json`.

## Penekanan kata
Gaya, alasan dari referensi atau desain, warna, dan tempatnya.
```

Semua nilai harus lewat token CSS variable, supaya ganti sekali berlaku di semua halaman. Salin nilai yang sama ke `.tema/token.json` untuk dicek script:

```json
{
  "warna": ["#111418", "#f4f1ea", "#ff5a1f"],
  "font": ["<font judul>", "<font isi>"],
  "penekanan": ["<gaya dari penekanan.md>"],
  "penekanan_alasan": "<apa di referensi atau desain yang membuatnya cocok>",
  "sudut": ["0px", "12px", "pill"],
  "bayangan": ["4px 4px 0 #111418"],
  "motif_wajib": ["nama-motif"],
  "halaman": ["/", "/halaman-2", "/halaman-3"],
  "halaman_kerja": ["/halaman-3"],
  "sidebar_admin": "<bulat atau kotak, sesuai jawaban user>",
  "sidebar_jawaban": "<kalimat jawaban user, disalin>"
}
```

`warna` memuat semua warna latar, teks, dan border, termasuk putih dan hitam kalau dipakai. `font` memuat nama keluarga saja, hasil `cocok_font.py`. `penekanan` memuat gaya `data-tekan` yang boleh dipakai; `[]` kalau tanpa penekanan. `pill` berarti sudut bulat penuh. `sidebar_admin` dan `sidebar_jawaban` hanya untuk proyek berpanel admin, dan hanya diisi **setelah** user menjawab. `kaca` diisi `true` hanya kalau referensi memakai kaca. `halaman` berisi alamat setiap halaman yang harus jadi, halaman utama paling depan; script cek membuka semuanya. `motif_wajib` berisi motif yang harus muncul di setiap halaman; tandai elemennya dengan `data-motif="nama-motif"`. Warna, sudut, atau bayangan baru hasil inovasi boleh; tambahkan ke token supaya dipakai seragam.

TEMA.md adalah catatan kerja. Jangan minta user membacanya; langsung lanjut ke rencana isi. Kalau user ingin melihat atau mengubahnya, silakan.

## Ikon, label, dan nomor
- Ikon mengikuti gaya referensi (garis atau isi, tebal, ujung, warna, emoji pun boleh kalau referensi memakainya). Buat SVG inline yang seragam dan simpan di satu tempat. Artinya tetap dikenali (cari = kaca pembesar); tombol berikon saja diberi `aria-label`.
- Label, chip, badge, nomor section, dan angka besar dipakai kalau referensi memakainya atau kalau membantu pembaca. Bentuknya mengikuti referensi dan boleh dikembangkan (jalur tahap, ikon per status, stiker).
- Status tetap bisa dibedakan tanpa warna.

## Sentuhan detail
Jumlahnya tidak dibatasi: ornamen, tekstur, bentuk latar, huruf raksasa samar, hover, transisi, parallax ringan, ilustrasi bergerak. Pilih yang terasa lahir dari referensi. Animasi masuk mengikuti references/animasi.md. Matikan gerak saat `prefers-reduced-motion`.

## Gambar dan ilustrasi
- Baca `SKILL_DIR/references/arahan-gambar.md` dan isi bagian Arahan gambar di TEMA.md: gambar apa yang cocok dengan tema ini untuk **proyek ini**.
- **Referensi berilustrasi, hasilnya juga berilustrasi.** Buat ilustrasi sendiri (SVG) yang kaya dan berasal dari dunia proyek: lapisan depan, tengah, dan latar, benda atau tokoh, gradasi dan bayangan sesuai gaya referensi, bagian yang keluar bingkai atau menyeberang section. Ikon yang diperbesar atau foto di dalam kotak bukan pengganti ilustrasi. Kalau SVG-mu belum sekelas referensi, katakan jujur dan beri user prompt gambar AI siap pakai untuk tiap tempat.
- Referensi berfoto: **minta foto user dulu**, sekali, sambil menyebut foto yang dibutuhkan. Jangan menunggu jawabannya untuk bekerja: pasang tempat foto yang ditandai jelas dengan bentuk potongan sesuai tema.
- Periksa setiap gambar di hasil potret: tidak ada garis nyasar, bagian terpotong janggal, atau bentuk yang tidak dikenali.

## Teks
Teks generik membuat desain bagus pun terasa hambar.
- Tulis dari proyeknya: nama, barang, aktivitas, dan orang yang memakainya.
- Tulis untuk pembaca halaman itu. Halaman publik bicara ke pengunjung; petunjuk mengelola isi hanya ada di halaman pengelola, kecuali user memintanya.
- Angka yang berupa klaim (jumlah pengguna, rating) hanya dari user, atau diberi tanda "Data contoh".
- Judul menyebut hal konkret tentang proyek itu, bukan pujian umum. Fakta di judul harus benar.
- Uji: kalau judul masih cocok dipindah ke proyek lain, tulis ulang.
- Tombol menyebut hasilnya, bukan "Submit" atau "Klik di sini".
- Pesan kosong dan error memberi tahu langkah berikutnya.
- Nada ikut tema dan jenis halaman; layar kerja ringkas dan jelas.
- Jangan mengarang testimoni, rating, jumlah pelanggan, penghargaan, atau janji yang tidak diberikan user. Data contoh untuk daftar dan tabel boleh, beri tanda "Data contoh".

## Penekanan kata penting
**Tidak ada gaya bawaan**, termasuk garis bawah. Baca `SKILL_DIR/references/penekanan.md` sebelum memilih:
1. Referensi membedakan kata tertentu: pakai bentuk, arah, tebal, dan warna yang sama (catat di `penekanan` pada bedah.json).
2. Tidak ada contoh: turunkan dari bentuk desainnya (potongan miring → jajar genjang; blok pekat → kotak latar; serba bulat → pil; gambar tangan → coretan; editorial → ganti huruf atau warna; garis → garis bawah). Bentuk sendiri boleh.
3. Pakai seperlunya, 1-3 kata. Tidak di tombol, menu, form, dan tabel.

Kode siap pakai: salin `SKILL_DIR/assets/penekanan.css` (dan `penekanan.js` untuk coretan tangan) ke proyek, lalu tandai kata dengan `data-tekan="<gaya>"`.

### Cek daftar sebelum menulis kode
`python SKILL_DIR/scripts/cek_daftar.py --tahap analisis --lembar .tema/lembar/referensi-a`

`--lembar` diisi folder yang dicetak `lembar.py` untuk acuan utama. Perintah ini hanya untuk Mode referensi; Mode brief-first tidak memiliki lembar/bedah referensi, jadi lewati pemeriksaan ini. Selama hasilnya BELUM LOLOS, lengkapi dulu. Setiap nomor potongan harus tercatat, satu baris paling banyak 4 potongan, dan potongan yang hanya latar ditulis `polos`. Referensi tanpa foto: di bawah judul Daftar periksa foto tulis `Tidak ada foto di referensi.` Perintah ini juga menjalankan `cek_bedah.py`, memastikan bagian Arahan gambar terisi, font sudah dicocokkan, dan penekanan kata sudah diputuskan.

## 4. Rencana isi dan inovasi
Lakukan **sebelum** menulis kode, tanpa menunggu diminta.

Baca `SKILL_DIR/references/inovasi.md` dan isi tabel **Analisis kecocokan per section** di TEMA.md: untuk tiap section, apa yang dilakukan referensi, bentuk isi proyek, dua pilihan, dan yang dipilih beserta alasannya.

**Mode referensi:** mulai dari konsep tiap section yang sudah dibedah; isi proyek menempati peran visual yang sama, lalu variasikan subjek dan detailnya.

**Mode brief-first (tanpa screenshot):** mulai dari tujuan pengguna dan karakter proyek. Tulis satu kalimat tesis visual, tiga ciri pembeda yang konsisten, palet dan tipografi yang punya alasan, lalu pilih struktur section satu per satu. Jangan memakai tren sebagai pengganti konsep. Pilihan seperti editorial, tipografi besar, full-bleed, split layout, list, timeline, image-led, atau grid boleh dipakai bila cocok dengan isi; tidak ada archetype yang otomatis menjadi default.

Catat di tabel Konsep per section. Contoh (referensi liburan, proyek sewa motor):

| Konsep referensi | Tetap sama | Dibuat beda |
|---|---|---|
| judul raksasa di kiri, kendaraan penuh muatan keluar bingkai di kanan, jalan melengkung turun ke blok gelap | skala, komposisi, jalan sebagai jembatan | pengendara motor berboncengan dengan bawaan, jalan kota berpenanda lokasi |
| panel berbingkai putih menyeberang batas, card harga bergaya tiket dengan pita tegak | lapisan, pita, subjek keluar card | motor keluar card, pita berisi lama sewa, pilihan harian atau mingguan |

- Minimal satu **ide andalan** per proyek, berguna dan berfungsi, diletakkan **di dalam** salah satu konsep (mis. jalan di hero menjadi pemilih rute), bukan menggantikannya.
- Komponen baru diberi nama sendiri di `data-komponen`; tidak dicocokkan dengan referensi. Jangan menyebut elemen sebagai card kecuali memang memiliki struktur dan fungsi sebuah card.
- Minimal setiap section punya alasan: mengapa elemen utama berada di posisi itu, apa yang dilihat lebih dulu, bagaimana mata bergerak, dan apa yang terjadi saat layar mengecil.
- Inovasi boleh berupa tata letak, posisi, ritme, skala tipografi, susunan vertikal/horizontal, alignment, whitespace, crop gambar, bentuk tepi, animasi, atau micro-interaction. Inovasi **tidak harus** menambah komponen.
- Tidak mengarang fakta dan tidak butuh backend.

Saat menyerahkan hasil, sebutkan dengan bahasa biasa apa yang sama dengan referensi dan apa yang dibuat beda.

## Header dan pembuka halaman
Header atau hero mengikuti referensi dan tugas halaman, boleh di halaman mana pun. Di halaman kerja (katalog, form, admin) usahakan isi utama cepat terlihat, dan tandai dengan `data-isi`. Tiap halaman punya satu `h1`. Variasikan pembuka supaya tidak terasa salinan. Inspirasi:

| Halaman | Pilihan pembuka |
|---|---|
| Masuk, daftar | form terbuka tanpa bingkai, panel form, atau layar dibelah antara ilustrasi/foto dan form—pilih sesuai referensi dan kebutuhan |
| Katalog, daftar | pencarian dan filter sebagai pembuka; atau header berilustrasi |
| Detail satu item | jejak navigasi kecil, nama item di samping gambar besar |
| Keranjang, checkout | ringkasan di kolom samping yang menempel |
| Akun, pesanan | identitas pengguna sebagai judul, tab di bawahnya |
| Berhasil, kosong, tidak ditemukan | ilustrasi dan judul di tengah |
| Tentang, kontak | judul dan isi berdampingan; atau satu kalimat besar |
| Admin | judul sebaris dengan tombol aksi |

## Panel admin
### Wajib tanya dulu: sudut sidebar
Kalau permintaan atau PRD memuat panel admin atau dashboard pengelola, **tanyakan ini sebelum menulis kode apa pun, lalu akhiri giliranmu dan tunggu jawabannya.** Pakai alat tanya kalau ada. Contoh:

> Sidebar panel admin mau bersudut **bulat lembut** atau **kotak**? Saran saya bulat lembut: sidebar diberi jarak sedikit dari tepi layar, sudutnya melengkung tipis (sekitar 12px).

- Bulat lembut adalah **saran**, bukan bawaan. Jangan memilihkan, jangan menebak dari referensi atau dari gaya tema.
- Tidak perlu bertanya lagi hanya kalau user sudah menyebut bentuknya (di pesan, PRD, atau TEMA.md). "Terserah" berarti pakai saran, dan tetap dicatat.
- Catat jawabannya di `"sidebar_admin"` (`bulat` atau `kotak`) dan `"sidebar_jawaban"` pada token.json. Kalau user meminta panel admin tanpa sidebar, isi `tanpa`.

| Pilihan | Bentuknya |
|---|---|
| bulat | lengkung tipis: sidebar diberi jarak 10-12px dari tepi layar, sudut 12px (boleh 8-16px); item menu sudut 8-10px. Kalau menempel di tepi, cukup sisi dalam yang membulat |
| kotak | menempel penuh setinggi layar, semua sudut 0 |

Beri kotak sidebar atribut `data-sidebar`. Di ponsel sidebar jadi laci atau bar bawah. Halaman masuk admin tidak memakai sidebar.

### Variasi supaya tidak generik
Panel admin tetap memakai identitas tema, dan disusun dari pekerjaan pengelolanya.
- **Sidebar:** pilih minimal dua: kelompok menu bernama, penanda aktif yang meniru motif tema, permukaan warna gelap atau aksen dari token, blok akun dan keluar di bawah, versi ringkas berikon.
- **Dasbor:** mulai dari yang perlu dikerjakan sekarang (mis. pesanan menunggu diproses), bukan empat card angka kembar sebaris. Gabungkan satu area lebar dengan satu kolom sempit; ukuran card mengikuti isi.
- **Daftar data:** tidak semua halaman berupa judul lalu tabel. Pilih sesuai tugas: tab per status, panel detail di samping tabel, baris bergambar, atau papan per tahap.
- **Detail dan form:** dua kolom dengan panel ringkasan, atau bertahap untuk form panjang. Form di halaman mana pun: baca `SKILL_DIR/references/form.md` sebelum menulis kodenya.

## 5. Halaman pertama
Buat halaman pertama dari daftar, berisi komponen yang benar-benar akan dipakai. Beri tiap section atribut `data-section="nama"` dan `data-konsep="<nama di konsep_section>"`, dan tiap elemen yang ada di bedah.json atribut `data-komponen="<nama>"`. Jalankan proyeknya, lalu potret:

`python SKILL_DIR/scripts/potret.py http://localhost:5173`

1. Buka semua gambar di `.tema/potret/`. Jangan menilai dari JSON saja.
2. Cocokkan `bentuk` dan `sudut` tiap section dengan tabel Bentuk section. `geser_samping: true` harus diperbaiki.
3. **Mode referensi:** bandingkan per komponen dengan referensi:
   `python SKILL_DIR/scripts/banding.py --ref referensi/a.png --ref-persen 10,20,30,18 --hasil .tema/potret/beranda/desktop-hero.png --nama hero`
   Buka gambar utuhnya **dan** semua `banding-hero-detail-*.png`. Kalau kotaknya berisi foto, tambahkan `--foto` (beri `--ref-persen` dan `--hasil-persen` yang pas di fotonya); daftar `foto.beda` menyebut perbedaannya. Beda karena isi fotonya lain boleh; beda perlakuan (mis. referensi hitam putih, hasil berwarna) diperbaiki.
4. Perbesar juga potret hasil supaya detail kecil tidak luput, lalu buka semua potongannya:
   `python SKILL_DIR/scripts/lembar.py .tema/potret/beranda/desktop-penuh.png --sisi 360 --maks 80 --skala 5`
5. Jalankan dua pemeriksa ini sampai lolos:
   `python SKILL_DIR/scripts/cek_wadah.py http://localhost:5173` (animasi belum diputuskan atau berlebihan, form masih polos, card tambahan, foto masih berlatar, gambar kecil hilang, foto bertumpuk/berjejer yang belum bisa diganti)
   `python SKILL_DIR/scripts/cek_state.py http://localhost:5173` (contoh sorot di referensi jadi hover/focus, bukan warna tetap)
   **Mode brief-first:** jalankan `cek_wadah.py` saja.
6. Isi kolom hasil di kedua Daftar periksa, baris demi baris, dengan melihat potret. "Sama" hanya kalau sudah dilihat berdampingan. Tulis beda yang spesifik (tebal garis, arah coretan, potongan foto), bukan "kurang mirip". Yang dibandingkan konsep dan gayanya, bukan isinya. "Sengaja tidak dipakai" wajib beralasan, mis. melanggar aturan nomor atau header.
7. **Mode referensi:** cocokkan tema dengan angka, bukan perasaan:
   `python SKILL_DIR/scripts/cocok_tema.py http://localhost:5173`
   Script membandingkan warna, sudut, border, bayangan, dan material tiap komponen dengan bedah.json, menaruh tiap konsep section berdampingan, dan memastikan teks serta gambar referensi tidak disalin. **Buka `.tema/cocok/banding-tema.png`** dan lihat sendiri: lolos script belum tentu sekonsep. Lihat tiap baris konsep: kalau tidak terbaca sebagai satu konsep, atau terbaca sebagai jiplakan, perbaiki. Font, motif, ikon, dan proporsi juga dinilai dengan mata. **Mode brief-first:** jangan jalankan `cocok_tema.py` atau membuat bedah.json palsu; nilai hasil terhadap tesis visual, peta aset, dan keputusan layout di TEMA.md.
8. Perbaiki lalu potret dan cocokkan ulang, ulangi sampai lolos (berhenti kalau sudah tidak ada kemajuan). Isi `saran` hanya catatan: perbaiki kalau memang tidak sengaja. Yang diperbaiki hasilnya; **jangan mengubah bedah.json atau token.json supaya lolos** (kecuali memang salah ukur, buktikan dengan `ukur.py`). Setelah itu, **khusus Mode referensi**, jalankan `python SKILL_DIR/scripts/cek_daftar.py --tahap hasil --lembar .tema/lembar/referensi-a` sampai lolos. Beda yang masih tersisa ditulis apa adanya dan dilaporkan ke user.

**Mode brief-first:** pada langkah 2 cocokkan section dengan rencana layout di TEMA.md, bukan gambar referensi. Lewati pencocokan gambar/bedah (3, 6, 7, dan daftar periksa pada 8). Nilai hasil terhadap tesis visual dan keputusan layout di TEMA.md, lalu periksa detail serta responsivitas dengan mata.

**Hanya satu halaman diminta:** tunjukkan hasilnya, ajak komentar bebas ("bagian mana yang kurang pas?"), lalu tawarkan halaman lanjutan.
**Dua atau lebih:** langsung lanjut ke langkah 6 tanpa menunggu.

Penjelasan hasil cukup 2-4 kalimat tanpa istilah desain, sebut bagian yang tebakan. Sertakan `banding-tema.png` untuk user (tampilkan, atau sebut lokasinya), beserta daftar `sengaja` dan yang masih BEDA. Gambar itu memuat referensi: untuk dilihat user saja, jangan ikut dipublikasikan. Kalau Playwright tidak bisa jalan, tetap bangun semua halaman, lalu minta user mengirim screenshot.

## Redesign
Simpan versi dulu **sebelum** mengubah apa pun. Sebut folder yang berisi tampilan:

`python SKILL_DIR/scripts/versi.py simpan src --catatan "sebelum <perubahan>"`

| Komentar soal | Tingkat | Yang diubah |
|---|---|---|
| satu bagian | perbaiki sebagian | bagian itu saja |
| suasana keseluruhan | ganti rasa | token di TEMA.md, token.json, dan CSS |
| tata letak | ulang susunan | letak saja, gaya tetap |

Terjemahkan komentar jadi perubahan nyata (hiasan, jarak, warna, ukuran) dan sebutkan apa yang diubah. Kalau keluhannya umum saja, tanya satu hal: warnanya, tulisannya, terlalu penuh, atau terlalu polos?

Komentar user menang atas referensi. Catat perubahannya di TEMA.md, dan di bedah.json sebagai `sengaja_beda` supaya pencocokan tidak mengembalikannya.

"Balikin yang tadi":
`python SKILL_DIR/scripts/versi.py daftar`, lalu `python SKILL_DIR/scripts/versi.py pulihkan <nomor>`. Versi saat ini otomatis disimpan sebelum dipulihkan. Kalau token ikut berubah, sesuaikan lagi TEMA.md dan token.json.

## 6. Halaman lainnya
Sebelum membuat halaman kedua, tambahkan ke TEMA.md bagian **Sistem dari halaman pertama**: nama file komponen navigasi, footer, button, permukaan/card bila ada, judul section di dalam halaman (bukan pembuka halaman), ikon, dan motif, beserta cara pakainya. Jadikan komponen bersama, bukan salinan per file. Jangan membuat komponen card bersama bila halaman pertama tidak memiliki card.

**Mulai dari sini jangan buka gambar referensi lagi.** Lihat potret halaman pertama.

- Header mengikuti bagian Header dan pembuka halaman.
- Navigasi dan footer adalah komponen yang sama persis; hanya penanda halaman aktif yang berubah. Layar kerja (admin) boleh memakai sidebar; catat alamatnya di `"halaman_kerja"` pada token.json.
- Susunan isi mengikuti tugas halaman itu, memakai komponen halaman pertama.

Kerjakan satu per satu sampai daftar habis, tanpa bertanya di antaranya. Di luar daftar yang diminta, usulkan saja halaman yang masuk akal dan bangun kalau user memilihnya.

- Isi dari permintaan dan PRD, bentuk dari Identitas desain, hiasan sesuai tabel Penerapan per jenis halaman. Tambahkan dulu barisnya di Rencana isi.
- Navigasi, footer, gaya judul (font, berat, warna), dan motif wajib sama di semua halaman yang sejenis. Identitas desain sama di semua halaman; susunan dan **pembuka halaman** berbeda sesuai tugasnya.
- Pakai ulang komponen yang memang ada (button, permukaan/card bila ada, input, navigasi, ikon). Varian baru boleh kalau tugasnya memang beda, asal sekeluarga.
- Nilai gaya baru ditambahkan dulu ke TEMA.md dan token.json.
- Referensi bercahaya (`"cahaya": "ada"`): semua halaman memakai `data-halaman` + `data-cahaya` dari `cahaya.css` yang sama.
- Section selebar halaman: `width: 100%` tanpa `margin` samping dan `max-width`. Batasi lebar hanya pada pembungkus isinya. Selebar halaman bukan berarti kotak: di tiap pergantian warna pakai bentuk tepi dari `tepi_section`, di semua halaman publik.
- Halaman saling tersambung lewat navigasi dan tombolnya.
- Pakai aset user. Kalau tidak ada, tandai tempatnya dengan jelas.

## Standar taste dan anti-template
Ini pemeriksaan wajib, bukan kumpulan efek dekoratif. Daftar tanda desain generik ada di `SKILL_DIR/references/inovasi.md`.

- **Jangan cardify.** Kalau referensi tidak punya card, jangan menambah card. Jika referensi punya satu card penonjol, jangan otomatis mengubah semua konten menjadi card. Jangan mengemas setiap heading, foto, statistik, atau paragraf ke dalam kotak.
- Jangan menganggap bidang warna, garis pembatas, area background, thumbnail, atau elemen hover sebagai card. Kenali dahulu batas, fungsi, dan state-nya.
- Setiap section harus memilih struktur berdasarkan konten dan referensi: teks editorial, komposisi gambar, list, baris, tabel, grid terbuka, split layout, blok full-bleed, timeline, atau panel bila memang sesuai. Sebut alasan pilihan itu di TEMA.md.
- Jangan memakai dashboard 4-stat-card, bento grid, rounded rectangle, gradient, glassmorphism, pill, shadow, floating badge, atau blob hanya karena sedang populer. Gunakan hanya bila mendukung konsep proyek atau benar-benar terlihat di referensi.
- Buat hierarki yang jelas: satu fokus utama per section, lalu elemen pendukung. Sisakan ruang kosong yang disengaja; jangan mengisi semua area dengan ornamen.
- Buat detail khas dari dunia proyek (data, objek, alur, istilah, atau metafora visual yang relevan), bukan sekadar menempelkan dekorasi acak.
- Animasi dan hover harus punya tujuan serta feedback yang jelas. Hormati `prefers-reduced-motion`; jangan membuat gerak terus-menerus yang mengganggu.
- Bila desain mulai terasa seperti template generik, kurangi komponen, ubah komposisi, atau cari satu gestur visual yang lebih spesifik—jangan menambah efek untuk menutupinya.
- Font, warna, sudut, border, dan bayangan berasal dari sistem tema, bukan default framework. Hindari slogan generik dan lorem ipsum.

## 7. Periksa sebelum bilang selesai
Potret dan cek **semua** halaman:

```
python SKILL_DIR/scripts/potret.py http://localhost:5173 http://localhost:5173/halaman-2 http://localhost:5173/halaman-3
python SKILL_DIR/scripts/cek_konsisten.py http://localhost:5173
python SKILL_DIR/scripts/cocok_tema.py http://localhost:5173
python SKILL_DIR/scripts/cek_wadah.py http://localhost:5173
python SKILL_DIR/scripts/cek_state.py http://localhost:5173
python SKILL_DIR/scripts/lebur.py cek http://localhost:5173
```
`lebur.py cek` hanya bila `.tema/lebur/` ada; buka juga `hasil-latar.png`. User mengirim screenshot bergaris: `lebur.py cek <screenshot.png>`.

`cek_konsisten.py` mengecek halaman terhadap token dan dijalankan di kedua mode. `cocok_tema.py` mengecek komponen terhadap referensi dan hanya dijalankan di Mode referensi. Di Mode brief-first, jangan membuat bedah referensi palsu; lakukan review visual berdasarkan TEMA.md.

0. Script membuka semua alamat di `"halaman"`. `error` atau `isi_sama_dengan` berarti halaman itu belum benar-benar ada. Beri user daftar tiap halaman beserta statusnya.
1. Perbaiki temuan `cek_konsisten.py` yang menggagalkan. `penekanan`: gaya tidak terdaftar, kosong, belum terpasang, atau kurang kontras. `font_judul_beda`: `h1` tidak memakai font hasil pencocokan. `sidebar`: kalau belum ditanyakan, tanya user sekarang, jangan isi sendiri. Isi `saran` (warna, font, sudut, bayangan, nomor, label, pembuka) tidak menggagalkan: perbaiki yang tidak sengaja, biarkan yang memang inovasi. Script juga melaporkan foto (`<img>` maupun latar CSS) yang gepeng atau resolusinya kurang (ganti file atau pakai `object-fit: cover` / `background-size: cover`; jangan membesarkan foto kecil), teks yang kontrasnya kurang, link kosong atau rusak, dan gambar rusak; semuanya diperbaiki. Kalau warna aksen gagal kontras, ganti warna teks di atasnya atau tambah token warna yang lebih gelap untuk teks, lalu beri tahu user. Script tidak memeriksa teks di atas gambar atau gradien, warna di dalam SVG, gambar latar di `::before` atau `::after`, hover, modal yang tertutup, link ke website lain, atau halaman "tidak ditemukan" buatan aplikasi satu halaman, jadi cek itu sendiri.
Daftar `periksa_manual` berisi foto yang terpotong banyak: lihat satu per satu di potret. Kalau potongannya memang disengaja dan subjeknya utuh, beri atribut `data-potong-sengaja`.
Lihat juga setiap foto di potret: wajah atau subjek tidak terpotong dan perlakuannya sama di semua halaman. Script tidak bisa menilai ini.
2. Lihat gambarnya berdampingan: apakah terasa satu website? Cek 3 ciri wajib tema.
   Cek juga bentuk, ukuran, dan posisi tiap motif terhadap TEMA.md; script hanya tahu motifnya ada.
   Mode referensi: taruh hasil di sebelah referensi, section demi section: konsepnya harus terbaca sama, isi dan detailnya beda. Section yang terlihat seperti template biasa atau lebih polos daripada referensi dibangun ulang dari konsepnya. Mode brief-first: cocokkan hasil dengan tesis visual dan tabel Keputusan layout per section; bangun ulang bagian yang terasa generik atau tidak punya hierarki. Cek juga teks dan wajah tidak tertutup.
3. Cek tampilan ponsel dan **state interaksi**. Jalankan:
   `python SKILL_DIR/scripts/interaksi.py http://localhost:5173`
   Buka screenshot normal/hover/focus/active dan `laporan.json`. Tambahkan selector khusus untuk card/elemen custom, misalnya `--selector 'button, a[href], [data-interaction], article[tabindex]'`. Jika ingin menguji state setelah klik, hanya tandai elemen aman dengan `data-uji-klik="true"`, lalu gunakan `--klik-aman`; jangan klik submit, hapus, bayar, atau aksi destruktif. Script memakai fokus programatik, jadi **uji juga Tab/Shift+Tab secara manual** untuk memastikan `:focus-visible`, urutan fokus, dan tidak ada focus trap.
4. Laporkan jujur: bagian yang TEBAKAN, yang belum dicek, dan yang belum berfungsi karena hanya tampilan.
