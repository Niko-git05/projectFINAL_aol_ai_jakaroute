# Hasil Evaluasi JakaRoute (Bab 4 Laporan)

Dibangkitkan otomatis oleh `python skrip/jalankan_evaluasi.py` pada 2026-12-14. Jaringan: 167 simpul, 224 ruas, v_max = 55.3 km/jam. Semua angka memakai data simulasi Jabodetabek. Biaya tiap segmen berasal dari prediksi machine learning (aktif).

## 4.1 Desain pengujian

Setiap skenario dijalankan dengan tiga algoritma pada fungsi biaya dan jam keberangkatan yang sama:

1. **Baseline (Dijkstra jarak)**: rute dengan jarak fisik terpendek, tanpa memperhitungkan kepadatan, waktu tunggu, dan jam sibuk.
2. **JakaRoute (Weighted A\*, w = 1)**: f(n) = g(n) + w·h(n), dengan Cost = α·Time + β·CrowdingPenalty + γ·TransferPenalty (+ δ·Stairs bila mode ramah disabilitas aktif), h(n) = α·Haversine/v_max. Time dan Crowding tiap segmen adalah prediksi model ML (faktor kemacetan di-clip ≥ 1 agar h(n) tetap admissible).
3. **Acuan optimal (UCS)**: Uniform Cost Search pada fungsi biaya yang sama tanpa heuristik, untuk mengukur rasio optimalitas A\*.

Rute baseline dinilai ulang dengan metrik yang sama (waktu termasuk tunggu, tarif, transit, kepadatan) agar perbandingan adil.

## 4.2 Hasil 15 skenario

| Kode | Skenario | Hari & jam | Prioritas | Waktu B → AI | Hemat waktu | Tarif B → AI | Transit B → AI | Kenyamanan B → AI | Efisiensi f | Optimalitas A\* | Ekspansi A\*/UCS |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 | Bogor → Blok M BCA | Hari kerja 07:30 | Seimbang | 2 jam 37 menit → 2 jam 37 menit | 0,0% | Rp3.500 → Rp3.500 | 0 → 0 | 35,2 → 35,2 | 0,0% | 100,00% | 92 / 106 |
| S02 | Bekasi → Blok M BCA | Hari kerja 07:30 | Seimbang | 1 jam 29 menit → 1 jam 29 menit | 0,0% | Rp3.500 → Rp3.500 | 0 → 0 | 36,2 → 36,2 | 0,0% | 100,00% | 61 / 82 |
| S03 | Depok → Tanah Abang | Hari kerja 07:30 | Seimbang | 1 jam 19 menit → 1 jam 19 menit | 0,0% | Rp4.000 → Rp4.000 | 1 → 1 | 16,0 → 16,0 | 0,0% | 100,00% | 75 / 81 |
| S04 | Tebet → Sudirman | Hari kerja 07:30 | Paling sepi | 33 menit → 33 menit | 0,0% | Rp3.000 → Rp3.000 | 1 → 1 | 8,1 → 8,1 | 0,0% | 100,00% | 60 / 64 |
| S05 | Bogor → Blok M BCA | Hari kerja 12:00 | Seimbang | 1 jam 53 menit → 1 jam 53 menit | 0,0% | Rp3.500 → Rp3.500 | 0 → 0 | 57,0 → 57,0 | 0,0% | 100,00% | 58 / 73 |
| S06 | Depok → Jakarta Kota | Hari kerja 12:00 | Seimbang | 1 jam 6 menit → 1 jam 6 menit | 0,0% | Rp5.000 → Rp5.000 | 0 → 0 | 61,8 → 61,8 | 0,0% | 100,00% | 25 / 33 |
| S07 | Jatinegara → Harmoni (TJ) | Hari kerja 17:30 | Seimbang | 1 jam 5 menit → 53 menit | 17,5% | Rp3.000 → Rp6.500 | 1 → 1 | 22,2 → 32,6 | 17,3% | 100,00% | 114 / 129 |
| S08 | Blok M BCA → Bekasi | Hari kerja 17:30 | Seimbang | 1 jam 37 menit → 1 jam 16 menit | 21,9% | Rp3.500 → Rp10.000 | 0 → 1 | 30,9 → 19,3 | 2,5% | 100,00% | 141 / 187 |
| S09 | Pasar Senen → Sudirman ♿ | Hari kerja 17:30 | Seimbang | 59 menit → 41 menit | 30,5% | Rp3.500 → Rp3.000 | 1 → 1 | 28,0 → 27,9 | 57,1% | 100,00% | 27 / 36 |
| S10 | Bogor → Blok M BCA | Hari kerja 21:00 | Seimbang | 1 jam 38 menit → 1 jam 38 menit | 0,0% | Rp3.500 → Rp3.500 | 0 → 0 | 72,2 → 72,2 | 0,0% | 100,00% | 30 / 37 |
| S11 | Serpong → Bundaran HI Bank DKI | Hari kerja 07:30 | Seimbang | 1 jam 46 menit → 1 jam 22 menit | 23,1% | Rp13.000 → Rp8.000 | 2 → 2 | 30,1 → 21,2 | 15,1% | 100,00% | 37 / 45 |
| S12 | Cibinong → Dukuh Atas BNI | Hari kerja 07:30 | Seimbang | 1 jam 56 menit → 1 jam 52 menit | 2,8% | Rp5.000 → Rp14.100 | 2 → 2 | 18,6 → 27,3 | 6,3% | 100,00% | 65 / 73 |
| S13 | Kuningan (LRT) → Cikarang | Hari kerja 17:30 | Seimbang | 1 jam 46 menit → 1 jam 46 menit | 0,0% | Rp12.300 → Rp12.300 | 1 → 1 | 18,5 → 18,5 | 0,0% | 100,00% | 217 / 247 |
| S14 | Tangerang → Harmoni (TJ) | Hari kerja 07:30 | Seimbang | 1 jam 31 menit → 1 jam 18 menit | 14,3% | Rp6.500 → Rp6.500 | 2 → 1 | 32,4 → 25,6 | 13,7% | 100,00% | 29 / 33 |
| S15 | Tanjung Priok → Lebak Bulus Grab | Akhir pekan 12:00 | Seimbang | 2 jam 19 menit → 1 jam 36 menit | 31,3% | Rp13.000 → Rp16.000 | 3 → 2 | 34,8 → 37,8 | 34,4% | 100,00% | 150 / 179 |

