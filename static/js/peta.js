const PetaJakaRoute = (() => {
    const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services";
    const alamatTile = (layanan) => `${ESRI}/${layanan}/MapServer/tile/{z}/{y}/{x}`;
    const ATRIBUSI = "Peta dasar &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors";
    const ATRIBUSI_SATELIT = "Citra &copy; Esri, Maxar, Earthstar Geographics";
    const JENIS_PETA = ["standar", "jalan", "satelit", "kemacetan"];
    const ZOOM_IKON_TEMPAT = 12;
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

    function warnaModa(moda) {
        return JakaRoute.warnaCss(`--moda-${moda}`);
    }

    function buat(idElemen, jaringan, opsi = {}) {
        const peta = L.map(idElemen, { zoomControl: true, preferCanvas: false, attributionControl: true, zoomSnap: 0.25 }).setView([-6.27, 106.84], 10);
        const wadah = peta.getContainer();
        peta.createPane("jaringan").style.zIndex = 390;
        peta.createPane("tempat").style.zIndex = 395;
        let dasar = null;
        let jenisPeta = "standar";
        const lapisanJaringan = L.layerGroup().addTo(peta);
        const lapisanTempat = L.layerGroup().addTo(peta);
        const lapisanSimpul = L.layerGroup().addTo(peta);
        const lapisanRute = {};
        const penandaSimpul = {};
        const cincinKepadatan = {};
        const petaSimpul = Object.fromEntries(jaringan.simpul.map((simpul) => [simpul.id, simpul]));
        let kepadatanTerakhir = {};
        let kemacetanTerakhir = {};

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
            wadah.classList.toggle("ada-rute", Boolean(lapisanRute.ai && peta.hasLayer(lapisanRute.ai)));
        }

        function aksiPopup(kode) {
            if (!opsi.tombolPopup) return "";
            const aman = JakaRoute.amankanHtml(kode);
            return `<div class="aksi-popup"><button type="button" data-atur="asal" data-kode="${aman}">Jadikan asal</button><button type="button" data-atur="tujuan" data-kode="${aman}">Jadikan tujuan</button>${opsi.tombolSinggah ? `<button type="button" data-atur="singgah" data-kode="${aman}">+ Tambah tujuan</button>` : ""}</div>`;
        }

        function warnaJalurPeta(jalur) {
            if (jenisPeta !== "kemacetan") return jalur.warna;
            const faktor = kemacetanTerakhir[[jalur.line, ...[jalur.asal, jalur.tujuan].sort()].join("|")];
            return JakaRoute.warnaCss(faktor ? `--status-${tingkatKemacetan(faktor)}` : "--seri-netral");
        }

        function rangkaiJalur() {
            const rangkaian = [];
            jaringan.jalur.filter((jalur) => jalur.line !== "JALAN").forEach((jalur) => {
                const warna = warnaJalurPeta(jalur);
                const akhir = rangkaian[rangkaian.length - 1];
                if (akhir && akhir.line === jalur.line && akhir.ujung === jalur.asal && akhir.warna === warna) {
                    akhir.koordinat.push(...jalur.koordinat.slice(1));
                    akhir.ujung = jalur.tujuan;
                } else {
                    rangkaian.push({ line: jalur.line, moda: jalur.moda, warna, ujung: jalur.tujuan, koordinat: [...jalur.koordinat] });
                }
            });
            return rangkaian;
        }

        function gambarJaringan() {
            lapisanJaringan.clearLayers();
            const dasarGaya = { pane: "jaringan", interactive: false, lineCap: "round" };
            jaringan.jalur.filter((jalur) => jalur.line === "JALAN").forEach((jalur) => {
                L.polyline(jalur.koordinat, { ...dasarGaya, color: JakaRoute.warnaCss("--tinta-kedua"), weight: 1.5, opacity: 0.55, dashArray: "3 5" }).addTo(lapisanJaringan);
            });
            const rangkaian = rangkaiJalur();
            const menyala = rangkaian.filter((item) => jenisPeta !== "kemacetan" || item.moda === "TJ");
            rangkaian.filter((item) => !menyala.includes(item)).forEach((item) => L.polyline(item.koordinat, { ...dasarGaya, color: item.warna, weight: 2, opacity: 0.45 }).addTo(lapisanJaringan));
            menyala.forEach((item) => L.polyline(item.koordinat, { ...dasarGaya, color: item.warna, weight: 11, opacity: 0.22 }).addTo(lapisanJaringan));
            menyala.forEach((item) => L.polyline(item.koordinat, { ...dasarGaya, color: item.warna, weight: 3.5, opacity: 0.9 }).addTo(lapisanJaringan));
            menyala.forEach((item) => L.polyline(item.koordinat, { ...dasarGaya, color: "#ffffff", weight: 3, opacity: 0.95, dashArray: "1 24", className: "jaringan-animasi" }).addTo(lapisanJaringan));
        }

        function isiPopup(simpul) {
            const persen = kepadatanTerakhir[simpul.id];
            return `<div class="popup-simpul"><strong>${JakaRoute.amankanHtml(simpul.nama)}</strong><br>
                <span class="titik-moda moda-${simpul.moda}"></span> ${jaringan.nama_moda[simpul.moda]} · ${JakaRoute.amankanHtml(simpul.wilayah)}<br>
                ${persen !== undefined ? JakaRoute.lencanaKepadatan(persen) : ""}
                <br><span class="kecil">${simpul.ramah_disabilitas ? "♿ Akses relatif ramah (tangga minim)" : "⚠ Ada tangga / JPO saat transit"}</span>
                ${aksiPopup(simpul.id)}
            </div>`;
        }

        function gambarSimpul() {
            lapisanSimpul.clearLayers();
            jaringan.simpul.forEach((simpul) => {
                const cincin = L.circleMarker([simpul.lat, simpul.lng], { radius: 9, weight: 2.5, color: JakaRoute.warnaCss("--status-lengang"), fill: false, opacity: 0.9, interactive: false });
                const titik = L.circleMarker([simpul.lat, simpul.lng], { radius: 5, weight: 1.5, color: JakaRoute.warnaCss("--latar-kartu"), fillColor: warnaModa(simpul.moda), fillOpacity: 1 });
                titik.bindTooltip(simpul.nama, { direction: "top", offset: [0, -6], className: "tooltip-simpul" });
                titik.bindPopup(() => isiPopup(simpul));
                cincin.addTo(lapisanSimpul);
                titik.addTo(lapisanSimpul);
                cincinKepadatan[simpul.id] = cincin;
                penandaSimpul[simpul.id] = titik;
            });
            perbaruiKepadatan(kepadatanTerakhir);
        }

        function gambarTempat() {
            (opsi.tempat || []).forEach((tempat) => {
                const ikon = L.divIcon({ className: "wadah-tempat", html: `<span class="ikon-tempat tempat-${tempat.kategori}" aria-hidden="true"><span>${JakaRoute.IKON_KATEGORI[tempat.kategori] || "📍"}</span></span>`, iconSize: [26, 26], iconAnchor: [13, 13], popupAnchor: [0, -10] });
                L.marker([tempat.lat, tempat.lng], { icon: ikon, pane: "tempat", keyboard: false })
                    .bindTooltip(JakaRoute.amankanHtml(tempat.nama), { direction: "top", offset: [0, -10], className: "tooltip-simpul" })
                    .bindPopup(`<div class="popup-simpul"><strong>${JakaRoute.amankanHtml(tempat.nama)}</strong><br>${JakaRoute.IKON_KATEGORI[tempat.kategori] || "📍"} ${JakaRoute.amankanHtml(tempat.label_kategori || "Tempat")} · ${JakaRoute.amankanHtml(tempat.wilayah)}${aksiPopup(tempat.id)}</div>`)
                    .addTo(lapisanTempat);
            });
        }

        function aturUkuranTempat() {
            wadah.classList.toggle("peta-jauh", peta.getZoom() < ZOOM_IKON_TEMPAT);
        }

        function perbaruiKepadatan(petaKepadatan, kemacetan) {
            kepadatanTerakhir = petaKepadatan || {};
            if (kemacetan) {
                kemacetanTerakhir = kemacetan;
                if (jenisPeta === "kemacetan") gambarJaringan();
            }
            Object.entries(kepadatanTerakhir).forEach(([kode, persen]) => {
                if (cincinKepadatan[kode]) cincinKepadatan[kode].setStyle({ color: JakaRoute.warnaKepadatan(persen) });
            });
        }

        function hapusRute(nama) {
            if (lapisanRute[nama]) {
                peta.removeLayer(lapisanRute[nama]);
                delete lapisanRute[nama];
            }
            perbaruiRedup();
        }

        function gambarRute(nama, segmen, gaya) {
            hapusRute(nama);
            const grup = L.layerGroup();
            segmen.filter((item) => item.cari_garis).forEach((item) => {
                L.polyline(item.koordinat, { color: JakaRoute.warnaCss("--tinta-kedua"), weight: 2, opacity: 0.5, dashArray: "1 9", lineCap: "round", interactive: false }).addTo(grup);
            });
            segmen = segmen.filter((item) => !item.cari_garis);
            if (gaya === "baseline") {
                segmen.forEach((item) => {
                    L.polyline(item.koordinat, { color: JakaRoute.warnaCss("--rute-baseline"), weight: 5, opacity: 0.85, dashArray: "10 9", lineCap: "round" }).addTo(grup);
                });
            } else {
                segmen.filter((item) => item.line !== "JALAN").forEach((item) => {
                    L.polyline(item.koordinat, { color: item.warna, weight: 24, opacity: 0.35, lineCap: "round", className: "rute-pendar", interactive: false }).addTo(grup);
                });
                segmen.forEach((item) => {
                    L.polyline(item.koordinat, { color: JakaRoute.warnaCss("--latar-kartu"), weight: 11, opacity: 0.95, lineCap: "round", interactive: false }).addTo(grup);
                });
                segmen.forEach((item) => {
                    const jalan = item.line === "JALAN";
                    const ojek = item.line === "OJEK";
                    const garis = L.polyline(item.koordinat, {
                        color: jalan ? JakaRoute.warnaCss("--tinta-kedua") : item.warna,
                        weight: jalan ? 5 : ojek ? 5 : 7,
                        opacity: 1,
                        dashArray: jalan ? "2 8" : ojek ? "8 8" : null,
                        lineCap: "round",
                    });
                    const nama = jalan ? "Jalan kaki" : ojek ? "Ojek online (perkiraan lalu lintas jalan)" : JakaRoute.amankanHtml(jaringan.line[item.line] ? jaringan.line[item.line].nama : item.line);
                    garis.bindTooltip(jalan || ojek ? nama : `${nama} · kepadatan ML ${item.kepadatan}%${item.level ? ` (${item.level})` : ""}`, { sticky: true });
                    garis.addTo(grup);
                });
                segmen.forEach((item) => {
                    L.polyline(item.koordinat, { color: "#ffffff", weight: 2.5, opacity: 0.9, dashArray: "1 16", lineCap: "round", className: "rute-animasi", interactive: false }).addTo(grup);
                });
            }
            grup.addTo(peta);
            lapisanRute[nama] = grup;
            perbaruiRedup();
            return grup;
        }

        function buatIkonPenanda(titik) {
            if (titik.kelas === "asal") {
                return {
                    ikon: L.divIcon({
                        className: "",
                        html: '<div class="gmaps-asal"><span class="gmaps-asal-inti"></span></div>',
                        iconSize: [24, 24],
                        iconAnchor: [12, 12],
                        popupAnchor: [0, -12],
                    }),
                    offset: [0, -12],
                };
            }
            if (titik.kelas === "tujuan") {
                return {
                    ikon: L.divIcon({
                        className: "",
                        html: `<div class="gmaps-pin-wadah">
                            <span class="gmaps-titik-dasar"></span>
                            <svg class="gmaps-pin-svg" viewBox="0 0 32 42" width="32" height="42" aria-hidden="true">
                                <path d="M16 1.5C8.54 1.5 2.5 7.54 2.5 15c0 9.6 11.4 22.7 12.72 24.18a1.05 1.05 0 0 0 1.56 0C18.1 37.7 29.5 24.6 29.5 15 29.5 7.54 23.46 1.5 16 1.5z" fill="#ea4335" stroke="#ffffff" stroke-width="2"/>
                                <circle cx="16" cy="14.5" r="5" fill="#8c1d18"/>
                            </svg>
                        </div>`,
                        iconSize: [34, 46],
                        iconAnchor: [17, 41],
                        popupAnchor: [0, -38],
                    }),
                    offset: [0, -38],
                };
            }
            if (titik.kelas === "singgah") {
                return {
                    ikon: L.divIcon({
                        className: "",
                        html: `<div class="gmaps-pin-wadah singgah">
                            <span class="gmaps-titik-dasar kecil"></span>
                            <svg class="gmaps-pin-svg" viewBox="0 0 32 42" width="28" height="37" aria-hidden="true">
                                <path d="M16 1.5C8.54 1.5 2.5 7.54 2.5 15c0 9.6 11.4 22.7 12.72 24.18a1.05 1.05 0 0 0 1.56 0C18.1 37.7 29.5 24.6 29.5 15 29.5 7.54 23.46 1.5 16 1.5z" fill="#7c3aed" stroke="#ffffff" stroke-width="2"/>
                                <circle cx="16" cy="14.5" r="7.4" fill="#ffffff"/>
                            </svg>
                            <span class="gmaps-angka-singgah">${JakaRoute.amankanHtml(titik.label)}</span>
                        </div>`,
                        iconSize: [30, 42],
                        iconAnchor: [15, 37],
                        popupAnchor: [0, -34],
                    }),
                    offset: [0, -34],
                };
            }
            return {
                ikon: L.divIcon({
                    className: "",
                    html: `<div class="penanda-titik ${titik.kelas || ""}">${JakaRoute.amankanHtml(titik.label)}</div>`,
                    iconSize: [30, 30],
                    iconAnchor: [15, 15],
                    popupAnchor: [0, -12],
                }),
                offset: [0, -12],
            };
        }

        function tandaiTitik(nama, daftarTitik) {
            hapusRute(nama);
            const grup = L.layerGroup();
            daftarTitik.forEach((titik) => {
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
        }

        function aturTampil(nama, tampil) {
            const lapisan = { jaringan: lapisanJaringan, tempat: lapisanTempat }[nama] || lapisanRute[nama];
            if (!lapisan) return;
            if (tampil && !peta.hasLayer(lapisan)) lapisan.addTo(peta);
            if (!tampil && peta.hasLayer(lapisan)) peta.removeLayer(lapisan);
            perbaruiRedup();
        }

        let batasTerakhir = null;
        function sorotKoordinat(daftarKoordinat) {
            if (!daftarKoordinat.length) return;
            batasTerakhir = daftarKoordinat;
            peta.invalidateSize();
            peta.fitBounds(L.latLngBounds(daftarKoordinat).pad(0.12), { maxZoom: 14, animate: false });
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

        function tambahLegenda() {
            const legenda = L.control({ position: "bottomleft" });
            legenda.onAdd = () => {
                const div = L.DomUtil.create("details", "legenda-peta");
                div.open = false;
                div.innerHTML = `
                    <summary>Keterangan</summary>
                    <div class="legenda-kemacetan">
                        <div class="legenda-judul">Perkiraan kemacetan (bus)</div>
                        <div><span class="garis-legenda macet lengang"></span>Lancar</div>
                        <div><span class="garis-legenda macet sedang"></span>Ramai</div>
                        <div><span class="garis-legenda macet padat"></span>Macet</div>
                    </div>
                    <div class="legenda-judul">Jenis transportasi</div>
                    ${["KRL", "MRT", "LRT", "TJ"].map((moda) => `<div><span class="titik-moda moda-${moda}"></span>${jaringan.nama_moda[moda]}</div>`).join("")}
                    <div class="legenda-judul">Kepadatan (cincin)</div>
                    <div><span class="cincin lengang"></span>Sepi &lt;50%</div>
                    <div><span class="cincin sedang"></span>Sedang 50–74%</div>
                    <div><span class="cincin padat"></span>Padat ≥75%</div>
                    <div class="legenda-judul">Rute</div>
                    <div><span class="garis-legenda ai"></span>Rute JakaRoute</div>
                    <div><span class="garis-legenda ojek"></span>Ojek online</div>
                    <div><span class="garis-legenda baseline"></span>Rute standar</div>`;
                L.DomEvent.disableClickPropagation(div);
                return div;
            };
            legenda.addTo(peta);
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
                    if (batasTerakhir) peta.fitBounds(L.latLngBounds(batasTerakhir).pad(0.12), { maxZoom: 14, animate: false });
                }, 120);
            }).observe(document.getElementById(idElemen));
        }

        if (opsi.tombolPopup) {
            peta.on("click", (kejadian) => {
                const { lat, lng } = kejadian.latlng;
                const kode = `osm:${lat.toFixed(6)},${lng.toFixed(6)}:Titik di peta (${lat.toFixed(4)}, ${lng.toFixed(4)})`;
                L.popup().setLatLng(kejadian.latlng).setContent(`<div class="popup-simpul"><strong>Titik di peta</strong><br><span class="kecil">${lat.toFixed(5)}, ${lng.toFixed(5)}</span>${aksiPopup(kode)}</div>`).openOn(peta);
            });
        }

        peta.on("zoomend", aturUkuranTempat);
        pasangDasar(JakaRoute.ambilTema());
        gambarJaringan();
        gambarTempat();
        gambarSimpul();
        tambahLegenda();
        tambahSumberPeta();
        sorotKoordinat(jaringan.simpul.map((simpul) => [simpul.lat, simpul.lng]));
        aturUkuranTempat();

        return { peta, gambarRute, hapusRute, tandaiTitik, perbaruiKepadatan, aturTampil, aturJenisPeta, sorotKoordinat, petaSimpul };
    }

    return { buat, warnaModa };
})();
