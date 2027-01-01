# Aset: perlakuan ditentukan oleh slot di referensi

Setiap tempat gambar di referensi (slot) sudah menjawab "foto di sini pakai latar atau tidak". Baca jawabannya dari referensi, lalu olah aset proyek supaya cocok. **User tidak perlu menyuruh menghapus background.** Slot tanpa latar berarti izin menghapusnya sudah ada (selalu pada salinan, file asli tetap).

## 1. Temukan semua slot, termasuk yang kecil
`python SKILL_DIR/scripts/deteksi_aset.py referensi/a.png`

Buka `peta.png` dan semua `lembar-*.png` di `.tema/deteksi/`. Ikon, foto menu 30px, avatar, dan thumbnail ikut diperbesar di sana. Referensi kecil membuat detailnya buram; bentuk luarnya tetap terbaca, dan itu yang dinilai. Deteksi tidak sempurna: potongan huruf judul besar ikut bernomor (masukkan ke `bukan_aset`), dan foto yang hanya muncul sebagai bagian kotak besar atau tidak bernomor tetap dibuatkan slot sendiri.

## 2. Baca bentuk luar tiap gambar
Tanyakan: **gambar itu berakhir di mana?**

| Perlakuan | Tandanya | Di hasil |
|---|---|---|
| `LEPAS` | berakhir mengikuti siluet benda; di sekelilingnya langsung warna section atau card. Termasuk benda di latar putih yang menyatu dengan permukaan putih | PNG/SVG transparan, diletakkan langsung, **tanpa kotak apa pun** |
| `LEPAS_ALAS` | siluet benda di atas bentuk **satu warna rata** (lingkaran, blob, pita); benda boleh melewati bentuk itu | foto transparan + bentuk hiasan CSS (`data-alas`, atau `::before`) |
| `BINGKAI` | berakhir di bentuk geometris (kotak, lingkaran, lengkung) dan di dalamnya ada **pemandangan**: meja, dinding, ruangan | foto berlatar, `object-fit: cover` + `border-radius`/`clip-path`. Latar dipertahankan |
| `TEMBUS` | pemandangan di dalam bingkai, tetapi sebagian benda keluar dari bingkai | dua lapis: foto berbingkai di bawah, salinan transparan bendanya di atas, posisi sama |
| `LATAR` | gambar samar atau penuh di belakang teks dan isi | `background-image`, opasitas seperti referensi |
| `JENDELA` | **beberapa bingkai, isinya satu foto**: bahu, lengan, atau garis meja di satu bingkai menyambung ke bingkai sebelahnya melewati celah | satu foto dipotong banyak bentuk (bagian 2a) |
| `TIMBUL` | subjek **tanpa latar** di tengah kotak atau lingkaran satu warna, kepala atau badan menyembul keluar sehingga terasa 3D | foto transparan + alas, menyembul seperti referensi (bagian 2b) |
| `IKON` | gambar datar beberapa warna: ikon, logo, panah, lencana | SVG inline, tanpa kotak kecuali referensi memberinya lingkaran atau kotak |

Jangan tertukar: lingkaran **rata** di belakang benda adalah alas (`LEPAS_ALAS`); lingkaran berisi **tekstur atau ruangan** adalah bingkai (`BINGKAI`). Dua card bersebelahan boleh beda perlakuan, jadi putuskan per slot.

## 2a. JENDELA: satu foto, banyak bingkai
**Baca juga `hero-jendela.md`** (resep, sentuhan wajib, contoh kode). Nama umumnya *split image mask* atau *clipping mask multi-bentuk*: beberapa kotak (besar dan kecil, bisa miring) menjadi "jendela" ke satu foto di belakangnya.

**Tes sambungan**, wajib untuk setiap kolase: lihat kedua sisi tiap celah. Ada benda yang menyambung: `JENDELA`, satu slot untuk seluruh kolase. Tiap kotak punya subjek dan sudut pandang sendiri: `BINGKAI`, satu slot per kotak.

**Celah di antara bingkai adalah latar yang tembus, bukan hiasan.** Jangan digambar sebagai garis putih di atas foto, dan jangan dibuat dari dua foto yang ditumpuk.

1. Ambil bentuknya (kotak `--persen` hanya sekeliling kolase):
   `python SKILL_DIR/scripts/bingkai.py ambil referensi/a.png --persen x,y,w,h --nama hero --teks kiri` (`--teks` = sisi judul di referensi)
   Kolase hitam putih dengan stiker berwarna: tambah `--abaikan-berwarna`. Lencana yang menempel di sudut: `--abaikan x,y,w,h`.
2. Buka `.tema/bingkai/hero-peta.png`: jumlah dan garis merah harus pas.
3. Cek foto proyek **sebelum** menulis kode: `python SKILL_DIR/scripts/bingkai.py pratinjau --nama hero --foto <file> --fokus 50,30`. Wajah tidak boleh terbelah celah. Pilih foto lebar dengan subjek besar.
4. Salin SVG dari `.tema/bingkai/hero.svg` (satu `<image>`, satu `clipPath` berisi semua bentuk), isi `href` dan `aria-label`. Lencana dan bintang tetap elemen terpisah di atasnya.

Semua kotak bingkai masuk `kandidat` di **satu** entri slot:
```json
{"nama": "hero", "perlakuan": "JENDELA", "kotak": "51,21,35,18", "kandidat": [3, 4, 5, 6]}
```

## 2b. TIMBUL: subjek menyembul dari kotak atau lingkaran
Ini efek *pop-out* dari **foto asli yang latarnya dihapus**. Bukan ilustrasi 3D atau render 3D: jangan menggantinya dengan gambar buatan.

