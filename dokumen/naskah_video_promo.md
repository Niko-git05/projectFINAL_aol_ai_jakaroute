# Naskah & Storyboard Video Promosi JakaRoute (±88 detik)

**Tujuan video:** memperkenalkan JakaRoute kepada dosen, juri, dan calon pengguna, yaitu pekerja dan pelajar yang bepergian di Jabodetabek. Video menunjukkan masalah (rute terpendek ≠ rute terbaik saat jam sibuk), cara AI menyelesaikannya, dan bukti angkanya.

**Format:** 16:9, 1080p, rekaman layar aplikasi + 2–3 klip B-roll suasana perjalanan harian (rekam sendiri atau stok bebas lisensi). Voice-over santai, Bahasa Indonesia. Musik latar instrumental pelan, turun volumenya saat voice-over.

**Persiapan rekaman:**

1. Jalankan `python aplikasi.py`, lalu buka browser dengan zoom 100% dan ukuran jendela 1440 × 900. Sembunyikan bookmark bar.
2. Pakai tema **gelap** untuk adegan peta (lebih dramatis) dan tema **terang** untuk adegan angka (lebih mudah dibaca). Tema diatur dengan parameter `?tema=gelap` atau `?tema=terang`.
3. Siapkan tab-tab berikut agar tidak ada waktu loading saat rekaman:

| Tab | Alamat |
|---|---|
| A | `http://127.0.0.1:5000/?asal=blok_m_mrt&tujuan=bekasi&jam=17.5&tema=gelap` |
| B | `http://127.0.0.1:5000/?asal=bogor&tujuan=bundaran_hi_mrt&singgah=depok,manggarai&jam=7.5&tema=gelap` |
| C | `http://127.0.0.1:5000/?asal=lokasi:mall_alam_sutera&tujuan=lokasi:summarecon_mall_bekasi&jam=7.5&tema=gelap` |
| D | `http://127.0.0.1:5000/?asal=bogor&tujuan=bogor&singgah=lokasi:grand_indonesia|lokasi:universitas_indonesia|lokasi:kota_tua&atur=1&jam=7.5&tema=gelap` |
| E | `http://127.0.0.1:5000/evaluasi?tema=terang` |
| F | `http://127.0.0.1:5000/tentang?tema=terang#analisis-model` |

Angka di naskah diambil dari `dokumen/hasil_evaluasi.md` (data simulasi). Bila dataset diubah, cocokkan ulang angkanya.

---

## Storyboard per shot

