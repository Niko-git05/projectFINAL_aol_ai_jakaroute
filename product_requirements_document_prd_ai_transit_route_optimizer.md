# Product Requirements Document (PRD)
**Project Name:** JakaRoute AI (Smart Public Transportation Route Optimizer)  
**Context:** Assurance of Learning (AOL) - Artificial Intelligence Course  
**SDG Alignment:** SDG #11 — Sustainable Cities and Communities (*iv. Inefficient public transportation routes*)  
**Timeline:** 48 Hours (MVP Application, PKM-style Report, & Promotional Video)  

---

## 1. Executive Summary & Objective
Membangun aplikasi berbasis web (*Minimum Viable Product* / MVP) yang menyelesaikan masalah **ketidakefisienan rute transportasi publik terintegrasi** di Jakarta (KRL Commuter Line, MRT Jakarta, dan TransJakarta Koridor Utama). 

Aplikasi ini dirancang khusus untuk memenuhi seluruh kriteria rubrik penilaian AOL Artificial Intelligence (bobot 50% pada desain aplikasi & akurasi pendekatan AI, 30% laporan terstruktur, 10% komunikasi profesional, dan 10% kolaborasi tim), sekaligus memberikan visualisasi perbandingan yang kuat untuk kebutuhan video promosi.

---

## 2. Academic & Rubric Alignment (`projek_ai.docx`)
Claude harus memastikan arsitektur kode dan output aplikasi mendukung pemenuhan kriteria penilaian berikut:
1. **LO 5 & L.Obj 6.2 (Bobot 50% - Target Excellent 85-100):** 
   - Mengimplementasikan algoritma kecerdasan buatan yang valid secara teoretis (*Informed Search* & *Local Search / Heuristic Optimization*).
   - Menyediakan metrik evaluasi terukur (penghematan waktu tempuh, efisiensi biaya, pengurangan kepadatan transit, dan waktu eksekusi komputasi) dengan akurasi/optimalitas rute $\ge 85\%$ dibandingkan rute konvensional (*baseline*).
2. **LO 6 & L.Obj 3.2 (Bobot 10% - Communication & Ethics):** 
   - Menyertakan fitur *Explainable AI (XAI)* sederhana pada UI (menjelaskan *mengapa* agen AI memilih rute tersebut, misalnya menghindari titik *bottleneck* jam sibuk) dan pertimbangan etika AI (aksesibilitas rute ramah disabilitas/prioritas serta transparansi bobot preferensi pengguna).
3. **LO 5 & L.Obj 6.2 (Bobot 30% - Report Support):** 
   - Aplikasi harus mampu mengekspor atau menampilkan log perhitungan iterasi algoritma (nilai $g(n)$, $h(n)$, dan $f(n)$) agar dapat langsung disalin ke dalam Bab Hasil & Pembahasan laporan format PKM-KC.

---

## 3. Intelligent Agent Architecture (AI Core)

### 3.1. PEAS Specification
- **Performance Measure:** Meminimalkan total waktu tempuh ($T$), meminimalkan tingkat kepadatan penumpang ($C$), meminimalkan jumlah transit antar-moda ($Tr$), dan menjaga biaya tarif tetap terjangkau ($B$).
- **Environment:** Jaringan graf transportasi publik Jakarta (25–30 simpul halte/stasiun transit utama) yang bersifat *Partially Observable*, *Stochastic* (kepadatan berubah tergantung jam sibuk), *Sequential*, *Dynamic*, dan *Discrete*.
- **Actuators:** Rekomendasi urutan rute perjalanan, estimasi waktu tiba (ETA), peringatan kepadatan, dan visualisasi jalur pada peta interaktif.
- **Sensors:** Input pengguna (titik asal, titik tujuan, jam keberangkatan, mode preferensi), serta dataset graf bobot jalan/rel dan profil kepadatan historis per jam.

### 3.2. Algorithmic Approach (Multi-Algorithm Comparison)
Aplikasi wajib mengimplementasikan dan membandingkan **tiga pendekatan** dalam satu layar agar terlihat kontras saat demo dan laporan:
1. **Baseline (Uninformed / Conventional Shortest Distance - BFS/Dijkstra):** Hanya mencari jarak fisik terpendek tanpa memedulikan kemacetan, waktu tunggu transit, atau kepadatan jam sibuk.
2. **Primary AI Engine — Weighted $A^*$ Search (Informed Search):**
   - **Evaluation Function:** 
     $$f(n) = g(n) + w \cdot h(n)$$
   - **Dynamic Edge Cost $g(n)$:** 
     $$\text{Cost}(u, v) = \alpha \cdot \text{Time}(u, v, t) + \beta \cdot \text{CrowdingPenalty}(u, v, t) + \gamma \cdot \text{TransferPenalty}(u, v)$$
     *(di mana $t$ adalah parameter waktu/jam sibuk seperti 07:00–09:00 dan 17:00–19:30, serta $\alpha, \beta, \gamma$ adalah bobot dinamis berdasarkan preferensi pengguna).*
   - **Heuristic Function $h(n)$:** *Haversine Distance* dibagi kecepatan rata-rata maksimum moda transportasi ($v_{\max}$), menjamin sifat *admissible* dan *consistent*.
