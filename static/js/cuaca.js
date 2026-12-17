const CuacaJakaRoute = (() => {
    const ALAMAT_CUACA = "https://api.open-meteo.com/v1/forecast";
    const ALAMAT_RADAR = "https://api.rainviewer.com/public/weather-maps.json";
    const KOLOM = "temperature_2m,apparent_temperature,relative_humidity_2m,is_day,weather_code,cloud_cover,wind_speed_10m,wind_direction_10m,wind_gusts_10m";
    const MODEL = "icon_seamless";
    const HARI_MODEL = 6;
    const UMUR_CUACA_MS = 15 * 60000;
    const UMUR_RADAR_MS = 10 * 60000;
    const JEDA_PERIKSA_MS = 5 * 60000;
    const JEDA_GAGAL_MS = 60000;
    const BATAS_TUNGGU_MS = 12000;
    const KUNCI_SIMPAN = "jakaroute-cuaca";
    const RADAR = { lat: -6.35, lng: 106.8, ukuran: 256, zoom: 7 };
    const WILAYAH_BAWAAN = "Jakarta Pusat";
    const SUMBER = {
        cuaca: 'Cuaca: <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a> (<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>)',
        radar: 'Radar hujan: <a href="https://www.rainviewer.com/" target="_blank" rel="noopener">RainViewer</a>',
    };
    const AWAN = '<path d="M7.2 18.5h9.6a4 4 0 0 0 .6-7.95A5.6 5.6 0 0 0 6.7 9.6a4.5 4.5 0 0 0 .5 8.9z"/>';
    const AWAN_ATAS = '<path d="M7.2 14.5h9.6a3.7 3.7 0 0 0 .5-7.36A5.4 5.4 0 0 0 7 6.3a4.1 4.1 0 0 0 .2 8.2z"/>';
    const BENTUK = {
        cerah: '<circle cx="12" cy="12" r="4.2"/><path d="M12 2.8v2M12 19.2v2M2.8 12h2M19.2 12h2M5.5 5.5l1.4 1.4M17.1 17.1l1.4 1.4M18.5 5.5l-1.4 1.4M6.9 17.1l-1.4 1.4"/>',
        malam: '<path d="M20 14.2A8.3 8.3 0 0 1 9.8 4a8.3 8.3 0 1 0 10.2 10.2z"/>',
        sebagian: '<path d="M8.5 3v1.4M3 8.5h1.4M4.6 4.6l1 1M12.4 4.6l-1 1M5.6 11a3.6 3.6 0 1 1 6.2-3.6"/><path d="M9 19.5h8a3.4 3.4 0 0 0 .5-6.76 4.8 4.8 0 0 0-9.2-.8A3.8 3.8 0 0 0 9 19.5z"/>',
        mendung: AWAN,
        kabut: `${AWAN_ATAS}<path d="M5 18h14M8 21h8"/>`,
        hujan: `${AWAN_ATAS}<path d="m8.5 17.5-1 3M12.5 17.5l-1 3M16.5 17.5l-1 3"/>`,
        petir: `${AWAN_ATAS}<path d="m12.8 16-2.6 3.2h3.4L11 22.4"/>`,
    };
    const TEKS_HUJAN = ["", "Hujan ringan", "Hujan sedang", "Hujan lebat"];
    const ARAH_ANGIN = ["utara", "timur laut", "timur", "tenggara", "selatan", "barat daya", "barat", "barat laut"];

    const ikon = (nama) => `<svg class="ikon" viewBox="0 0 24 24" aria-hidden="true">${BENTUK[nama]}</svg>`;
    const rataRata = (daftar) => daftar.reduce((total, nilai) => total + nilai, 0) / daftar.length;
    const antara = (nilai, bawah, atas) => Math.min(1, Math.max(0, (nilai - bawah) / (atas - bawah)));

    function jarakKm(a, b) {
        return Math.hypot(a.lng - b.lng, a.lat - b.lat) * 110.6;
    }

    async function ambil(alamat) {
        const pembatal = new AbortController();
        const pengatur = setTimeout(() => pembatal.abort(), BATAS_TUNGGU_MS);
        try {
            const respons = await fetch(alamat, { signal: pembatal.signal });
            if (!respons.ok) throw new Error(`Layanan cuaca menjawab ${respons.status}`);
            return await respons.json();
        } finally {
            clearTimeout(pengatur);
        }
    }

    function muatGambar(alamat) {
        return new Promise((selesai, gagal) => {
            const gambar = new Image();
            const pengatur = setTimeout(() => gagal(new Error("Radar terlalu lama")), BATAS_TUNGGU_MS);
            gambar.crossOrigin = "anonymous";
            gambar.onload = () => { clearTimeout(pengatur); selesai(gambar); };
            gambar.onerror = () => { clearTimeout(pengatur); gagal(new Error("Radar gagal dimuat")); };
            gambar.src = alamat;
        });
    }

    function tingkatWarna(merah, hijau, biru, tembus) {
        if (tembus < 255) return 0;
        if (merah < 160 && biru > merah) return hijau >= 85 ? 1 : 2;
        if (merah === 255 && biru === 0 && hijau >= 170) return 2;
        return 3;
    }

    const proyeksiX = (lng) => (lng + 180) / 360;
    const proyeksiY = (lat) => {
        const sudut = (lat * Math.PI) / 180;
        return (1 - Math.log(Math.tan(sudut) + 1 / Math.cos(sudut)) / Math.PI) / 2;
    };

    async function bacaRadar(alamat) {
        const { ukuran, zoom, lat: latPusat, lng: lngPusat } = RADAR;
        const gambar = await muatGambar(`${alamat}/${ukuran}/${zoom}/${latPusat.toFixed(2)}/${lngPusat.toFixed(2)}/2/0_0.png`);
        const kanvas = document.createElement("canvas");
        kanvas.width = ukuran;
        kanvas.height = ukuran;
        const pena = kanvas.getContext("2d", { willReadFrequently: true });
        pena.drawImage(gambar, 0, 0, ukuran, ukuran);
        const warna = pena.getImageData(0, 0, ukuran, ukuran).data;
        const tingkat = new Uint8Array(ukuran * ukuran);
        let gema = 0;
        for (let i = 0; i < tingkat.length; i += 1) {
            tingkat[i] = tingkatWarna(warna[i * 4], warna[i * 4 + 1], warna[i * 4 + 2], warna[i * 4 + 3]);
            if (warna[i * 4 + 3]) gema += 1;
        }
        const dunia = 256 * 2 ** zoom;
        const baca = (kolom, baris) => (kolom >= 0 && baris >= 0 && kolom < ukuran && baris < ukuran ? tingkat[baris * ukuran + kolom] : 0);
        const hujan = (lat, lng) => {
            const kolom = Math.floor((proyeksiX(lng) - proyeksiX(lngPusat)) * dunia + ukuran / 2);
            const baris = Math.floor((proyeksiY(lat) - proyeksiY(latPusat)) * dunia + ukuran / 2);
            let total = baca(kolom, baris);
            let bobot = 1;
            for (let y = -1; y <= 1; y += 1) {
                for (let x = -1; x <= 1; x += 1) {
                    if (!x && !y) continue;
                    total += baca(kolom + x, baris + y) * 0.35;
                    bobot += 0.35;
                }
            }
            return total / bobot;
        };
        return { gema, hujan };
    }

    async function ambilRadar() {
        const daftar = await ambil(ALAMAT_RADAR);
        const gambar = daftar.radar.past;
        const terbaru = gambar[gambar.length - 1];
        if (!terbaru || Date.now() / 1000 - terbaru.time > 3600) return null;
        const radar = await bacaRadar(daftar.host + terbaru.path);
        if (radar.gema) return radar;
        const lebihLama = [1, 4, 7, 10].map((mundur) => gambar[gambar.length - 1 - mundur]).filter(Boolean);
        const sebelumnya = await Promise.all(lebihLama.map((item) => bacaRadar(daftar.host + item.path).catch(() => ({ gema: 0 }))));
        return sebelumnya.some((item) => item.gema) ? radar : null;
    }

    function tingkatKode(kode) {
        if (kode >= 95 || [65, 67, 82].includes(kode)) return 3;
        if ([63, 66, 81].includes(kode)) return 2;
        return kode >= 51 && kode <= 80 ? 1 : 0;
    }

    function tentukanKondisi(data) {
        if (data.petir) return { ikon: "petir", teks: "Hujan petir" };
        if (data.tingkatHujan) return { ikon: "hujan", teks: data.sebagian ? "Hujan sebagian" : TEKS_HUJAN[data.tingkatHujan] };
        if (data.berkabut) return { ikon: "kabut", teks: "Berkabut" };
        if (data.awan >= 85) return { ikon: "mendung", teks: "Mendung" };
        if (data.awan >= 55) return { ikon: "mendung", teks: "Berawan" };
        if (data.awan >= 25) return { ikon: data.siang ? "sebagian" : "malam", teks: "Cerah berawan" };
        return { ikon: data.siang ? "cerah" : "malam", teks: "Cerah" };
    }

    function buat(opsi) {
        const J = JakaRoute;
        const elemen = {
            kotak: document.getElementById("cuaca"),
            tombol: document.getElementById("tombol-cuaca"),
            ikon: document.getElementById("ikon-cuaca"),
            suhu: document.getElementById("suhu-cuaca"),
            kondisi: document.getElementById("kondisi-cuaca"),
            wilayah: document.getElementById("wilayah-cuaca"),
            panel: document.getElementById("panel-cuaca"),
        };
        const efek = EfekCuacaJakaRoute.buat(opsi.peta);
        const simpanan = new Map();
        const sumberTerpasang = new Set();
        let nomor = 0;
        let pengatur = null;
        let keadaan = null;
        let pilihan = null;
        let asalTerakhir = null;

        const kelompok = {};
        opsi.simpul.forEach((simpul) => (kelompok[simpul.wilayah] = kelompok[simpul.wilayah] || []).push(simpul));
        const wilayah = Object.entries(kelompok).sort(([a], [b]) => a.localeCompare(b, "id")).map(([nama, titik]) => ({
            nama,
            titik,
            lat: Number(rataRata(titik.map((item) => item.lat)).toFixed(3)),
            lng: Number(rataRata(titik.map((item) => item.lng)).toFixed(3)),
        }));

        function denganSimpanan(kunci, umur, pengambil) {
            const lama = simpanan.get(kunci);
            if (lama && Date.now() - lama.waktu < lama.umur) return lama.janji;
            const isi = { waktu: Date.now(), umur, janji: pengambil() };
            isi.janji.catch(() => { isi.umur = JEDA_GAGAL_MS; });
            simpanan.set(kunci, isi);
            return isi.janji;
        }

        function alamatCuaca(tambahan, denganModel) {
            const parameter = new URLSearchParams({
                latitude: wilayah.map((item) => item.lat).join(","),
                longitude: wilayah.map((item) => item.lng).join(","),
                timezone: "Asia/Jakarta",
                ...tambahan,
            });
            if (denganModel) parameter.set("models", MODEL);
            return `${ALAMAT_CUACA}?${parameter}`;
        }

        function bacaTersimpan() {
            try {
                const tersimpan = JSON.parse(localStorage.getItem(KUNCI_SIMPAN));
                return tersimpan && tersimpan.isi.length === wilayah.length && Date.now() - tersimpan.waktu < UMUR_CUACA_MS ? tersimpan.isi : null;
            } catch {
                return null;
            }
        }

        async function unduhSekarang() {
            const tersimpan = bacaTersimpan();
            if (tersimpan) return tersimpan;
            const data = await ambil(alamatCuaca({ current: KOLOM, hourly: "precipitation_probability", forecast_hours: 1 }, true));
            const isi = data.map((item) => ({ ...item.current, peluang: item.hourly.precipitation_probability[0] }));
            localStorage.setItem(KUNCI_SIMPAN, JSON.stringify({ waktu: Date.now(), isi }));
            return isi;
        }

        async function unduhTanggal(tanggal, denganModel) {
            const data = await ambil(alamatCuaca({ hourly: `${KOLOM},precipitation_probability`, start_date: tanggal, end_date: tanggal }, denganModel));
            return data.map((item) => item.hourly);
        }

        async function prakiraan({ tanggal, jam }) {
            const selisihHari = Math.round((Date.parse(tanggal) - Date.parse(opsi.hariIni())) / 86400000);
            const perJam = await denganSimpanan(tanggal, UMUR_CUACA_MS, () => unduhTanggal(tanggal, selisihHari <= HARI_MODEL));
            const [pukul, menit] = jam.split(":").map(Number);
            const indeks = Math.min(23, pukul + (menit >= 30 ? 1 : 0));
            return perJam.map((item) => {
                const isi = Object.fromEntries(Object.entries(item).map(([nama, nilai]) => [nama, nilai[indeks]]));
                return { ...isi, peluang: isi.precipitation_probability };
            });
        }

        function rangkum(mentah, radar) {
            return wilayah.map((tempat, indeks) => {
                const data = mentah[indeks];
                if (!Number.isFinite(data.temperature_2m) || !Number.isFinite(data.cloud_cover)) throw new Error("Data cuaca tidak lengkap");
                const kode = data.weather_code;
                const terukur = radar ? tempat.titik.map((titik) => radar.hujan(titik.lat, titik.lng)).filter((nilai) => nilai >= 0.5) : [];
                const bagian = terukur.length / tempat.titik.length;
                const hujanRadar = bagian >= 0.15 ? Math.max(1, Math.round(rataRata(terukur))) : 0;
                const isi = {
                    ...tempat,
                    suhu: Math.round(data.temperature_2m),
                    terasa: Math.round(data.apparent_temperature),
                    lembap: Math.round(data.relative_humidity_2m),
                    awan: data.cloud_cover,
                    angin: Math.round(data.wind_speed_10m),
                    arahAngin: data.wind_direction_10m,
                    hembusan: data.wind_gusts_10m || 0,
                    siang: data.is_day === 1,
                    peluang: data.peluang,
                    tingkatHujan: radar ? hujanRadar : tingkatKode(kode),
                    sebagian: Boolean(radar) && bagian < 0.5,
                    petir: !radar && kode >= 95,
                    berkabut: kode === 45 || kode === 48,
                };
                return { ...isi, kondisi: tentukanKondisi(isi) };
            });
        }

        function susunMedan(data, radar) {
            const campur = (lat, lng, nilai) => {
                let total = 0;
                let bobot = 0;
                let terdekat = Infinity;
                data.forEach((item) => {
                    const jarak = jarakKm(item, { lat, lng });
                    const berat = 1 / (jarak ** 3 + 8);
                    terdekat = Math.min(terdekat, jarak);
                    total += nilai(item) * berat;
                    bobot += berat;
                });
                return (total / bobot) * (1 - antara(terdekat, 13, 24));
            };
            const kuatAngin = (item) => Math.max(antara(item.angin, 16, 34), antara(item.hembusan, 34, 62));
            const berangin = data.filter((item) => kuatAngin(item) > 0);
            const angin = (lat, lng) => {
                if (!berangin.length) return { kuat: 0, arah: 0 };
                const dekat = berangin.reduce((a, b) => (jarakKm(a, { lat, lng }) <= jarakKm(b, { lat, lng }) ? a : b));
                return { kuat: campur(lat, lng, kuatAngin), arah: ((dekat.arahAngin + 90) * Math.PI) / 180 };
            };
            return {
                angin,
                siang: data.filter((item) => item.siang).length >= data.length / 2,
                hujan: radar ? radar.hujan : (lat, lng) => campur(lat, lng, (item) => item.tingkatHujan),
                awan: (lat, lng) => campur(lat, lng, (item) => antara(item.awan, 55, 100)),
                pusatCerah: data.filter((item) => !item.tingkatHujan && item.awan < 55).map((item) => ({ lat: item.lat, lng: item.lng, kuat: 1 - antara(item.awan, 15, 70) })),
            };
        }

        function wilayahAsal() {
            const asal = opsi.asal();
            if (!asal) return null;
            return opsi.simpul.reduce((a, b) => (jarakKm(a, asal) <= jarakKm(b, asal) ? a : b)).wilayah;
        }

        function teksWaktu() {
            return keadaan.sekarang ? `Cuaca sekarang, diperbarui pukul ${keadaan.pukul} WIB` : `Prakiraan ${opsi.teksTanggal()}, pukul ${keadaan.jam} WIB`;
        }

        function render() {
            const asal = wilayahAsal();
            if (asal !== asalTerakhir) {
                asalTerakhir = asal;
                pilihan = null;
            }
            const nama = pilihan || asal || WILAYAH_BAWAAN;
            const data = keadaan.data.find((item) => item.nama === nama) || keadaan.data[0];
            elemen.kotak.hidden = false;
            elemen.ikon.innerHTML = ikon(data.kondisi.ikon);
            elemen.suhu.textContent = `${data.suhu}°`;
            elemen.kondisi.textContent = data.kondisi.teks;
            elemen.wilayah.textContent = keadaan.sekarang ? data.nama : `${data.nama}, ${keadaan.jam}`;
            elemen.tombol.setAttribute("aria-label", `${keadaan.sekarang ? "Cuaca" : "Prakiraan cuaca"} ${data.nama}, ${data.kondisi.teks}, ${data.suhu} derajat`);
            const rincian = [
                ["Terasa seperti", `${data.terasa}°C`],
                ["Kelembapan", `${data.lembap}%`],
                ["Angin", `${data.angin} km/jam dari ${ARAH_ANGIN[Math.round(data.arahAngin / 45) % 8]}`],
                Number.isFinite(data.peluang) && ["Peluang hujan", `${data.peluang}%`],
            ].filter(Boolean);
            const kondisi = data.sebagian && data.tingkatHujan ? `${TEKS_HUJAN[data.tingkatHujan]} di sebagian wilayah` : data.kondisi.teks;
            const gulir = elemen.panel.scrollTop;
            const fokus = elemen.panel.contains(document.activeElement) && document.activeElement.dataset.wilayah;
            elemen.panel.innerHTML = `
                <p class="judul-cuaca">${J.amankanHtml(data.nama)}</p>
                <p class="catatan-kecil">${kondisi}, ${data.suhu}°C<br>${J.amankanHtml(teksWaktu())}</p>
                <dl class="rincian-cuaca">${rincian.map(([label, isi]) => `<div><dt>${label}</dt><dd>${isi}</dd></div>`).join("")}</dl>
                <ul class="daftar-cuaca">${keadaan.data.map((item) => `<li><button type="button" data-wilayah="${J.amankanHtml(item.nama)}" aria-pressed="${item.nama === data.nama}">${ikon(item.kondisi.ikon)}<span>${J.amankanHtml(item.nama)}<small>${item.kondisi.teks}</small></span><strong>${item.suhu}°</strong></button></li>`).join("")}</ul>
                <p class="catatan-kecil sumber-cuaca">${SUMBER.cuaca}${keadaan.radar ? `<br>${SUMBER.radar}` : ""}</p>`;
            elemen.panel.scrollTop = gulir;
            if (fokus) elemen.panel.querySelector(`[data-wilayah="${fokus}"]`).focus({ preventScroll: true });
        }

        function pasangSumber() {
            const dipakai = !keadaan ? [] : keadaan.radar ? [SUMBER.cuaca, SUMBER.radar] : [SUMBER.cuaca];
            [...sumberTerpasang].filter((item) => !dipakai.includes(item)).forEach((item) => {
                opsi.peta.attributionControl.removeAttribution(item);
                sumberTerpasang.delete(item);
            });
            dipakai.filter((item) => !sumberTerpasang.has(item)).forEach((item) => {
                opsi.peta.attributionControl.addAttribution(item);
                sumberTerpasang.add(item);
            });
        }

        function sembunyikan() {
            keadaan = null;
            elemen.kotak.hidden = true;
            aturPanel(false);
            efek.atur(null);
        }

        async function muat() {
            const ini = ++nomor;
            const waktu = opsi.waktu();
            const kunci = waktu.sekarang ? "sekarang" : `${waktu.tanggal} ${waktu.jam}`;
            elemen.kotak.classList.toggle("memuat", Boolean(keadaan) && keadaan.kunci !== kunci);
            try {
                const [mentah, radar] = await Promise.all(waktu.sekarang
                    ? [denganSimpanan("sekarang", UMUR_CUACA_MS, unduhSekarang), denganSimpanan("radar", UMUR_RADAR_MS, ambilRadar).catch(() => null)]
                    : [prakiraan(waktu), null]);
                if (ini !== nomor) return;
                const sama = keadaan && keadaan.kunci === kunci && keadaan.radar === radar && (!waktu.sekarang || keadaan.mentah === mentah);
                if (!sama) {
                    const data = rangkum(mentah, radar);
                    keadaan = { kunci, mentah, radar, data, sekarang: waktu.sekarang, jam: waktu.jam, pukul: waktu.sekarang ? mentah[0].time.slice(11, 16) : "" };
                    efek.atur(susunMedan(data, radar));
                }
                render();
            } catch {
                if (ini !== nomor) return;
                sembunyikan();
            }
            elemen.kotak.classList.remove("memuat");
            pasangSumber();
        }

        function perbarui() {
            clearTimeout(pengatur);
            pengatur = setTimeout(muat, 250);
        }

        function aturPanel(terbuka) {
            elemen.panel.hidden = !terbuka;
            elemen.tombol.setAttribute("aria-expanded", String(terbuka));
        }

        elemen.tombol.addEventListener("click", () => aturPanel(elemen.panel.hidden));
        elemen.kotak.addEventListener("keydown", (kejadian) => {
            if (kejadian.key !== "Escape") return;
            aturPanel(false);
            elemen.tombol.focus();
        });
        document.addEventListener("pointerdown", (kejadian) => {
            if (!kejadian.target.closest("#cuaca")) aturPanel(false);
        });
        elemen.panel.addEventListener("click", (kejadian) => {
            const tombol = kejadian.target.closest("[data-wilayah]");
            if (!tombol || !keadaan) return;
            pilihan = tombol.dataset.wilayah;
            render();
            opsi.saatWilayahDipilih(kelompok[pilihan].map((item) => [item.lat, item.lng]));
        });
        setInterval(() => { if (!document.hidden) perbarui(); }, JEDA_PERIKSA_MS);
        document.addEventListener("visibilitychange", () => { if (!document.hidden) perbarui(); });

        return { perbarui, tampilkanEfek: efek.tampilkan };
    }

    return { buat };
})();
