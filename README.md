# JakaRoute

**Asisten rute angkutan umum se-Jabodetabek yang menggabungkan machine learning dan algoritma pencarian.** Model ML memperkirakan waktu tempuh dan kepadatan tiap segmen perjalanan. Perkiraan itu langsung menjadi biaya ruas (*edge cost*) untuk Weighted A\* (rute) dan Simulated Annealing (urutan singgah).

- **Dari pintu ke pintu:** ketik mal, kampus, kantor, rumah sakit, atau alamat mana pun (146 tempat populer + pencarian OpenStreetMap). JakaRoute menambahkan jalan kaki atau ojek online ke stasiun/halte terdekat. Bila kedua tempat berdekatan, disarankan ojek langsung beserta pilihan angkutan umumnya. Garis ojek, jalan kaki, dan bus di peta mengikuti jalan sebenarnya.
- **172 titik** (stasiun, halte, terminal), **33 lin**, **13 kota/kabupaten**: KRL, MRT, LRT Jabodebek & LRT Jakarta, 12 koridor TransJakarta, 10 rute Transjabodetabek (termasuk Alam Sutera S61, PIK 2 T31, Sawangan D41, Summarecon Bekasi).
- **Sampai 3 pilihan rute** sekaligus (Tercepat, Termurah, Paling sepi, Sedikit transit), lengkap dengan waktu, jam tiba, ongkos, transit, dan prediksi kepadatan.
- **Satu halaman** untuk rute biasa, rute dengan beberapa tujuan, dan **urutan tujuan otomatis** (Simulated Annealing, dicek dengan brute force).
- **Berangkat sekarang** (jam WIB) atau atur jam & hari sendiri. Lalu lintas jalan raya **live dari TomTom** bila kunci API diatur.
- Perbandingan **5 model ML** (Ridge, Random Forest, LightGBM, XGBoost, CatBoost); yang terbaik dipilih otomatis.

Proyek AOL mata kuliah Artificial Intelligence, Binus University. Topik **SDG 11 Sustainable Cities and Communities** (Target 11.2).

**Demo Live:** https://jakaroute-ai.vercel.app

![Perencana rute JakaRoute: Mall Alam Sutera → Summarecon Mall Bekasi](dokumen/gambar/beranda_tempat.png)

<img src="dokumen/gambar/beranda_hp.png" alt="Tampilan JakaRoute di HP" width="260">

---

## Daftar isi