| # | Waktu | Visual di layar | Voice-over | Teks on-screen |
|---|---|---|---|---|
| 1 | 0:00–0:07 | B-roll: peron KRL penuh sesak, antrean halte bus, jam dinding menunjuk 17:30. | "Jam setengah enam sore. Kamu mau pulang ke Bekasi dari Blok M." | **17:30 · Blok M → Bekasi** |
| 2 | 0:07–0:14 | B-roll: orang melihat ponsel dengan aplikasi peta, lalu wajah frustrasi di dalam bus yang tertahan macet. | "Aplikasi peta bilang: naik bus tol, rutenya paling pendek. Tapi di jam segini, tol lagi macet total." | **Rute terpendek ≠ rute tercepat** |
| 3 | 0:14–0:20 | Logo JakaRoute muncul, lalu transisi ke Tab A (perencana, tema gelap). | "Kenalin, JakaRoute. Agen cerdas yang cari rute angkutan umum Jabodetabek paling masuk akal, bukan cuma paling pendek." | **JakaRoute** · SDG 11 Sustainable Cities |
| 4 | 0:20–0:30 | Tab A: zoom ke peta. Garis putus-putus (konvensional, bus tol) lalu garis biru beranimasi (AI: MRT → KRL). Kursor menunjuk kartu perbandingan. | "Garis putus-putus itu rute konvensional. Garis yang bergerak itu pilihan AI: MRT ke Sudirman, lanjut KRL ke Bekasi. Hasilnya, kamu sampai sekitar 20 menit lebih cepat." | **1 jam 37 menit → 1 jam 16 menit · hemat 22%** |
| 5 | 0:30–0:39 | Tab A: scroll ke kotak XAI "Mengapa AI memilih rute ini?". Sorot kalimat tentang tol macet, badge **Prediksi ML**, dan poin "Yang perlu diperhatikan" soal tarif. | "Dan AI-nya jujur. Model machine learning memprediksi tol lagi macet hampir dua setengah kali lipat. Dia juga bilang terus terang kalau tarifnya naik enam ribu lima ratus. Keputusannya tetap di tangan kamu." | **Explainable AI: alasan + catatan jujur** |
| 6 | 0:39–0:46 | Tab A: di dropdown **Jam**, pilih **07:30**, lalu **21:30**. Cincin kepadatan berubah warna merah → hijau, dan rute ikut berubah. | "Ganti jamnya, rekomendasinya ikut berubah. Pagi, sore, malam, AI baca pola kepadatan tiap stasiun." | **Kepadatan & kemacetan berubah per jam** |
| 7 | 0:46–0:54 | Tab B (Bogor → Depok → Manggarai → Bundaran HI, 07:30): tunjukkan tombol **+ Tambah tujuan**, lalu scroll ke tabel perjalanan (Tahap, Asal → Tujuan, Transportasi, Estimasi waktu, Status kepadatan ML). | "Mau mampir dulu? Tambahkan titik singgah, urutannya tetap. JakaRoute hitung tiap tahap, lengkap dengan prediksi kepadatan dari machine learning." | **Rute berantai A → B → C** |
| 8a | 0:54–1:01 | Tab C: ketik "alam sutera" di kolom Dari dan "summarecon bekasi" di kolom Ke. Tunjukkan dropdown Tempat populer, lalu tiga kartu **Pilihan rute** (Tercepat 2 jam 55 menit, Termurah, Alternatif) dan ojek hijau putus-putus di peta. | "Nggak harus dari stasiun. Ketik mal, kampus, atau alamat. JakaRoute sambungkan ojek ke stasiun terdekat, lalu kasih beberapa pilihan rute sekaligus." | **Dari pintu ke pintu · 3 pilihan rute** |
| 8b | 1:01–1:08 | Tab D: saklar **Atur urutan tujuan otomatis** menyala. Sorot kartu **Waktu dihemat vs urutan awal** dan kalimat "sudah dicek dengan memeriksa semua kemungkinan urutan". | "Mau mampir ke tiga tempat? Nyalakan atur urutan otomatis. Simulated Annealing cari urutan tercepat, dan kami cek ulang ke semua kemungkinan: tetap optimal." | **Urutan otomatis · hemat 1 jam 20 menit** |
| 9 | 1:08–1:15 | Tab F: tabel **Perbandingan 5 model machine learning** (Ridge, Random Forest, LightGBM, XGBoost, CatBoost), sorot baris CatBoost "Dipilih". | "Kami bandingkan lima model machine learning. CatBoost menang tipis, lalu prediksinya jadi biaya tiap ruas untuk Weighted A Star." | **5 model dibandingkan · CatBoost dipilih** |
| 10 | 1:15–1:22 | Tab E (evaluasi, tema terang): empat KPI dan tabel 15 skenario. Zoom ke kartu Saran rute yang tepat, Tebakan kepadatan yang tepat, dan Rata-rata waktu dihemat. | "Kami uji di lima belas skenario se-Jabodetabek dan ribuan kombinasi rute. A Star selalu menemukan rute optimal, dan sekitar 94 dari 100 saran rutenya tepat di data simulasi." | **15 skenario · Saran rute tepat 94,0% · Tebakan kepadatan 84,4%** |
| 11 | 1:22–1:28 | Kembali ke B-roll: penumpang keluar stasiun dengan santai. Lalu logo, URL/QR repositori, ikon SDG 11, dan nama tim. | "JakaRoute. Karena perjalanan pulang seharusnya nggak bikin capek duluan." | **JakaRoute** · Rute cerdas untuk kota berkelanjutan · SDG 11 · *Data simulasi untuk edukasi* |

**Total: ±88 detik.** Bila perlu dipotong ke 60 detik, hapus shot 6, 7, dan 9, lalu ringkas shot 2 menjadi 4 detik.

---

## Catatan produksi

- **Kursor:** aktifkan efek sorot kursor (misalnya lingkaran kuning) agar penonton tahu apa yang diklik.
- **Zoom-in:** perbesar 120–150% saat menyorot angka atau teks XAI, agar tetap terbaca di layar ponsel.
- **Teks on-screen:** maksimal 7 kata per kartu, tampil minimal 2 detik.
- **Subtitle:** pasang subtitle Bahasa Indonesia penuh. Banyak penonton menonton tanpa suara.
- **Kejujuran data:** shot terakhir wajib mencantumkan "Data simulasi untuk edukasi". Jangan menyebut aplikasi memakai data real-time operator. Lalu lintas live (TomTom) hanya boleh disebut bila server rekaman sudah diberi `TOMTOM_API_KEY`, dan itu pun hanya untuk bus/tol/ojek, bukan kepadatan kereta.
- **Hak cipta:** pakai musik dan B-roll bebas lisensi. Logo operator (KAI Commuter, MRT, TransJakarta) tidak ditampilkan sebagai endorsement.
