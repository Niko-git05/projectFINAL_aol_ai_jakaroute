# JakaRoute

**Asisten rute angkutan umum se-Jabodetabek yang menggabungkan machine learning dan algoritma pencarian.** Model machine learning memperkirakan seberapa macet dan seberapa padat tiap bagian perjalanan. Perkiraan itu dipakai algoritma A\* untuk memilih rute terbaik, lalu JakaRoute menjelaskan alasannya dengan bahasa sehari-hari.

**Buka situsnya:** https://jakaroute-ai.vercel.app

Proyek AOL mata kuliah Artificial Intelligence (COMP6056001), Binus University. Topik **SDG 11 Sustainable Cities and Communities** (Target 11.2).

![Rute dari Mall Alam Sutera ke Summarecon Mall Bekasi](dokumen/gambar/beranda_tempat.png)

| Cakupan | Hasil pengujian |
|---|---|
| **188 titik** stasiun, halte, dan terminal di **13 kota/kabupaten** | **93,4%** saran pindah atau tetap di rute standar tepat (Macro F1 0,934, 10.800 perjalanan simulasi) |
| **35 lin** KRL, MRT, LRT Jabodebek, LRT Jakarta, 12 koridor TransJakarta, 11 rute Transjabodetabek, dan rute 7C | **82,9%** tebakan tingkat kepadatan KRL tepat pada ruas yang tidak ikut dilatih (Macro F1 0,733), dan **86,4%** untuk "Padat atau tidak padat" saja |
| **146 tempat populer**, ditambah pencarian alamat OpenStreetMap | **8,7%** rata-rata meleset perkiraan waktu tempuh jalan pada wilayah yang tidak ikut dilatih |
| **5 model** machine learning dibandingkan dengan **data terukur**, LightGBM dipakai untuk waktu dan gabungan 3 model untuk kepadatan KRL | A\* selalu menemukan biaya yang sama dengan pencarian lengkap (UCS) |

---

## Daftar isi