1. [Arsitektur hybrid AI](#arsitektur-hybrid-ai)
2. [Hasil model machine learning](#hasil-model-machine-learning)
3. [Hasil evaluasi rute](#hasil-evaluasi-rute)
4. [Apakah datanya live?](#apakah-datanya-live)
5. [Instalasi & menjalankan](#instalasi--menjalankan)
6. [Deploy ke Vercel](#deploy-ke-vercel)
7. [Fitur setiap halaman](#fitur-setiap-halaman)
8. [API](#api)
9. [Struktur folder](#struktur-folder)
10. [Data, asumsi, dan keterbatasan](#data-asumsi-dan-keterbatasan)
11. [Masalah yang sering muncul](#masalah-yang-sering-muncul)

---

## Arsitektur hybrid AI

```
nama tempat / alamat ──► daftar tempat populer + OpenStreetMap ──► titik asal/tujuan + ojek/jalan kaki ke stasiun

jam, hari, moda, jarak, kepadatan koridor ──► Model ML (CatBoost) ──► faktor kemacetan & kepadatan per segmen
                                                     (opsional) TomTom live ──► faktor macet bus/tol/ojek saat ini
                                                                             │
asal, singgah, tujuan, prioritas ──────────────────────────────► Weighted A* (biaya ruas = prediksi ML)
                                                                             │
                                          rute alternatif (metode penalti) + Simulated Annealing (urutan singgah)
```

| Peran | Metode |
|---|---|
| Prediksi waktu tempuh segmen | Regresi faktor kemacetan (Ridge / Random Forest / LightGBM / XGBoost / **CatBoost**, dipilih lewat CV) |
| Prediksi kepadatan segmen | Regresi kepadatan → level Sepi (<50%), Sedang (50–74%), Padat (≥75%) |
| Pencarian rute | Weighted A\* pada ruang keadaan (simpul, lin aktif, sudah naik) |
| Pilihan rute | Preset prioritas + metode penalti (ruas terpakai ×1,6), maksimal 3 rute berbeda |
| Rute berantai | A\* per tahap; jam berangkat tahap berikutnya digeser sesuai perkiraan tiba |
| Urutan tujuan otomatis | Simulated Annealing dengan tujuan akhir tetap (diverifikasi brute force) |
| Keputusan pindah/tetap | Ambang hemat hasil validasi silang |

**Biaya ruas:** `Cost = α·Waktu + β·Kepadatan + γ·Transit (+ δ·Tangga)`. Waktu dan kepadatan diambil dari tabel prediksi ML (`model/prediksi_segmen.json`, 48 slot setengah jam × 2 kategori hari, diinterpolasi). Faktor kemacetan di-*clip* ≥ 1, dan kecepatan ojek di bawah v_max, sehingga heuristik `h(n) = α·Haversine/v_max` tetap **admissible dan consistent**. A\* dengan w = 1 tetap optimal (diuji otomatis, termasuk dari/ke tempat).

---

## Hasil model machine learning

Dibuat oleh `python skrip/latih_model_ml.py` → `model/laporan_ml.json`. Tabel yang sama tampil di halaman **Tentang JakaRoute → Model ML**.

**Data:** 77.280 observasi segmen dari 70 hari simulasi (368 segmen berarah × jam acak). Uji memakai 33.120 observasi dari 30 hari lain. Validasi silang 5-lipatan dikelompokkan per hari. Kelima model memakai fitur yang sama dan hyperparameter setara (±400 pohon, kedalaman 6).

| Model | Akurasi level kepadatan | Macro F1 | MAE waktu | R² waktu | Waktu latih | Prediksi/segmen |
|---|---:|---:|---:|---:|---:|---:|
| Tebakan rata-rata (dummy) | 62,14% | 0,256 | 1,99 mnt | 0,808 | – | – |
| Profil jam sibuk tetap (tanpa ML) | 84,66% | 0,765 | 1,39 mnt | 0,898 | – | – |
| Ridge Regression | 69,41% | 0,466 | 1,67 mnt | 0,869 | 0,07 dtk | 0,12 µs |
| Random Forest | 83,85% | 0,746 | 1,49 mnt | 0,893 | 3,24 dtk | 2,96 µs |
| LightGBM | 84,30% | 0,754 | 1,44 mnt | 0,895 | 1,61 dtk | 3,15 µs |
| XGBoost | 84,17% | 0,751 | 1,45 mnt | 0,894 | 3,45 dtk | 1,15 µs |
| **CatBoost (dipakai)** | **84,36%** | **0,754** | **1,44 mnt** | **0,897** | **10,67 dtk** | **0,17 µs** |

**Cara membaca angka ini:**

- **Tiga model gradient boosting praktis setara** (beda < 0,2 poin akurasi). CatBoost dipilih karena MAE validasi silangnya paling kecil, bukan karena dipilih manual.
- **Akurasi 84,4% sedikit di bawah target 85%, dan kami laporkan apa adanya.** Batas atas teoretisnya 84,7%, yaitu akurasi bila rumus pola rata-rata diketahui persis. Sisa kesalahan berasal dari variasi harian acak yang memang tidak bisa ditebak sebelum berangkat. Terhadap kondisi rata-rata jam itu, akurasinya 97,1%.
- **Waktu latih tidak terasa oleh pengguna.** Situs membaca tabel prediksi yang sudah dihitung, jadi tidak perlu memuat library ML sama sekali (penting untuk Vercel).

---

## Hasil evaluasi rute

### 15 skenario (`python skrip/jalankan_evaluasi.py`)

| Kode | Skenario | Hari & jam | Rute standar → JakaRoute | Hemat |
|---|---|---|---:|---:|
| S01 | Bogor → Blok M BCA | Hari kerja 07:30 | 2 jam 37 menit → 2 jam 37 menit | rute sama |
| S02 | Bekasi → Blok M BCA | Hari kerja 07:30 | 1 jam 29 menit → 1 jam 29 menit | rute sama |
| S03 | Depok → Tanah Abang | Hari kerja 07:30 | 1 jam 19 menit → 1 jam 19 menit | rute sama |
| S04 | Tebet → Sudirman | Hari kerja 07:30 | 33 menit → 33 menit | rute sama |
| S05 | Bogor → Blok M BCA | Hari kerja 12:00 | 1 jam 53 menit → 1 jam 53 menit | rute sama |
| S06 | Depok → Jakarta Kota | Hari kerja 12:00 | 1 jam 6 menit → 1 jam 6 menit | rute sama |
| S07 | Jatinegara → Harmoni (TJ) | Hari kerja 17:30 | 1 jam 5 menit → 53 menit | 11 menit (17,5%) |
| S08 | Blok M BCA → Bekasi | Hari kerja 17:30 | 1 jam 37 menit → 1 jam 16 menit | 21 menit (21,9%) |
| S09 | Pasar Senen → Sudirman ♿ | Hari kerja 17:30 | 59 menit → 41 menit | 18 menit (30,5%) |
| S10 | Bogor → Blok M BCA | Hari kerja 21:00 | 1 jam 38 menit → 1 jam 38 menit | rute sama |
| S11 | Serpong → Bundaran HI Bank DKI | Hari kerja 07:30 | 1 jam 22 menit → 1 jam 22 menit | rute sama |
| S12 | Cibinong → Dukuh Atas BNI | Hari kerja 07:30 | 1 jam 56 menit → 1 jam 52 menit | 3 menit (2,8%) |
| S13 | Kuningan (LRT) → Cikarang | Hari kerja 17:30 | 1 jam 46 menit → 1 jam 46 menit | rute sama |
| S14 | Tangerang → Harmoni (TJ) | Hari kerja 07:30 | 1 jam 17 menit → 1 jam 18 menit | 1 menit lebih lama, biaya total lebih rendah |
| S15 | Tanjung Priok → Lebak Bulus Grab | Akhir pekan 12:00 | 2 jam 19 menit → 1 jam 36 menit | 44 menit (31,3%) |

**Ringkasan 15 skenario:**

- Rata-rata waktu dihemat **6,5 menit** per perjalanan (6,9% lebih cepat).
- JakaRoute memilih rute berbeda di 6 dari 15 skenario, 5 di antaranya lebih cepat. Di 9 skenario lain rute standar memang sudah terbaik.
- Waktu mencari satu rute dengan A\* rata-rata beberapa milidetik.

Detail uji menyeluruh (ribuan pasangan acak, A\* = UCS, pelanggaran admissible) ada di `dokumen/hasil_evaluasi.md`.

### Keputusan pindah/tetap terhadap hari acak (`python skrip/latih_evaluasi_model.py`)

Setiap perjalanan uji dinilai sebagai keputusan **Pindah** dari rute standar atau **Tetap**. JakaRoute memutuskan sebelum berangkat (dari prediksi ML), lalu dinilai terhadap hari simulasi yang acak. Ambang terpilih: **7,5 menit-ekuivalen**.

| Uji | Akurasi | Macro F1 |
|---|---:|---:|
| Latih | 94,0% | 0,934 |
| **Uji (pasangan & hari baru)** | **92,0%** | **0,914** |
| Dummy "selalu tetap" | 64,0% | 0,390 |

Optimalitas nyata terhadap rute terbaik yang baru diketahui setelah hari itu selesai: 98,68%.

---

## Apakah datanya live?

| Data | Sumber | Live? |
|---|---|---|
| Suhu, awan, angin, dan prakiraan cuaca | **Open-Meteo** (model ICON dari DWD), diambil langsung oleh browser, cache 15 menit | **Ya**, berupa hasil model cuaca untuk waktu sekarang. Untuk tanggal dan jam lain ditampilkan prakiraannya. |
| Letak hujan saat ini | Radar **RainViewer**, gambar baru tiap 10 menit | **Ya**. Bila radar gagal atau kosong 2 jam terakhir, dipakai data Open-Meteo. |
| Kemacetan jalan untuk bus TransJakarta, Transjabodetabek tol, dan ojek | **TomTom Traffic Flow** (18 titik sampel, cache 15 menit) | **Ya**, bila `TOMTOM_API_KEY` diatur dan pengguna memilih "Berangkat sekarang". Bila API gagal, otomatis kembali ke prediksi ML. |
| Waktu tempuh kereta (KRL, MRT, LRT) | Prediksi ML | Tidak. Tidak ada API posisi kereta yang terbuka. |
| Kepadatan penumpang | Prediksi ML | Tidak. Operator tidak membuka data tap-in/kepadatan secara live. |
| Jarak dan garis jalan untuk ojek & jalan kaki | **Valhalla (FOSSGIS)** dari data OpenStreetMap | Diminta saat rute dicari, lalu disimpan di cache. Isinya bentuk dan jarak jalan, bukan kondisi macet. Bila layanan gagal, dipakai perkiraan garis lurus × 1,6. |
| Koordinat tempat & alamat | Daftar tempat + OpenStreetMap (Nominatim) | Pencarian alamat langsung ke OSM. |

Google Maps tidak dipakai karena API-nya berbayar dan syaratnya melarang menampilkan datanya di atas peta selain Google Maps. Badge **"Lalu lintas live"** hanya muncul bila data TomTom benar-benar dipakai.


**Cuaca hanya informasi dan tampilan**, jadi tidak mengubah pilihan rute atau angka evaluasi. Model ICON dipilih setelah dibandingkan dengan 181 catatan per jam Bandara Soekarno-Hatta dan Halim (13–17 Desember 2026): rata-rata selisih suhu 1,15°C (pilihan bawaan Open-Meteo 1,43°C) dan salah menyebut hujan 27 dari 166 jam kering (bawaan 80). Perbandingan ini kecil, hanya empat hari dan dua lokasi. ICON dipakai sampai 6 hari ke depan, setelah itu model bawaan Open-Meteo.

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
pip install -r requirements-ml.txt     # numpy, scikit-learn, lightgbm, xgboost, catboost, joblib
python skrip/buat_dataset_graf.py      # data/simpul.json, jalur.json, profil_kepadatan.json
python skrip/buat_dataset_lokasi.py    # data/lokasi_populer.json (--tanpa-osm untuk melewati cek OSM)
python skrip/buat_garis_jalan.py       # data/garis_jalan.json: bentuk jalan untuk bus & jalan kaki antarhalte (butuh internet, ±3 menit)
python skrip/buat_garis_akses.py       # data/garis_akses.json: garis ojek & jalan kaki tempat populer ↔ stasiun/halte (butuh internet, ±40 menit, bisa dilanjutkan)
python skrip/buat_jadwal_krl.py        # data/jadwal_krl.json dari API Comuline (butuh internet, data mentah disimpan di .tmp/)
python skrip/latih_model_ml.py         # ±4 menit (5 model × 2 target) → model/*.pkl, prediksi_segmen.json, laporan_ml.json
python skrip/latih_evaluasi_model.py   # model/laporan_model.json
python skrip/jalankan_evaluasi.py      # dokumen/hasil_evaluasi.md/.csv/.json (--cepat untuk melewati uji menyeluruh)
```

**Automated test:** `python -m unittest discover -s tests -v` (88 test). Cakupannya:

- dataset, cakupan 13 kota/kabupaten, dan tempat populer;
- heuristik konsisten & admissible (termasuk dengan biaya ML, akhir pekan, dan dari/ke tempat);
- A\* = UCS pada sampel pasangan, termasuk rute mal → mal;
- rute berantai, rute alternatif yang berbeda, SA dengan tujuan tetap = brute force;
- tabel prediksi ML, cadangan profil, faktor live hanya untuk bus/tol/ojek (TomTom di-*mock*);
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

## Fitur setiap halaman

1. **Perencana Rute (`/`)**: satu halaman untuk semua jenis perjalanan (halaman Multi-Tujuan lama otomatis dialihkan ke sini).
   - Kolom Dari/Ke kosong dengan contoh di placeholder. Saat kolom diklik, muncul 3 saran acak lalu semua lokasi A–Z. Hasil ketikan dikelompokkan: Tempat populer, Stasiun & halte, Hasil OpenStreetMap. Klik peta untuk memilih titik mana pun.
   - Tombol **+ Tambah tujuan** menambah tujuan lain yang bisa dihapus dan diurutkan. Saklar **Atur urutan tujuan otomatis** muncul bila tujuan tambahan ≥ 2. Di kode, API, dan URL namanya tetap `singgah`.
   - **Berangkat:** Berangkat sekarang (jam WIB) atau Pilih waktu (kalender Tanggal, hari ini sampai 14 hari ke depan, dan Jam yang digulir bebas untuk jam dan menit, bisa juga diketik; jam sibuk diberi tulisan). Ini perkiraan menurut pola, bukan ramalan kejadian: model ML mengenal dua pola, hari kerja dan akhir pekan. Libur nasional dan cuti bersama (SKB 3 Menteri, `data/hari_libur.json`, perlu diperbarui tiap tahun) memakai pola akhir pekan. **Utamakan:** dropdown Seimbang, Tercepat, Paling sepi, Sedikit transit.
   - **Jenis peta:** Standar, Jalan, Satelit, dan Kemacetan. Warna Kemacetan adalah perkiraan model ML untuk koridor bus pada hari dan jam yang dipilih (lancar < 1,25× waktu dasar, ramai < 1,65×, macet di atasnya), bukan data lalu lintas langsung. Ikon tempat (mall, kampus, rumah sakit, dan lainnya) tampil penuh mulai zoom 12; klik untuk menjadikannya asal, tujuan, atau tujuan tambahan. Gambar peta diunduh dari server Esri, jadi kecepatannya bergantung pada koneksi internet.
   - **Susunan:** di laptop ada tiga bagian, yaitu isian dan pilihan rute di kiri, peta di tengah, dan detail perjalanan di kanan. Di HP dan tablet tegak, peta di atas dan lembar isi di bawahnya, dengan menu di bilah bawah. Setelah rute ditemukan, isian menyusut jadi satu baris dengan tombol **Ubah**.
   - **Pilihan rute:** kartu Rekomendasi paling atas. Label seperti Tercepat atau Termurah hanya muncul di kartu yang unggul sendiri, maksimal dua label. Tiap kartu punya batang yang lebarnya sesuai lama tiap bagian perjalanan. Arahkan kursor ke kartu untuk melihat rutenya di peta.
   - **Peta:** garis jaringan abu-abu, titik stasiun dan halte menyala sesuai moda (KRL merah, MRT biru, LRT hijau toska, TransJakarta oranye, Transjabodetabek ungu), dan rute pilihan oranye. Setelah rute dipilih, titik yang dilewati tetap menyala dan yang lain meredup. Tombol moda di peta (di HP ada di **Lapisan**) menyalakan atau mematikan titik tiap moda, dan pilihannya diingat. Titik naik diberi label nama lin dan jam berangkat.
   - **Detail perjalanan:** jam tiba, durasi, ongkos, dan garis waktu perjalanan.
   - **Tiga tab:** **Langkah** berisi jam berangkat, jam sampai, dan dua keberangkatan berikutnya (tanda ± berarti perkiraan), dan bisa diklik untuk mendekatkan peta. **Perbandingan** berisi tabel dengan rute standar dan perkiraan kepadatan tiap lin. **Kenapa rute ini?** berisi alasannya.
   - **Beberapa tujuan:** total perjalanan, waktu yang dihemat dari urutan awal, dan daftar tahap yang bisa dipilih.
   - **Cuaca:** kotak di kanan atas peta menampilkan suhu dan kondisi di daerah asal (Jakarta Pusat bila belum dipilih). Klik untuk rincian dan daftar 13 kota/kabupaten. Di peta, hujan, awan, cahaya cerah, dan angin hanya digambar di daerah yang mengalaminya. Mengikuti "Berangkat sekarang" atau waktu yang dipilih. Bila layanan cuaca gagal, kotaknya tidak tampil dan pencarian rute tetap jalan.
   - Tombol **Lapisan** mengatur rute, jaringan, tempat, dan efek cuaca yang tampil di peta, serta memuat keterangan warna.
2. **Evaluasi (`/evaluasi`)**
   - 4 kartu: **Saran rute yang tepat** (akurasi keputusan pindah/tetap), **Tebakan kepadatan yang tepat** (akurasi model ML), Rata-rata waktu dihemat, dan Cakupan Jabodetabek (termasuk kecepatan hitung rute).
   - Grafik lama perjalanan 15 skenario dan peringkat waktu dihemat terbesar.
   - Tabel 15 skenario (Rute standar, Rute JakaRoute, Waktu dihemat) yang bisa diunduh sebagai CSV.
3. **Tentang JakaRoute (`/tentang`)**
   - Paling atas: Analisis model dalam 4 tab: Model ML (dengan **tabel perbandingan 5 model**), Keputusan rute, Penelitian terdahulu, Data (status live hanya tampil bila TomTom aktif).
   - Di bawahnya: Tentang JakaRoute, keunggulan, Latar belakang & SDG 11, Arsitektur hybrid AI, Etika & transparansi (termasuk catatan privasi pencarian OSM).

Tampilan menyesuaikan laptop, tablet, iPhone, dan Android, termasuk posisi miring. Tema terang/gelap tersedia di semua halaman (tombol kanan atas atau `?tema=gelap`).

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
├── fitur_model.py            Fitur ML & pembangkit data observasi segmen (hanya untuk pelatihan)
├── evaluasi_model.py         Evaluasi keputusan pindah/tetap terhadap hari acak
├── requirements.txt          Runtime (Flask)
├── requirements-ml.txt       Library pelatihan ML
├── api/index.py, vercel.json, .vercelignore   Deploy Vercel
├── data/                     simpul.json, jalur.json, profil_kepadatan.json, lokasi_populer.json, hari_libur.json, garis_jalan.json, garis_akses.json, jadwal_krl.json
├── model/                    model_*.pkl, prediksi_segmen.json, laporan_ml.json, laporan_model.json
├── skrip/                    buat_dataset_graf.py, buat_dataset_lokasi.py, buat_garis_jalan.py, buat_garis_akses.py, buat_jadwal_krl.py, latih_model_ml.py, latih_evaluasi_model.py, jalankan_evaluasi.py
├── templates/                dasar, beranda, evaluasi, tentang
├── static/                   css/tampilan.css (gaya umum), css/perencana.css (halaman peta), huruf/ (Plus Jakarta Sans), js/ (umum, peta, kalender, pemilih_jam, cuaca, efek_cuaca, perencana, evaluasi, tentang)
├── tests/test_aplikasi.py    88 automated test
└── dokumen/                  hasil_evaluasi.*, gambar/
```

---

## Data, asumsi, dan keterbatasan

- **Koordinat** stasiun dan tempat populer berasal dari OpenStreetMap (dicek otomatis). Sebagian halte TransJakarta dan beberapa tempat memakai koordinat manual.
- **Data latih ML berasal dari simulator kami sendiri**, karena tidak ada data tap-in atau GPS operator yang terbuka. Akurasi ML mengukur kemampuan menangkap pola simulasi, bukan kondisi nyata hari ini. Data live (bila aktif) hanya kemacetan jalan raya.
- **Pencarian nama tempat bukan machine learning**, melainkan pencocokan teks dan geocoding. ML bekerja di bagian angkutan umum.
- **Jadwal KRL** berasal dari jadwal KAI Commuter lewat [API Comuline](https://api.comuline.com) versi 30 Maret 2025, disimpan sekali di `data/jadwal_krl.json`. Jadwal terbaru bisa berbeda, dan API tidak membedakan hari kerja dan akhir pekan. Cilejit, Daru, Tenjo, Tigaraksa, Jatake, dan JIS tidak punya data yang cocok, jadi jamnya dihitung dari stasiun tetangga dan diberi tanda ±.
- **KRL dari Kampung Bandan ke arah Jatinegara tidak berhenti di Pasar Senen**, sesuai jadwal tersebut. Perencana rute mengikuti aturan ini.
- **Jadwal MRT, LRT, dan bus adalah perkiraan** dari selang kedatangan di `data/jalur.json`, dimulai dari ujung jalur. Jam operasinya MRT 05.00–24.00, LRT Jabodebek 05.20–23.00, LRT Jakarta 05.30–22.05, Transjabodetabek 05.00–22.00 (GTFS TransJakarta), dan koridor TransJakarta 24 jam.
- **Aturan sempat naik:** waktu sampai + waktu pindah peron + 2 menit masuk peron tidak boleh melewati jam berangkat. Lama perjalanan tetap dari prediksi ML. Risiko tidak terangkut saat peron penuh memengaruhi pilihan rute, tetapi tidak menggeser jam.
- **Evaluasi 15 skenario, uji keputusan, dan penentuan urutan banyak tujuan tetap memakai waktu tunggu rata-rata**, jadi waktunya bisa sedikit berbeda dari halaman Perencana Rute.
- **Ojek online:** waktu = jarak jalan motor tanpa tol dari Valhalla (cadangan: garis lurus × 1,6, median dari 451 pasangan titik contoh) ÷ 24 km/jam × faktor macet + 4 menit menunggu; tarif perkiraan (minimal Rp11.000 untuk 4 km, lalu Rp2.700/km). Bukan harga resmi aplikasi. Ojek langsung ditawarkan bila jarak lurusnya ≤ 5 km atau lebih dekat daripada total jarak ke stasiun/halte di kedua ujung.
- **Garis di peta:** semua ruas bus dan jalan kaki antarhalte mengikuti jalan. Garis ojek dan jalan kaki dari tempat populer ke stasiun/halte sudah tersimpan di `data/garis_akses.json`. Titik lain diminta ke Valhalla, lalu OSRM sebagai cadangan. Selama garisnya belum didapat, peta menampilkan garis tipis putus-putus dan browser mencoba lagi otomatis. Garis kereta ditarik lurus antar stasiun. Garis ini hanya tampilan, jadi waktu dan jarak bus tidak berubah.
- **Tarif angkutan** disederhanakan: KRL Rp3.000 untuk 25 km pertama +Rp1.000/10 km; MRT maks. Rp14.000; LRT Rp5.000 + Rp700/km; TJ Rp3.500 (Rp2.000 pukul 05–07); integrasi JakLingko maks. Rp10.000.
- Angkot/mikrotrans dan kereta bandara belum dimasukkan. Lin Rangkasbitung dibatasi sampai Tigaraksa.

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

**Sumber:** cuaca [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0); radar hujan [RainViewer](https://www.rainviewer.com/); peta dasar © Esri, HERE, Garmin, © OpenStreetMap contributors; geocoding Nominatim (OpenStreetMap); rute jalan Valhalla dari FOSSGIS (OpenStreetMap); lalu lintas TomTom Traffic (opsional); jadwal KRL Comuline (data KAI Commuter). Huruf: Plus Jakarta Sans (lisensi OFL, `static/huruf/OFL.txt`). Library: Flask, Leaflet.js; untuk pelatihan scikit-learn, LightGBM, XGBoost, CatBoost. Rujukan algoritma: Russell & Norvig, *AIMA* (4th ed.).

> **Disclaimer:** JakaRoute adalah prototipe edukasi dengan data simulasi. Periksa informasi resmi KAI Commuter, MRT Jakarta, LRT Jabodebek, dan TransJakarta sebelum bepergian.
