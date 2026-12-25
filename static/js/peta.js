const PetaJakaRoute = (() => {
    const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services";
    const alamatTile = (layanan) => `${ESRI}/${layanan}/MapServer/tile/{z}/{y}/{x}`;
    const ATRIBUSI = "Peta dasar &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors";
    const ATRIBUSI_SATELIT = "Citra &copy; Esri, Maxar, Earthstar Geographics";
    const JENIS_PETA = ["standar", "jalan", "satelit", "kemacetan"];
    const ZOOM_IKON_TEMPAT = 12;
    const ZOOM_SELURUH_WILAYAH = 9.75;
    const BATAS_TUNGGU_TILE = 30000;

    function lapisanDasar(jenis, tema) {
        if (jenis === "jalan") return { kunci: "jalan", daftar: [["World_Street_Map", 18, ATRIBUSI]] };
        if (jenis === "satelit") return { kunci: "satelit", daftar: [["World_Imagery", 18, ATRIBUSI_SATELIT], ["Reference/World_Boundaries_and_Places", 18, ATRIBUSI]] };
        return { kunci: `abu-${tema}`, daftar: [[tema === "gelap" ? "Canvas/World_Dark_Gray_Base" : "Canvas/World_Light_Gray_Base", 16, ATRIBUSI]] };
    }

    function tingkatKemacetan(faktor) {
        if (faktor >= 1.65) return "padat";
        return faktor >= 1.25 ? "sedang" : "lengang";
    }

    const MODA_KERETA = ["KRL", "MRT", "LRT"];
    const PESAN_TITIK = {
        luar_wilayah: "Titik ini berada di luar Jabodetabek. Pilih titik di dalam wilayah Jabodetabek.",
        jauh_dari_jalan: "Titik ini tidak dapat dijangkau karena tidak ada jalan di dekatnya, misalnya di laut, di danau, atau di kawasan tertutup seperti landasan bandara. Pilih titik yang lebih dekat dengan jalan.",
        terpisah: "Titik ini tidak tersambung lewat jalan darat ke stasiun atau halte mana pun, misalnya di pulau. Pilih titik lain di daratan.",
    };
    const NAMA_TINGKAT_MACET = { lengang: "lancar", sedang: "ramai", padat: "macet" };

    function buat(idElemen, jaringan, opsi = {}) {
        const peta = L.map(idElemen, { zoomControl: false, preferCanvas: false, attributionControl: true, zoomSnap: 0.25 }).setView([-6.27, 106.84], 10);
        const wadah = peta.getContainer();
        peta.createPane("jaringan").style.zIndex = 390;
        peta.createPane("tempat").style.zIndex = 395;
        peta.createPane("simpul").style.zIndex = 405;
        let dasar = null;
        let jenisPeta = "standar";
        const lapisanJaringan = L.layerGroup().addTo(peta);
        const lapisanTempat = L.layerGroup().addTo(peta);
        const lapisanSimpul = L.layerGroup().addTo(peta);
        const lapisanRute = {};
        const kodeRute = {};
        const daftarTitik = new Map();
        const cahayaModa = {};
        const golonganBerubah = new Set();
        let modaMati = new Set();
        let radiusTerakhir = null;
        const petaSimpul = Object.fromEntries(jaringan.simpul.map((simpul) => [simpul.id, simpul]));
        const golonganSimpul = golongkanSimpul();
        let kepadatanTerakhir = {};
        let kemacetanTerakhir = {};

        function golongkanSimpul() {
            const lin = {};
            jaringan.jalur.filter((jalur) => jalur.line !== "JALAN").forEach((jalur) => {
                [jalur.asal, jalur.tujuan].forEach((kode) => (lin[kode] = lin[kode] || []).push(jaringan.line[jalur.line].nama));
            });
            return Object.fromEntries(jaringan.simpul.map((simpul) => {
                const antarkota = simpul.moda === "TJ" && lin[simpul.id] && lin[simpul.id].every((nama) => nama.startsWith("Transjabodetabek"));
                return [simpul.id, antarkota ? "TJB" : simpul.moda];
            }));
        }

        function buatTile([layanan, zoomAsli, atribusi]) {
            const lapisan = L.tileLayer(alamatTile(layanan), { attribution: atribusi, maxNativeZoom: zoomAsli, maxZoom: 18 });
            lapisan.on("tileerror", ({ tile }) => {
                const percobaan = Number(tile.dataset.percobaan || 0);
                if (percobaan >= 2) return;
                tile.dataset.percobaan = percobaan + 1;
                const [asal, tujuan] = tile.src.includes("//server.") ? ["//server.", "//services."] : ["//services.", "//server."];
                const alamat = tile.src.replace(asal, tujuan);
                setTimeout(() => { if (tile.isConnected) tile.src = alamat; }, 1200 * (percobaan + 1));
            });
            return lapisan;
        }

        function pasangDasar(tema) {
            const { kunci, daftar } = lapisanDasar(jenisPeta, tema);
            if (dasar && dasar.kunci === kunci) return;
            const lama = dasar;
            const grup = L.layerGroup(daftar.map(buatTile));
            dasar = { kunci, grup };
            if (lama) {
                const lepas = () => peta.removeLayer(lama.grup);
                grup.getLayers()[0].once("load", lepas);
                setTimeout(lepas, BATAS_TUNGGU_TILE);
            }
            grup.addTo(peta);
        }

        function aturJenisPeta(jenis) {
            jenisPeta = JENIS_PETA.includes(jenis) ? jenis : "standar";
            wadah.classList.toggle("peta-kemacetan", jenisPeta === "kemacetan");
            pasangDasar(JakaRoute.ambilTema());
            gambarJaringan();
            return jenisPeta;
        }

        function perbaruiRedup() {
            const tampil = ["ai", "baseline"].filter((nama) => lapisanRute[nama] && peta.hasLayer(lapisanRute[nama]));
            wadah.classList.toggle("ada-rute", tampil.length > 0);
            const dilewati = new Set(tampil.flatMap((nama) => kodeRute[nama]));
            daftarTitik.forEach((item, kode) => aturKeadaan(item, tampil.length ? (dilewati.has(kode) ? "dilewati" : "redup") : "nyala"));
            perbaruiCahaya();
        }

        function aturKeadaan(item, keadaan) {
            const mati = modaMati.has(item.golongan);
            const baru = keadaan === "dilewati" ? "nyala" : mati ? "hilang" : keadaan;
            if (item.keadaan === baru) return;
            item.keadaan = baru;
            const opacity = baru === "redup" ? 0.22 : 1;
            if (baru === "hilang") lapisanSimpul.removeLayer(item.titik);
            else item.titik.setStyle({ opacity, fillOpacity: opacity }).addTo(lapisanSimpul);
            golonganBerubah.add(item.golongan);
        }

        function perbaruiCahaya() {
            golonganBerubah.forEach((golongan) => {
                const nyala = [...daftarTitik.values()].filter((item) => item.golongan === golongan && item.keadaan === "nyala");
                cahayaModa[golongan].setLatLngs(nyala.map(({ titik }) => [titik.getLatLng(), titik.getLatLng()]));
            });
            golonganBerubah.clear();
        }

        function aturModa(mati) {
            modaMati = mati;
            perbaruiRedup();
        }

        function aksiPopup(kode) {
            if (!opsi.tombolPopup) return "";
            const aman = JakaRoute.amankanHtml(kode);
            return `<div class="aksi-popup"><button type="button" data-atur="asal" data-kode="${aman}">Jadikan asal</button><button type="button" data-atur="tujuan" data-kode="${aman}">Jadikan tujuan</button>${opsi.tombolSinggah ? `<button type="button" data-atur="singgah" data-kode="${aman}">+ Tambah tujuan</button>` : ""}</div>`;
        }

        function warnaJalurPeta(jalur) {
            if (jenisPeta !== "kemacetan") return JakaRoute.warnaCss("--peta-jaringan");
            const faktor = kemacetanTerakhir[[jalur.line, ...[jalur.asal, jalur.tujuan].sort()].join("|")];
            return JakaRoute.warnaCss(faktor ? `--macet-${tingkatKemacetan(faktor)}` : "--peta-jaringan");
        }

        function kelompokJalur() {
            const kelompok = new Map();
            jaringan.jalur.filter((jalur) => jalur.line !== "JALAN").forEach((jalur) => {
                const menyala = jenisPeta !== "kemacetan" || jalur.moda === "TJ";
                const warna = warnaJalurPeta(jalur);
                const kunci = `${menyala}|${warna}`;
                if (!kelompok.has(kunci)) kelompok.set(kunci, { menyala, warna, ujung: null, garis: [] });
                const isi = kelompok.get(kunci);
                const ujung = `${jalur.line}|${jalur.asal}`;
                if (isi.ujung === ujung) isi.garis[isi.garis.length - 1].push(...jalur.koordinat.slice(1));
                else isi.garis.push([...jalur.koordinat]);
                isi.ujung = `${jalur.line}|${jalur.tujuan}`;
            });
            return [...kelompok.values()].sort((a, b) => a.menyala - b.menyala);
        }

        function gambarJaringan() {
            lapisanJaringan.clearLayers();
            const dasarGaya = { pane: "jaringan", interactive: false, lineCap: "round" };
            const kelompok = kelompokJalur();
            L.polyline(jaringan.jalur.filter((jalur) => jalur.line === "JALAN").map((jalur) => jalur.koordinat), { ...dasarGaya, color: JakaRoute.warnaCss("--tinta-kedua"), weight: 1.5, opacity: 0.55, dashArray: "3 5" }).addTo(lapisanJaringan);
            kelompok.forEach((item) => L.polyline(item.garis, { ...dasarGaya, color: item.warna, weight: item.menyala ? 3.5 : 2, opacity: item.menyala ? 0.9 : 0.45 }).addTo(lapisanJaringan));
            L.polyline(kelompok.filter((item) => item.menyala).flatMap((item) => item.garis), { ...dasarGaya, color: JakaRoute.warnaCss("--latar-kartu"), weight: 2, opacity: 0.9, dashArray: "1 24", className: "jaringan-animasi" }).addTo(lapisanJaringan);
        }

        function isiPopup(simpul) {
            const persen = kepadatanTerakhir[simpul.id];
            return `<div class="popup-simpul"><strong>${JakaRoute.amankanHtml(simpul.nama)}</strong><br>
                <span class="titik-moda moda-${golonganSimpul[simpul.id]}"></span> ${jaringan.nama_moda[simpul.moda]} · ${JakaRoute.amankanHtml(simpul.wilayah)}<br>
                ${persen !== undefined ? JakaRoute.lencanaKepadatan(persen) : ""}
                <br>${simpul.ramah_disabilitas ? "Akses relatif ramah, tangga minim" : "Ada tangga atau JPO saat transit"}
                ${aksiPopup(simpul.id)}
            </div>`;
        }

        function gambarSimpul() {
            lapisanSimpul.clearLayers();
            const opacity = JakaRoute.ambilTema() === "gelap" ? 0.4 : 0.24;
            new Set(Object.values(golonganSimpul)).forEach((golongan) => {
                if (cahayaModa[golongan]) cahayaModa[golongan].remove();
                cahayaModa[golongan] = L.polyline([], { pane: "jaringan", color: JakaRoute.warnaCss(`--moda-${golongan}`), opacity, lineCap: "round", smoothFactor: 0, noClip: true, interactive: false }).addTo(peta);
            });
            jaringan.simpul.forEach((simpul) => {
                const golongan = golonganSimpul[simpul.id];
                const warna = JakaRoute.warnaCss(`--moda-${golongan}`);
                const titik = L.circleMarker([simpul.lat, simpul.lng], { pane: "simpul", color: JakaRoute.warnaCss("--latar-kartu"), fillColor: warna });
                titik.bindTooltip(simpul.nama, { direction: "top", offset: [0, -6], className: "tooltip-simpul" });
                titik.bindPopup(() => isiPopup(simpul));
                daftarTitik.set(simpul.id, { golongan, titik, keadaan: null });
            });
            radiusTerakhir = null;
            aturUkuranSimpul();
            perbaruiRedup();
        }

        function aturUkuranSimpul() {
            const zoom = peta.getZoom();
            const [radius, radiusCahaya, tepi] = zoom >= ZOOM_IKON_TEMPAT ? [6, 14, 1.75] : zoom >= ZOOM_SELURUH_WILAYAH ? [4, 9, 1] : [3, 6, 0.75];
            if (radius === radiusTerakhir) return;
            radiusTerakhir = radius;
            Object.values(cahayaModa).forEach((cahaya) => cahaya.setStyle({ weight: radiusCahaya * 2 }));
            daftarTitik.forEach(({ titik }) => titik.setRadius(radius).setStyle({ weight: tepi }));
        }

        function gambarTempat() {
            (opsi.tempat || []).forEach((tempat) => {
                const ikon = L.divIcon({ className: "wadah-tempat", html: `<span class="ikon-tempat" aria-hidden="true">${JakaRoute.IKON_KATEGORI[tempat.kategori] || JakaRoute.IKON_KATEGORI.osm}</span>`, iconSize: [26, 26], iconAnchor: [13, 13], popupAnchor: [0, -10] });
                L.marker([tempat.lat, tempat.lng], { icon: ikon, pane: "tempat", keyboard: false })
                    .bindTooltip(JakaRoute.amankanHtml(tempat.nama), { direction: "top", offset: [0, -10], className: "tooltip-simpul" })
                    .bindPopup(`<div class="popup-simpul"><strong>${JakaRoute.amankanHtml(tempat.nama)}</strong><br>${JakaRoute.amankanHtml(tempat.label_kategori || "Tempat")} · ${JakaRoute.amankanHtml(tempat.wilayah)}${aksiPopup(tempat.id)}</div>`)
                    .addTo(lapisanTempat);
            });
        }

        function aturUkuranTempat() {
            const jauh = peta.getZoom() < ZOOM_IKON_TEMPAT;
            wadah.classList.toggle("peta-jauh", jauh);
            aturUkuranSimpul();
        }

        function perbaruiKepadatan(petaKepadatan, kemacetan) {
            kepadatanTerakhir = petaKepadatan || {};
            if (kemacetan) {
                kemacetanTerakhir = kemacetan;
                if (jenisPeta === "kemacetan") gambarJaringan();
            }
        }

        function lepasRute(nama) {
            if (!lapisanRute[nama]) return;
            peta.removeLayer(lapisanRute[nama]);
            delete lapisanRute[nama];
        }

        function hapusRute(nama) {
            lepasRute(nama);
            perbaruiRedup();
        }

        function gambarRute(nama, segmen, gaya) {
            lepasRute(nama);
            kodeRute[nama] = segmen.flatMap((item) => [item.asal, item.tujuan]);
            const grup = L.layerGroup();
            segmen.filter((item) => item.cari_garis).forEach((item) => {
                L.polyline(item.koordinat, { color: JakaRoute.warnaCss("--tinta-kedua"), weight: 2, opacity: 0.5, dashArray: "1 9", lineCap: "round", interactive: false }).addTo(grup);
            });
            segmen = segmen.filter((item) => !item.cari_garis);
            const tinta = JakaRoute.warnaCss("--tinta-utama");
            const tepi = JakaRoute.warnaCss("--latar-kartu");
            if (gaya === "baseline") {
                segmen.forEach((item) => L.polyline(item.koordinat, { color: JakaRoute.warnaCss("--rute-baseline"), weight: 3.5, opacity: 0.85, dashArray: "7 9", lineCap: "round" }).addTo(grup));
            } else {
                segmen.forEach((item) => L.polyline(item.koordinat, { color: tepi, weight: item.line === "JALAN" ? 9 : 13, opacity: 0.95, lineCap: "round", interactive: false }).addTo(grup));
                segmen.forEach((item) => {
                    const jalan = item.line === "JALAN";
                    const ojek = item.line === "OJEK";
                    const kereta = MODA_KERETA.includes(item.moda);
                    const tingkat = tingkatKemacetan(item.faktor_macet || 1);
                    const warna = jalan ? tinta : JakaRoute.warnaCss(kereta ? `--moda-${item.moda}` : `--macet-${tingkat}`);
                    const lalinTeks = `jalan ${NAMA_TINGKAT_MACET[tingkat]}`;
                    const nama = jalan ? "Jalan kaki" : ojek ? "Ojek online" : JakaRoute.amankanHtml(jaringan.line[item.line] ? jaringan.line[item.line].nama : item.line);
                    const kepadatanTeks = `kepadatan ${item.kepadatan}%${item.level ? ` (${item.level})` : ""}`;
                    const teks = jalan ? nama : ojek ? `${nama} · ${lalinTeks}` : kereta ? `${nama} · ${kepadatanTeks}` : `${nama} · ${lalinTeks} · ${kepadatanTeks}`;
                    L.polyline(item.koordinat, { color: warna, weight: jalan ? 4.5 : ojek ? 6 : 7.5, opacity: 1, dashArray: jalan ? "0.1 8" : ojek ? "9 10" : null, lineCap: "round" })
                        .bindTooltip(teks, { sticky: true, className: "tooltip-simpul" })
                        .addTo(grup);
                });
                segmen.filter((item) => !["JALAN", "OJEK"].includes(item.line)).forEach((item) => L.polyline(item.koordinat, { color: "#ffffff", weight: 2.5, opacity: 0.9, dashArray: "1 16", lineCap: "round", className: "rute-animasi", interactive: false }).addTo(grup));
            }
            grup.addTo(peta);
            lapisanRute[nama] = grup;
            perbaruiRedup();
            return grup;
        }

        function buatIkonPenanda(titik) {
            const bentuk = {
                asal: [22, '<div class="penanda-asal"></div>'],
                tujuan: [36, `<div class="penanda-tujuan">${JakaRoute.IKON_MODA.TUJUAN}</div>`],
                singgah: [30, `<div class="penanda-singgah">${JakaRoute.amankanHtml(titik.label)}</div>`],
                transit: [16, `<div class="penanda-transit"><span class="label-naik">${JakaRoute.amankanHtml(titik.label)}</span></div>`],
            };
            const [ukuran, html] = bentuk[titik.kelas];
            return { ikon: L.divIcon({ className: "", html, iconSize: [ukuran, ukuran], iconAnchor: [ukuran / 2, ukuran / 2], popupAnchor: [0, -ukuran / 2] }), offset: [0, -ukuran / 2 - 4] };
        }

        function rapikanLabel() {
            const dipakai = [];
            const batas = wadah.getBoundingClientRect();
            wadah.querySelectorAll(".label-naik").forEach((label) => {
                label.style.setProperty("--geser", "0px");
                const awal = label.getBoundingClientRect();
                const geser = Math.max(batas.left + 8 - awal.left, 0) || Math.min(batas.right - 8 - awal.right, 0);
                if (Math.abs(geser) < 120) label.style.setProperty("--geser", `${geser}px`);
                const kotak = label.getBoundingClientRect();
                const bentrok = dipakai.some((lain) => kotak.left < lain.right + 6 && kotak.right > lain.left - 6 && kotak.top < lain.bottom + 4 && kotak.bottom > lain.top - 4);
                label.classList.toggle("tertutup", bentrok);
                if (!bentrok) dipakai.push(kotak);
            });
        }

        function tandaiTitik(nama, daftarPenanda) {
            lepasRute(nama);
            const grup = L.layerGroup();
            daftarPenanda.forEach((titik) => {
                const simpul = petaSimpul[titik.kode] || (Number.isFinite(titik.lat) ? { lat: titik.lat, lng: titik.lng, nama: titik.judul } : null);
                if (!simpul) return;
                const { ikon, offset } = buatIkonPenanda(titik);
                const teks = `<strong>${JakaRoute.amankanHtml(titik.judul || simpul.nama)}</strong>`;
                const penanda = L.marker([simpul.lat, simpul.lng], { icon: ikon, zIndexOffset: 1000, keyboard: false })
                    .bindTooltip(teks, { direction: "top", offset, permanent: !!titik.permanen, className: "tooltip-titik" })
                    .bindPopup(`<div class="popup-simpul">${teks}</div>`);
                penanda.on("popupopen", () => penanda.closeTooltip());
                penanda.addTo(grup);
            });
            grup.addTo(peta);
            lapisanRute[nama] = grup;
            rapikanLabel();
        }

        function aturTampil(nama, tampil) {
            const lapisan = { jaringan: lapisanJaringan, tempat: lapisanTempat }[nama] || lapisanRute[nama];
            if (!lapisan) return;
            if (tampil && !peta.hasLayer(lapisan)) lapisan.addTo(peta);
            if (!tampil && peta.hasLayer(lapisan)) peta.removeLayer(lapisan);
            perbaruiRedup();
        }

        const tepiPeta = () => (opsi.tepi ? opsi.tepi() : { kiri: 0, atas: 0, kanan: 0, bawah: 0 });

        function paskanPeta(daftarKoordinat, maxZoom = 14) {
            const tepi = tepiPeta();
            peta.fitBounds(L.latLngBounds(daftarKoordinat).pad(0.04), { paddingTopLeft: [tepi.kiri, tepi.atas], paddingBottomRight: [tepi.kanan, tepi.bawah], maxZoom, animate: false });
        }

        function terlihat(daftarKoordinat) {
            const tepi = tepiPeta();
            const ukuran = peta.getSize();
            const batas = L.latLngBounds(peta.containerPointToLatLng([tepi.kiri, tepi.atas]), peta.containerPointToLatLng([ukuran.x - tepi.kanan, ukuran.y - tepi.bawah]));
            return batas.contains(L.latLngBounds(daftarKoordinat));
        }

        let batasTerakhir = null;
        function sorotKoordinat(daftarKoordinat, maxZoom) {
            if (!daftarKoordinat.length) return;
            batasTerakhir = daftarKoordinat;
            peta.invalidateSize();
            paskanPeta(daftarKoordinat, maxZoom);
        }

        function tambahSumberPeta() {
            peta.attributionControl.setPrefix(false);
            peta.attributionControl.addAttribution("Rute jalan: Valhalla (FOSSGIS), &copy; OpenStreetMap contributors");
            const kontrol = L.control({ position: "bottomright" });
            kontrol.onAdd = () => {
                const tombol = L.DomUtil.create("button", "tombol-sumber");
                tombol.type = "button";
                tombol.textContent = "ⓘ";
                tombol.title = "Sumber peta";
                tombol.setAttribute("aria-label", "Sumber peta");
                const atur = (tutup) => {
                    wadah.classList.toggle("sumber-tutup", tutup);
                    tombol.setAttribute("aria-expanded", String(!tutup));
                };
                atur(false);
                setTimeout(() => atur(true), 5000);
                peta.on("dragstart", () => atur(true));
                L.DomEvent.disableClickPropagation(tombol);
                L.DomEvent.on(tombol, "click", () => atur(!wadah.classList.contains("sumber-tutup")));
                return tombol;
            };
            kontrol.addTo(peta);
        }

        function isiLegenda() {
            if (!opsi.legenda) return;
            opsi.legenda.innerHTML = `
                <div class="legenda-judul">Bus dan ojek</div>
                <div><span class="garis-legenda macet lengang"></span>Lancar</div>
                <div><span class="garis-legenda macet sedang"></span>Ramai</div>
                <div><span class="garis-legenda macet padat"></span>Macet</div>
                <div class="legenda-judul">Kereta</div>
                <div><span class="garis-legenda moda-KRL"></span>KRL</div>
                <div><span class="garis-legenda moda-MRT"></span>MRT</div>
                <div><span class="garis-legenda moda-LRT"></span>LRT</div>
                <div class="legenda-judul">Lainnya</div>
                <div><span class="garis-legenda ojek"></span>Ojek</div>
                <div><span class="garis-legenda jalan"></span>Jalan kaki</div>
                <div class="legenda-tambahan"><span class="garis-legenda baseline"></span>Rute standar</div>
                <div class="legenda-tambahan"><span class="garis-legenda jaringan"></span>Jaringan</div>
`;
        }

        document.addEventListener("tema-berubah", (kejadian) => {
            pasangDasar(kejadian.detail.tema);
            gambarJaringan();
            gambarSimpul();
            if (opsi.saatTemaBerubah) opsi.saatTemaBerubah();
        });

        if (window.ResizeObserver) {
            let jedaUkuran = null;
            new ResizeObserver(() => {
                clearTimeout(jedaUkuran);
                jedaUkuran = setTimeout(() => {
                    peta.invalidateSize();
                    if (batasTerakhir) paskanPeta(batasTerakhir);
                }, 120);
            }).observe(document.getElementById(idElemen));
        }

        if (opsi.tombolPopup) {
            peta.on("click", async (kejadian) => {
                const { lat, lng } = kejadian.latlng;
                const kode = `osm:${lat.toFixed(6)},${lng.toFixed(6)}:Titik di peta (${lat.toFixed(4)}, ${lng.toFixed(4)})`;
                const kepala = `<strong>Titik di peta</strong><br><span class="catatan-kecil">${lat.toFixed(5)}, ${lng.toFixed(5)}</span>`;
                const popup = L.popup().setLatLng(kejadian.latlng).setContent(`<div class="popup-simpul">${kepala}<p class="catatan-kecil titik-diperiksa">Memeriksa titik…</p></div>`).openOn(peta);
                let hasil = { bisa: true };
                try {
                    const respons = await fetch(`/api/cek-titik?lat=${lat.toFixed(6)}&lng=${lng.toFixed(6)}`);
                    if (respons.ok) hasil = await respons.json();
                } catch (galat) {
                    hasil = { bisa: true };
                }
                if (!peta.hasLayer(popup)) return;
                const isi = hasil.bisa
                    ? aksiPopup(kode)
                    : `<p class="titik-tak-terjangkau" role="alert">${PESAN_TITIK[hasil.alasan] || PESAN_TITIK.jauh_dari_jalan}</p>`;
                popup.setContent(`<div class="popup-simpul">${kepala}${isi}</div>`);
            });
        }

        peta.on("zoomend", aturUkuranTempat);
        peta.on("moveend", rapikanLabel);
        peta.on("movestart", () => wadah.classList.add("sedang-digeser"));
        peta.on("moveend", () => wadah.classList.remove("sedang-digeser"));
        pasangDasar(JakaRoute.ambilTema());
        gambarJaringan();
        gambarTempat();
        gambarSimpul();
        tambahSumberPeta();
        L.control.zoom({ position: "bottomright", zoomInTitle: "Perbesar", zoomOutTitle: "Perkecil" }).addTo(peta);
        isiLegenda();
        sorotKoordinat(jaringan.simpul.map((simpul) => [simpul.lat, simpul.lng]));
        aturUkuranTempat();

        return { peta, gambarRute, hapusRute, tandaiTitik, perbaruiKepadatan, aturTampil, aturJenisPeta, aturModa, sorotKoordinat, terlihat, petaSimpul };
    }

    return { buat };
})();
