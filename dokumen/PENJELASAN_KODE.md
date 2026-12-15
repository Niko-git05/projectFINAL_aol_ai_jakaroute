# Penjelasan Kode JakaRoute (Jabodetabek · 167 Simpul · 146 Tempat · Prediksi ML + Weighted A\* + Simulated Annealing)

Semua file kode di proyek ini ditulis **tanpa inline comment**. Dokumen ini menjelaskan:

- arsitektur aplikasi;
- kegunaan setiap file, konstanta, dan fungsi;
- keputusan desain AI, termasuk cara model machine learning dipakai sebagai biaya ruas;
- kaitan antara kode dan rubrik AOL (desain & akurasi AI, laporan PKM, etika).

Angka hasil terbaru selalu ada di `dokumen/hasil_evaluasi.md`, `model/laporan_ml.json`, dan halaman **Evaluasi** / **Tentang JakaRoute**. Dokumen ini sengaja tidak menyalin semua angka agar tidak basi.

## Daftar isi

1. [Arsitektur & alur data](#1-arsitektur--alur-data)
2. [`skrip/buat_dataset_graf.py`](#2-skripbuat_dataset_grafpy)
3. [`fitur_model.py` & `skrip/latih_model_ml.py`](#3-fitur_modelpy--skriplatih_model_mlpy)
4. [`mesin_rute.py`](#4-mesin_rutepy)
5. [`evaluasi_model.py` & `skrip/latih_evaluasi_model.py`](#5-evaluasi_modelpy--skriplatih_evaluasi_modelpy)
6. [`aplikasi.py`](#6-aplikasipy)
7. [`skrip/jalankan_evaluasi.py`](#7-skripjalankan_evaluasipy)
8. [Halaman web (`templates/`) & skrip browser (`static/js/`)](#8-halaman-web-templates--skrip-browser-staticjs)
9. [Pengujian otomatis (`tests/test_aplikasi.py`)](#9-pengujian-otomatis-teststest_aplikasipy)
10. [Keputusan desain & keterbatasan untuk laporan](#10-keputusan-desain--keterbatasan-untuk-laporan)
11. [Tempat, ojek, rute alternatif, data live & Vercel](#11-tempat-ojek-rute-alternatif-data-live--vercel)

---

## 1. Arsitektur & alur data

```text
skrip/buat_dataset_graf.py ──► data/simpul.json            (167 simpul, 13 kota/kabupaten)
                               data/jalur.json             (30 lin, 224 ruas termasuk 40 transfer jalan kaki)
                               data/profil_kepadatan.json  (kurva 24 jam per moda, hari kerja & akhir pekan)
                                        │
skrip/latih_model_ml.py ◄── fitur_model.py (bangkitkan data latih dari simulator)
        │
        ▼
model/model_waktu_segmen.pkl, model/model_kepadatan_segmen.pkl  (CatBoost terpilih lewat CV dari 5 kandidat)
model/prediksi_segmen.json   (tabel prediksi: ruas × hari kerja/akhir pekan × 48 slot setengah jam)
model/laporan_ml.json        (metrik uji jujur, perbandingan model, feature importance)
                                        │
                                        ▼
                                 mesin_rute.py  (engine AI murni, tanpa Flask)
            biaya ruas = prediksi ML  →  Weighted A* per kaki  →  Simulated Annealing untuk urutan
                     ┌──────────────────┼──────────────────────┐
                     ▼                  ▼                      ▼
              aplikasi.py        skrip/jalankan_evaluasi.py   tests/test_aplikasi.py
         (Flask: 3 halaman +     (dokumen/hasil_evaluasi       (71 test: graf, heuristik,
           11 endpoint JSON)       .md / .csv / .json)          optimalitas, ML, tempat, live, API)
                     │
                     ▼ JSON
              Browser: Leaflet (peta) + JS vanilla
```

Engine AI dipisah dari Flask, sehingga aplikasi web, skrip evaluasi laporan, dan unit test memakai **kode yang sama persis**. Angka di laporan PKM pun pasti sama dengan yang tampil di aplikasi.

Model ML tidak dipanggil di setiap ekspansi A\*. Setelah pelatihan, model dijalankan sekali untuk semua ruas dan semua slot waktu, lalu hasilnya disimpan sebagai tabel. Saat mencari rute, engine cukup membaca tabel dan menginterpolasi antar-slot, sehingga satu rute tetap dihitung dalam hitungan milidetik.

---

## 2. `skrip/buat_dataset_graf.py`

Membangun dataset graf dari daftar stasiun/halte yang ditulis tangan (koordinat dicek silang dengan OpenStreetMap), lalu memvalidasinya.

| Konstanta | Isi |
|---|---|
| `DAFTAR_SIMPUL` | 167 stasiun/halte/terminal: `id`, nama, moda, lat/lng, `kota` (Jakarta Pusat … Kab. Bekasi, Kab. Tangerang), `faktor_hub`, `ramah_disabilitas`, `waktu_transfer_internal_menit`, `tingkat_tangga_internal` |
| `DAFTAR_LINE` | 30 lin layanan + `JALAN`: KRL (Bogor/Nambo, Cikarang, Rangkasbitung s.d. Tigaraksa, Tangerang, Tanjung Priok), MRT, LRT Jabodebek & LRT Jakarta, koridor TransJakarta, serta Transjabodetabek/Royaltrans (profil `TOL`). Masing-masing punya warna peta, headway, `faktor_kepadatan`, dan `profil_kemacetan` |
| `SEGMEN_LINE` | Urutan simpul setiap lin. Ruas dibentuk dari pasangan simpul berurutan. |
| `TRANSFER_JALAN_KAKI` | 40 transfer antar-moda (misalnya Sudirman ↔ Dukuh Atas, Juanda ↔ Harmoni) beserta tingkat tangga/JPO |
| `FAKTOR_LINTASAN_MODA` | Pengali haversine → jarak lintasan nyata per moda |
| `KURVA_KEPADATAN_MODA`, `FAKTOR_KEMACETAN_MODA` | 24 nilai per moda untuk hari kerja dan akhir pekan (kunci berakhiran `_akhir_pekan`) |
| `KATEGORI_HEADWAY_PER_JAM` | Jam 0–23 → `malam` / `normal` / `sibuk` |
| `PUSAT_KOTA` | Monas, dipakai untuk menentukan arah ruas (masuk atau keluar kota) |

Fungsi:

- `hitung_jarak_haversine_km`: jarak garis lurus di permukaan bumi.
- `buat_daftar_simpul`, `buat_daftar_jalur`: membentuk simpul dan ruas (`jarak = haversine × faktor lintasan`, `waktu_dasar = jarak / kecepatan moda`), termasuk ruas transfer jalan kaki.
- `periksa_dataset`: memastikan graf terhubung, tidak ada id ganda, dan **setiap ruas ≥ haversine**. Syarat terakhir ini yang membuat heuristik admissible.
- `main`: menulis tiga file JSON dan mencetak jumlah simpul, ruas, dan v_max (55,29 km/jam).

---

## 3. `fitur_model.py` & `skrip/latih_model_ml.py`

### 3.1 Data & fitur (`fitur_model.py`)

Tidak ada data tap-in atau GPS publik per ruas untuk seluruh Jabodetabek. Karena itu, data latih **dibangkitkan dari simulator perjalanan** proyek ini sendiri. Hal ini ditulis terang di halaman Tentang JakaRoute.

- `daftar_segmen_berarah()`: semua ruas kendaraan berarah (368 ruas, tanpa jalan kaki).
- `vektor_fitur(jalur, jam, akhir_pekan)` menghasilkan `NAMA_FITUR`:
  - `jam_keberangkatan`, `jam_sin`, `jam_cos` (jam dibuat siklis agar 23:30 dekat dengan 00:00);
  - `kategori_hari` (0 hari kerja, 1 akhir pekan);
  - one-hot moda (`moda_KRL`, `moda_MRT`, `moda_LRT`, `moda_TJ`) dan `lewat_tol`;
  - `jarak_km`, `waktu_jadwal_menit`, `kepadatan_koridor` (faktor kepadatan historis lin);
  - `faktor_hub`, `arah_masuk_kota`, `jarak_pusat_km`.
- `observasi_segmen(...)`: satu observasi "nyata" untuk satu ruas pada satu jam di satu hari. Nilainya berasal dari kondisi hari acak `mesin_rute.buat_kondisi_hari` (kemacetan lognormal per lin, gangguan acak, kepadatan acak) ditambah derau per perjalanan (`SIMPANGAN_PER_PERJALANAN` = 0,05).
- `bangkitkan_data(daftar_hari, benih, jumlah_jam, saring_jam)`: untuk setiap hari dan setiap ruas, mengambil `jumlah_jam` jam acak di jam operasi 05:00–23:30. Hari dengan `hari % 7 ∈ {5, 6}` dianggap akhir pekan.
- `kelas_level`, `nama_level`: kepadatan → kelas Sepi (< 0,50), Sedang (0,50–0,75), Padat (≥ 0,75).

Ada dua target:

| Target | Arti | Dipakai sebagai |
|---|---|---|
| `faktor` | pengali waktu tempuh terhadap jadwal | waktu tempuh ruas |
| `kepadatan` | indeks kepadatan 0–0,99 di dalam kendaraan | penalti kepadatan dan badge level |

### 3.2 Pelatihan (`skrip/latih_model_ml.py`)

1. Data latih dari hari 0–69, data uji dari hari 1000–1029. Hari uji tidak pernah dilihat saat pelatihan.
2. Lima kandidat, yaitu Ridge, Random Forest, LightGBM, XGBoost, dan CatBoost (hyperparameter setara: ±400 pohon, kedalaman 6), dibandingkan dengan **GroupKFold(5) per hari** (satu hari tidak boleh muncul di latih dan validasi sekaligus). Model dengan MAE validasi silang terkecil dipilih untuk tiap target.
3. Model terpilih dievaluasi di data uji, bersama dua pembanding: *dummy* (selalu rata-rata) dan `profil_statis` (rumus profil generator tanpa variasi harian).
4. Metrik yang dilaporkan:
   - regresi: MAE, RMSE, R², MAPE;
   - level kepadatan: akurasi, macro F1, matriks konfusi 3×3, akurasi per kategori hari;
   - uji **jam yang tidak pernah dilihat** (09–11 dan 19–21 disembunyikan saat latih);
   - **batas atas teoretis** akibat derau harian dan akurasi terhadap kondisi rata-rata;
   - permutation importance tiap fitur.
5. Untuk setiap kandidat dicatat juga **waktu latih** (`detik_latih`) dan **waktu prediksi per baris** (`mikrodetik_per_prediksi`).
6. Menyimpan `model/model_waktu_segmen.pkl`, `model/model_kepadatan_segmen.pkl` (joblib), `model/prediksi_segmen.json`, dan `model/laporan_ml.json`.

Selama membangkitkan data, skrip memanggil `mesin_rute.aktifkan_prediksi_ml(False)` agar label tidak tercampur prediksi model lama.

Hasil uji saat ini (CatBoost terpilih untuk kedua target):

| Model | Akurasi level kepadatan | Macro F1 | MAE waktu | Waktu latih (2 target) |
|---|---:|---:|---:|---:|
| Ridge | 69,41% | 0,466 | 1,67 menit | 0,07 detik |
| Random Forest | 83,85% | 0,746 | 1,49 menit | 3,24 detik |
| LightGBM | 84,30% | 0,754 | 1,44 menit | 1,61 detik |
| XGBoost | 84,17% | 0,751 | 1,45 menit | 3,45 detik |
| **CatBoost (dipakai)** | **84,36%** | 0,754 | **1,44 menit** (R² 0,897) | 10,67 detik |

Batas atas teoretis 84,66%, dummy 62,14%, akurasi terhadap kondisi rata-rata 97,1%. Tiga model gradient boosting hanya berbeda < 0,2 poin; CatBoost menang tipis pada MAE validasi silang. Waktu latih tidak berpengaruh ke pengguna, karena situs hanya membaca tabel prediksi.

Target awal ≥ 85% tidak tercapai. Penyebabnya bukan model yang lemah: label mengandung variasi harian acak yang memang tidak bisa diprediksi dari fitur apa pun. Bahkan rumus generator data itu sendiri hanya mencapai 84,7%. Angka ini dilaporkan apa adanya, tidak ditulis keras di kode.

---

## 4. `mesin_rute.py`

### 4.1 Konstanta

| Konstanta | Nilai | Arti |
|---|---|---|
| `PENALTI_TRANSIT_MENIT` | 10 | Penalti per pindah lin, dalam menit-ekuivalen (dikali γ) |
| `PENALTI_TANGGA_PER_TINGKAT` | 12 | δ per tingkat tangga/JPO saat mode ramah disabilitas aktif |
| `PENALTI_PERON_PADAT_MENIT` | 12 | Penalti tambahan × kepadatan peron saat transit |
| `AMBANG_KEPADATAN_NYAMAN` | 0,35 | Di bawah nilai ini kepadatan tidak dikenai penalti |
| `PENGALI_PENALTI_KEPADATAN` | 1,2 | Pada kepadatan 100%, penalti = 1,2 × waktu tempuh |
| `AMBANG_TERTINGGAL_KERETA` | 0,8 | Di atas 80% kepadatan peron, ada risiko tidak terangkut |
| `BATAS_KEPADATAN` | 0,99 | Batas atas indeks kepadatan |
| `BATAS_TITIK_SINGGAH` | 6 | Batas singgah, agar brute-force validasi (720 permutasi) tetap cepat |
| `JUMLAH_SLOT_PREDIKSI` | 48 | Slot setengah jam di tabel prediksi ML |
| `BATAS_LEVEL_KEPADATAN` | 0,50 / 0,75 | Batas Sepi / Sedang / Padat |
| `PRESET_PRIORITAS` | 4 preset | `seimbang`, `tercepat`, `terlengang`, `minim_transit` untuk α/β/γ |
| `SKENARIO_EVALUASI` | 15 skenario | S1–S10 Jakarta dan sekitarnya; S11–S15 wilayah penyangga (Serpong, Cibinong, Cikarang, Tangerang, Tanjung Priok akhir pekan) |
| `NAMA_MODA` | — | Nama tampilan moda |

### 4.2 Graf, profil, dan hari

- `muat_graf()` (di-cache): membaca ketiga JSON, membuat daftar tetangga dua arah, dan menghitung `kecepatan_maksimum_kmj`.
- `interpolasi_kurva(kurva, jam)`: interpolasi linear antar-jam.
- `kunci_profil(nama, akhir_pekan)`: memilih kurva hari kerja atau `_akhir_pekan`.
- `ambil_headway`, `ambil_faktor_kemacetan`, `hitung_faktor_arah`, `hitung_kepadatan_simpul`, `hitung_kepadatan_jalur`: semuanya menerima `akhir_pekan`. Pada akhir pekan, faktor arah komuter = 1 (tidak ada arus pagi/sore satu arah).

### 4.3 Integrasi prediksi ML

- `muat_prediksi_ml()` (di-cache): membaca `model/prediksi_segmen.json`, atau `None` bila belum ada.
- `aktifkan_prediksi_ml(aktif)`, `prediksi_ml_tersedia()`: sakelar untuk pelatihan dan pengujian.
- `interpolasi_slot(deret, jam)`: interpolasi linear di antara 48 slot.
- `perkiraan_segmen(jalur, jam, akhir_pekan)`: **titik masuk ML ke pencarian.**
  - Bila tabel tersedia, mengembalikan `faktor` (di-*clip* ≥ 1,0), `kepadatan` (0–0,99), dan `sumber = "ml"`.
  - Bila tidak, memakai profil historis dengan `sumber = "profil"`. Aplikasi tetap berjalan tanpa file model.
  - Clip `faktor ≥ 1` menjamin waktu tempuh tidak pernah lebih cepat dari jadwal. Karena jadwal sendiri ≥ jarak/v_max, heuristik A\* tetap admissible dan konsisten.
- `muat_laporan_ml()`, `info_prediksi_ml()`: ringkasan model (nama, akurasi, batas atas) untuk badge di UI.
- `level_kepadatan(nilai)`: nilai → Sepi/Sedang/Padat.
- `format_durasi(menit)`: `179 → "2 jam 59 menit"`, `60 → "1 jam"`, `49 → "49 menit"`.

### 4.4 Fungsi biaya

`buat_bobot(prioritas, alfa, beta, gamma, ramah_disabilitas, akhir_pekan)` mengembalikan α, β, γ, δ, dan flag `akhir_pekan`.

`hitung_rincian_langkah(line_sebelumnya, sudah_naik, jalur, jam, bobot, kondisi)` adalah inti model biaya. Untuk satu ruas:

1. `waktu_tempuh = waktu_dasar × faktor` dari `perkiraan_segmen` (prediksi ML).
2. Bila **naik lin baru**:
   - `waktu_tunggu = headway/2`;
   - ada waktu tertinggal bila peron > 80%.
3. Bila naik lin baru setelah sudah naik sebelumnya, langkah itu dihitung sebagai transit, ditambah waktu transfer dan tangga internal stasiun.
4. `penalti_kepadatan = waktu_tempuh × max(0, c − 0,35)/0,65 × 1,2`, dengan `c` = kepadatan prediksi ML, ditambah penalti peron padat saat transit.
5. `biaya = α·waktu_total + β·penalti_kepadatan + γ·10·transit + δ·tangga`.

Fungsi mengembalikan semua komponen beserta `faktor_kemacetan` dan `sumber_perkiraan`, sehingga evaluator, XAI, dan tabel UI memakai rincian yang sama dengan pencarian.

Bila parameter `kondisi` diisi (dari `buat_kondisi_hari`), ruas memakai kondisi hari acak itu. Mode ini hanya untuk membangkitkan data dan menguji keputusan, bukan untuk rute di aplikasi.

`hitung_heuristik(simpul, tujuan, bobot)` = `α × haversine / v_max × 60`.

### 4.5 Pencarian

- `cari_rute_informasi(...)`: **Weighted A\*** (`pakai_heuristik=True`) atau **UCS** (`False`).
  - **Keadaan** = `(simpul, lin aktif, sudah_naik)`, agar "tetap di KRL Bogor" berbeda dari "pindah ke KRL Cikarang" di Manggarai.
  - Antrean prioritas `heapq` dengan pemecah seri `itertools.count`, dan daftar tertutup `sudah_diperluas`.
  - Dua ruas jalan kaki berturut-turut dilarang.
  - Log iterasi (g, h, f, ukuran open set) tetap tersedia untuk laporan.
- `cari_rute_jarak_terpendek(asal, tujuan)`: **baseline** Dijkstra pada `jarak_km` saja, tanpa jam dan kepadatan.

### 4.6 Evaluasi rute, ringkasan tahap & XAI

- `hitung_tarif_kelompok`, `hitung_tarif`: tarif per kelompok moda dengan batas JakLingko.
- `evaluasi_rute(daftar_jalur, jam, bobot)`: menjalankan ulang `hitung_rincian_langkah` sepanjang rute. Hasilnya meliputi:
  - waktu total dan komponennya;
  - `status_kepadatan` (persen rata-rata, puncak, level, level puncak, sumber ML/profil);
  - lin termacet (`susun_line_termacet` menghitung pengali dari tunda dan waktu dasar);
  - segmen peta berwarna sesuai level kepadatan ML (`susun_segmen_peta`);
  - tarif, biaya f, komponen biaya, dan langkah perjalanan.
- `ringkas_moda(langkah)`, `ringkas_tahap(nomor, hasil_ai, nama_asal, nama_tujuan, jam)`: satu baris tabel perjalanan (asal → tujuan, jam berangkat, moda/koridor, durasi teks, jarak, transit, tarif, kepadatan).
- `jumlahkan_tahapan(tahapan)`: total durasi, jarak, transit, tarif, dan waktu tiba.
- `hitung_kontribusi_faktor`, `buat_penjelasan_xai`: memecah selisih biaya terhadap rute terpendek menjadi faktor (kemacetan, peron padat, jadwal, lintasan, transit, aksesibilitas), lalu menulis narasi faktor dominan. Narasi juga menyebut prediksi ML: "Prediksi machine learning untuk pukul … kepadatan rata-rata … (level), puncak …%".

### 4.7 Perencanaan rute

- `rencanakan_rute(asal, tujuan, jam, prioritas, ramah_disabilitas, bobot_heuristik, …, akhir_pekan)`: memvalidasi input, menjalankan baseline, A\*, dan UCS, lalu mengembalikan:
  - perbandingan dengan rute terpendek;
  - rasio optimalitas;
  - keputusan, keyakinan, dan XAI;
  - `permintaan.kategori_hari`;
  - `prediksi_ml`.
- `rencanakan_rute_berantai(daftar_titik, jam, …)`: rute **A → B → C → … dengan urutan tetap**.
  - A\* dijalankan per kaki. Jam berangkat kaki berikutnya = jam sebelumnya + waktu tempuh kaki itu, sehingga prediksi ML ikut bergeser sesuai jam.
  - Dua titik: hasil `rencanakan_rute` ditambah `titik`, `tahapan`, dan `total`.
  - Lebih dari dua titik: `detail_tahap` (AI, baseline, keputusan, keyakinan, XAI per kaki), `tahapan`, dan `total` dengan `waktu_tiba`.
  - Titik berurutan yang sama ditolak.

### 4.8 Urutan tujuan terbaik

- `hitung_biaya_urutan`, `daftar_tetangga_urutan` (swap + 2-opt).
- `jalankan_hill_climbing`: pembanding *steepest-ascent*.
- `jalankan_simulated_annealing`: langkah acak swap/2-opt, terima langkah memburuk dengan peluang `exp(−Δ/T)`, T₀ = 0,3 × biaya awal, `T ← 0,95·T` setiap 25 iterasi, benih 42.
- `jalankan_brute_force`: semua permutasi, sebagai validasi optimum.
- Parameter `akhir` (`normalisasi_akhir`): `None` = akhir bebas, `0` = kembali ke asal, indeks lain = tujuan akhir tetap. HC, SA, dan brute-force memakai aturan yang sama.
- `optimasi_multi_tujuan(asal, daftar_singgah, jam, …, akhir_pekan, tujuan)`: membangun matriks biaya dengan A\* (biaya ruas dari prediksi ML), menjalankan SA, HC, dan brute-force, lalu mengembalikan hasil ringkas (urutan, biaya, perkiraan waktu, rasio terhadap brute-force).
- `rencanakan_perjalanan(asal, tujuan, jam, singgah, …, atur_urutan)`: titik masuk tunggal perencana. Bila `atur_urutan` aktif dan singgah ≥ 2, SA menyusun ulang singgah (tujuan tetap di akhir), lalu rute berantai dihitung pada urutan itu. Hasilnya diberi `optimasi_urutan`: urutan awal vs terbaik, waktu keduanya dari rute berantai sungguhan, `hemat_teks` ("38 menit"), dan apakah sama dengan brute-force. Tanpa singgah, hasil juga diberi `alternatif`.

### 4.9 Evaluasi untuk laporan & data jaringan

- `ringkas_hasil_skenario`: satu baris per skenario, termasuk `kategori_hari`, moda baseline/AI, dan durasi teks.
- `ringkas_kelompok`, `jalankan_evaluasi(bobot_heuristik)`: 15 skenario, ringkasan semua / jam sibuk / di luar jam sibuk.
- `ringkas_kpi_evaluasi(evaluasi)`: 4 KPI halaman Evaluasi, yaitu:
  - akurasi keputusan rute (`akurasi_keputusan_persen`, dari `laporan_model.json`);
  - akurasi ML beserta batas atasnya;
  - rata-rata efisiensi waktu dan jumlah skenario yang lebih cepat;
  - waktu komputasi rata-rata/maksimum;
  - cakupan simpul, lin, dan wilayah.
- `jalankan_analisis_sensitivitas_w`: dipakai skrip laporan saja (bagian w tidak tampil di UI).
- `ambil_kepadatan_jaringan(jam, akhir_pekan)`, `ambil_data_jaringan()`: data peta, termasuk `jumlah_wilayah` dan `prediksi_ml`.

---

## 5. `evaluasi_model.py` & `skrip/latih_evaluasi_model.py`

Selain model ML per ruas, keputusan akhir JakaRoute ("pindah dari rute terpendek atau tetap") juga diuji sebagai klasifikasi dua kelas:

- **Hari simulasi:** `buat_kondisi_hari(benih, skala)` membangkitkan kondisi acak satu hari.
- **Label:** UCS pada kondisi hari itu (*hindsight*). Label = Pindah bila rute terpendek ≥ 10% dan ≥ 5 menit-ekuivalen lebih buruk.
- **Prediksi:** JakaRoute menyarankan pindah bila prediksi hemat ≥ ambang m. Ambang dipilih dengan validasi silang 5-lipatan pada macro F1.
- **Sampel:** graf 167 simpul punya ±27.700 pasangan, sehingga `sampel_pasangan()` mengambil 1.500 pasangan (`JUMLAH_PASANGAN_SAMPEL`), dibagi 70/30 (benih 42). `uji_optimalitas_w` memakai 600 pasangan.
- **Fungsi utama:** `kumpulkan_sampel`, `hitung_metrik_klasifikasi`, `validasi_silang`, `tuning_ambang`, `uji_optimalitas_w`, `jalankan_evaluasi_model`.
- **Di aplikasi:** `putuskan_rekomendasi` membaca ambang dari `model/laporan_model.json`. `hitung_keyakinan` menjalankan 60 hari simulasi untuk peluang rute JakaRoute lebih baik serta hemat median/P10/P90.

---

## 6. `aplikasi.py`

- `alamat_statis(nama_file)`: URL statis dengan `?v=<mtime>` (*cache busting*).
- `tambah_header_keamanan`: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`.
- Validasi input:
  - `respons_error`, `ambil_json_permintaan`, `baca_bilangan`, `baca_boolean`;
  - `baca_akhir_pekan` (`kategori_hari` berisi nama hari `senin`–`minggu`, `hari_kerja`, atau `akhir_pekan`; nama hari dipetakan ke dua pola yang dikenal model ML). Bila ada `tanggal`, `kalender.baca_tanggal` memeriksa format dan rentang 14 hari, lalu libur nasional/cuti bersama dari `data/hari_libur.json` dihitung sebagai akhir pekan;
  - `hari_sesuai_hari_ini` (hari yang dipilih harus sama dengan hari ini agar perjalanan dianggap "sekarang" dan memakai lalu lintas live);
  - `baca_daftar_kode` (daftar singgah).

  Semua `ValueError` diubah menjadi `400 {"pesan_error": ...}`.
- `ambil_evaluasi_tersimpan`: hasil evaluasi di-cache karena deterministik.
- **Halaman:** `/`, `/evaluasi`, `/tentang`. `/multi-tujuan` dan `/tentang-ai` dialihkan (301). `/tentang` menerima `laporan`, `laporan_ml`, `perbandingan_ml` (hasil `ringkas_perbandingan_ml`: tabel 5 model, nilai terbaik per kolom, dan kalimat kesimpulan yang disusun dari angka), jumlah simpul/ruas/lin/wilayah/tempat, dan `status_live`.
- `baca_waktu_berangkat`: bila `berangkat_sekarang` bernilai benar, jam dan jenis hari diambil dari waktu WIB server (dibulatkan 15 menit).
- **API:**

  | Endpoint | Isi |
  |---|---|
  | `/api/jaringan` | simpul, ruas, lin, wilayah, info ML |
  | `/api/kepadatan` | kepadatan per simpul dan `kemacetan` per koridor bus (`hitung_kemacetan_koridor`, arah termacet) pada `jam` dan `tanggal` atau `kategori_hari` |
  | `/api/rute` | `asal`, `tujuan`, `singgah`, `jam`, `tanggal` atau `kategori_hari`, `berangkat_sekarang`, `prioritas`, `ramah_disabilitas`, `atur_urutan` → `rencanakan_perjalanan` di dalam `pakai_lalu_lintas_live`; menambah `waktu_berangkat` dan `status_live` |
  | `/api/multi-tujuan` | urutan terbaik SA (ringkas) + HC + brute-force, untuk pengujian |
  | `/api/lokasi` | daftar tempat populer |
  | `/api/cari-lokasi` | `?q=…&osm=0/1` → hasil simpul, tempat populer, dan OpenStreetMap |
  | `/api/garis-jalan` | `?moda=OJEK/JALAN&asal=lat,lng&tujuan=lat,lng` → bentuk jalan dari `rute_jalan.py`; di luar Jabodetabek `400`, layanan mati `null` |
  | `/api/status-live` | status TomTom, jam WIB sekarang, jenis hari |
  | `/api/evaluasi` | hasil 15 skenario + `kpi` + `daftar_skenario` |
  | `/api/evaluasi.csv` | CSV UTF-8 BOM `evaluasi_skenario_jakaroute.csv` |
  | `/api/laporan-ml` | isi `model/laporan_ml.json` |
  | `/api/laporan-model` | isi `model/laporan_model.json` |
- Server hanya mendengarkan `127.0.0.1`, dan debug mati kecuali `FLASK_DEBUG=1`.

---

## 7. `skrip/jalankan_evaluasi.py`

Menghasilkan bahan **Bab 4 laporan PKM**:

- `jalankan_uji_menyeluruh()`: 1.500 pasangan sampel × 4 jam. Skrip menghitung:
  - % AI ≤ baseline;
  - % A\* = UCS;
  - rata-rata hemat dan ekspansi;
  - jumlah **pelanggaran admissible**.
- `susun_markdown(...)` menulis bagian berikut:
  - 4.1 desain pengujian;
  - 4.2 hasil 15 skenario (durasi format "X jam Y menit");
  - 4.3 ringkasan;
  - 4.4 sensitivitas w;
  - 4.5 uji menyeluruh;
  - 4.6 contoh jejak iterasi A\*;
  - 4.7 narasi XAI;
  - 4.8 model ML (dibaca dari `model/laporan_ml.json`);
  - 4.9 pembahasan berbasis data, tanpa pernyataan yang ditulis keras.
- `main()`: argumen `--cepat` melewati uji menyeluruh. Output ke `dokumen/hasil_evaluasi.md`, `.csv`, dan `.json`.

---

## 8. Halaman web (`templates/`) & skrip browser (`static/js/`)

| Template | Isi |
|---|---|
| `dasar.html` | Layout, navigasi 3 halaman, lencana SDG 11, tombol tema. **Tanpa footer.** Disclaimer data simulasi dipindah ke kartu Etika di Tentang. Skrip kecil di `<head>` menerapkan tema sebelum render. |
| `beranda.html` | Satu-satunya halaman perencana (gabungan Perencanaan Rute dan Multi-Tujuan): asal, daftar singgah, saklar "Atur urutan tujuan otomatis" (muncul bila singgah ≥ 2), tujuan, Berangkat (Berangkat sekarang / Pilih waktu dengan kalender Tanggal (hari ini sampai +14 hari, dari `kalender.daftar_tanggal`) dan dropdown Jam tiap 30 menit), dropdown Utamakan, ramah disabilitas. Kolom kosong dengan placeholder contoh; hasil baru muncul setelah asal dan tujuan dipilih. Hasil: kartu Pilihan rute (maks. 3), kartu optimasi urutan, Peta dengan seluruh rantai rute, badge prediksi ML, ringkasan hasil, tabel perjalanan (Tahap, Asal → Tujuan, Transportasi, Estimasi waktu, Status kepadatan ML), pemilih tahap untuk perbandingan & linimasa, lalu 4 kartu fitur (Jaringan Terintegrasi, Prediksi ML, Optimasi & Multi-Singgah, SDG 11). |
| `evaluasi.html` | 4 kartu (Saran rute yang tepat, Tebakan kepadatan yang tepat, Rata-rata waktu dihemat, Cakupan Jabodetabek) dan satu tabel Skenario, Rute Standar, Rute JakaRoute, Waktu Dihemat, serta unduhan CSV. |
| `tentang.html` | Paling atas tab analisis model: model ML (KPI, cara pelatihan, tabel perbandingan 5 model dengan waktu latih/prediksi, perbandingan per target, matriks konfusi, feature importance, ketahanan), keputusan rute, penelitian terdahulu, dan data. Di bawahnya pengantar Tentang JakaRoute dan 3 kartu: Latar Belakang & SDG 11.2, Arsitektur Hybrid AI (bahasa sehari-hari), Etika & Transparansi. |

| Skrip | Isi |
|---|---|
| `umum.js` | Objek global `JakaRoute`:<br>• tema;<br>• `ambilJson`/`kirimJson`;<br>• `buatPilihSimpul`, combobox pencarian: saat dibuka menampilkan Saran lokasi (3 tempat acak) dan Semua lokasi (A–Z); saat mengetik menampilkan kelompok Tempat populer, Stasiun & halte, dan Hasil OpenStreetMap (dipanggil setelah jeda 450 ms bila hasil lokal < 3);<br>• `formatDurasi` ("X jam Y menit"), format jam dan Rupiah;<br>• `lencanaLevel` untuk chip Sepi/Sedang/Padat;<br>• `amankanHtml` (escape XSS), ekspor, notifikasi, `bacaParameterUrl`. |
| `peta.js` | `PetaJakaRoute.buat`:<br>• empat jenis peta (Standar mengikuti tema, Jalan, Satelit, Kemacetan); tile lama dilepas setelah tile baru siap, dan tile gagal dicoba ulang;<br>• ikon tempat per kategori (titik kecil bila peta jauh);<br>• jaringan menyala per line (diredupkan saat ada rute) dan cincin kepadatan;<br>• popup "Jadikan asal/tujuan" dan "+ Tambah tujuan";<br>• rute AI dan rute standar; ojek digambar garis hijau putus-putus;<br>• klik di mana saja di peta untuk menjadikan titik itu asal/tujuan/singgah (kode `osm:`);<br>• tooltip "kepadatan ML x% (level)". |
| `kalender.js` | `KalenderJakaRoute.buat`: panel kalender bulanan. Pilihannya dibaca dari `<select id="pilih-tanggal">` tersembunyi yang diisi server, jadi hanya hari ini sampai +14 hari yang bisa diklik. Libur diberi warna, titik, dan nama. Mendukung tombol panah, Enter, dan Esc. |
| `perencana.js` | Kelola singgah (tambah, hapus, naik/turun). Mode Berangkat sekarang (jam WIB lewat `Intl`) atau Pilih waktu. Memilih jenis peta dan menyimpannya di `localStorage`. Membaca dan menulis parameter URL (`asal`, `tujuan`, `singgah` dipisah `|`, `atur`, `jam`, `tanggal` (tautan lama dengan `hari` tetap diterima), `prioritas`, `ramah`). Kartu Pilihan rute: klik untuk ganti prioritas atau pratinjau rute alternatif. Lencana "Lalu lintas live" bila TomTom aktif. Hitung ulang otomatis dengan jeda. Menggambar rantai rute dengan penanda A/1/2/B, badge ML, tabel per segmen (satu kaki) atau per kaki (multi-kaki), dan perbandingan/linimasa per tahap. |
| `evaluasi.js` | Render KPI dan tabel skenario, dengan tautan "Buka ↗" ke perencana (termasuk `&hari=`). |
| `tentang.js` | Navigasi tab dengan hash URL dan tombol panah. |

Chart.js tidak dipakai lagi. Feature importance di halaman Tentang memakai batang CSS sederhana yang disertai nilai angka.

---

## 9. Pengujian otomatis (`tests/test_aplikasi.py`)

71 test, dijalankan dengan `python -m unittest discover -s tests`.

| Kelas | Yang diuji |
|---|---|
| `UjiDatasetGraf` | Graf terhubung; cakupan Jabodetabek (≥ 150 simpul, 4 moda, nama simpul di Bogor, Depok, Tangerang, Bekasi, Cikarang, Tigaraksa, Parungpanjang, Tanjung Priok, Serpong; atribut wilayah); jarak ruas ≥ haversine; waktu dasar ≥ jarak/v_max |
| `UjiHeuristik` | **Konsistensi** h pada semua ruas untuk sepertiga tujuan, hari kerja dan akhir pekan; h(tujuan) = 0; **admissible** terhadap biaya UCS |
| `UjiPencarian` | **A\* = UCS pada 700 pasangan sampel** (hari kerja 17:30 dan akhir pekan 12:00) dengan biaya prediksi ML; biaya AI ≤ baseline; biaya evaluator = biaya pencarian; rute tersambung; batas w × optimal; jam sibuk lebih padat dari malam; akhir pekan pagi lebih sepi; toggle disabilitas; input salah ditolak |
| `UjiRuteBerantai` | Rute A → … → E tersambung berurutan; dua titik = rute biasa; titik berurutan sama ditolak |
| `UjiFormatDurasi` | `format_durasi` dan `level_kepadatan` |
| `UjiPrediksiMl` | Tabel prediksi mencakup semua ruas kendaraan; biaya rute bersumber `ml`; cadangan `profil` saat ML dimatikan; laporan ML jujur (akurasi ≤ batas atas, tidak ditulis keras) |
| `UjiTarif` | Tarif KRL, batas MRT, TJ pagi dini |
| `UjiMultiTujuan` | SA dan HC mencapai optimum brute-force; SA deterministik; batas singgah |
| `UjiEvaluasi` | 15 skenario memenuhi target optimalitas dan tidak lebih buruk dari baseline |
| `UjiKeputusanDanKondisiAcak` | Hari acak deterministik; keputusan pindah/setara/sama; keyakinan dalam rentang |
| `UjiEvaluasiModel` | Metrik klasifikasi; evaluasi pada subset kecil |
| `UjiTitikTempat` | Rute mal → mal (akses + angkutan + akses); A\* = UCS dan admissible dari/ke tempat; titik OSM & validasi batas; alternatif berbeda; alias `terlengang`; SA dengan akhir tetap = brute-force |
| `UjiOjek` | Tempat berdekatan = satu ojek langsung + pilihan Angkutan umum; ojek/jalan kaki ke stasiun selalu disambung angkutan umum pada 120 pasangan acak; perjalanan jauh tetap naik angkutan umum |
| `UjiRuteJalan` | Jarak jalan dipakai ojek dan disimpan di cache; layanan mati tetap memberi rute; bentuk garis; batas wilayah dan jarak; garis jaringan menyambung ke stasiun (Valhalla di-*mock*, test tidak butuh internet) |
| `UjiLaluLintasLive` | Faktor live hanya ke bus/tol/ojek, kereta tetap `ml`; pemuat di-*mock*; tanpa kunci = tidak live |
| `UjiPencarianLokasi` | Pencarian lokal; OSM di-*mock* dan difilter ke batas Jabodetabek |
| `UjiAplikasiWeb` | 3 halaman `200` tanpa `<footer>`, `/multi-tujuan` 301, dropdown Utamakan, kalender tanggal, dropdown jam, batas 14 hari, libur nasional, pemilih jenis peta, kemacetan koridor bus, placeholder kosong; nama hari dipetakan ke kategori; hari lain tidak dianggap "sekarang"; API jaringan/kepadatan (dengan `kategori_hari`); rute biasa dan berantai akhir pekan; input salah `400`; multi-tujuan; evaluasi + KPI + CSV; `/api/laporan-ml` |

---

## 10. Keputusan desain & keterbatasan untuk laporan

1. **Mengapa ML di dalam biaya ruas, bukan di luar pencarian?** Model memprediksi waktu tempuh dan kepadatan setiap ruas. Prediksi itulah yang dijumlahkan A\* dan dioptimasi SA, jadi rute yang dipilih benar-benar bergantung pada prediksi ML, bukan sekadar diberi label setelahnya.
2. **Mengapa tabel prediksi, bukan memanggil model langsung?** Satu pencarian bisa memperluas ratusan keadaan. Memanggil CatBoost di setiap ekspansi akan memperlambat rute dari milidetik ke detik. Tabel 48 slot dengan interpolasi memberi hasil yang hampir sama dengan biaya jauh lebih kecil.
3. **Menjaga optimalitas.** Faktor waktu ML di-*clip* ≥ 1, sehingga waktu tempuh tidak pernah lebih cepat dari jadwal dan heuristik `α × haversine / v_max` tetap admissible serta konsisten. Ini diverifikasi: A\* = UCS pada semua pasangan uji dan tidak ada pelanggaran admissible.
4. **Mengapa baseline memakai jarak?** Rute "terpendek" adalah cara yang umum dipakai orang dan aplikasi peta sederhana. Membandingkannya dengan biaya dinamis menunjukkan nilai tambah AI secara langsung.
5. **Keadaan dengan lin aktif.** Tanpa lin aktif dalam keadaan, transit di dalam satu stasiun tidak terdeteksi. Konsekuensinya, ruang keadaan lebih besar daripada jumlah simpul.
6. **Heuristik hanya memakai suku α.** Suku kepadatan, transit, dan tangga bisa bernilai nol, sehingga memasukkannya ke h akan merusak sifat admissible.
7. **Mengapa SA bila brute-force bisa?** Untuk ≤ 6 titik brute-force masih murah dan dipakai sebagai **validasi**. SA dipakai karena tetap layak untuk 10+ titik, sedangkan brute-force O(n!).
8. **Keterbatasan:**
   - data latih ML berasal dari simulator, bukan sensor atau tap-in nyata. Akurasi 84,36% berarti "model mempelajari pola simulator dengan baik", bukan "akurat terhadap kondisi lapangan";
   - akurasi level kepadatan dibatasi variasi harian acak (batas atas ±84,7%);
   - jadwal dimodelkan sebagai headway rata-rata, bukan GTFS;
   - tarif adalah aproksimasi;
   - gangguan operasional nyata (kereta mogok, banjir) tidak dimodelkan;
   - topologi lin disederhanakan (halte kunci, bukan semua halte);
   - pada rute berantai, setiap kaki memakai jam tiba kaki sebelumnya, sedangkan matriks biaya multi-tujuan dihitung pada jam berangkat awal.
9. **Etika:**
   - setiap rekomendasi menyertakan alasan dan hal yang perlu diperhatikan, termasuk biaya yang naik;
   - badge ML selalu menampilkan akurasi uji sebenarnya;
   - mode ramah disabilitas memberi bobot besar pada tangga/JPO;
   - wilayah penyangga (Bogor, Depok, Tangerang, Bekasi) diperlakukan setara dengan Jakarta;
   - tidak ada data pribadi yang disimpan;
   - kartu Etika di halaman Tentang menyatakan bahwa data adalah simulasi.

---

## 11. Tempat, ojek, rute alternatif, data live & Vercel

### 11.1 Tempat populer & OpenStreetMap
- `skrip/buat_dataset_lokasi.py` menulis `data/lokasi_populer.json`: 146 tempat (mal, kampus, rumah sakit, wisata, transportasi, perkantoran, perumahan) dengan alias. Koordinat dicek ke Nominatim; koordinat OSM dipakai bila selisihnya ≤ 3 km, selain itu koordinat manual dipertahankan.
- `pencarian_lokasi.py`: `cari_lokal` (skor tepat 100 / awalan 80 / kata 60 / substring 40), `cari_osm` (Nominatim, kotak Jabodetabek, jeda 1,1 detik, cache memori + `data/cache_geocode.json`, atau `/tmp` di Vercel), dan `cari_lokasi` yang memanggil OSM hanya bila hasil lokal < 3. User-Agent generik `JakaRoute/1.0 (proyek edukasi)`; tidak ada data pribadi yang dikirim.
- Pencocokan nama tempat **bukan** machine learning, melainkan pencarian teks dan geocoding. ML tetap bekerja di bagian angkutan umum.

### 11.2 Simpul virtual & ojek (`mesin_rute.py`)
- Kode titik `lokasi:<id>` dan `osm:<lat>,<lng>:<Nama>` (tanpa status di server). `graf_dengan_titik(asal, tujuan)` menyalin graf secara dangkal ke `ContextVar`, menambah simpul virtual, dan menghubungkannya ke 3 simpul terdekat, simpul terdekat tiap moda dalam 10 km, serta semua simpul dalam jarak jalan kaki.
- Jarak ≤ 1,2 km: jalan kaki (×1,3, 4,5 km/jam). Lebih jauh: lin `OJEK` (jarak jalan nyata dari `rute_jalan.py`, cadangannya garis lurus × 1,6; 24 km/jam dibagi faktor macet jalan raya, tunggu 4 menit). Tarif ojek minimal Rp11.000 untuk ≤ 4 km, lalu Rp2.700/km.
- `tambah_akses_langsung`: ruas ojek langsung asal → tujuan bila jarak lurusnya ≤ 5 km, atau lebih dekat daripada total jarak ke stasiun terdekat di kedua ujung.
- `saring_akses`: ojek ke stasiun/halte paling jauh setengah jarak lurus perjalanan (stasiun terdekat selalu boleh), supaya ojek tidak melewati tujuan lalu naik kereta balik.
- `langkah_sia_sia`: rute yang tidak langsung harus naik angkutan umum minimal sekali. Aturan ini mencegah ojek → stasiun → ojek dan ojek → stasiun → jalan kaki, dan berlaku di A\* maupun Dijkstra. Untuk itu keadaan Dijkstra menyimpan `(simpul, sudah_naik)`; pada rute antar stasiun nilainya selalu sama, jadi hasil evaluasi tidak berubah.
- Ojek tidak dihitung sebagai transit. Kecepatannya di bawah v_max, sehingga heuristik tetap admissible (diuji).

### 11.3 Rute alternatif
`rute_alternatif` menjalankan setiap preset prioritas, lalu metode penalti: ruas yang sudah dipakai dikalikan 1,6 lewat `pengali_jalur`, hingga 5 percobaan. Rute yang lebih lambat dari 1,5× rute tercepat dibuang. Maksimal 3 rute berbeda, diberi label Tercepat, Termurah, Paling sepi, atau Sedikit transit.

Bila rute terbaiknya ojek langsung, satu pilihan berlabel **Angkutan umum** selalu disertakan. Pilihan ini dicari dengan ruas ojek langsung ditutup dan biaya ojek lain dikalikan 2, supaya porsi angkutan umumnya lebih besar.

### 11.4 Lalu lintas live (`lalu_lintas_live.py`)
- Sumber: TomTom Traffic Flow Segment API. Kunci diambil dari env var `TOMTOM_API_KEY` dan tidak pernah ditulis di kode.
- Satu titik sampel per lin TransJakarta/tol (18 titik). Faktor = `currentTravelTime / freeFlowTravelTime`, dibatasi 1–4 (jalan ditutup = 4). Cache 15 menit, 8 permintaan paralel, timeout 4 detik; bila gagal, mundur 60 detik dan kembali ke prediksi ML.
- Faktor dipakai di atas prediksi ML hanya bila pengguna memilih "Berangkat sekarang" (±45 menit dari jam WIB sekarang), dan hanya untuk bus TJ, Transjabodetabek tol, serta ojek (median faktor). **Kereta dan kepadatan penumpang selalu prediksi ML**, karena tidak ada data live yang terbuka untuk keduanya.

### 11.5 Rute jalan (`rute_jalan.py`)
- Sumber: Valhalla milik FOSSGIS (data OpenStreetMap, tanpa kunci). Profil `motor_scooter` untuk ojek (tidak lewat tol) dan `pedestrian` untuk jalan kaki.
- `muat_jarak_jalan`: satu permintaan matriks (maksimal 100 sel) per pencarian. Untuk dua titik arahnya tepat; untuk banyak tujuan jarak pulang dianggap sama dengan jarak pergi. Hasilnya dipakai `buat_jalur_akses` lewat `pakai_jarak_jalan` (`ContextVar`).
- `muat_garis_jalan`: bentuk jalan, diurai dari polyline6 lalu disederhanakan dengan Douglas-Peucker. Peramban memintanya setelah rute tampil, sehingga hasil tidak menunggu garis.
- Jeda 1,1 detik antar permintaan. Cache memori + `data/cache_jalan.json` (`/tmp` di Vercel) berisi pasangan koordinat dan hasilnya, tanpa identitas pengguna. Bila gagal, layanan tidak dipanggil selama 60 detik dan jarak memakai perkiraan.
- `skrip/buat_garis_jalan.py` membuat `data/garis_jalan.json` sekali saja untuk ruas bus dan jalan kaki antarhalte. Ruas yang memutar lebih dari 1,8× jarak lurus + 0,4 km tetap lurus.

### 11.6 Deploy Vercel
- `api/index.py` mengekspor `app` dari `aplikasi.py`; `vercel.json` mengarahkan semua alamat ke fungsi itu dan menyertakan folder `data`, `model`, `templates`, `static`.
- `requirements.txt` hanya berisi Flask, karena runtime tidak memuat numpy/scikit-learn (membaca `model/prediksi_segmen.json`). Library ML ada di `requirements-ml.txt`, hanya untuk melatih ulang.
- `.vercelignore` mengecualikan `.venv`, `tests`, `dokumen`, `skrip`, dan `model/*.pkl`.