Keterangan: B = rute konvensional (baseline). Kenyamanan = 100 − rata-rata kepadatan tertimbang waktu. Efisiensi f = penurunan biaya total f(n) AI terhadap baseline.

## 4.3 Ringkasan: jam sibuk vs di luar jam sibuk

| Metrik | Semua (15) | Jam sibuk | Di luar jam sibuk |
|---|---:|---:|---:|
| Jumlah skenario | 15 | 11 | 4 |
| Rata-rata hemat waktu (menit) | 9,0 | 8,3 | 10,9 |
| Rata-rata hemat waktu (%) | 9,4% | 10,0% | 7,8% |
| Rata-rata penurunan kepadatan (%) | -0,7% | -1,4% | 1,1% |
| Rata-rata efisiensi biaya f (%) | 9,8% | 10,2% | 8,6% |
| Rata-rata selisih tarif (AI − B) | +Rp1.106 | +Rp1.236 | +Rp750 |
| Rata-rata selisih transit (AI − B) | -0,07 | +0,00 | -0,25 |
| Optimalitas A\* minimum | 100,00% | 100,00% | 100,00% |
| AI tidak lebih buruk dari baseline (biaya f) | 100,0% | 100,0% | 100,0% |
| Rata-rata ekspansi A\* / UCS | 78,7 / 93,7 | 83,5 / 98,5 | 65,8 / 80,5 |
| Rute AI berbeda dari baseline | 7 | 6 | 1 |

## 4.4 Analisis sensitivitas bobot heuristik w

| w | Rata-rata ekspansi A\* | Rata-rata ekspansi UCS | Optimalitas rata-rata | Optimalitas minimum | Waktu A\* (ms) |
|---:|---:|---:|---:|---:|---:|
| 1 | 78,7 | 93,7 | 100,00% | 100,00% | 1,27 |
| 1.25 | 75,1 | 93,7 | 100,00% | 100,00% | 1,34 |
| 1.5 | 70,7 | 93,7 | 100,00% | 100,00% | 1,23 |
| 2 | 63,1 | 93,7 | 100,00% | 100,00% | 1,18 |
| 3 | 52,2 | 93,7 | 100,00% | 100,00% | 1,50 |

Waktu eksekusi (ms) bergantung pada perangkat. Nilai di atas diukur pada laptop pengembang dan hanya untuk perbandingan relatif.

## 4.5 Uji menyeluruh sampel acak pasangan asal–tujuan

1.500 pasangan acak (benih 42) dari 27.722 pasangan simpul diuji pada 4 jam preset (prioritas Seimbang, hari kerja), total 6.000 perencanaan rute (112,9 detik).

