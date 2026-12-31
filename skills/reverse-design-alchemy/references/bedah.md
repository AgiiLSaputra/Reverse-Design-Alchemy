# Bedah per elemen (`.tema/bedah.json`)

Daftar periksa per potongan memastikan tidak ada **area** referensi yang terlewat. File ini memastikan tidak ada **elemen** yang terlewat, dan angkanya dipakai `cocok_tema.py` untuk membandingkan hasil.

## Urutan kerja
1. Untuk tiap elemen: cari kotaknya (`potong.py --grid`), ukur (`ukur.py`), lalu **lihat** potongannya.
2. Isi file di bawah. Warna disalin dari `ukur.py` atau dari yang benar-benar terlihat, bukan dikira-kira.
3. `python SKILL_DIR/scripts/cek_bedah.py`, lalu buka `.tema/bedah/*.png`: tiap potongan harus berisi elemen yang dimaksud.

## Peran yang wajib dijawab
`header`, `navigasi`, `hero`, `card`, `button-utama`, `button-kedua`, `input`, `badge`, `footer`, `judul-section`, `ikon`, `gambar`.

Ada di referensi: buat entrinya. Tidak terlihat: masukkan ke `tidak_ada` (nanti diturunkan dari token dan dilabeli TEBAKAN). **Tiap struktur card yang benar-benar berbeda** boleh menjadi entri sendiri (`card-produk`, `card-promo`). Namun jika struktur dan kontennya sama lalu hanya warna/border/bayangan berubah pada hover, focus, active, atau selected, buat satu entri komponen dan catat state-nya—jangan membuat entri card baru hanya karena warnanya berbeda. Varian button juga dibedakan menurut struktur/peran, bukan sekadar warna state.

## Bentuk file
```json
{
  "referensi": "referensi/a.png",
  "halaman": "0,0,100,100",
  "lebar_desain": 1440,
  "lingkup": "penuh",
  "cahaya": "tidak",
  "ruang": "tidak",
  "mirip_persis": false,
  "teks_referensi": ["NamaMerekDiReferensi", "Judul besar di referensi"],
  "ganti_foto": [],
  "konsep_section": [
    {"nama": "hero", "kotak": "0,0,100,16", "konsep": "judul raksasa di kiri, ilustrasi besar keluar bingkai di kanan, jalan melengkung turun ke blok gelap", "wadah": []}
  ],
  "slot_aset": [{"nama": "hero-motor", "perlakuan": "LEPAS", "kotak": "55,2,40,12", "kandidat": [3]}],
  "bukan_aset": [1, 2, "4-12"],
  "kelompok": [{"nama": "produk", "anggota": ["3.5,49,31,29", "34.5,49,31,29", "65.5,49,31,29"], "tafsiran": "sorot", "sorot": 2}],
  "tepi_section": [
    {"arah": "terang-ke-gelap", "bentuk": "miring", "kotak": "0,9,100,8"},
    {"arah": "gelap-ke-terang", "bentuk": "membulat", "kotak": "0,47,100,6", "menimpa": true}
  ],
  "penekanan": [{"kotak": "20,12,18,4", "bentuk": "jajargenjang", "warna": "#FF5A1F"}],
  "komponen": {
    "card-produk": {
      "peran": "card",
      "kotak": "3.5,49,31,29",
      "latar": "#FFFFFF",
      "teks": "#14110F",
      "border": {"tebal_px": 3, "warna": "#14110F"},
      "sudut_px": 20,
      "bayangan": "keras",
      "material": "padat",
      "anatomi": "gambar di atas, judul rata kiri, harga dan tombol sebaris",
      "posisi": "tombol menempel pojok kanan bawah, padding lega",
      "interaksi": {
        "normal": "latar putih, bayangan offset",
        "hover": "latar aksen; keyakinan: sedang; bukti: warna berubah pada contoh yang sama",
        "focus-visible": "tidak terlihat",
        "active": "tidak terlihat",
        "selected": "tidak terlihat",
        "disabled": "tidak terlihat"
      },
      "label": "DIUKUR"
    },
    "ikon-garis": {
      "peran": "ikon",
      "kotak": "10,60,5,5",
      "anatomi": "garis tebal 2px, ujung bulat",
      "posisi": "di kiri atas tiap card",
      "label": "TERLIHAT"
    }
  },
  "tidak_ada": ["input", "badge"],
  "warna_turunan": {"#B00020": "warna error, tidak ada di referensi"}
}
```