3. **Secondary AI Option — Hill Climbing / Simulated Annealing (Multi-Stop Route Optimization):**
   - Digunakan jika pengguna memasukkan lebih dari 1 tujuan (*multi-destination* / titik singgah) untuk mengoptimalkan urutan kunjungan terbaik.

---

## 4. Functional Requirements (MVP Features)

### 4.1. Interactive Map & Graph Visualization
- Menampilkan peta Jakarta dengan 25–30 *nodes* (stasiun KRL, MRT, dan halte BRT TransJakarta utama seperti Dukuh Atas, Bundaran HI, Manggarai, Tanah Abang, Harmoni, Cawang, Blok M, Kota, Juanda, Sudirman, Lebak Bulus, Bekasi, Depok, dsb.).
- Koordinat geografis (`lat`, `lng`) harus akurat agar garis rute tergambar rapi di atas peta.
- Kode warna berbeda untuk setiap moda transportasi (KRL = Merah, MRT = Biru Tua, TransJakarta = Biru Muda/Oranye) dan indikator warna kepadatan (*Hijau* = Lengang, *Kuning* = Sedang, *Merah* = Padat).

### 4.2. User Control Panel
- **Origin & Destination Selector:** Dropdown dengan fitur pencarian untuk memilih halte/stasiun asal dan tujuan.
- **Departure Time Simulator:** Slider atau pilihan waktu (`07:30 Pagi - Jam Sibuk`, `12:00 Siang - Normal`, `17:30 Sore - Jam Sibuk`, `21:00 Malam - Lengang`) yang secara *real-time* mengubah bobot kepadatan pada graf.
- **AI Optimization Priority (User Preference):**
  - *Balanced AI (Default)*
  - *Fastest Time ($\alpha$ tinggi)*
  - *Least Crowded / Comfort ($\beta$ tinggi)*
  - *Minimum Transit ($\gamma$ tinggi)*
- **Ethical / Accessibility Toggle:** Opsi *"Prioritas Rute Ramah Disabilitas / Minim Tangga"* yang memberikan penalti tinggi pada jembatan penyeberangan/transit ekstrem.

### 4.3. Side-by-Side Comparison Dashboard (Crucial for Promo Video & Report)
Menampilkan kartu perbandingan langsung antara **Rute Konvensional (Baseline)** vs **Rute Rekomendasi JakaRoute AI**:
- Total Waktu Tempuh (menit) + persentase penghematan waktu.
- Estimasi Biaya Tarif (Rupiah, mendukung integrasi tarif JakLingko/KRL/MRT).
- Jumlah Transit & Indeks Kenyamanan/Kepadatan ($1 - 100\%$).
- **AI Decision Explanation (XAI Box):** Narasi otomatis yang menjelaskan keputusan AI (contoh: *"AI menghindari transit di Stasiun Manggarai pada pukul 17:30 karena indeks kepadatan mencapai 92%, dan mengalihkan rute melalui MRT Dukuh Atas dengan penghematan waktu 18 menit"*).
- **Algorithm Transparency Modal/Tab:** Tabel berisi jumlah *nodes explored*, waktu eksekusi komputasi (ms), dan jejak nilai $g(n), h(n), f(n)$ untuk kebutuhan dokumentasi laporan PKM.

---

## 5. Tech Stack & Architecture Constraints
Agar pengembangan selesai dalam waktu **< 6 jam** tanpa kendala konfigurasi server yang rumit:
- **Architecture:** Single-Page Web Application (dapat dijalankan langsung di browser atau via Python Streamlit/Flask, namun **Single-File HTML + Tailwind CSS + Leaflet.js + Vanilla JS** sangat direkomendasikan karena nol-instalasi, super cepat, responsif, dan mudah direkam untuk video demo).
- **Map Library:** Leaflet.js (dengan CartoDB Positron / OpenStreetMap dark/light tile layer yang estetik untuk video promosi).
- **Charting (Optional):** Chart.js untuk grafik perbandingan metrik *Baseline vs AI*.
- **Dataset:** Embedded JSON dataset yang realistis berisi 28 simpul transportasi Jakarta beserta matriks koneksi (*edges*), jarak aktual (km), waktu tempuh dasar (menit), tarif, jenis moda, dan kurva kepadatan per jam.

---

## 6. Deliverables Checklist for Claude
Saat diminta mengeksekusi proyek ini, Claude harus menghasilkan output secara bertahap:
1. **Step 1 — Dataset & Graph Engine:** Membuat struktur data graf 28 halte/stasiun Jakarta lengkap dengan koordinat asli, koneksi antar-moda, serta implementasi algoritma Dijkstra (Baseline) dan Weighted $A^*$ (AI).
2. **Step 2 — Complete Interactive Web App:** Menggabungkan engine AI tersebut ke dalam antarmuka web modern (UI bersih, *dark/light mode* profesional, peta interaktif Leaflet, panel kontrol, dashboard perbandingan, dan log iterasi algoritma).
3. **Step 3 — Evaluation & PKM Report Data:** Menyediakan skrip/tabel ringkasan hasil pengujian 10 skenario rute berbeda (jam sibuk vs jam normal) beserta perhitungan persentase peningkatan efisiensi untuk dimasukkan ke Bab 4 Laporan PKM.
4. **Step 4 — Video Promo Script & Storyboard:** Menyusun naskah video promosi berdurasi 60–90 detik yang menonjolkan fitur aplikasi secara visual.