| Jam | Periode | Pasangan | AI ≤ baseline | A\* = UCS (optimal) | Optimalitas min. | Rute berbeda | Rata-rata hemat waktu | Rata-rata efisiensi f | Hemat maks. (mnt) | Ekspansi A\*/UCS | Pelanggaran admissible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 07:30 | jam sibuk pagi | 1500 | 100,00% | 100,00% | 100,00% | 49,3% | 9,4% | 10,7% | 114,1 | 101,2 / 124,6 | 0 |
| 12:00 | jam normal | 1500 | 100,00% | 100,00% | 100,00% | 47,3% | 8,4% | 11,2% | 77,6 | 91,3 / 123,5 | 0 |
| 17:30 | jam sibuk sore | 1500 | 100,00% | 100,00% | 100,00% | 48,4% | 10,0% | 10,9% | 126,0 | 108,9 / 126,2 | 0 |
| 21:00 | malam hari yang sepi | 1500 | 100,00% | 100,00% | 100,00% | 45,1% | 7,4% | 9,6% | 74,6 | 93,0 / 127,5 | 0 |

Rata-rata hemat waktu di sini dihitung atas semua pasangan sampel, termasuk pasangan yang rutenya sama (hemat 0%), sehingga nilainya lebih kecil dari rata-rata skenario terpilih.

## 4.6 Contoh jejak iterasi Weighted A\* (S01, 20 ekspansi pertama)

| Langkah | Simpul | Line aktif | g(n) | h(n) | f(n) | Open set |
|---:|---|---|---:|---:|---:|---:|
| 1 | Bogor | - | 0.000 | 42.226 | 42.226 | 0 |
| 2 | Bogor (Halte Transjabodetabek) | JALAN | 13.577 | 42.608 | 56.185 | 1 |
| 3 | Cilebut | KRL_BOGOR | 28.760 | 34.546 | 63.306 | 1 |
| 4 | Bojonggede | KRL_BOGOR | 43.648 | 30.023 | 73.671 | 2 |
| 5 | Citayam | KRL_BOGOR | 61.024 | 24.667 | 85.690 | 2 |
| 6 | Bogor | KRL_BOGOR | 46.284 | 42.226 | 88.510 | 3 |
| 7 | Depok | KRL_BOGOR | 79.044 | 19.486 | 98.530 | 3 |
| 8 | Bogor (Halte Transjabodetabek) | JALAN | 59.862 | 42.608 | 102.470 | 3 |
| 9 | Depok Baru | KRL_BOGOR | 85.594 | 17.923 | 103.516 | 2 |
| 10 | Terminal Depok | JALAN | 92.571 | 17.995 | 110.567 | 3 |
| 11 | Pondok Cina | KRL_BOGOR | 95.722 | 15.578 | 111.300 | 3 |
| 12 | Universitas Indonesia | KRL_BOGOR | 99.843 | 14.565 | 114.408 | 3 |
| 13 | Universitas Pancasila | KRL_BOGOR | 108.285 | 12.244 | 120.529 | 3 |
| 14 | Lenteng Agung | KRL_BOGOR | 112.549 | 11.250 | 123.799 | 3 |
| 15 | Pondok Rajeg | KRL_NAMBO | 98.678 | 26.293 | 124.971 | 3 |
| 16 | Tanjung Barat | KRL_BOGOR | 121.513 | 9.102 | 130.615 | 4 |
| 17 | Citayam | KRL_NAMBO | 107.171 | 24.667 | 131.838 | 4 |
| 18 | Cibinong | KRL_NAMBO | 104.758 | 27.314 | 132.072 | 3 |
| 19 | Pasar Minggu | KRL_BOGOR | 131.583 | 7.309 | 138.892 | 3 |
| 20 | Nambo | KRL_NAMBO | 115.593 | 29.745 | 145.338 | 3 |

Log lengkap tiap rute tersedia di respons `/api/rute` (`log_iterasi`).

## 4.7 Penjelasan AI (XAI) per skenario