| Kunci | Isi |
|---|---|
| `kotak` | x,y,lebar,tinggi dalam persen **gambar asli**, beri sedikit latar di sekelilingnya |
| `halaman` | batas desain di gambar (buang latar mockup) |
| `lebar_desain` | lebar layar yang diwakili referensi dalam px CSS: 1440 desktop, 390 ponsel. Dipakai menskalakan sudut dan border |
| `sudut_px`, `border.tebal_px` | piksel **di gambar referensi**, bukan nilai CSS |
| `bayangan` | `tidak ada`, `lembut` (kabur), `keras` (offset pekat) |
| `material` | `padat`, `kaca`, `transparan`, `lebur` (memudar ke latar, references/lebur-cahaya.md) |
| `latar`, `teks` | hex, atau `null` kalau tidak ada atau berupa foto. Gradasi **jangan** `null`: ukur dengan `ruang.py` (ruang-kaca.md) |
| `cahaya` (tingkat atas) | `"ada"` kalau latar punya terang/glow, `"tidak"` kalau polos (references/lebur-cahaya.md) |
| `ruang` (tingkat atas) | `"ada"` kalau ada card melayang, miring, berperspektif, mengorbit, atau bergradasi/berkaca; `"tidak"` kalau sudah dilihat dan tidak ada |
| `anatomi` | isi komponen dan urutannya (slot), bukan teks aslinya |
| `posisi` | letak bagian **di dalam** komponen dan cara menimpa. Ini bagian dari tema. Komposisi antar elemen satu section ditulis di `konsep_section` |
| `interaksi` | object opsional berisi state `normal`, `hover`, `focus-visible`, `active`, `selected`, `expanded`, `disabled`, ditambah bukti dan keyakinan bila state hanya dugaan |
| `teks_referensi` | merek, judul, slogan referensi. Tidak boleh muncul di hasil |
| `wadah` (per konsep) | nama komponen card yang ada di section itu; `[]` kalau tanpa card. Dipakai `cek_wadah.py` |
| `slot_aset`, `bukan_aset` | perlakuan tiap gambar dan pemilahan nomor deteksi (references/aset.md) |
| `penekanan` | cara referensi membedakan kata penting: `kotak`, `bentuk` (nama gaya di penekanan.md atau `kustom-<nama>`), `warna`; `[]` kalau tidak ada |
| `ganti_foto` | keputusan tiap foto bertumpuk, sederet, atau galeri: `tumpuk`, `geser`, `galeri`, `slide`, `diam`; `[]` kalau tidak ada (references/ganti-foto.md) |
| `kelompok` | deretan item sejenis dan anggota yang tampil beda (references/state.md) |
| `konsep_section` | satu entri tiap section referensi, lihat di bawah |

Nama pola yang disarankan: `header`, `navigasi`, `footer`, `hero-teks-foto`, `hero-tengah`, `baris-logo`, `grid-card`, `daftar-baris`, `dua-kolom`, `testimoni`, `banner-ajakan`, `galeri`, `tabel`, `form`. Bentuk baru diberi nama sendiri.

## State interaksi

Satu komponen dapat terlihat berbeda karena state, bukan karena jenis komponen berbeda. Di mockup statis, satu item yang tampil lain di antara saudara beranatomi sama adalah contoh state, walaupun tanpa kursor (references/state.md). Nilai `latar`, `teks`, dan `bayangan` komponen diambil dari anggota **mayoritas**; gaya anggota yang menonjol ditulis di `interaksi.hover` (atau `selected`). Kotak `komponen` juga harus menunjuk anggota mayoritas.

| State | Bukti visual yang dicari | Makna saat diterapkan |
|---|---|---|
| `normal` | kondisi dasar | tampilan sebelum interaksi |
| `hover` | pointer/cursor berada di atas; perubahan warna/bayangan | sementara selama pointer berada di atas |
| `focus-visible` | outline/ring atau indikator keyboard | fokus dari navigasi keyboard |
| `active` | tampilan seperti ditekan/bergeser | selama pointer atau tombol ditekan |
| `selected` | check, underline, latar aktif, penanda tetap | pilihan yang bertahan setelah pointer pergi |
| `expanded` | chevron berubah, panel muncul, aria-expanded | konten dibuka |
| `disabled` | kontras/opacity berubah dan tidak aktif | tidak dapat dipakai |

