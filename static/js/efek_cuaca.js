const EfekCuacaJakaRoute = (() => {
    const JEDA_GAMBAR_MS = 33;
    const UKURAN_SEL = 26;
    const TAMBAHAN_TEPI = 96;
    const BATAS_HUJAN = 0.35;
    const BATAS_AWAN = 0.25;
    const BATAS_ANGIN = 0.3;
    const WARNA = {
        terang: { hujan: "44, 98, 158", naungan: "86, 122, 164", awan: "255, 255, 255", bayang: "112, 124, 142", siang: "255, 176, 46", malam: "92, 122, 214", angin: "74, 88, 108", kuatAwan: 0.8, kuatCahaya: 0.34 },
        gelap: { hujan: "164, 206, 248", naungan: "86, 134, 190", awan: "176, 188, 208", bayang: "20, 24, 32", siang: "255, 186, 74", malam: "112, 142, 240", angin: "206, 216, 232", kuatAwan: 0.34, kuatCahaya: 0.24 },
    };

    const acakTetap = (a, b, garam) => {
        const nilai = Math.sin(a * 127.1 + b * 311.7 + garam * 74.7) * 43758.5453;
        return nilai - Math.floor(nilai);
    };

    function kanvasBaru(lebar, tinggi) {
        const kanvas = document.createElement("canvas");
        kanvas.width = Math.max(1, Math.round(lebar));
        kanvas.height = Math.max(1, Math.round(tinggi));
        return kanvas;
    }

    function bulatanLembut(warna, kuat) {
        const kanvas = kanvasBaru(128, 128);
        const pena = kanvas.getContext("2d");
        const gradasi = pena.createRadialGradient(64, 64, 0, 64, 64, 64);
        gradasi.addColorStop(0, `rgba(${warna}, ${kuat})`);
        gradasi.addColorStop(0.5, `rgba(${warna}, ${kuat * 0.5})`);
        gradasi.addColorStop(1, `rgba(${warna}, 0)`);
        pena.fillStyle = gradasi;
        pena.fillRect(0, 0, 128, 128);
        return kanvas;
    }

    function gambarAwan(warna) {
        const kanvas = kanvasBaru(240, 170);
        const pena = kanvas.getContext("2d");
        const bayang = bulatanLembut(warna.bayang, 0.42);
        const putih = bulatanLembut(warna.awan, 0.95);
        const gumpal = [[62, 88, 50], [104, 64, 58], [150, 72, 54], [182, 92, 44], [118, 94, 60]];
        gumpal.forEach(([x, y, jari]) => pena.drawImage(bayang, x - jari, y - jari + 10, jari * 2, jari * 2));
        gumpal.forEach(([x, y, jari]) => pena.drawImage(putih, x - jari, y - jari - 4, jari * 2, jari * 2));
        return kanvas;
    }

    function buat(peta) {
        const panel = peta.createPane("cuaca");
        panel.style.zIndex = 380;
        panel.style.pointerEvents = "none";
        const kanvas = L.DomUtil.create("canvas", "kanvas-cuaca", panel);
        kanvas.setAttribute("aria-hidden", "true");
        const pena = kanvas.getContext("2d");
        const diam = window.matchMedia("(prefers-reduced-motion: reduce)");
        let medan = null;
        let aktif = true;
        let digeser = false;
        let bingkai = null;
        let waktuTerakhir = 0;
        let ukuran = { x: 0, y: 0 };
        let dasar = null;
        let awan = [];
        let hujan = null;
        let angin = null;
        let alat = null;
        let temaAlat = null;

        function siapkanAlat() {
            const tema = JakaRoute.ambilTema() === "gelap" ? "gelap" : "terang";
            if (tema === temaAlat) return;
            temaAlat = tema;
            const warna = WARNA[tema];
            alat = {
                warna,
                awan: gambarAwan(warna),
                naungan: bulatanLembut(warna.naungan, 0.13),
                siang: bulatanLembut(warna.siang, warna.kuatCahaya),
                malam: bulatanLembut(warna.malam, warna.kuatCahaya * 0.6),
            };
        }

        const keGeografis = (x, y) => peta.containerPointToLatLng([x - TAMBAHAN_TEPI, y - TAMBAHAN_TEPI]);
        const keKanvas = (lat, lng) => peta.latLngToContainerPoint([lat, lng]).add([TAMBAHAN_TEPI, TAMBAHAN_TEPI]);

        function daftarSel() {
            const selHujan = [];
            const selAngin = [];
            for (let y = UKURAN_SEL / 2; y < ukuran.y; y += UKURAN_SEL) {
                for (let x = UKURAN_SEL / 2; x < ukuran.x; x += UKURAN_SEL) {
                    const { lat, lng } = keGeografis(x, y);
                    const deras = medan.hujan(lat, lng);
                    if (deras >= BATAS_HUJAN) selHujan.push({ x, y, kuat: Math.min(3, deras) });
                    const tiupan = medan.angin(lat, lng);
                    if (tiupan.kuat >= BATAS_ANGIN) selAngin.push({ x, y, ...tiupan });
                }
            }
            return { selHujan, selAngin };
        }

        function susunAwan() {
            const langkah = 0.18 * 2 ** (10 - Math.round(peta.getZoom()));
            const atas = keGeografis(0, 0);
            const bawah = keGeografis(ukuran.x, ukuran.y);
            const hasil = [];
            for (let baris = Math.floor(bawah.lat / langkah) - 1; baris <= Math.ceil(atas.lat / langkah) + 1; baris += 1) {
                for (let kolom = Math.floor(atas.lng / langkah) - 1; kolom <= Math.ceil(bawah.lng / langkah) + 1; kolom += 1) {
                    const lat = (baris + acakTetap(baris, kolom, 1) * 0.8) * langkah;
                    const lng = (kolom + acakTetap(baris, kolom, 2) * 0.8) * langkah;
                    const tebal = medan.awan(lat, lng);
                    if (tebal < BATAS_AWAN || acakTetap(baris, kolom, 3) > 0.3 + tebal * 0.45) continue;
                    const { x, y } = keKanvas(lat, lng);
                    const lebar = 120 + acakTetap(baris, kolom, 4) * 90;
                    hasil.push({ x, y, lebar, tebal, fase: acakTetap(baris, kolom, 5) * Math.PI * 2 });
                }
            }
            return hasil;
        }

        function gambarDasar(selHujan) {
            dasar = kanvasBaru(kanvas.width, kanvas.height);
            const penaDasar = dasar.getContext("2d");
            penaDasar.scale(kanvas.width / ukuran.x, kanvas.height / ukuran.y);
            medan.pusatCerah.forEach(({ lat, lng, kuat }) => {
                const pusat = keKanvas(lat, lng);
                const tepi = keKanvas(lat + 0.13, lng);
                const jari = Math.min(420, Math.max(70, pusat.y - tepi.y));
                penaDasar.globalAlpha = kuat;
                penaDasar.drawImage(medan.siang ? alat.siang : alat.malam, pusat.x - jari, pusat.y - jari, jari * 2, jari * 2);
            });
            selHujan.forEach(({ x, y, kuat }) => {
                penaDasar.globalAlpha = Math.min(1, 0.35 + kuat * 0.22);
                penaDasar.drawImage(alat.naungan, x - UKURAN_SEL * 2, y - UKURAN_SEL * 2, UKURAN_SEL * 4, UKURAN_SEL * 4);
            });
        }

        function lahirkan(partikel, sel, tersebar) {
            const asal = sel[Math.floor(Math.random() * sel.length)];
            partikel.x = asal.x + (Math.random() - 0.5) * UKURAN_SEL;
            partikel.y = asal.y + (Math.random() - 0.5) * UKURAN_SEL;
            partikel.kuat = asal.kuat;
            partikel.arah = asal.arah || 0;
            partikel.umur = tersebar ? Math.random() : 0;
            return partikel;
        }

        function susunPartikel(sel, batas, perSel) {
            if (!sel.length) return null;
            const jumlah = Math.min(batas, Math.ceil(sel.reduce((total, item) => total + item.kuat, 0) * perSel));
            return { sel, butir: Array.from({ length: jumlah }, () => lahirkan({}, sel, true)) };
        }

        function susunUlang() {
            hentikan();
            const tampil = aktif && medan;
            kanvas.style.display = tampil ? "" : "none";
            if (!tampil) return;
            siapkanAlat();
            const layar = peta.getSize();
            if (!layar.x || !layar.y) return;
            const kepadatanLayar = Math.min(window.devicePixelRatio || 1, 1.5);
            ukuran = { x: layar.x + TAMBAHAN_TEPI * 2, y: layar.y + TAMBAHAN_TEPI * 2 };
            kanvas.width = Math.round(ukuran.x * kepadatanLayar);
            kanvas.height = Math.round(ukuran.y * kepadatanLayar);
            kanvas.style.width = `${ukuran.x}px`;
            kanvas.style.height = `${ukuran.y}px`;
            L.DomUtil.setPosition(kanvas, peta.containerPointToLayerPoint([-TAMBAHAN_TEPI, -TAMBAHAN_TEPI]));
            const { selHujan, selAngin } = daftarSel();
            const hemat = layar.x < 700;
            gambarDasar(selHujan);
            awan = susunAwan();
            hujan = susunPartikel(selHujan, hemat ? 130 : 300, 1.1);
            angin = susunPartikel(selAngin, hemat ? 16 : 36, 0.08);
            gambar(performance.now(), 0);
            mulai();
        }

        function gambarHujan(detik) {
            pena.lineWidth = 1.5;
            pena.strokeStyle = `rgb(${alat.warna.hujan})`;
            hujan.butir.forEach((butir) => {
                butir.umur += detik * (2 + butir.kuat * 0.35);
                if (butir.umur >= 1) lahirkan(butir, hujan.sel, false);
                const jatuh = (butir.umur - 0.5) * 62;
                const panjang = 9 + butir.kuat * 3;
                pena.globalAlpha = Math.sin(Math.PI * butir.umur) * 0.75;
                pena.beginPath();
                pena.moveTo(butir.x - jatuh * 0.18, butir.y + jatuh);
                pena.lineTo(butir.x - jatuh * 0.18 - panjang * 0.18, butir.y + jatuh + panjang);
                pena.stroke();
            });
        }

        function gambarAngin(detik) {
            pena.lineWidth = 1.6;
            pena.strokeStyle = `rgb(${alat.warna.angin})`;
            angin.butir.forEach((butir) => {
                butir.umur += detik * (0.32 + butir.kuat * 0.2);
                if (butir.umur >= 1) lahirkan(butir, angin.sel, false);
                const maju = (butir.umur - 0.5) * 150;
                pena.save();
                pena.translate(butir.x, butir.y);
                pena.rotate(butir.arah);
                pena.globalAlpha = Math.sin(Math.PI * butir.umur) * 0.55;
                pena.beginPath();
                pena.moveTo(maju - 34, 0);
                pena.bezierCurveTo(maju - 14, -7, maju + 8, 7, maju + 30, 0);
                pena.stroke();
                pena.restore();
            });
        }

        function gambar(sekarang, detik) {
            pena.setTransform(1, 0, 0, 1, 0, 0);
            pena.globalAlpha = 1;
            pena.clearRect(0, 0, kanvas.width, kanvas.height);
            pena.drawImage(dasar, 0, 0);
            pena.scale(kanvas.width / ukuran.x, kanvas.height / ukuran.y);
            pena.lineCap = "round";
            awan.forEach(({ x, y, lebar, tebal, fase }) => {
                const tinggi = lebar * 0.708;
                const geser = diam.matches ? 0 : Math.sin(sekarang / 7000 + fase) * 16;
                pena.globalAlpha = alat.warna.kuatAwan * (0.45 + tebal * 0.55);
                pena.drawImage(alat.awan, x - lebar / 2 + geser, y - tinggi / 2, lebar, tinggi);
            });
            if (angin) gambarAngin(detik);
            if (hujan) gambarHujan(detik);
        }

        function putar(sekarang) {
            bingkai = requestAnimationFrame(putar);
            if (sekarang - waktuTerakhir < JEDA_GAMBAR_MS - 2) return;
            const detik = waktuTerakhir ? Math.min(0.1, (sekarang - waktuTerakhir) / 1000) : 0;
            waktuTerakhir = sekarang;
            gambar(sekarang, detik);
        }

        function mulai() {
            if (bingkai || digeser || document.hidden || diam.matches || !aktif || !medan || !(awan.length || hujan || angin)) return;
            waktuTerakhir = 0;
            bingkai = requestAnimationFrame(putar);
        }

        function hentikan() {
            cancelAnimationFrame(bingkai);
            bingkai = null;
        }

        peta.on("movestart", () => { digeser = true; hentikan(); });
        peta.on("zoomstart", () => { kanvas.style.display = "none"; });
        peta.on("moveend", () => { digeser = false; susunUlang(); });
        peta.on("resize", susunUlang);
        document.addEventListener("visibilitychange", () => (document.hidden ? hentikan() : mulai()));
        document.addEventListener("tema-berubah", susunUlang);
        if (diam.addEventListener) diam.addEventListener("change", susunUlang);

        return {
            atur: (medanBaru) => { medan = medanBaru; susunUlang(); },
            tampilkan: (tampil) => { aktif = tampil; susunUlang(); },
        };
    }

    return { buat };
})();