- **S01** (Bogor → Blok M BCA, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 92 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S02** (Bekasi → Blok M BCA, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 61 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S03** (Depok → Tanah Abang, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 75 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S04** (Tebet → Sudirman, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 60 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S05** (Bogor → Blok M BCA, 12:00): Pada pukul 12:00 (jam normal), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 58 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S06** (Depok → Jakarta Kota, 12:00): Pada pukul 12:00 (jam normal), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 25 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S07** (Jatinegara → Harmoni (TJ), 17:30): JakaRoute memilih lintasan yang lebih cepat ditempuh pada pukul 17:30 walaupun jaraknya 11.28 km (rute standar 10.17 km), lalu mengalihkan rute melalui TransJakarta Koridor 1 (transit di Dukuh Atas (TJ)) dengan penghematan waktu 11 menit.
- **S08** (Blok M BCA → Bekasi, 17:30): JakaRoute menghindari Transjabodetabek Bekasi–Blok M (via Tol) karena pada pukul 17:30 jalan tol sedang macet (waktu tempuh ×2.45, tertunda ±42 menit), lalu mengalihkan rute melalui MRT Lin Utara-Selatan, KRL Lin Cikarang (transit di Sudirman) dengan penghematan waktu 21 menit.
- **S09** (Pasar Senen → Sudirman, 17:30): JakaRoute menghindari tangga dan jembatan penyeberangan (JPO) di Monas (TJ) karena mode ramah disabilitas aktif (jumlah tangga 8 → 1), lalu mengalihkan rute melalui KRL Lin Cikarang (via Pasar Senen), KRL Lin Cikarang (transit di Jatinegara) dengan penghematan waktu 18 menit.
- **S10** (Bogor → Blok M BCA, 21:00): Pada pukul 21:00 (malam hari yang sepi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 30 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S11** (Serpong → Bundaran HI Bank DKI, 07:30): JakaRoute menghindari Transjabodetabek BSD–Senayan (via Tol) karena pada pukul 07:30 jalan tol sedang macet (waktu tempuh ×2.14, tertunda ±22 menit), lalu mengalihkan rute melalui KRL Lin Cikarang (transit di Tanah Abang, Dukuh Atas BNI) dengan penghematan waktu 24 menit.
- **S12** (Cibinong → Dukuh Atas BNI, 07:30): JakaRoute menghindari transit di Manggarai pada pukul 07:30 karena kepadatannya mencapai 99%, lalu mengalihkan rute melalui LRT Jabodebek Lin Cibubur (transit di Citayam, Cikoko (LRT)) dengan penghematan waktu 3 menit.
- **S13** (Kuningan (LRT) → Cikarang, 17:30): Pada pukul 17:30 (jam sibuk sore), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 217 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S14** (Tangerang → Harmoni (TJ), 07:30): JakaRoute menghindari Transjabodetabek Poris Plawad–Grogol (via Tol) karena pada pukul 07:30 jalan tol sedang macet (waktu tempuh ×2.16, tertunda ±20 menit), lalu mengalihkan rute melalui TransJakarta Koridor 8 (transit di Terminal Grogol (TJ)) dengan penghematan waktu 13 menit.
- **S15** (Tanjung Priok → Lebak Bulus Grab, 12:00): JakaRoute menghindari transit di Semanggi / Benhil (TJ) pada pukul 12:00 karena kepadatannya mencapai 63%, lalu mengalihkan rute melalui KRL Lin Cikarang (transit di Kampung Bandan, Dukuh Atas BNI) dengan penghematan waktu 44 menit.

## 4.8 Model machine learning segmen

Data: 77.280 observasi latih (70 hari) dan 33.120 observasi uji (30 hari berbeda). Simulator perjalanan JakaRoute: profil jam sibuk per moda × variasi harian acak (kemacetan lognormal, gangguan layanan, kepadatan per lin) × variasi per perjalanan. Bukan data tap-in atau GPS nyata.

| Model | Akurasi level kepadatan | Macro F1 | MAE kepadatan (poin %) | MAE waktu (menit) | MAPE waktu | Waktu latih (detik) | Prediksi (µs/segmen) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline rata-rata (dummy) | 62,1% | 0,256 | 17,66 | 1,99 | 16,1% | – | – |
| Profil jam sibuk tetap (tanpa ML) | 84,7% | 0,765 | 5,29 | 1,39 | 10,0% | – | – |
| Ridge Regression | 69,4% | 0,466 | 10,48 | 1,67 | 12,5% | 0,07 | 0,12 |
| Random Forest | 83,9% | 0,746 | 5,54 | 1,49 | 11,3% | 3,24 | 2,96 |
| LightGBM (Gradient Boosting) | 84,3% | 0,754 | 5,41 | 1,44 | 10,8% | 1,61 | 3,15 |
| XGBoost (Gradient Boosting) | 84,2% | 0,751 | 5,40 | 1,45 | 10,9% | 3,45 | 1,15 |
| CatBoost (Gradient Boosting) (dipakai) | 84,4% | 0,754 | 5,38 | 1,44 | 10,8% | 10,67 | 0,17 |

Batas atas teoretis akurasi level (rumus pola rata-rata diketahui persis): 84,7%. Akurasi terhadap kondisi rata-rata: 97,1%.

## 4.9 Pembahasan singkat

- Pada jam sibuk, JakaRoute menghemat rata-rata **10,0%** waktu tempuh (±8 menit per perjalanan). Di luar jam sibuk penghematannya 7,8%, karena rute terpendek umumnya sudah cukup baik ketika jaringan sepi.
- Weighted A\* dengan w = 1 selalu menemukan rute dengan biaya sama dengan UCS (optimalitas minimum 100,00%), sambil memperluas lebih sedikit keadaan (78,7 vs 93,7). Angka 100% ini adalah jaminan matematis (heuristik consistent) terhadap model biaya yang sama, bukan akurasi dunia nyata. Uji terhadap hari acak ada di `model/laporan_model.json`.
- Rute JakaRoute berbeda dari rute terpendek pada 7 dari 15 skenario. Hal yang perlu diperhatikan (tarif, kepadatan, transit) dilaporkan apa adanya di tabel 4.2.
