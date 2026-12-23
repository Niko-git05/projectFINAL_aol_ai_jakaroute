const JakaRoute = (() => {
    const NAMA_MODA_SINGKAT = { KRL: "KRL", MRT: "MRT", LRT: "LRT", TJ: "TJ", JALAN: "Jalan" };
    const gambarIkon = (isi) => `<svg class="ikon" viewBox="0 0 24 24" width="17" height="17" aria-hidden="true">${isi}</svg>`;
    const IKON_MODA = {
        KRL: gambarIkon('<rect x="5" y="3" width="14" height="14.5" rx="3.5"/><path d="M5 11h14M12 3v8M8.5 14.3h.01M15.5 14.3h.01M8.5 17.5 6.5 21M15.5 17.5l2 3.5"/>'),
        MRT: gambarIkon('<path d="M5 17.5V10a7 7 0 0 1 14 0v7.5z"/><path d="M8 12V9.6a4 4 0 0 1 8 0V12zM8.5 14.8h.01M15.5 14.8h.01M3.5 21h17"/>'),
        LRT: gambarIkon('<rect x="6" y="5" width="12" height="12.5" rx="3"/><path d="M9.5 2.5h5M12 2.5V5M6 11.5h12M9 14.5h.01M15 14.5h.01M9 17.5 7.5 21M15 17.5l1.5 3.5"/>'),
        TJ: gambarIkon('<rect x="4.5" y="3.5" width="15" height="14.5" rx="3"/><path d="M4.5 12h15M8 15.2h.01M16 15.2h.01M7 18v2.5M17 18v2.5M2.5 8v3M21.5 8v3"/>'),
        JALAN: gambarIkon('<circle cx="13" cy="4" r="1.6"/><path d="m10 21 2-6-2.5-2.5L11 8l3 2.5 3 .8M14 21l-.8-4.5-1.2-1.5M11 8 8 9.8 7 13"/>'),
        OJEK: gambarIkon('<circle cx="6" cy="17" r="3"/><circle cx="18.5" cy="17" r="2.5"/><path d="M9 17h4.5l3-6H19M14 6h2.5l2 8.5M4 11h6.5l2 3"/>'),
        TUJUAN: gambarIkon('<path d="M6 21V4M6 4.5h11l-2.2 3.7L17 12H6"/>'),
    };
    let dataJaringanJanji = null;

    function ambilTema() {
        return document.documentElement.getAttribute("data-tema") || "terang";
    }

    function aturTema(tema) {
        document.documentElement.setAttribute("data-tema", tema);
        localStorage.setItem("jakaroute-tema", tema);
        document.querySelector('meta[name="theme-color"]').content = warnaCss("--latar-kartu");
        document.dispatchEvent(new CustomEvent("tema-berubah", { detail: { tema } }));
    }

    function pasangTombolTema() {
        const tombol = document.getElementById("tombol-tema");
        if (!tombol) return;
        tombol.addEventListener("click", () => aturTema(ambilTema() === "gelap" ? "terang" : "gelap"));
    }

    function warnaCss(nama) {
        return getComputedStyle(document.documentElement).getPropertyValue(nama).trim();
    }

    async function ambilJson(alamat) {
        const respons = await fetch(alamat);
        const data = await respons.json().catch(() => ({}));
        if (!respons.ok) throw new Error(data.pesan_error || `Permintaan gagal (${respons.status})`);
        return data;
    }

    async function kirimJson(alamat, isi) {
        const respons = await fetch(alamat, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(isi),
        });
        const data = await respons.json().catch(() => ({}));
        if (!respons.ok) throw new Error(data.pesan_error || `Permintaan gagal (${respons.status})`);
        return data;
    }

    function ambilJaringan() {
        if (!dataJaringanJanji) dataJaringanJanji = ambilJson("/api/jaringan");
        return dataJaringanJanji;
    }

    function formatJam(jam) {
        const total = Math.round((((jam % 24) + 24) % 24) * 60) % 1440;
        return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
    }

    function labelPeriode(jam) {
        const pagi = Math.max(0, 1 - Math.abs(jam - 7.75) / 2.5);
        const sore = Math.max(0, 1 - Math.abs(jam - 18) / 2.5);
        if (pagi >= 0.3) return "Jam sibuk pagi · arus masuk Jakarta padat";
        if (sore >= 0.3) return "Jam sibuk sore · arus keluar Jakarta padat";
        if (jam >= 21 || jam < 5) return "Malam hari · jaringan sepi";
        return "Jam normal";
    }

    function kategoriHari(hari) {
        return hari === "sabtu" || hari === "minggu" ? "akhir_pekan" : "hari_kerja";
    }

    function formatRupiah(nilai) {
        return "Rp" + Math.round(nilai).toLocaleString("id-ID");
    }

    function formatAngka(nilai, desimal = 1) {
        return Number(nilai).toLocaleString("id-ID", { minimumFractionDigits: 0, maximumFractionDigits: desimal });
    }

    function formatDurasi(nilai) {
        const total = Math.max(0, Math.round(Number(nilai) || 0));
        const jam = Math.floor(total / 60);
        const menit = total % 60;
        if (jam === 0) return `${menit} menit`;
        if (menit === 0) return `${jam} jam`;
        return `${jam} jam ${menit} menit`;
    }

    function formatMenit(nilai) {
        return formatDurasi(nilai);
    }

    function lencanaLevel(level) {
        const kelas = { Sepi: "lengang", Lengang: "lengang", Sedang: "sedang", Padat: "padat" }[level] || "lengang";
        return `<span class="lencana-padat ${kelas}">${amankanHtml(level)}</span>`;
    }

    function tingkatKepadatan(persen) {
        if (persen >= 75) return { kelas: "padat", label: "Padat" };
        if (persen >= 50) return { kelas: "sedang", label: "Sedang" };
        return { kelas: "lengang", label: "Sepi" };
    }

    function lencanaKepadatan(persen) {
        const tingkat = tingkatKepadatan(persen);
        return `<span class="lencana-padat ${tingkat.kelas}" title="Indeks kepadatan ${persen}%">${tingkat.label} ${Math.round(persen)}%</span>`;
    }

    function amankanHtml(teks) {
        return String(teks ?? "").replace(/[&<>"']/g, (huruf) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[huruf]));
    }

    const ikonKecil = (isi) => `<svg class="ikon" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">${isi}</svg>`;
    const IKON_KATEGORI = {
        mall: ikonKecil('<path d="M5.5 8h13l1 12.5h-15z"/><path d="M8.7 10.5V7a3.3 3.3 0 0 1 6.6 0v3.5"/>'),
        belanja: ikonKecil('<path d="M3 4h2.5l2.3 11h10l2-8H6.3"/><circle cx="9.5" cy="19" r="1.3"/><circle cx="16.5" cy="19" r="1.3"/>'),
        kampus: ikonKecil('<path d="m2.5 9.5 9.5-4.5 9.5 4.5-9.5 4.5z"/><path d="M6.5 11.8V17c3 2.2 8 2.2 11 0v-5.2"/>'),
        rumah_sakit: ikonKecil('<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M12 8.2v7.6M8.2 12h7.6"/>'),
        wisata: ikonKecil('<path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"/>'),
        transportasi: ikonKecil('<path d="M10 14 3 11.5v-2l7 1V5.2a2 2 0 0 1 4 0v5.3l7-1v2L14 14v4l2 1.5V21l-4-1-4 1v-1.5l2-1.5z"/>'),
        kantor: ikonKecil('<rect x="5.5" y="3.5" width="13" height="17" rx="2"/><path d="M9.5 8h.01M14.5 8h.01M9.5 12h.01M14.5 12h.01M10.5 20.5V16h3v4.5"/>'),
        perumahan: ikonKecil('<path d="m3.5 11.5 8.5-7.5 8.5 7.5M6 9.8V20h12V9.8M10.2 20v-5.5h3.6V20"/>'),
        osm: ikonKecil('<path d="M12 21.5S5 15.2 5 10a7 7 0 0 1 14 0c0 5.2-7 11.5-7 11.5z"/><circle cx="12" cy="10" r="2.4"/>'),
    };
    const ILUSTRASI_RUTE = '<svg class="ilustrasi-rute" viewBox="0 0 120 48" aria-hidden="true"><path d="M12 38 C 34 4, 86 44, 108 10"/><circle class="titik-awal" cx="12" cy="38" r="5"/><circle class="titik-akhir" cx="108" cy="10" r="6"/></svg>';
    const JUMLAH_SARAN = 3;
    const NAMA_HARI = { senin: "Senin", selasa: "Selasa", rabu: "Rabu", kamis: "Kamis", jumat: "Jumat", sabtu: "Sabtu", minggu: "Minggu" };
    let daftarTitikJanji = null;
    const titikOsmTersimpan = new Map();

    function ambilDaftarTitik() {
        if (!daftarTitikJanji) {
            daftarTitikJanji = Promise.all([ambilJaringan(), ambilJson("/api/lokasi").catch(() => ({ lokasi: [] }))]).then(([jaringan, lokasi]) => {
                const simpul = jaringan.simpul.map((item) => ({ id: item.id, nama: item.nama, moda: item.moda, wilayah: item.wilayah || "", jenis: "simpul", lat: item.lat, lng: item.lng }));
                const tempat = lokasi.lokasi.map((item) => ({ id: item.kode, nama: item.nama, moda: "TEMPAT", wilayah: item.wilayah, jenis: "tempat", kategori: item.kategori, label_kategori: item.label_kategori, alias: item.alias || [], lat: item.lat, lng: item.lng }));
                return [...simpul, ...tempat].sort((a, b) => a.nama.localeCompare(b.nama, "id"));
            });
        }
        return daftarTitikJanji;
    }

    function titikDariKodeOsm(kode) {
        if (!kode || !kode.startsWith("osm:")) return null;
        if (titikOsmTersimpan.has(kode)) return titikOsmTersimpan.get(kode);
        const isi = kode.slice(4);
        const pemisah = isi.indexOf(":");
        const [lat, lng] = (pemisah >= 0 ? isi.slice(0, pemisah) : isi).split(",").map(Number);
        if (!Number.isFinite(lat) || !Number.isFinite(lng)) return null;
        const titik = { id: kode, nama: pemisah >= 0 ? isi.slice(pemisah + 1) : `Titik ${lat.toFixed(4)}, ${lng.toFixed(4)}`, moda: "TEMPAT", wilayah: "", jenis: "osm", kategori: "osm", label_kategori: "Hasil OpenStreetMap", lat, lng };
        titikOsmTersimpan.set(kode, titik);
        return titik;
    }

    function normalisasiTeks(teks) {
        return String(teks || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
    }

    function skorTitik(titik, kata) {
        const kandidat = [titik.nama, ...(titik.alias || []), titik.jenis === "simpul" ? `stasiun ${titik.nama}` : "", titik.wilayah, NAMA_MODA_SINGKAT[titik.moda] || ""].map(normalisasiTeks);
        let skor = 0;
        kandidat.forEach((teks) => {
            if (!teks) return;
            if (teks === kata) skor = Math.max(skor, 100);
            else if (teks.startsWith(kata)) skor = Math.max(skor, 80);
            else if (` ${teks}`.includes(` ${kata}`)) skor = Math.max(skor, 60);
            else if (teks.includes(kata)) skor = Math.max(skor, 40);
            else if (kata.split(" ").every((bagian) => teks.includes(bagian))) skor = Math.max(skor, 30);
        });
        return skor;
    }

    function ikonTitik(titik) {
        if (titik.jenis === "simpul") return `<span class="titik-moda moda-${titik.moda}" aria-hidden="true"></span>`;
        return IKON_KATEGORI[titik.kategori] || IKON_KATEGORI.osm;
    }

    function infoTitik(titik) {
        if (titik.jenis === "simpul") return `${NAMA_MODA_SINGKAT[titik.moda]} · ${amankanHtml(titik.wilayah)}`;
        return `${amankanHtml(titik.label_kategori || "Tempat")}${titik.wilayah ? ` · ${amankanHtml(titik.wilayah)}` : ""}`;
    }

    function buatPilihSimpul(wadah, daftarSimpul, saatDipilih) {
        const input = wadah.querySelector("input");
        const daftar = wadah.querySelector(".daftar-pilihan");
        let kodeTerpilih = null;
        let indeksSorot = -1;
        let hasilSaring = [];
        let hasilOsm = [];
        let pengaturOsm = null;
        let kataOsm = "";
        let memuatOsm = false;
        let diLuarWilayah = false;
        let saranAcak = [];
        let jelajah = true;

        function acakSaran() {
            const kandidat = daftarSimpul.filter((item) => item.jenis === "tempat");
            saranAcak = [];
            while (kandidat.length && saranAcak.length < JUMLAH_SARAN) {
                saranAcak.push(kandidat.splice(Math.floor(Math.random() * kandidat.length), 1)[0]);
            }
        }

        function kataCari() {
            return jelajah ? "" : normalisasiTeks(input.value);
        }

        function cariTitik(kode) {
            return daftarSimpul.find((item) => item.id === kode) || hasilOsm.find((item) => item.id === kode) || titikDariKodeOsm(kode);
        }

        function kelompokkan(kata) {
            if (!kata) {
                return [{ judul: "Saran lokasi", item: saranAcak }, { judul: "Semua lokasi", item: daftarSimpul }].filter((grup) => grup.item.length);
            }
            const cocok = daftarSimpul.map((item) => ({ item, skor: skorTitik(item, kata) })).filter((pasangan) => pasangan.skor > 0)
                .sort((a, b) => b.skor - a.skor || a.item.nama.localeCompare(b.item.nama, "id")).map((pasangan) => pasangan.item);
            const kelompok = [
                { judul: "Tempat populer", item: cocok.filter((item) => item.jenis === "tempat").slice(0, 8) },
                { judul: "Stasiun & halte", item: cocok.filter((item) => item.jenis === "simpul").slice(0, 10) },
                { judul: "Hasil OpenStreetMap", item: hasilOsm },
            ];
            return kelompok.filter((grup) => grup.item.length);
        }

        function render() {
            const kata = kataCari();
            const kelompok = kelompokkan(kata);
            hasilSaring = kelompok.flatMap((grup) => grup.item);
            let indeks = -1;
            const isi = kelompok.map((grup) => `<li class="judul-grup" role="presentation">${grup.judul}</li>` + grup.item.map((titik) => {
                indeks += 1;
                return `<li role="option" data-kode="${amankanHtml(titik.id)}" class="${indeks === indeksSorot ? "sorot" : ""}" aria-selected="${indeks === indeksSorot}">${ikonTitik(titik)}<span class="nama-pilihan">${amankanHtml(titik.nama)}</span><span class="info-pilihan">${infoTitik(titik)}</span></li>`;
            }).join("")).join("");
            const status = memuatOsm ? `<li class="kosong">Mencari di OpenStreetMap…</li>` : "";
            const kosong = diLuarWilayah
                ? "Hasil pencarian di luar Jabodetabek tidak ditemukan (hanya sekitar Jabodetabek saja)."
                : "Hasil pencarian tidak ditemukan. Coba nama tempat, stasiun, atau alamat lain.";
            daftar.innerHTML = isi || status ? isi + status : `<li class="kosong kosong-ilustrasi">${ILUSTRASI_RUTE}<span>${kosong}</span></li>`;
        }

        function jadwalkanOsm() {
            clearTimeout(pengaturOsm);
            const kata = normalisasiTeks(input.value);
            const lokal = kata ? daftarSimpul.filter((item) => skorTitik(item, kata) > 0).length : 99;
            if (kata.length < 3 || lokal >= 3) {
                hasilOsm = [];
                memuatOsm = false;
                diLuarWilayah = false;
                return;
            }
            if (kata === kataOsm) return;
            diLuarWilayah = false;
            memuatOsm = true;
            pengaturOsm = setTimeout(async () => {
                kataOsm = kata;
                try {
                    const data = await ambilJson(`/api/cari-lokasi?q=${encodeURIComponent(input.value.trim())}`);
                    if (normalisasiTeks(input.value) !== kata) return;
                    const kodeLokal = new Set(daftarSimpul.map((item) => item.id));
                    hasilOsm = data.hasil.filter((item) => item.jenis === "osm" && !kodeLokal.has(item.kode)).map((item) => {
                        const titik = { id: item.kode, nama: item.nama, moda: "TEMPAT", wilayah: item.wilayah, jenis: "osm", kategori: "osm", label_kategori: "OpenStreetMap", lat: item.lat, lng: item.lng };
                        titikOsmTersimpan.set(item.kode, titik);
                        return titik;
                    });
                    diLuarWilayah = Boolean(data.di_luar_wilayah) && !hasilOsm.length;
                } catch (galat) {
                    hasilOsm = [];
                    diLuarWilayah = false;
                } finally {
                    memuatOsm = false;
                    if (!daftar.hidden) render();
                }
            }, 450);
        }

        function sorot(indeks) {
            const opsi = daftar.querySelectorAll("li[data-kode]");
            if (opsi[indeksSorot]) {
                opsi[indeksSorot].classList.remove("sorot");
                opsi[indeksSorot].setAttribute("aria-selected", "false");
            }
            indeksSorot = Math.max(0, Math.min(opsi.length - 1, indeks));
            if (!opsi[indeksSorot]) return;
            opsi[indeksSorot].classList.add("sorot");
            opsi[indeksSorot].setAttribute("aria-selected", "true");
            opsi[indeksSorot].scrollIntoView({ block: "nearest" });
        }

        function bukaJelajah() {
            jelajah = true;
            acakSaran();
            buka();
        }

        function buka() {
            indeksSorot = -1;
            render();
            daftar.hidden = false;
            daftar.scrollTop = 0;
            input.setAttribute("aria-expanded", "true");
        }

        function tutup() {
            daftar.hidden = true;
            input.setAttribute("aria-expanded", "false");
        }

        function pilih(kode, beritahu = true) {
            const titik = cariTitik(kode);
            if (!titik) return false;
            kodeTerpilih = kode;
            input.value = titik.nama;
            tutup();
            if (beritahu && saatDipilih) saatDipilih(kode);
            return true;
        }

        input.addEventListener("focus", () => { input.select(); bukaJelajah(); });
        input.addEventListener("click", () => { if (daftar.hidden) bukaJelajah(); });
        input.addEventListener("input", () => { kodeTerpilih = null; jelajah = !normalisasiTeks(input.value); jadwalkanOsm(); buka(); });
        input.addEventListener("keydown", (kejadian) => {
            if (daftar.hidden && (kejadian.key === "ArrowDown" || kejadian.key === "Enter")) { kejadian.preventDefault(); bukaJelajah(); return; }
            if (kejadian.key === "ArrowDown") { sorot(indeksSorot + 1); kejadian.preventDefault(); }
            else if (kejadian.key === "ArrowUp") { sorot(indeksSorot - 1); kejadian.preventDefault(); }
            else if (kejadian.key === "Enter") {
                kejadian.preventDefault();
                if (jelajah && indeksSorot < 0) { tutup(); return; }
                const target = hasilSaring[Math.max(0, indeksSorot)];
                if (target) pilih(target.id);
            } else if (kejadian.key === "Escape") { tutup(); }
        });
        input.addEventListener("blur", () => setTimeout(() => {
            tutup();
            if (kodeTerpilih) {
                const titik = cariTitik(kodeTerpilih);
                if (titik) input.value = titik.nama;
            }
        }, 150));
        daftar.addEventListener("mousedown", (kejadian) => {
            kejadian.preventDefault();
            const item = kejadian.target.closest("li[data-kode]");
            if (item) pilih(item.dataset.kode);
        });

        return {
            ambil: () => kodeTerpilih,
            atur: (kode, beritahu = false) => pilih(kode, beritahu),
            kosongkan: () => { kodeTerpilih = null; input.value = ""; },
            titik: () => (kodeTerpilih ? cariTitik(kodeTerpilih) : null),
            input,
        };
    }

    function unduhTeks(namaFile, isi, tipe = "text/csv;charset=utf-8") {
        const blob = new Blob(["﻿" + isi], { type: tipe });
        const tautan = document.createElement("a");
        tautan.href = URL.createObjectURL(blob);
        tautan.download = namaFile;
        document.body.appendChild(tautan);
        tautan.click();
        tautan.remove();
        setTimeout(() => URL.revokeObjectURL(tautan.href), 1000);
    }

    function keCsv(kolom, baris) {
        const lindungi = (nilai) => {
            const teks = String(nilai ?? "");
            return /[",;\n]/.test(teks) ? `"${teks.replace(/"/g, '""')}"` : teks;
        };
        return [kolom.map((item) => lindungi(item.label)).join(","), ...baris.map((data) => kolom.map((item) => lindungi(data[item.kunci])).join(","))].join("\n");
    }

    function keMarkdown(kolom, baris) {
        const kepala = `| ${kolom.map((item) => item.label).join(" | ")} |`;
        const garis = `| ${kolom.map((item) => (item.angka ? "---:" : "---")).join(" | ")} |`;
        const isi = baris.map((data) => `| ${kolom.map((item) => String(data[item.kunci] ?? "").replace(/\|/g, "/")).join(" | ")} |`);
        return [kepala, garis, ...isi].join("\n");
    }

    async function salinTeks(teks) {
        try {
            await navigator.clipboard.writeText(teks);
            tampilkanNotifikasi("Tersalin ke clipboard");
        } catch (galat) {
            const area = document.createElement("textarea");
            area.value = teks;
            document.body.appendChild(area);
            area.select();
            document.execCommand("copy");
            area.remove();
            tampilkanNotifikasi("Tersalin ke clipboard");
        }
    }

    function tampilkanNotifikasi(pesan) {
        let elemen = document.getElementById("notifikasi");
        if (!elemen) {
            elemen = document.createElement("div");
            elemen.id = "notifikasi";
            elemen.className = "notifikasi";
            elemen.setAttribute("role", "status");
            document.body.appendChild(elemen);
        }
        elemen.textContent = pesan;
        elemen.classList.add("tampil");
        clearTimeout(elemen._waktu);
        elemen._waktu = setTimeout(() => elemen.classList.remove("tampil"), 1800);
    }

    function gayaGrafik() {
        return {
            tinta: warnaCss("--tinta-utama"),
            tintaKedua: warnaCss("--tinta-kedua"),
            garis: warnaCss("--garis-tipis"),
            sumbu: warnaCss("--garis-sumbu"),
            permukaan: warnaCss("--latar-kartu"),
            seri: [1, 2, 3, 4, 5, 6].map((nomor) => warnaCss(`--seri-${nomor}`)),
            netral: warnaCss("--seri-netral"),
        };
    }

    function aturDefaultGrafik() {
        if (!window.Chart) return;
        const gaya = gayaGrafik();
        Chart.defaults.font.family = warnaCss("--huruf") || "system-ui";
        Chart.defaults.font.size = 12;
        Chart.defaults.color = gaya.tintaKedua;
        Chart.defaults.borderColor = gaya.garis;
        Chart.defaults.plugins.tooltip.backgroundColor = warnaCss("--latar-tooltip");
        Chart.defaults.plugins.tooltip.titleColor = warnaCss("--tinta-tooltip");
        Chart.defaults.plugins.tooltip.bodyColor = warnaCss("--tinta-tooltip");
        Chart.defaults.plugins.tooltip.padding = 10;
        Chart.defaults.plugins.tooltip.cornerRadius = 8;
        Chart.defaults.plugins.legend.labels.usePointStyle = true;
        Chart.defaults.plugins.legend.labels.pointStyle = "rectRounded";
        Chart.defaults.plugins.legend.labels.boxWidth = 10;
        Chart.defaults.plugins.legend.labels.boxHeight = 10;
    }

    function bacaParameterUrl() {
        return Object.fromEntries(new URLSearchParams(window.location.search).entries());
    }

    function tungguSampaiPagi(info) {
        return Boolean(info && (info.sampai_pagi ?? (info.besok || Number(String(info.jam_berangkat).slice(0, 2)) < 6)));
    }

    function teksKapan(info) {
        return `${info.besok ? "besok " : ""}pukul ${info.jam_berangkat}`;
    }

    const FORMAT_PANJANG = new Intl.DateTimeFormat("id-ID", { timeZone: "Asia/Jakarta", weekday: "long", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });
    const FORMAT_PENDEK = new Intl.DateTimeFormat("id-ID", { timeZone: "Asia/Jakarta", weekday: "short", day: "numeric", month: "short", year: "numeric" });
    const PESAN_MALAM = ["Selamat malam, terima kasih sudah berjuang hari ini.", "Selamat beristirahat, semoga tidurmu nyenyak.", "Sampai jumpa besok, tetap jaga kesehatan."];
    const SAPAAN = [
        { sampai: 4, pesan: PESAN_MALAM },
        { sampai: 11, pesan: ["Selamat pagi, semangat menjalani hari ini!", "Sudah sarapan? Isi tenaga dulu sebelum berangkat.", "Cek rute sebelum berangkat supaya tidak terburu-buru."] },
        { sampai: 15, pesan: ["Selamat siang, tetap semangat!", "Jangan lupa minum air putih yang cukup.", "Istirahat sejenak itu penting, lalu lanjutkan lagi."] },
        { sampai: 19, pesan: ["Selamat sore, sedikit lagi harimu selesai!", "Hati-hati di perjalanan pulang.", "Semoga perjalananmu lancar sampai rumah."] },
        { sampai: 24, pesan: PESAN_MALAM },
    ];

    function bagianWaktu(format, tanggal) {
        return Object.fromEntries(format.formatToParts(tanggal).map((bagian) => [bagian.type, bagian.value]));
    }

    function pasangJamDanSapaan() {
        const jamDigital = document.getElementById("jam-digital");
        const tanggalPanjang = document.getElementById("tanggal-panjang");
        const tanggalPendek = document.getElementById("tanggal-pendek");
        const isiSapaan = document.getElementById("isi-sapaan");
        let sapaanAktif = null;

        function perbarui() {
            const sekarang = new Date();
            const w = bagianWaktu(FORMAT_PANJANG, sekarang);
            const pendek = bagianWaktu(FORMAT_PENDEK, sekarang);
            const jam = Number(w.hour) % 24;
            if (jamDigital) {
                jamDigital.textContent = `${w.hour}:${w.minute}:${w.second}`;
                tanggalPanjang.textContent = `${w.weekday}, ${w.day} ${w.month} ${w.year}`;
                tanggalPendek.textContent = `${pendek.weekday}, ${pendek.day} ${pendek.month} ${pendek.year}`;
            }
            const sapaan = SAPAAN.find((item) => jam < item.sampai);
            if (isiSapaan && sapaan.pesan !== sapaanAktif) {
                sapaanAktif = sapaan.pesan;
                const teks = sapaan.pesan.join("   •   ");
                isiSapaan.style.setProperty("--durasi-sapaan", `${Math.max(20, Math.round(teks.length * 0.22))}s`);
                isiSapaan.innerHTML = `<span>${amankanHtml(teks)}</span><span aria-hidden="true">${amankanHtml(teks)}</span>`;
            }
            setTimeout(perbarui, 1000 - (Date.now() % 1000) + 5);
        }

        if (jamDigital || isiSapaan) perbarui();
    }

    function pasangLayarPembuka() {
        const layar = document.getElementById("layar-pembuka");
        if (!layar) return;
        const kurangiGerak = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        if (!document.documentElement.classList.contains("logo-perdana") || kurangiGerak) {
            layar.remove();
            return;
        }
        const tutup = () => layar.classList.add("selesai");
        const tekanEsc = (kejadian) => { if (kejadian.key === "Escape") tutup(); };
        layar.addEventListener("click", tutup);
        document.addEventListener("keydown", tekanEsc);
        layar.addEventListener("animationend", (kejadian) => {
            if (kejadian.target !== layar || kejadian.animationName !== "pembuka-hilang") return;
            document.removeEventListener("keydown", tekanEsc);
            layar.remove();
        });
    }

    pasangLayarPembuka();
    pasangTombolTema();
    pasangJamDanSapaan();
    aturDefaultGrafik();
    document.addEventListener("tema-berubah", aturDefaultGrafik);

    return {
        NAMA_MODA_SINGKAT, IKON_MODA, gambarIkon, ambilTema, warnaCss, ambilJson, kirimJson, ambilJaringan,
        NAMA_HARI, kategoriHari, formatJam, labelPeriode, formatRupiah, formatAngka, formatMenit, formatDurasi, lencanaLevel, tingkatKepadatan,
        lencanaKepadatan, amankanHtml, buatPilihSimpul, ambilDaftarTitik, titikDariKodeOsm, IKON_KATEGORI, unduhTeks, keCsv, keMarkdown, salinTeks,
        tampilkanNotifikasi, gayaGrafik, aturDefaultGrafik, bacaParameterUrl, tungguSampaiPagi, teksKapan, ILUSTRASI_RUTE,
    };
})();
