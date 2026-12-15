const PetaJakaRoute = (() => {
    const TILE = {
        terang: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        gelap: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    };
    const ATRIBUSI = "Peta dasar &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors";

    function warnaModa(moda) {
        return JakaRoute.warnaCss(`--moda-${moda}`);
    }

    function buat(idElemen, jaringan, opsi = {}) {
        const peta = L.map(idElemen, { zoomControl: true, preferCanvas: false, attributionControl: true, zoomSnap: 0.25 }).setView([-6.27, 106.84], 10);
        let lapisanTile = L.tileLayer(TILE[JakaRoute.ambilTema()], { attribution: ATRIBUSI, maxZoom: 16 }).addTo(peta);
        const lapisanJaringan = L.layerGroup().addTo(peta);
        const lapisanSimpul = L.layerGroup().addTo(peta);
        const lapisanRute = {};
        const penandaSimpul = {};
        const cincinKepadatan = {};
        const petaSimpul = Object.fromEntries(jaringan.simpul.map((simpul) => [simpul.id, simpul]));
        let kepadatanTerakhir = {};

        function gambarJaringan() {
            lapisanJaringan.clearLayers();
            jaringan.jalur.forEach((jalur) => {
                const jalan = jalur.line === "JALAN";
                L.polyline(jalur.koordinat, {
                    color: jalan ? JakaRoute.warnaCss("--tinta-kedua") : jalur.warna,
                    weight: jalan ? 1.5 : 3,
                    opacity: jalan ? 0.55 : 0.45,
                    dashArray: jalan ? "3 5" : null,
                    interactive: false,
                }).addTo(lapisanJaringan);
            });
        }

        function isiPopup(simpul) {
            const persen = kepadatanTerakhir[simpul.id];
            return `<div class="popup-simpul"><strong>${JakaRoute.amankanHtml(simpul.nama)}</strong><br>
                <span class="titik-moda moda-${simpul.moda}"></span> ${jaringan.nama_moda[simpul.moda]} · ${JakaRoute.amankanHtml(simpul.wilayah)}<br>
                ${persen !== undefined ? JakaRoute.lencanaKepadatan(persen) : ""}
                <br><span class="kecil">${simpul.ramah_disabilitas ? "♿ Akses relatif ramah (tangga minim)" : "⚠ Ada tangga / JPO saat transit"}</span>
                ${opsi.tombolPopup ? `<div class="aksi-popup"><button type="button" data-atur="asal" data-kode="${simpul.id}">Jadikan asal</button><button type="button" data-atur="tujuan" data-kode="${simpul.id}">Jadikan tujuan</button>${opsi.tombolSinggah ? `<button type="button" data-atur="singgah" data-kode="${simpul.id}">+ Singgah</button>` : ""}</div>` : ""}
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

        function perbaruiKepadatan(petaKepadatan) {
            kepadatanTerakhir = petaKepadatan || {};
            Object.entries(kepadatanTerakhir).forEach(([kode, persen]) => {
                if (cincinKepadatan[kode]) cincinKepadatan[kode].setStyle({ color: JakaRoute.warnaKepadatan(persen) });
            });
        }

        function hapusRute(nama) {
            if (lapisanRute[nama]) {
                peta.removeLayer(lapisanRute[nama]);
                delete lapisanRute[nama];
            }
        }

        function gambarRute(nama, segmen, gaya) {
            hapusRute(nama);
            const grup = L.layerGroup();
            if (gaya === "baseline") {
                segmen.forEach((item) => {
                    L.polyline(item.koordinat, { color: JakaRoute.warnaCss("--rute-baseline"), weight: 5, opacity: 0.85, dashArray: "10 9", lineCap: "round" }).addTo(grup);
                });
            } else {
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
            return grup;
        }

        function tandaiTitik(nama, daftarTitik) {
            hapusRute(nama);
            const grup = L.layerGroup();
            daftarTitik.forEach((titik) => {
                const simpul = petaSimpul[titik.kode] || (Number.isFinite(titik.lat) ? { lat: titik.lat, lng: titik.lng, nama: titik.judul } : null);
                if (!simpul) return;
                const ikon = L.divIcon({ className: "", html: `<div class="penanda-titik ${titik.kelas || ""}">${JakaRoute.amankanHtml(titik.label)}</div>`, iconSize: [30, 30], iconAnchor: [15, 15] });
                L.marker([simpul.lat, simpul.lng], { icon: ikon, zIndexOffset: 1000, keyboard: false })
                    .bindTooltip(`<strong>${JakaRoute.amankanHtml(titik.judul || simpul.nama)}</strong>`, { direction: "right", offset: [14, 0], permanent: !!titik.permanen, className: "tooltip-titik" })
                    .addTo(grup);
            });
            grup.addTo(peta);
            lapisanRute[nama] = grup;
        }

        function aturTampil(nama, tampil) {
            const lapisan = nama === "jaringan" ? lapisanJaringan : lapisanRute[nama];
            if (!lapisan) return;
            if (tampil && !peta.hasLayer(lapisan)) lapisan.addTo(peta);
            if (!tampil && peta.hasLayer(lapisan)) peta.removeLayer(lapisan);
        }

        let batasTerakhir = null;
        function sorotKoordinat(daftarKoordinat) {
            if (!daftarKoordinat.length) return;
            batasTerakhir = daftarKoordinat;
            peta.invalidateSize();
            peta.fitBounds(L.latLngBounds(daftarKoordinat).pad(0.12), { maxZoom: 14, animate: false });
        }

        function tambahLegenda() {
            const legenda = L.control({ position: "bottomleft" });
            legenda.onAdd = () => {
                const div = L.DomUtil.create("div", "legenda-peta");
                div.innerHTML = `
                    <div class="legenda-judul">Moda</div>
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
            peta.removeLayer(lapisanTile);
            lapisanTile = L.tileLayer(TILE[kejadian.detail.tema], { attribution: ATRIBUSI, maxZoom: 16 }).addTo(peta);
            lapisanTile.bringToBack();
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
                L.popup().setLatLng(kejadian.latlng).setContent(`<div class="popup-simpul"><strong>Titik di peta</strong><br><span class="kecil">${lat.toFixed(5)}, ${lng.toFixed(5)}</span>
                    <div class="aksi-popup"><button type="button" data-atur="asal" data-kode="${JakaRoute.amankanHtml(kode)}">Jadikan asal</button><button type="button" data-atur="tujuan" data-kode="${JakaRoute.amankanHtml(kode)}">Jadikan tujuan</button>${opsi.tombolSinggah ? `<button type="button" data-atur="singgah" data-kode="${JakaRoute.amankanHtml(kode)}">+ Singgah</button>` : ""}</div></div>`).openOn(peta);
            });
        }

        gambarJaringan();
        gambarSimpul();
        tambahLegenda();
        sorotKoordinat(jaringan.simpul.map((simpul) => [simpul.lat, simpul.lng]));

        return { peta, gambarRute, hapusRute, tandaiTitik, perbaruiKepadatan, aturTampil, sorotKoordinat, petaSimpul };
    }

    return { buat, warnaModa };
})();
