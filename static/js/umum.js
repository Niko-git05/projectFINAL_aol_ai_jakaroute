const JakaRoute = (() => {
    const NAMA_MODA_SINGKAT = { KRL: "KRL", MRT: "MRT", LRT: "LRT", TJ: "TJ", JALAN: "Jalan" };
    const IKON_MODA = { KRL: "🚆", MRT: "🚇", LRT: "🚈", TJ: "🚌", JALAN: "🚶", OJEK: "🛵", TEMPAT: "📍" };
    let dataJaringanJanji = null;

    function ambilTema() {
        return document.documentElement.getAttribute("data-tema") || "terang";
    }

    function aturTema(tema) {
        document.documentElement.setAttribute("data-tema", tema);
        localStorage.setItem("jakaroute-tema", tema);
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
        const ikon = { lengang: "●", sedang: "◆", padat: "▲" }[kelas];
        return `<span class="lencana-padat ${kelas}"><span aria-hidden="true">${ikon}</span> ${amankanHtml(level)}</span>`;
    }

    function tingkatKepadatan(persen) {
        if (persen >= 75) return { kelas: "padat", label: "Padat", ikon: "▲" };
        if (persen >= 50) return { kelas: "sedang", label: "Sedang", ikon: "◆" };
        return { kelas: "lengang", label: "Sepi", ikon: "●" };
    }

    function warnaKepadatan(persen) {
        const tingkat = tingkatKepadatan(persen).kelas;
        return warnaCss(`--status-${tingkat}`);
    }

    function lencanaKepadatan(persen) {
        const tingkat = tingkatKepadatan(persen);
        return `<span class="lencana-padat ${tingkat.kelas}" title="Indeks kepadatan ${persen}%"><span aria-hidden="true">${tingkat.ikon}</span> ${tingkat.label} ${Math.round(persen)}%</span>`;
    }

    function amankanHtml(teks) {
        return String(teks ?? "").replace(/[&<>"']/g, (huruf) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[huruf]));
    }

    const IKON_KATEGORI = { mall: "🛍️", belanja: "🛒", kampus: "🎓", rumah_sakit: "🏥", wisata: "📍", transportasi: "✈️", kantor: "🏢", perumahan: "🏘️", osm: "🌐" };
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
        return `<span class="ikon-tempat" aria-hidden="true">${IKON_KATEGORI[titik.kategori] || "📍"}</span>`;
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
            daftar.innerHTML = isi || status ? isi + status : `<li class="kosong">Tidak ditemukan. Coba nama tempat, stasiun, atau alamat lain.</li>`;
        }

        function jadwalkanOsm() {
            clearTimeout(pengaturOsm);
            const kata = normalisasiTeks(input.value);
            const lokal = kata ? daftarSimpul.filter((item) => skorTitik(item, kata) > 0).length : 99;
            if (kata.length < 3 || lokal >= 3) {
                hasilOsm = [];
                memuatOsm = false;
                return;
            }
            if (kata === kataOsm) return;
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
                } catch (galat) {
                    hasilOsm = [];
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

    pasangTombolTema();
    aturDefaultGrafik();
    document.addEventListener("tema-berubah", aturDefaultGrafik);

    return {
        NAMA_MODA_SINGKAT, IKON_MODA, ambilTema, warnaCss, ambilJson, kirimJson, ambilJaringan,
        NAMA_HARI, kategoriHari, formatJam, labelPeriode, formatRupiah, formatAngka, formatMenit, formatDurasi, lencanaLevel, tingkatKepadatan, warnaKepadatan,
        lencanaKepadatan, amankanHtml, buatPilihSimpul, ambilDaftarTitik, titikDariKodeOsm, IKON_KATEGORI, unduhTeks, keCsv, keMarkdown, salinTeks,
        tampilkanNotifikasi, gayaGrafik, aturDefaultGrafik, bacaParameterUrl,
    };
})();