1. [Tampilan situs](#tampilan-situs)
2. [Fitur setiap halaman](#fitur-setiap-halaman)
3. [Alur kerja](#alur-kerja)
4. [Metode AI yang dipakai](#metode-ai-yang-dipakai)
5. [Hasil model machine learning](#hasil-model-machine-learning)
6. [Hasil evaluasi rute](#hasil-evaluasi-rute)
7. [Perbandingan dengan penelitian terdahulu](#perbandingan-dengan-penelitian-terdahulu)
8. [Apakah datanya live?](#apakah-datanya-live)
9. [Sumber data dan API](#sumber-data-dan-api)
10. [Data, asumsi, dan keterbatasan](#data-asumsi-dan-keterbatasan)
11. [Etika dan privasi](#etika-dan-privasi)
12. [Instalasi & menjalankan](#instalasi--menjalankan)
13. [Deploy ke Vercel](#deploy-ke-vercel)
14. [API](#api)
15. [Struktur folder](#struktur-folder)
16. [Masalah yang sering muncul](#masalah-yang-sering-muncul)

---

## Tampilan situs

| Halaman awal | Pilih tanggal dan jam |
|---|---|
| ![Halaman awal dengan peta jaringan dan cuaca](dokumen/gambar/beranda.png) | ![Kalender dengan tanda hari libur](dokumen/gambar/beranda_kalender.png) |
| Titik stasiun dan halte menyala sesuai moda. | Sampai 14 hari ke depan, lengkap dengan hari libur. |

| Alasan rute dipilih | Ojek langsung untuk jarak dekat |
|---|---|
| ![Tab Kenapa rute ini](dokumen/gambar/beranda_alasan.png) | ![Rute ojek dari Central Park ke Glodok](dokumen/gambar/beranda_ojek.png) |
| Alasan ditulis dengan kalimat biasa. | Garis ojek mengikuti bentuk jalan. |

| Beberapa tujuan | Cuaca live |
|---|---|
| ![Urutan tiga tujuan dari Bogor](dokumen/gambar/beranda_singgah.png) | ![Rincian cuaca tiap kota dan kabupaten](dokumen/gambar/beranda_cuaca.png) |
| Urutan kunjungan diatur otomatis. | Suhu dan kondisi 13 kota/kabupaten. |

| Evaluasi | Tentang JakaRoute |
|---|---|
| ![Halaman Evaluasi](dokumen/gambar/evaluasi.png) | ![Halaman Tentang JakaRoute](dokumen/gambar/tentang.png) |
| Hasil 15 perjalanan yang diuji. | Ringkasan akurasi, keunggulan, dan cara kerja. |

| Tema gelap | Tampilan HP |
|---|---|
| ![Tema gelap](dokumen/gambar/beranda_gelap.png) | <img src="dokumen/gambar/beranda_hp.png" alt="Tampilan JakaRoute di HP" width="240"> |

---

## Fitur setiap halaman

1. **Perencana Rute (`/`)**: satu halaman untuk semua jenis perjalanan (halaman Multi-Tujuan lama otomatis dialihkan ke sini).
   - Kolom Dari/Ke kosong dengan contoh di placeholder. Saat kolom diklik, muncul 3 saran acak lalu semua lokasi A–Z. Hasil ketikan dikelompokkan: Tempat populer, Stasiun & halte, Hasil OpenStreetMap. Klik peta untuk memilih titik mana pun. Tombol **Lokasi saya** mengisi titik asal dari GPS setelah browser meminta izin, dan tombol panah membalik urutan perjalanan. Hasil dicari otomatis setelah isian lengkap.
   - Tombol **Tambahkan tujuan** menambah tujuan lain yang bisa dihapus dan diurutkan. Saklar **Atur urutan tujuan otomatis** muncul bila tujuan tambahan ≥ 2. Di kode, API, dan URL namanya tetap `singgah`.
   - **Berangkat:** Berangkat sekarang (jam WIB) atau Pilih waktu (kalender Tanggal, hari ini sampai 14 hari ke depan, dan Jam yang digulir bebas untuk jam dan menit, bisa juga diketik; jam sibuk diberi tulisan). Ini perkiraan menurut pola, bukan ramalan kejadian: model ML mengenal dua pola, hari kerja dan akhir pekan. Libur nasional dan cuti bersama (SKB 3 Menteri, `data/hari_libur.json`, perlu diperbarui tiap tahun) memakai pola akhir pekan. **Utamakan:** dropdown Seimbang, Tercepat, Paling sepi, Sedikit transit. Saklar **Ramah disabilitas** menghindari tangga dan jembatan penyeberangan.
   - **Jenis peta:** Standar, Jalan, Satelit, dan Kemacetan. Warna Kemacetan adalah perkiraan model ML untuk koridor bus pada hari dan jam yang dipilih (lancar < 1,25× waktu dasar, ramai < 1,65×, macet di atasnya), bukan data lalu lintas langsung. Ikon tempat (mall, kampus, rumah sakit, dan lainnya) tampil penuh mulai zoom 12; klik untuk menjadikannya asal, tujuan, atau tujuan tambahan. Gambar peta diunduh dari server Esri, jadi kecepatannya bergantung pada koneksi internet.
   - **Susunan:** di laptop ada tiga bagian, yaitu isian dan pilihan rute di kiri, peta di tengah, dan detail perjalanan di kanan. Di HP dan tablet tegak, peta di atas dan lembar isi di bawahnya, dengan menu di bilah bawah. Setelah rute ditemukan, isian menyusut jadi satu baris dengan tombol **Ubah**.
   - **Ojek dan jalan kaki ke stasiun:** jalan kaki (sampai 1,2 km) atau ojek online ditambahkan ke stasiun atau halte terdekat. Bila kedua tempat berdekatan, ojek langsung ikut ditawarkan bersama pilihan angkutan umumnya.
   - **Pilihan rute:** sampai 3 rute berbeda. Kartu Rekomendasi paling atas. Label seperti Tercepat atau Termurah hanya muncul di kartu yang unggul sendiri, maksimal dua label. Tiap kartu punya batang yang lebarnya sesuai lama tiap bagian perjalanan. Arahkan kursor ke kartu untuk melihat rutenya di peta.
   - **Peta:** garis jaringan abu-abu, titik stasiun dan halte menyala sesuai moda (KRL merah, MRT biru, LRT hijau toska, TransJakarta oranye, Transjabodetabek ungu), dan rute pilihan oranye. Setelah rute dipilih, titik yang dilewati tetap menyala dan yang lain meredup. Tombol moda di peta (di HP ada di **Lapisan**) menyalakan atau mematikan titik tiap moda, dan pilihannya diingat. Titik naik diberi label nama lin dan jam berangkat.
   - **Detail perjalanan:** jam tiba, durasi, ongkos, dan garis waktu perjalanan.
   - **Tiga tab:** **Langkah** berisi jam berangkat, jam sampai, dan dua keberangkatan berikutnya (tanda ± berarti perkiraan), dan bisa diklik untuk mendekatkan peta. **Perbandingan** berisi tabel dengan rute standar dan perkiraan kepadatan tiap lin. **Kenapa rute ini?** berisi alasannya.
   - **Beberapa tujuan:** total perjalanan, waktu yang dihemat dari urutan awal, dan daftar tahap yang bisa dipilih.
   - **Cuaca:** kotak di kanan atas peta menampilkan suhu dan kondisi di daerah asal (Jakarta Pusat bila belum dipilih). Klik untuk rincian dan daftar 13 kota/kabupaten. Di peta, hujan, awan, cahaya cerah, dan angin hanya digambar di daerah yang mengalaminya. Mengikuti "Berangkat sekarang" atau waktu yang dipilih. Bila layanan cuaca gagal, kotaknya tidak tampil dan pencarian rute tetap jalan.
   - Tombol **Lapisan** mengatur rute, jaringan, tempat, dan efek cuaca yang tampil di peta, serta memuat keterangan warna.
2. **Evaluasi (`/evaluasi`)**
   - Kartu amplop **Hasil pengujian JakaRoute** menampilkan akurasi saran rute di depannya. Saat diklik, amplop terbuka lalu muncul jendela berisi 4 kartu hasil uji (**Saran rute yang tepat**, **Tebakan kepadatan KRL yang tepat**, rata-rata waktu dihemat pada 15 perjalanan uji, dan Cakupan Jabodetabek), grafik dan tabel **15 perjalanan uji**, serta tombol unduh CSV.
   - Bagian utama halaman berisi **Perjalananmu**, yaitu maksimal 30 pencarian terakhir dari Perencana Rute. Ada 3 kartu (jumlah perjalanan, rata-rata waktu dihemat, dan rata-rata perkiraan meleset), grafik lama perjalanan, peringkat waktu dihemat, dan tabel yang bisa diunduh sebagai CSV.
   - Setelah sampai, pengguna mengisi kolom **Waktu sebenarnya** (dalam menit), lalu halaman langsung menunjukkan selisihnya dengan perkiraan JakaRoute, rata-rata melesetnya, dan berapa perjalanan yang selisihnya 5 menit atau kurang. Rute yang dibuka dari tautan tidak ikut dicatat.
   - Perjalanan malam yang perkiraannya termasuk menunggu kendaraan sampai pagi ditandai. Kalau rute standar baru bisa berangkat besok pagi, waktunya ditulis "–" dan tidak dibandingkan. Kalau rute JakaRoute yang harus menunggu sampai pagi, perjalanan itu tidak ikut dihitung dalam rata-rata meleset.
3. **Tentang JakaRoute (`/tentang`)**
   - Satu kartu akurasi dengan kalimat biasa (93 dari 100 saran rute tepat, diuji pada perjalanan simulasi), 4 kartu keunggulan, Arsitektur hybrid AI, dan kartu Etika dan transparansi AI yang bergeser otomatis (bisa digeser manual atau dihentikan).
4. **Rincian AI (tombol i di kanan atas semua halaman, `/rincian-ai`)**
   - Panel berisi 3 tab, yaitu **Model ML** (perbandingan 5 model, matriks konfusi, fitur paling berpengaruh, uji ketahanan, dan tautan sumber data), **Keputusan rute**, dan **Penelitian terdahulu**. Isinya baru diunduh saat tombol diklik.

Tampilan menyesuaikan laptop, tablet, iPhone, dan Android, termasuk posisi miring. Tema terang/gelap tersedia di semua halaman (tombol kanan atas atau `?tema=gelap`).

---

## Alur kerja

### Saat pengguna mencari rute

```mermaid
flowchart TD
    A["Isi asal, tujuan, waktu, dan prioritas"] --> B["Cocokkan nama tempat<br/>146 tempat populer, stasiun, OpenStreetMap"]
    B --> C["Sambungkan ke stasiun atau halte terdekat<br/>jalan kaki atau ojek, jarak dari Valhalla"]
    C --> D["Ambil prediksi kemacetan dan kepadatan<br/>tabel hasil ML per setengah jam"]
    T["TomTom live, opsional<br/>hanya untuk Berangkat sekarang"] -.-> D
    J["Jadwal KRL, MRT, LRT<br/>dan selang kedatangan bus"] --> E
    D --> E{"Tujuannya lebih dari satu<br/>dan urutan diatur otomatis?"}
    E -- Ya --> F["Simulated Annealing<br/>cari urutan kunjungan paling cepat"]
    E -- Tidak --> G["A* mencari rute dengan biaya terkecil"]
    F --> G
    G --> H["Bandingkan dengan rute standar<br/>dan cari sampai 3 pilihan rute"]
    H --> I["Tampilkan peta, langkah, jam berangkat,<br/>ongkos, kepadatan, dan alasannya"]
    W["Open-Meteo dan RainViewer"] --> X["Cuaca di peta<br/>tidak mengubah rute"]
    X --> I
```

### Saat data dan model disiapkan

```mermaid
flowchart LR
    A["Data resmi<br/>GTFS Transjakarta, MRT, LRT, KRL"] --> B["Graf jaringan<br/>188 titik, 264 ruas, 35 lin"]
    P["OpenStreetMap<br/>koordinat stasiun dan tempat"] --> B
    N["Data terukur<br/>kecepatan jalan HERE, TomTom,<br/>keterisian KRL, pengamatan bus,<br/>penumpang MRT, keterisian LRT"] --> D["Latih 5 model<br/>uji di wilayah dan ruas lain"]
    D --> E["LightGBM untuk waktu,<br/>gabungan 3 model untuk kepadatan KRL"]
    B --> F["Tabel prediksi<br/>48 slot x 2 jenis hari"]
    E --> F
    F --> G["Evaluasi 15 contoh<br/>dan 10.800 perjalanan uji"]
    F --> H["Situs JakaRoute"]
```

---

## Metode AI yang dipakai

| Peran | Metode |
|---|---|
| Prediksi waktu tempuh segmen | Regresi faktor kemacetan (Ridge / Random Forest / **LightGBM** / XGBoost / CatBoost, dipilih lewat CV) |
| Prediksi kepadatan KRL | Regresi keterisian (**rata-rata LightGBM, XGBoost, dan CatBoost**) → level Sepi (<50%), Sedang (50–74%), Padat (≥75%) |
| Pencarian rute | Weighted A\* pada ruang keadaan (simpul, lin aktif, sudah naik) |
| Pilihan rute | Preset prioritas + metode penalti (ruas terpakai ×1,6), maksimal 3 rute berbeda |
| Rute berantai | A\* per tahap; jam berangkat tahap berikutnya digeser sesuai perkiraan tiba |
| Urutan tujuan otomatis | Simulated Annealing dengan tujuan akhir tetap (diverifikasi brute force) |
| Keputusan pindah/tetap | Ambang hemat hasil validasi silang |

**Biaya ruas:** `Cost = α·Waktu + β·Kepadatan + γ·Transit (+ δ·Tangga)`. Waktu dan kepadatan diambil dari tabel prediksi ML (`model/prediksi_segmen.json`, 48 slot setengah jam × 2 kategori hari, diinterpolasi). Faktor kemacetan di-*clip* ≥ 1, dan kecepatan ojek di bawah v_max, sehingga heuristik `h(n) = α·Haversine/v_max` tetap **admissible dan consistent**. A\* dengan w = 1 tetap optimal (diuji otomatis, termasuk dari/ke tempat).

**Bobot tiap prioritas:**

| Prioritas | Waktu (α) | Kepadatan (β) | Pindah kendaraan (γ) |
|---|---:|---:|---:|
| Seimbang | 1,0 | 1,0 | 1,0 |
| Tercepat | 1,6 | 0,3 | 0,5 |
| Paling sepi | 0,8 | 2,5 | 0,8 |
| Sedikit transit | 0,8 | 0,8 | 3,0 |

Kecepatan tertinggi di jaringan (v_max) adalah 127,8 km/jam. Angkanya setinggi itu karena jam di jadwal KRL dibulatkan ke menit, jadi beberapa ruas pendek tampak lebih cepat dari kenyataannya. A\* tetap optimal, hanya penghematan pemeriksaannya lebih kecil.

---

## Hasil model machine learning

Dibuat oleh `python skrip/latih_model_ml.py` → `model/laporan_ml.json`. Tabel yang sama tampil di **tombol i → Model ML**.

Model dilatih dengan data terukur yang bisa dibuka umum. Daftar sumbernya ada di [Data terukur untuk ML](#data-terukur-untuk-ml).

- **Waktu tempuh:** 51.168 catatan kecepatan dari 10.048 ruas jalan Jakarta. Jakarta dibagi menjadi petak 2 km, 349 petak untuk latih dan 116 petak lain (19.024 catatan) untuk uji.
- **Kepadatan KRL:** 184 angka keterisian. Karena jumlahnya kecil, dipakai validasi silang 5 lipatan yang pembagian ruasnya diacak 20 kali. Semua angka KRL di bawah adalah rata-rata dari 20 pengacakan itu. Ruas yang diuji tidak pernah ikut dilatih.
- **Kepadatan bus:** rata-rata per jam dari 280 pengamatan, tanpa ML (alasannya di bawah).
- **Kepadatan MRT dan LRT:** tanpa ML. MRT dihitung dari jumlah penumpang dan perjalanan per jam di jurnal STTD, LRT dari angka yang disampaikan operator.

| Model | Akurasi level KRL | Padat atau tidak | Macro F1 | MAE keterisian (poin %) | MAE waktu per 10 km | MAPE waktu | R² waktu |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tebakan rata-rata (dummy) | 44,2% | 64,1% | 0,262 | 36,98 | 4,09 mnt | 12,6% | 0,679 |
| Ridge Regression | 35,3% | 64,0% | 0,245 | 37,39 | 3,37 mnt | 10,6% | 0,767 |
| Random Forest | 68,8% | 75,3% | 0,617 | 20,22 | 2,72 mnt | 8,8% | 0,846 |
| **LightGBM** (dipakai untuk waktu) | 80,2% | 83,9% | 0,711 | 12,66 | 2,70 mnt | 8,7% | 0,847 |
| XGBoost | 78,3% | 84,3% | 0,668 | 10,97 | 2,74 mnt | 8,8% | 0,843 |
| CatBoost | 81,4% | 84,9% | 0,676 | 10,87 | 2,74 mnt | 8,8% | 0,843 |
| **Gabungan 3 model** (dipakai untuk kepadatan) | 82,9% | 86,4% | 0,733 | 10,20 | – | – | – |

Rata-rata per jam tanpa ML meleset 3,73 menit per 10 km (11,3%).

**Cara membaca angka ini:**

- **Model dipilih dari MAE terkecil.** Gabungan 3 model, yaitu rata-rata tebakan LightGBM, XGBoost, dan CatBoost, paling dekat dengan angka keterisian yang sebenarnya. Angka itulah yang dipakai A\*.
- **Hasilnya bergantung pada pembagian ruas.** Dari 20 pengacakan, akurasi gabungan berkisar 76,6% sampai 86,4%. Karena itu yang dilaporkan rata-ratanya, bukan yang tertinggi.
- **Selalu menebak level terbanyak hanya benar 51,2%** untuk tiga level, dan 64,1% untuk "Padat atau tidak padat".
- **Level Sedang paling sulit.** Hanya 46% kejadian Sedang dikenali.
- **Angka ini hanya untuk KRL.** MRT dan LRT tidak punya angka akurasi karena tidak ditebak dengan ML.
- **ML tidak dipakai untuk kepadatan bus.** Pada 280 pengamatan akurasinya 34,9%, kalah dari selalu menebak level terbanyak (60,4%).
- **Angka ini tidak bisa dibandingkan dengan versi sebelumnya** (84,6%), karena versi itu dilatih dan diuji pada data simulasi.
- Situs membaca tabel prediksi yang sudah dihitung, jadi tidak perlu memuat library ML (penting untuk Vercel).

### Matriks konfusi kepadatan KRL (gabungan 3 model)

Jumlah dari 20 pengacakan, masing-masing 184 angka.

| Aktual ↓ / Prediksi → | Sepi | Sedang | Padat |
|---|---:|---:|---:|
| Sepi | **1.680** | 123 | 117 |
| Sedang | 7 | **201** | 232 |
| Padat | 15 | 135 | **1.170** |

### Fitur paling berpengaruh pada waktu tempuh

| Fitur | Pengaruh |
|---|---:|
| Kecepatan jalan saat lengang | 39,2% |
| Tingkat macet kota pada jam itu | 24,1% |
| Jarak ke pusat Jakarta | 19,2% |
| Lokasi utara–selatan | 10,9% |
| Lokasi barat–timur | 4,0% |
| Panjang ruas jalan | 1,1% |
| Jam keberangkatan | 1,0% |
| Arah menuju atau menjauhi pusat | 0,5% |

Dihitung dengan permutation importance pada data uji. Model kepadatan KRL memakai jam, siklus jam, arah menuju atau menjauhi pusat, dan jarak ke pusat Jakarta.

### Uji ketahanan

| Waktu tempuh | Sampel | Meleset | R² |
|---|---:|---:|---:|
| Jam sibuk | 5.437 | 8,9% | 0,843 |
| Di luar jam sibuk | 13.587 | 8,6% | 0,848 |
| Jam yang tidak pernah dilihat saat latih | 5.435 | 9,3% | 0,831 |

| Kepadatan KRL | Sampel | Akurasi level | Macro F1 |
|---|---:|---:|---:|
| Lintas Tangerang | 160 | 85,2% | 0,747 |
| Lintas Nambo, tidak pernah dilihat saat latih | 24 | 62,5% | 0,594 |

---

## Hasil evaluasi rute

### 15 skenario (`python skrip/jalankan_evaluasi.py`)

| Kode | Skenario | Hari & jam | Rute standar → JakaRoute | Hemat | Ongkos |
|---|---|---|---:|---:|---:|
| S01 | Bogor → Blok M BCA | Hari kerja 07:30 | 2 jam 1 menit → 1 jam 41 menit | 16,6% | Rp9.500 → Rp13.000 |
| S02 | Bekasi → Blok M BCA | Hari kerja 07:30 | 1 jam → 1 jam | rute sama | Rp10.000 |
| S03 | Depok → Tanah Abang | Hari kerja 07:30 | 59 menit → 59 menit | rute sama | Rp4.000 |
| S04 | Tebet → Sudirman | Hari kerja 07:30 | 22 menit → 22 menit | rute sama | Rp3.000 |
| S05 | Bogor → Blok M BCA | Hari kerja 12:00 | 1 jam 53 menit → 1 jam 39 menit | 12,1% | Rp9.500 → Rp13.000 |
| S06 | Depok → Jakarta Kota | Hari kerja 12:00 | 56 menit → 56 menit | rute sama | Rp5.000 |
| S07 | Jatinegara → Harmoni (TJ) | Hari kerja 17:30 | 56 menit → 56 menit | rute sama | Rp3.000 |
| S08 | Blok M BCA → Bekasi | Hari kerja 17:30 | 1 jam → 1 jam | rute sama | Rp10.000 |
| S09 | Pasar Senen → Sudirman ♿ | Hari kerja 17:30 | 1 jam 11 menit → 1 jam 8 menit | 4,1% | Rp11.500 → Rp3.000 |
| S10 | Bogor → Blok M BCA | Hari kerja 21:00 | 1 jam 51 menit → 1 jam 39 menit | 10,4% | Rp9.500 → Rp13.000 |
| S11 | Serpong → Bundaran HI Bank DKI | Hari kerja 07:30 | 1 jam 9 menit → 1 jam 9 menit | rute sama | Rp13.000 |
| S12 | Cibinong → Dukuh Atas BNI | Hari kerja 07:30 | 1 jam 47 menit → 1 jam 47 menit | rute sama | Rp5.000 |
| S13 | Kuningan (LRT) → Cikarang | Hari kerja 17:30 | 2 jam 13 menit → 1 jam 29 menit | 33,2% | Rp25.500 → Rp12.100 |
| S14 | Tangerang → Harmoni (TJ) | Hari kerja 07:30 | 1 jam 48 menit → 1 jam 30 menit | 17,2% | Rp9.500 → Rp6.500 |
| S15 | Tanjung Priok → Lebak Bulus Grab | Akhir pekan 12:00 | 2 jam 12 menit → 2 jam 2 menit | 7,5% | Rp13.000 → Rp17.000 |

**Ringkasan 15 skenario:**

- Rata-rata waktu dihemat **8,1 menit** per perjalanan (6,7%). Jam berangkatnya memakai jadwal KRL, MRT, dan LRT serta selang bus dari GTFS, sama seperti halaman Perencana Rute.
- JakaRoute lebih cepat di 7 skenario dan sama dengan rute standar di 8 skenario lainnya.
- Kepadatan rata-rata turun **8,8%**, dan ongkos rata-rata turun Rp693.
- Pada versi sebelumnya S04 dan S12 dialihkan ke LRT Jabodebek yang dikira sepi. Setelah memakai angka operator, LRT ternyata penuh pada jam sibuk, jadi rutenya tidak lagi dialihkan.
- S04 memakai prioritas Paling sepi, S09 memakai mode ramah disabilitas, dan contoh lain memakai Seimbang.
- Waktu mencari satu rute dengan A\* rata-rata beberapa milidetik.

### Uji 1.500 pasangan acak pada 4 jam berangkat

- Biaya rute A\* sama dengan UCS pada semua 6.000 pencarian, dan tidak ada pelanggaran syarat heuristik (*admissible*).
- Biaya rute JakaRoute tidak pernah lebih buruk daripada rute standar.
- Rute JakaRoute berbeda dari rute standar pada sekitar 54–56% pasangan.

Rinciannya ada di [`dokumen/hasil_evaluasi.md`](dokumen/hasil_evaluasi.md).

### Keputusan pindah/tetap terhadap hari acak (`python skrip/latih_evaluasi_model.py`)

Setiap perjalanan uji dinilai sebagai keputusan **Pindah** dari rute standar atau **Tetap**. JakaRoute memutuskan sebelum berangkat (dari prediksi ML), lalu dinilai terhadap hari simulasi yang acak. Ambang terpilih: **10 menit-ekuivalen**. Kemacetan dan kepadatan dasarnya dari data terukur, sedangkan naik turunnya tiap hari dan gangguan layanan dibuat acak oleh program.

| Uji | Akurasi | Macro F1 |
|---|---:|---:|
| Latih | 92,7% | 0,927 |
| **Uji (pasangan & hari baru)** | **93,4%** | **0,934** |
| Jam yang tidak ikut dilatih (17.30 dan 21.00) | 93,5% | 0,934 |
| Gangguan layanan dibuat lebih berat | 91,3% | 0,912 |
| Dummy "selalu tetap" | 55,5% | 0,357 |

Optimalitas nyata terhadap rute terbaik yang baru diketahui setelah hari itu selesai: 98,77%.

**Matriks konfusi keputusan (10.800 perjalanan uji):**

| Aktual ↓ / Saran → | Tetap | Pindah |
|---|---:|---:|
| Tetap | **5.533** | 459 |
| Pindah | 251 | **4.557** |

**Dibanding cara pencarian lain:**

| Cara | Akurasi | Macro F1 | Optimalitas nyata |
|---|---:|---:|---:|
| **JakaRoute A\* + ambang keputusan** | **93,4%** | **0,934** | **98,8%** |
| Weighted A\* (w = 2) | 90,8% | 0,908 | 99,0% |
| Uniform Cost Search | 90,8% | 0,908 | 99,0% |
| JakaRoute A\* tanpa ambang | 90,8% | 0,908 | 99,0% |
| Dijkstra waktu dinamis | 89,2% | 0,892 | 98,3% |
| Dijkstra waktu jadwal statis | 87,8% | 0,878 | 97,4% |
| Greedy Best-First Search | 60,8% | 0,598 | 72,0% |
| BFS jumlah halte | 59,7% | 0,584 | 69,1% |
| Dijkstra jarak terpendek | 55,5% | 0,357 | 87,2% |

---

## Perbandingan dengan penelitian terdahulu

| Penelitian | Wilayah dan data | Metode | Hasil dilaporkan |
|---|---|---|---|
| **JakaRoute** | Jabodetabek, 188 simpul dan 35 lin, dilatih dengan data terukur | LightGBM, gabungan 3 model, Weighted A\*, dan ambang keputusan | Akurasi keputusan 93,4%, akurasi kepadatan KRL 82,9% |
| [Nyonata (2017)](https://informatika.stei.itb.ac.id/~rinaldi.munir/Stmik/2016-2017/Makalah2017/Makalah-IF2211-2017-098.pdf) | KRL Jabodetabek, 4 kasus uji | Branch & Bound | Rute minim transit 130 menit, tercepat 88 menit |
| [Pratama (2024)](https://ojs.smkmerahputih.com/index.php/jimu/article/view/423) | Graf buatan 8 simpul | Dijkstra dan A\* | Rute sama, A\* 0,028 ms dan Dijkstra 0,036 ms |
| [Delling dkk. (2012), RAPTOR](https://doi.org/10.1137/1.9781611972924.13) | London, 20.843 halte | RAPTOR dan Dijkstra berbasis waktu | Kueri 7,3 ms dan 14,2 ms |
| [de Caro dkk. (2025)](https://doi.org/10.3390/smartcities8060190) | Lyon, simulasi 162.664 kueri | k-shortest paths dan peringkat sadar kepadatan | Kepadatan turun signifikan |

Penelitian lain di tabel ini tidak melaporkan akurasi atau F1, jadi angkanya tidak bisa diadu langsung dengan JakaRoute.

---

## Apakah datanya live?

| Data | Sumber | Live? |
|---|---|---|
| Suhu, awan, angin, dan prakiraan cuaca | **Open-Meteo** (model ICON dari DWD), diambil langsung oleh browser, cache 15 menit | **Ya**, berupa hasil model cuaca untuk waktu sekarang. Untuk tanggal dan jam lain ditampilkan prakiraannya. |
| Letak hujan saat ini | Radar **RainViewer**, gambar baru tiap 10 menit | **Ya**. Bila radar gagal atau kosong 2 jam terakhir, dipakai data Open-Meteo. |
| Kemacetan jalan untuk bus TransJakarta, Transjabodetabek, dan ojek | **TomTom Traffic Flow** (18 titik sampel, cache 15 menit) | **Ya**, bila `TOMTOM_API_KEY` diatur dan pengguna memilih "Berangkat sekarang". Bila API gagal, otomatis kembali ke prediksi ML. |
| Jadwal kendaraan | Jadwal KRL, MRT, dan LRT tersimpan, jam bus dihitung dari selang kedatangan | Tidak |
| Waktu tempuh kereta (KRL, MRT, LRT) | Jadwal operator | Tidak. Tidak ada API posisi kereta yang terbuka. |
| Kepadatan penumpang | Prediksi ML untuk KRL, rata-rata terukur untuk bus, hitungan dari penumpang per jam untuk MRT, dan angka operator untuk LRT | Tidak. Operator tidak membuka data tap-in/kepadatan secara live. |
| Jarak dan garis jalan untuk ojek & jalan kaki | **Valhalla (FOSSGIS)** dari data OpenStreetMap | Diminta saat rute dicari, lalu disimpan di cache. Isinya bentuk dan jarak jalan, bukan kondisi macet. Bila layanan gagal, dipakai perkiraan garis lurus × 1,6. |
| Koordinat tempat & alamat | Daftar tempat + OpenStreetMap (Nominatim) | Pencarian alamat langsung ke OSM. |

Google Maps tidak dipakai karena API-nya berbayar dan syaratnya melarang menampilkan datanya di atas peta selain Google Maps. Badge **"Lalu lintas live"** hanya muncul bila data TomTom benar-benar dipakai.

**Cuaca hanya informasi dan tampilan**, jadi tidak mengubah pilihan rute atau angka evaluasi. Model ICON dipilih setelah dibandingkan dengan 181 catatan per jam Bandara Soekarno-Hatta dan Halim (13–17 Desember 2026): rata-rata selisih suhu 1,15°C (pilihan bawaan Open-Meteo 1,43°C) dan salah menyebut hujan 27 dari 166 jam kering (bawaan 80). Perbandingan ini kecil, hanya empat hari dan dua lokasi. ICON dipakai sampai 6 hari ke depan, setelah itu model bawaan Open-Meteo.

---

## Sumber data dan API

| Sumber | Dipakai untuk | Kapan diambil | Kunci |
|---|---|---|---|
| [GTFS Transjakarta](https://gtfs.transjakarta.co.id) | Letak halte, rute, bentuk jalur, dan selang kedatangan bus | Tersimpan, 20 Desember 2026 | Tidak perlu |
| [MRT Jakarta](https://jakartamrt.co.id) | Jadwal keberangkatan | Tersimpan, 20 Desember 2026 | Tidak perlu |
| [LRT Jabodebek (KAI)](https://lrtjabodebek.kai.id/jadwal-keberangkatan) | Jadwal dan tarif antarstasiun | Tersimpan, 20 Desember 2026 | Tidak perlu |
| [LRT Jakarta](https://www.lrtjakarta.co.id/schedule) | Jadwal dan tarif | Tersimpan, 20 Desember 2026 | Tidak perlu |
| [Comuline](https://api.comuline.com) | Jadwal KRL dari KAI Commuter | Tersimpan, versi 30 Maret 2025 | Tidak perlu |
| [Wikipedia bahasa Indonesia](https://id.wikipedia.org/wiki/MRT_Jakarta) | Tabel tarif MRT (sumber kedua) | Tersimpan, 20 Desember 2026 | Tidak perlu |
| [SKB 3 Menteri](https://www.kemenkopmk.go.id) | Libur nasional dan cuti bersama | Tersimpan | Dokumen resmi |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) dan [Nominatim](https://nominatim.org) | Koordinat stasiun dan tempat, pencarian alamat | Tersimpan, dan langsung saat mencari alamat | Tidak perlu |
| [Valhalla](https://valhalla.github.io/valhalla), cadangan [OSRM](https://project-osrm.org) | Jarak dan bentuk jalan untuk ojek dan jalan kaki | Tersimpan untuk tempat populer, langsung untuk titik lain | Tidak perlu |
| [Esri ArcGIS](https://www.arcgis.com) | Gambar peta standar, jalan, dan satelit | Langsung | Tidak perlu |
| [Open-Meteo](https://open-meteo.com) | Suhu, awan, angin, kelembapan, dan prakiraan | Langsung | Tidak perlu |
| [RainViewer](https://www.rainviewer.com) | Letak hujan dari radar | Langsung | Tidak perlu |
| [TomTom Traffic](https://developer.tomtom.com) | Kemacetan jalan raya | Langsung, bila kuncinya dipasang. Belum aktif di situs online per 21 Desember 2026 | Perlu |

### Data terukur untuk ML

Berkasnya tersimpan di `data/nyata/`, dengan catatan pengolahan di [`SUMBER.json`](data/nyata/SUMBER.json). Data kecepatan jalan memuat © OpenStreetMap contributors dan HERE Traffic, dibagikan kembali dengan lisensi ODbL 1.0.

| Sumber | Pembuat | Isi | Dipakai untuk | Lisensi |
|---|---|---|---|---|
| [Traffic Congestion Dataset: Semarang, Bandung, Jakarta (2025–2026)](https://doi.org/10.5281/zenodo.19211072) | Hadi, F., Wahyuddin, Y., Sabri, L. M., & Indrajit, A. (2026) | Kecepatan rata-rata tiap ruas jalan Jakarta di 8 periode waktu, Maret 2025 sampai Maret 2026 | Melatih dan menguji model waktu tempuh | Open Database License (ODbL) 1.0 |
| [TomTom Traffic Index, Jakarta 2025](https://www.tomtom.com/traffic-index/city/jakarta/) | TomTom | Tingkat kemacetan per jam untuk 7 hari dalam seminggu | Pola per jam serta beda hari kerja dan akhir pekan | Halaman publik, hak cipta TomTom, dikutip dengan menyebut sumber |
| [Evaluasi Perjalanan KRL Commuter Line lintas Duri–Tangerang](https://digilib.ptdisttd.ac.id/865/1/JURNAL%20%28Dika%20Ilham%20Putra%20Wahyudi%29.pdf) | Wahyudi, D. I. P., PTDI-STTD | Keterisian 10 ruas KRL, 2 arah, 8 jam sibuk (160 angka, kondisi 2019) | Melatih dan menguji model kepadatan | Dokumen publik, dikutip dengan menyebut sumber |
| [Evaluasi Kinerja Operasional dan Kinerja Pelayanan KRL Rute Jakarta Kota–Nambo](https://jeiis.ub.ac.id/index.php/jeiis/article/download/28/41) | JEIIS, Universitas Brawijaya | Keterisian 12 kelompok stasiun, pagi dan sore hari kerja (24 angka) | Melatih dan menguji model kepadatan | Artikel jurnal publik, dikutip dengan menyebut sumber |
| [TransJakarta Bus Arrival Time Dataset](https://doi.org/10.5281/zenodo.25189233) | Sianipar, G., Gunawan, R., Sutanto, L., & Sujoko, F. (2026) | 284 pengamatan lapangan di halte TransJakarta, termasuk tingkat keterisian | Rata-rata kepadatan bus per jam | CC BY 4.0 |
| [Analisis Pola Operasi Weekday MRT Jakarta Berdasarkan Kepadatan Penumpang](https://jurnal.ptdisttd.ac.id/index.php/jpsttd/article/download/553/109/745) | Supriadi, Adji, & Widorisnomo (2020), Jurnal Penelitian Sekolah Tinggi Transportasi Darat 11(2) | Penumpang dan jumlah perjalanan MRT per jam pada hari kerja, September 2019 sampai Februari 2020 | Kepadatan MRT dan pola penumpang per jam | Artikel jurnal publik, dikutip dengan menyebut sumber |
| [Keterisian LRT Jabodebek pada jam sibuk 2026](https://www.cnbcindonesia.com/news/20260210164425-4-709922/terungkap-ini-jam-sibuk-lrt-jabodebek) | Pernyataan Executive Vice President LRT Jabodebek, dimuat CNBC Indonesia (10 Februari 2026) | Sekitar 122% pukul 07.00–08.00 dan sekitar 90% pukul 19.00–20.00 | Kepadatan LRT Jabodebek | Berita publik, dikutip dengan menyebut sumber |
| [Keterisian rata-rata LRT Jakarta 2025](https://www.bola.com/news/read/6222017/keterisian-baru-9-persen-lrt-jakarta-fokus-genjot-minat-penumpang) | Pernyataan Direktur Utama PT LRT Jakarta, dimuat Bola.com (27 November 2025) | Rata-rata sekitar 9% | Kepadatan LRT Jakarta | Berita publik, dikutip dengan menyebut sumber |
| [Rata-rata pengguna KRL hari kerja dan akhir pekan, Juni 2024](https://www.merahputih.com/post/read/di-hari-kerja-volume-penumpang-krl-tertinggi-capai-1-010-153-orang) | KAI Commuter melalui MerahPutih | 986.066 orang per hari kerja, 725.888 orang per hari libur dan akhir pekan | Perbandingan keramaian akhir pekan | Berita publik |

---

## Data, asumsi, dan keterbatasan

- **Koordinat** stasiun berasal dari OpenStreetMap (stasiun KRL, MRT, dan LRT selisihnya 0–17 m saat dicek 20 Desember 2026). Koordinat halte bus dari GTFS Transjakarta. Koordinat 73 tempat populer dari OpenStreetMap dan 73 lainnya diisi manual.
- **Data latih ML adalah data terukur**, tetapi cakupannya terbatas. Kecepatan jalan hanya ada untuk Jakarta, jadi ruas bus di Bodetabek memakai tebakan model. Dari 168 ruas bus, 65 diukur langsung. Jalur khusus bus dianggap sama lancarnya dengan jalan di sebelahnya.
- **Data HERE punya 8 periode waktu dan tidak memisahkan hari.** Pola per jam serta beda hari kerja dan akhir pekan diambil dari TomTom Traffic Index.
- **Kepadatan KRL** diukur di lintas Tangerang (2019) dan Nambo, hanya pada jam sibuk hari kerja. Lintas lain memakai tebakan model. Artikel Nambo hanya menulis pagi dan sore, jadi angkanya ditempatkan pada pukul 07.00 dan 17.00.
- **Kepadatan MRT hari kerja** dihitung dari penumpang dan perjalanan per jam September 2019 sampai Februari 2020, dengan kapasitas 920 orang per kereta sesuai jurnalnya. Datanya sebelum pandemi, berlaku untuk seluruh jalur (bukan per ruas atau per arah), dan kapasitas 920 lebih kecil daripada kapasitas penuh sesak, sehingga persentasenya cenderung tinggi.
- **Kepadatan LRT Jabodebek** hanya punya dua angka operator tahun 2026, sekitar 122% pukul 07.00–08.00 dan sekitar 90% pukul 19.00–20.00. Jam lain dan akhir pekan diperkirakan dari bentuk kurva KRL. Arah perjalanan tidak dibedakan. Penelitian [PTDI-STTD](https://digilib.ptdisttd.ac.id/7554/) mencatat angka lebih rendah pada Februari 2024 (51,71% pagi dan 41,01% sore).
- **Kepadatan LRT Jakarta** memakai satu angka rata-rata, 9%, untuk semua jam.
- **Kepadatan lain yang diperkirakan:** KRL di luar jam sibuk, akhir pekan untuk semua kereta, dan bus di jam yang pengamatannya sedikit. Polanya memakai penumpang MRT per jam 2019–2020.
- **Asumsi dalam uji keputusan:** peluang gangguan layanan, naik turunnya kepadatan harian, serta naik turunnya waktu tempuh KRL, MRT, dan LRT. Naik turunnya kecepatan jalan (22%) dihitung dari data HERE.
- **Pencarian nama tempat bukan machine learning**, melainkan pencocokan teks dan geocoding. ML bekerja di bagian angkutan umum.
- **Jadwal KRL** berasal dari jadwal KAI Commuter lewat [API Comuline](https://api.comuline.com) versi 30 Maret 2025, disimpan sekali di `data/jadwal_krl.json`. KAI memakai jadwal baru (Gapeka 2026) sejak 1 Desember 2026, tetapi versi itu belum tersedia di API terbuka, jadi jam KRL di sini masih versi lama. API tidak membedakan hari kerja dan akhir pekan. Cilejit, Daru, Tenjo, Tigaraksa, Jatake, dan JIS tidak punya data yang cocok, jadi jamnya dihitung dari stasiun tetangga dan diberi tanda ±.
- **KRL dari Kampung Bandan ke arah Jatinegara tidak berhenti di Pasar Senen**, sesuai jadwal tersebut. Perencana rute mengikuti aturan ini.
- **Jadwal MRT, LRT Jabodebek, dan LRT Jakarta** diambil dari situs resmi operator (`data/jadwal_resmi.json`), dibedakan hari kerja dan akhir pekan (LRT Jakarta satu jadwal untuk semua hari). Situs LRT Jabodebek tidak menulis arah kereta, jadi skrip memasangkan jam antar stasiun dari lama perjalanan. Sebanyak 82,4% jam di situs terpasang, dan 4,7% jam hasil pasangan adalah hitungan.
- **Jam bus adalah perkiraan**, dihitung dari ujung jalur memakai selang kedatangan resmi GTFS Transjakarta, jadi diberi tanda ±. GTFS tidak membedakan jam sibuk. Bila satu rute punya beberapa pola, dipakai pola reguler dua arah. Transjabodetabek dan 7C jalan 05.00–22.00, koridor TransJakarta 24 jam.
- **Waktu tempuh** KRL, MRT, dan LRT dihitung dari selisih jam di jadwal. Waktu tempuh bus tetap perkiraan (jarak GTFS ÷ 20 km/jam, atau 55 km/jam untuk ruas Transjabodetabek jarak jauh minimal 8 km) karena waktu di GTFS tampak dibuat seragam sekitar 15 km/jam.
- **Tangga, waktu pindah peron, dan tingkat ramai stasiun** adalah perkiraan. Untuk halte bus, perkiraan tangga disesuaikan dengan tanda akses kursi roda di GTFS.
- **Aturan sempat naik:** waktu sampai + waktu pindah peron + 2 menit masuk peron tidak boleh melewati jam berangkat. Lama perjalanan tetap dari prediksi ML. Risiko tidak terangkut saat peron penuh memengaruhi pilihan rute, tetapi tidak menggeser jam.
- **Evaluasi 15 skenario memakai jadwal yang sama dengan Perencana Rute. Uji keputusan, uji 1.500 pasangan acak, dan penentuan urutan banyak tujuan memakai waktu tunggu rata-rata**, jadi waktunya bisa sedikit berbeda dari halaman Perencana Rute.
- **Ojek online:** waktu = jarak jalan yang boleh dilewati motor dari Valhalla (cadangan: garis lurus × 1,6, median dari 451 pasangan titik contoh) ÷ 24 km/jam × faktor macet + 4 menit menunggu; tarif perkiraan (minimal Rp11.000 untuk 4 km, lalu Rp2.700/km, di dalam rentang KP 667/2022 zona II yaitu Rp10.200–11.200 dan Rp2.550–2.800/km). Bukan harga resmi aplikasi. Ojek langsung ditawarkan bila jarak lurusnya ≤ 5 km atau lebih dekat daripada total jarak ke stasiun/halte di kedua ujung.
- **Garis di peta:** garis KRL, MRT, dan LRT mengikuti rel dari OpenStreetMap (126 ruas), garis bus memakai bentuk rute GTFS, dan jalan kaki antarhalte mengikuti jalan dari Valhalla. Enam transfer pendek digambar lurus karena jalur Valhalla memutar terlalu jauh. Garis ojek dan jalan kaki dari tempat populer ke stasiun/halte sudah tersimpan di `data/garis_akses.json`. Titik lain diminta ke Valhalla, lalu OSRM sebagai cadangan. Selama garisnya belum didapat, peta menampilkan garis tipis putus-putus dan browser mencoba lagi otomatis. Garis ini hanya tampilan, jadi waktu dan jarak bus tidak berubah.
- **Tarif angkutan:** KRL Rp3.000 untuk 25 km pertama +Rp1.000/10 km (jaraknya perkiraan dari koordinat). MRT memakai tabel per pasangan stasiun dari Wikipedia bahasa Indonesia (sumber kedua). LRT Jabodebek memakai tabel resmi, maksimal Rp20.000 pada jam sibuk hari kerja dan Rp10.000 di luar itu. LRT Jakarta Rp5.000. TransJakarta Rp3.500 (Rp2.000 pukul 05–07). Integrasi JakLingko maksimal Rp10.000 untuk MRT, TransJakarta, dan LRT Jakarta. Tarif TransJakarta diberitakan naik mulai 1 Januari 2027, jadi angka ini perlu diperbarui setelah besarannya diumumkan.
- Angkot/mikrotrans dan kereta bandara belum dimasukkan. Lin Rangkasbitung dibatasi sampai Tigaraksa.

---

## Etika dan privasi

- **Tanpa akun, riwayat hanya di perangkat.** Pencarian terakhir disimpan di `localStorage` browser, tidak dikirim ke server, dan bisa dihapus lewat tombol Hapus riwayat di halaman Evaluasi.
- **GPS hanya bila diminta.** Lokasi dibaca satu kali saat tombol Lokasi saya ditekan dan browser memberi izin. Titik itu lalu diperlakukan seperti titik asal lain.
- **Yang dikirim ke layanan luar:** teks alamat yang dicari ke Nominatim, dan koordinat titik yang dipilih ke Valhalla atau OSRM untuk menghitung jalan. Browser juga mengunduh gambar peta dari Esri.
- **Cuaca** diambil untuk 13 titik wilayah yang sama bagi semua orang, jadi titik asal pengguna tidak ikut dikirim.
- **Setiap saran punya alasan.** Akurasi ditampilkan apa adanya, dan keputusan akhir tetap di tangan pengguna.

---

## Instalasi & menjalankan

Kebutuhan: **Python 3.10+** (teruji di 3.11.9), serta internet di browser untuk peta dasar dan Leaflet.

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt     # cukup Flask untuk menjalankan situs
python aplikasi.py                  # buka http://127.0.0.1:5000
```

Opsional, lalu lintas live: daftar gratis di <https://developer.tomtom.com>, buat API key, lalu `$env:TOMTOM_API_KEY="kunci-kamu"` (PowerShell) atau `export TOMTOM_API_KEY=kunci-kamu` sebelum `python aplikasi.py`. Jangan menulis kunci di kode atau meng-commit-nya.

Model ML dan laporan sudah tersedia di `model/`. Untuk membangun ulang semuanya, pasang library ML terlebih dahulu:

```bash
pip install -r requirements-ml.txt     # numpy, scipy, scikit-learn, lightgbm, xgboost, catboost, joblib
python skrip/ambil_data_resmi.py      # data/sumber_resmi.json, jadwal_resmi.json dari situs operator (butuh internet)
python skrip/buat_dataset_graf.py      # data/simpul.json, jalur.json
python skrip/buat_dataset_lokasi.py    # data/lokasi_populer.json (--tanpa-osm untuk melewati cek OSM)
python skrip/buat_garis_rel.py         # data/garis_rel.json: garis rel KRL, MRT, dan LRT dari OpenStreetMap lewat Overpass (butuh internet, ±1 menit)
python skrip/buat_garis_jalan.py       # data/garis_jalan.json: garis rute bus dari GTFS, jalan kaki antarhalte dari Valhalla (butuh internet, ±1 menit)
python skrip/buat_garis_akses.py       # data/garis_akses.json: garis ojek & jalan kaki tempat populer ↔ stasiun/halte (butuh internet, ±40 menit, bisa dilanjutkan)
python skrip/buat_jadwal_krl.py        # data/jadwal_krl.json dari API Comuline (butuh internet, data mentah disimpan di .tmp/)
python skrip/ambil_data_nyata.py       # data/nyata/: kecepatan jalan HERE dan pengamatan bus dari Zenodo (butuh internet, unduhan besar)
python skrip/susun_kondisi_nyata.py    # profil_kepadatan.json dan kemacetan_terukur.json dari data/nyata
python skrip/latih_model_ml.py         # ±30 detik (5 model × 2 target) → model/*.pkl, prediksi_segmen.json, laporan_ml.json
python skrip/latih_evaluasi_model.py   # model/laporan_model.json
python skrip/jalankan_evaluasi.py      # dokumen/hasil_evaluasi.md/.csv/.json (--cepat untuk melewati uji menyeluruh)
```

**Automated test:** `python -m unittest discover -s tests -v` (106 test). Cakupannya:

- dataset, cakupan 13 kota/kabupaten, dan tempat populer;
- heuristik konsisten & admissible (termasuk dengan biaya ML, akhir pekan, dan dari/ke tempat);
- A\* = UCS pada sampel pasangan, termasuk rute mal → mal;
- rute berantai, rute alternatif yang berbeda, SA dengan tujuan tetap = brute force;
- tabel prediksi ML, cadangan profil, faktor live hanya untuk bus TransJakarta, Transjabodetabek, dan ojek (TomTom di-*mock*);
- ojek langsung, tidak ada ojek yang disambung ojek, jarak dan garis jalan (Valhalla di-*mock*), dan rute tetap keluar saat layanan mati;
- jadwal: kendaraan yang dipilih selalu yang pertama masih terkejar, kereta yang berakhir sebelum tujuan tidak dipakai, A\* = UCS pada menit acak, dan perjalanan lewat tengah malam;
- susunan halaman dan kecocokan `id` antara HTML dan JavaScript;
- pencarian tempat (OSM di-*mock*), semua halaman dan endpoint API.

**Alamat demo:**

| Tujuan | Alamat |
|---|---|
| Mall Alam Sutera → Summarecon Mall Bekasi | `/?asal=lokasi:mall_alam_sutera&tujuan=lokasi:summarecon_mall_bekasi&jam=7.5` |
| Bogor → 3 tempat → Bogor, urutan otomatis | `/?asal=bogor&tujuan=bogor&singgah=lokasi:grand_indonesia\|lokasi:universitas_indonesia\|lokasi:kota_tua&atur=1&jam=7.5` |
| Tanjung Priok → Lebak Bulus akhir pekan | `/?asal=tanjung_priok&tujuan=lebak_bulus&jam=12&hari=akhir_pekan` |
| Pasar Senen → Sudirman, ramah disabilitas, tema gelap | `/?asal=pasar_senen&tujuan=sudirman&jam=17.5&ramah=1&tema=gelap` |

---

## Deploy ke Vercel

File yang sudah disiapkan: `api/index.py` (mengekspor `app`), `vercel.json` (semua alamat → Flask, menyertakan `data/`, `model/`, `templates/`, `static/`), `.vercelignore`, dan `requirements.txt` yang hanya berisi Flask.

1. Push folder ini ke repositori GitHub (pastikan `.venv/`, `data/cache_geocode.json`, dan `data/cache_jalan.json` tidak ikut; sudah ada di `.gitignore`).
2. Di <https://vercel.com> → **Add New → Project** → impor repositori. Framework preset: **Other**. Tidak perlu build command.
3. **Settings → Environment Variables:** tambahkan `TOMTOM_API_KEY` (Production & Preview). Tanpa variabel ini situs tetap jalan, hanya tanpa data live.
4. Deploy. Buka `/api/status-live` untuk memastikan `"dikonfigurasi": true`.

Catatan Vercel:

- Fungsi serverless tidak bisa menulis ke folder proyek. Cache pencarian OSM dan rute jalan otomatis dipindah ke `/tmp` (hilang saat instance baru dibuat).
- Cache TomTom tersimpan per instance selama 15 menit. Satu kali pembaruan = 18 permintaan, jadi kuota gratis TomTom (2.500 permintaan/hari) cukup untuk ±130 pembaruan per hari.
- Nominatim dan Valhalla FOSSGIS masing-masing membatasi 1 permintaan/detik. Untuk lalu lintas ramai, sebaiknya pakai server sendiri atau layanan berbayar.

---

## API

| Method | Endpoint | Body / parameter | Output utama |
|---|---|---|---|
| `GET` | `/api/jaringan` | – | `simpul`, `line`, `jalur`, `preset_prioritas`, `jam_preset`, `prediksi_ml` |
| `GET` | `/api/lokasi` | – | 146 tempat populer |
| `GET` | `/api/cari-lokasi` | `?q=alam sutera&osm=1` | hasil simpul, tempat populer, dan OpenStreetMap |
| `GET` | `/api/kepadatan` | `?jam=17:30&tanggal=2026-12-25` (hari ini sampai +14 hari) atau `kategori_hari` (nama hari, `hari_kerja`, `akhir_pekan`) | kepadatan 0–100 tiap titik dan faktor kemacetan tiap koridor bus |
| `POST` | `/api/rute` | `asal`, `tujuan`, `singgah`, `jam`, `tanggal` atau `kategori_hari`, `berangkat_sekarang`, `prioritas`, `ramah_disabilitas`, `atur_urutan` | `tahapan`, `total`, `titik`, `prediksi_ml`, `alternatif`, `optimasi_urutan`, `waktu_berangkat`, `status_live` |
| `POST` | `/api/multi-tujuan` | `asal`, `singgah` (2–6), `tujuan` (opsional), `jam`, `kategori_hari`, `prioritas` | urutan SA + HC + brute force (untuk pengujian) |
| `GET` | `/api/garis-jalan` | `?moda=OJEK&asal=-6.17,106.79&tujuan=-6.14,106.81` (`OJEK` atau `JALAN`, hanya Jabodetabek) | `koordinat` garis jalan, atau `null` dengan `coba_lagi: true` bila semua layanan sedang gagal |
| `GET` | `/api/status-live` | – | status TomTom, jam WIB sekarang |
| `GET` | `/api/evaluasi`, `/api/evaluasi.csv` | – | skenario, ringkasan, KPI / CSV |
| `GET` | `/api/laporan-ml`, `/api/laporan-model` | – | isi laporan model |

`jam` bisa ditulis `10:22` atau angka desimal seperti `7.5`. Kode titik: kode simpul (`bogor`), tempat populer (`lokasi:mall_alam_sutera`), atau koordinat (`osm:-6.2,106.8:Nama`). Error mengembalikan status `400` dengan `{"pesan_error": "..."}`.

---

## Struktur folder

```text
ai_transit_route_optimizer/
├── aplikasi.py               Server Flask: 3 halaman + API
├── mesin_rute.py             Graf, titik tempat & ojek, biaya dinamis (ML / live / profil), A*, UCS, alternatif, rute berantai, HC, SA, tarif, XAI
├── jadwal.py                 Keberangkatan berikutnya: jadwal KRL dan perkiraan moda lain
├── pencarian_lokasi.py       Pencarian tempat populer + OpenStreetMap (Nominatim)
├── rute_jalan.py             Jarak & garis jalan dari Valhalla (OpenStreetMap) dengan cadangan OSRM & cache
├── kalender.py               Pilihan tanggal 14 hari, hari libur nasional
├── lalu_lintas_live.py       TomTom Traffic Flow, cache 15 menit, cadangan ML
├── fitur_model.py            Membaca data terukur dan menyusun fitur ML (hanya untuk pelatihan)
├── evaluasi_model.py         Evaluasi keputusan pindah/tetap terhadap hari acak
├── requirements.txt          Runtime (Flask)
├── requirements-ml.txt       Library pelatihan ML
├── api/index.py, vercel.json, .vercelignore   Deploy Vercel
├── data/                     simpul.json, jalur.json, profil_kepadatan.json, sumber_resmi.json, jadwal_resmi.json, lokasi_populer.json, hari_libur.json, garis_jalan.json, garis_rel.json, garis_akses.json, jadwal_krl.json, kemacetan_terukur.json
├── data/nyata/               Data terukur untuk melatih ML dan SUMBER.json
├── model/                    model_*.pkl, prediksi_segmen.json, laporan_ml.json, laporan_model.json
├── skrip/                    ambil_data_resmi.py, buat_dataset_graf.py, buat_dataset_lokasi.py, buat_garis_jalan.py, buat_garis_rel.py, buat_garis_akses.py, buat_jadwal_krl.py, ambil_data_nyata.py, susun_kondisi_nyata.py, latih_model_ml.py, latih_evaluasi_model.py, jalankan_evaluasi.py
├── templates/                dasar, beranda, evaluasi, tentang, rincian_ai, ikon
├── static/                   css/tampilan.css (gaya umum), css/perencana.css (halaman peta), huruf/ (Plus Jakarta Sans), js/ (umum, peta, kalender, pemilih_jam, cuaca, efek_cuaca, perencana, riwayat, evaluasi, geser, rincian), gambar/ (ikon SDG)
├── tests/test_aplikasi.py    106 automated test
└── dokumen/                  hasil_evaluasi.*, gambar/
```

---

## Masalah yang sering muncul

| Masalah | Solusi |
|---|---|
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError` | Aktifkan `.venv`, lalu `pip install -r requirements.txt` (atau `requirements-ml.txt` untuk skrip pelatihan) |
| `UnicodeEncodeError` di terminal Windows | `$env:PYTHONIOENCODING="utf-8"` |
| Badge "Lalu lintas live" tidak muncul | `TOMTOM_API_KEY` belum diatur, mode berangkat bukan "Sekarang", atau API TomTom gagal (otomatis kembali ke ML) |
| Tempat tidak ditemukan | Coba nama lain atau klik langsung di peta. Pencarian OSM butuh internet di server |
| Peta abu-abu | Tidak ada koneksi internet (peta dasar & Leaflet dari CDN) |
| Port 5000 dipakai | `$env:PORT=5001; python aplikasi.py` |

---

**Sumber:** cuaca [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0); radar hujan [RainViewer](https://www.rainviewer.com/); peta dasar © Esri, HERE, Garmin, © OpenStreetMap contributors; geocoding Nominatim (OpenStreetMap); rute jalan Valhalla dari FOSSGIS (OpenStreetMap); lalu lintas TomTom Traffic (opsional); jadwal KRL Comuline (data KAI Commuter); rute, halte, dan selang bus [GTFS Transjakarta](https://gtfs.transjakarta.co.id); jadwal MRT Jakarta, LRT Jabodebek, dan LRT Jakarta dari situs operator; data latih ML HERE Traffic dan OpenStreetMap melalui Zenodo (ODbL), TransJakarta Bus Arrival Time Dataset (CC BY 4.0), TomTom Traffic Index, dan artikel ilmiah di `data/nyata/SUMBER.json`. Huruf: Plus Jakarta Sans (lisensi OFL, `static/huruf/OFL.txt`). Library: Flask, Leaflet.js; untuk pelatihan scikit-learn, LightGBM, XGBoost, CatBoost. Rujukan algoritma: Russell & Norvig, *AIMA* (4th ed.).

> **Disclaimer:** JakaRoute adalah prototipe edukasi dan hasilnya adalah perkiraan. Periksa informasi resmi KAI Commuter, MRT Jakarta, LRT Jabodebek, dan TransJakarta sebelum bepergian.