Jika elemen yang sama hanya berubah warna, ukuran, shadow, outline, atau transform, pertahankan satu komponen dengan beberapa state. Jangan menggandakan card. Simpan bukti serta tingkat keyakinan agar agent berikutnya tidak memperlakukan dugaan sebagai fakta.

## Tepi antar section (`tepi_section`)
Setiap tempat warna latar selebar halaman berganti dicatat, dibaca dari atas ke bawah. Cari dengan
`python SKILL_DIR/scripts/tepi.py referensi/a.png` (`--persen` kalau ada latar mockup), lalu lihat potongannya.

| Kunci | Isi |
|---|---|
| `arah` | `terang-ke-gelap` atau `gelap-ke-terang` |
| `bentuk` | `lurus`, `membulat`, `miring`, `lengkung`, `gelombang` |
| `kotak` | x,y,lebar,tinggi dalam persen gambar asli, selebar halaman |
| `menimpa` | `true` kalau ada card atau gambar yang duduk di atas dua warna sekaligus |

Bentuk tepi adalah **tema, bukan susunan**. Urutan section boleh beda, tetapi setiap pergantian
warna di hasil memakai bentuk tepi referensi untuk arah yang sama. Selebar halaman bukan berarti kotak.

```css
/* sudut blok gelap terlihat karena di belakangnya latar terang */
.blok-bulat-bawah { border-radius: 0 0 var(--sudut-blok) var(--sudut-blok); }
.blok-bulat-atas  { border-radius: var(--sudut-blok) var(--sudut-blok) 0 0; }
.blok-miring-atas { clip-path: polygon(0 8vw, 100% 0, 100% 100%, 0 100%); padding-top: 8vw; }
/* card yang menimpa batas */
.menimpa { position: relative; z-index: 2; margin-bottom: calc(-1 * clamp(40px, 8vw, 120px)); }
:root { --sudut-blok: clamp(32px, 7vw, 100px); }
```
- Section berurutan yang sewarna dibungkus **satu** blok; hanya tepi luarnya yang dibentuk.
- Sudut tidak terlihat kalau pembungkusnya berwarna sama dengan blok itu.
- Card yang menimpa batas tidak boleh terpotong `overflow: hidden` atau `clip-path` induknya, dan isi section
  di bawahnya diberi `padding-top` tambahan.
- Permintaan user ingin lurus: isi `"sengaja_beda": "user minta lurus"` pada entrinya.

## Konsep tiap section (`konsep_section`)
Satu entri untuk tiap section referensi, dari atas ke bawah. Inilah yang dibandingkan berdampingan.

| Kunci | Isi |
|---|---|
| `nama` | nama pendek, dipakai di `data-konsep` |
| `kotak` | x,y,lebar,tinggi dalam persen gambar asli: satu section utuh beserta yang keluar dari batasnya |
| `konsep` | komposisi dan gesturnya, minimal 8 kata: apa yang besar, letaknya, apa menimpa apa, arah alur. Bukan isi atau teksnya |

Konsep yang tidak berguna bagi proyek diberi `"tidak_dipakai": "alasan"`.

## Di kode hasil
- Tiap elemen yang punya entri diberi `data-komponen="<nama entri>"`, **semua** kemunculannya, bukan satu contoh.
- Tiap section diberi `data-section="nama"` dan `data-konsep="<nama>"`. Satu section boleh memuat dua konsep: `data-konsep="a b"`.

## Komponen hasil inovasi
Komponen atau varian baru diberi nama sendiri (mis. `card-rute`). Namanya tidak perlu ada di bedah.json; `cocok_tema.py` hanya mencatatnya di `saran`.

## Kalau memang sengaja beda
Permintaan user dan aturan skill tetap menang. Catat, jangan mengakali:
- di entri: `"sengaja_beda": {"latar": "user minta biru"}` (kunci: `latar`, `teks`, `warna border`, `border`, `sudut`, `bayangan`, `material`);
- elemen tidak dipakai sama sekali: `"tidak_dipakai": "halaman ini tidak butuh hero"`;
- user minta "ambil warnanya saja": `"lingkup": "warna"`; minta "mirip persis": `"mirip_persis": true`.

Semua pengecualian dicetak `cocok_tema.py` di `sengaja`, dan **disampaikan ke user** saat menyerahkan hasil.