Yang dibaca dari referensi: bentuk alas, subjek di tengah atau bergeser, lebarnya terhadap alas, seberapa jauh menyembul di atas, dan apakah bawahnya terpotong mengikuti alas.

```json
{"nama": "dokter", "perlakuan": "TIMBUL", "kotak": "55,10,30,30", "alas_bentuk": "bulat",
 "alas": "55,16,30,24", "subjek": "58,10,24,30", "kandidat": [7]}
```
`alas` dan `subjek` masing-masing x,y,lebar,tinggi dalam persen gambar referensi, pas di tepi bendanya.

```html
<div class="timbul">
  <span class="alas" data-alas="dokter"></span>
  <span class="potong"><img data-slot="dokter" src="dokter-tanpa-latar.png" alt="..."></span>
</div>
```
```css
.timbul { position: relative; width: min(100%, 400px); aspect-ratio: 1 / 1.15; }
.timbul .alas { position: absolute; inset: auto 0 0; aspect-ratio: 1; border-radius: 50%; background: var(--aksen); }
/* bawah mengikuti lingkaran, atas bebas menyembul. 43.5% = setengah lebar dibagi tinggi 1.15 */
.timbul .potong { position: absolute; inset: 0; overflow: hidden; border-radius: 0 0 50% 50% / 0 0 43.5% 43.5%; }
.timbul img { position: absolute; bottom: 0; left: 10%; width: 80%; height: 100%; object-fit: contain; object-position: bottom; }
```
Alas kotak: `.alas { border-radius: 24px }` dan `.potong { border-radius: 0 0 24px 24px }`. Sesuaikan tinggi, lebar, dan `left` sampai angkanya cocok dengan referensi.

## Membandingkan bentuk dengan referensi
`python SKILL_DIR/scripts/bingkai.py banding http://localhost:5173` (ikut dijalankan `cek_wadah.py`). Untuk `JENDELA` yang dibandingkan: jumlah bingkai, ukuran dan letaknya, satu foto, dan tidak tertutup elemen lain (lihat `.tema/bingkai/<nama>-banding.png`, kiri referensi). Untuk `JENDELA`, bingkai dicermin hanya kalau judul pindah sisi; fotonya tidak pernah ikut dibalik. Untuk `TIMBUL`: posisi, lebar, bagian yang menyembul, dan bentuk alas. User sengaja minta lain: isi `"sengaja_beda"` di slot.

## 3. Cocokkan dengan aset proyek
`inventaris_aset.py` menyebut keadaan file sekarang.

| Slot | File sudah transparan | File berlatar polos | File berlatar adegan |
|---|---|---|---|
| `LEPAS`, `LEPAS_ALAS`, `TIMBUL` | pakai | **hapus** | **hapus**; kalau hasilnya rusak, minta foto lain |
| `TEMBUS` | cari foto berlatar untuk lapis bawah | pakai + salinan transparan | pakai + salinan transparan |
| `BINGKAI`, `LATAR`, `JENDELA` | minta foto berlatar; sementara beri alas warna dan katakan ke user | pakai apa adanya | pakai apa adanya |

`python SKILL_DIR/scripts/hapus_latar.py public/img/burger.jpg public/img/ayam.png`

File yang sudah transparan tidak diubah pikselnya, kecuali dipaksa dengan `--metode`. Buka setiap `*-cek.png`: tepi, lubang, bagian benda yang ikut hilang, tampilan di latar gelap. Ada `gagal` atau hasilnya rusak: coba `--model isnet-general-use`, atau `--metode polos --toleransi 40` untuk latar studio. Tetap rusak: pasang tempat bertanda berbentuk siluet, minta foto lain, dan katakan terus terang. CSS (`mix-blend-mode`, `opacity`) bukan penghapus background.

## 4. Foto tanpa latar tidak butuh card
Referensi tidak memberi kotak pada benda lepas, jadi hasil juga tidak.
- Tanpa pembungkus berlatar, border, bayangan, atau cincin putih di sekelilingnya.
- Bayangan mengikuti siluet: `filter: drop-shadow(...)`, bukan `box-shadow`.
- Kedalaman datang dari ukuran, posisi, tumpang tindih, dan jarak.
- Kalau benda itu ada **di dalam** card pada referensi, card-nya milik teks dan benda bersama; jangan menambah kotak kedua untuk bendanya.

Gambar kecil yang belum punya aset tetap menempati slotnya (SVG buatan sendiri atau tempat bertanda dengan bentuk yang sama). Jangan diganti card dan jangan dihapus.

## 5. Catat
Di `.tema/bedah.json`:
```json
"slot_aset": [
  {"nama": "promo-burger", "perlakuan": "LEPAS_ALAS", "kotak": "26,35,13,8", "alas": "lingkaran kuning", "keluar": false, "kandidat": [21]},
  {"nama": "menu-kategori", "perlakuan": "LEPAS", "kotak": "14,25,72,4", "kandidat": ["11-19"]}
],
"bukan_aset": [1, 2, "6-10"]
```
`kandidat` adalah nomor dari lembar deteksi; setiap nomor masuk ke salah satunya. `keluar: false` berarti gambar tetap di dalam card seperti di referensi.

Di kode hasil, tiap gambar di slot diberi `data-slot="<nama>"` (boleh banyak elemen dengan nama sama). Lalu `cek_wadah.py` memastikan transparansinya benar dan tidak ada kotak tambahan.
