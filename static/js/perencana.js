(async () => {
    const J = JakaRoute;
    const elemen = {
        form: document.getElementById("form-rute"),
        pilihTanggal: document.getElementById("pilih-tanggal"),
        pilihanWaktu: document.getElementById("pilihan-waktu"),
        grupAturJam: document.getElementById("grup-atur-jam"),
        infoSekarang: document.getElementById("info-sekarang"),
        pilihPrioritas: document.getElementById("pilih-prioritas"),
        saklarRamah: document.getElementById("saklar-ramah"),
        saklarAturUrutan: document.getElementById("saklar-atur-urutan"),
        grupAturUrutan: document.getElementById("grup-atur-urutan"),
        tombolTukar: document.getElementById("tombol-tukar"),
        tombolTambahSinggah: document.getElementById("tombol-tambah-singgah"),
        tombolLokasiSaya: document.getElementById("tombol-lokasi-saya"),
        tombolReset: document.getElementById("tombol-reset"),
        statusMemuat: document.getElementById("status-memuat"),
        catatanCari: document.getElementById("catatan-cari"),
        tombolCari: document.getElementById("tombol-cari"),
        daftarSinggah: document.getElementById("daftar-singgah"),
        pilihanTahap: document.getElementById("pilihan-tahap"),
        pilihanRute: document.getElementById("pilihan-rute"),
        panel: document.getElementById("panel-perencana"),
        areaPeta: document.getElementById("peta"),
        bagianIsian: document.getElementById("bagian-isian"),
        ringkasIsian: document.getElementById("ringkas-isian"),
        ringkasan: document.getElementById("ringkasan-hasil"),
        kabarHasil: document.getElementById("kabar-hasil"),
        tabDetail: document.getElementById("tab-detail"),
        pilihLangkah: document.getElementById("pilih-langkah"),
        linimasa: document.getElementById("linimasa"),
        detailAlasan: document.getElementById("detail-alasan"),
        panelDetail: document.getElementById("panel-detail"),
        kepalaDetail: document.getElementById("kepala-detail"),
        kartuAngka: document.getElementById("kartu-angka"),
        saringModa: document.getElementById("saring-moda"),
        tombolLapisan: document.getElementById("tombol-lapisan"),
        panelLapisan: document.getElementById("panel-lapisan"),
        pesanError: document.getElementById("pesan-error"),
        hasil: document.getElementById("hasil"),
    };

    const LAYAR_LEBAR = window.matchMedia("(min-width: 1100px), (min-width: 640px) and (orientation: landscape)");
    const LAYAR_TIGA = window.matchMedia("(min-width: 1200px)");
    const LAYAR_SARING = window.matchMedia("(min-width: 1100px)");
    let jaringan;
    let daftarTitikMaster;
    try {
        [jaringan, daftarTitikMaster] = await Promise.all([J.ambilJaringan(), J.ambilDaftarTitik()]);
    } catch (galat) {
        tampilkanError(`Gagal memuat data jaringan: ${galat.message}`);
        return;
    }

    let hasilTerakhir = null;
    let tahapAktif = 0;
    let langkahAktif = "ai";
    let alternatifAktif = null;
    let pratinjau = null;
    let jedaPratinjau = null;
    let detailAktif = "langkah";
    let nomorPermintaan = 0;
    let jamAktif = J.formatJam(waktuJakarta().jam);
    let jamDipilihSendiri = false;
    let modeWaktu = "sekarang";
    let nomorGaris = 0;
    let petaDigeser = false;
    const garisJalan = new Map();
    const JEDA_COBA_GARIS = [0, 1500, 3000, 6000, 12000, 20000];
    const pemilihSinggah = [];

    function tepiPeta() {
        if (!LAYAR_LEBAR.matches) return { kiri: 28, atas: 72, kanan: 60, bawah: 48 };
        const detail = elemen.panelDetail.getBoundingClientRect();
        const kanan = LAYAR_TIGA.matches && detail.width ? elemen.areaPeta.getBoundingClientRect().right - detail.left + 36 : 72;
        return { kiri: 44, atas: LAYAR_SARING.matches ? 146 : 92, kanan, bawah: 44 };
    }

    function aturPosisiDetail() {
        const terpisah = LAYAR_TIGA.matches;
        elemen.panelDetail.classList.toggle("di-hasil", !terpisah);
        (terpisah ? elemen.panel.parentElement : elemen.hasil).append(elemen.panelDetail);
    }

    function tampilkanDetail(tampil) {
        elemen.panelDetail.hidden = !tampil;
        document.body.classList.toggle("ada-detail", tampil);
    }

    aturPosisiDetail();
    tampilkanDetail(false);
    LAYAR_TIGA.addEventListener("change", aturPosisiDetail);

    function aturPosisiSaring() {
        document.querySelector(LAYAR_SARING.matches ? ".kontrol-peta" : "#tempat-saring").append(elemen.saringModa);
    }
    aturPosisiSaring();
    LAYAR_SARING.addEventListener("change", aturPosisiSaring);

    const peta = PetaJakaRoute.buat("peta", jaringan, { tepi: tepiPeta, legenda: document.getElementById("legenda-peta"), tombolPopup: true, tombolSinggah: true, tempat: daftarTitikMaster.filter((titik) => titik.jenis === "tempat"), saatTemaBerubah: () => hasilTerakhir && renderPeta(hasilTerakhir, false) });
    const pilihAsal = J.buatPilihSimpul(document.querySelector('[data-target="asal"]'), daftarTitikMaster, () => jadwalkanCari(0));
    const pilihTujuan = J.buatPilihSimpul(document.querySelector('[data-target="tujuan"]'), daftarTitikMaster, () => jadwalkanCari(0));

    elemen.pilihPrioritas.innerHTML = Object.entries(jaringan.preset_prioritas).map(([kode, item]) => `<option value="${kode}">${J.amankanHtml(item.pilihan || item.label)}</option>`).join("");

    function aturChip(wadah, atribut, nilai) {
        wadah.querySelectorAll(".chip").forEach((chip) => {
            const aktif = chip.dataset[atribut] === String(nilai);
            chip.classList.toggle("aktif", aktif);
            chip.setAttribute("aria-checked", String(aktif));
        });
    }

    function pilihJenisPeta(jenis) {
        const terpasang = peta.aturJenisPeta(jenis);
        document.querySelectorAll("#pilih-peta button").forEach((tombol) => tombol.setAttribute("aria-pressed", String(tombol.dataset.peta === terpasang)));
        if (terpasang === "kemacetan") {
            tampilkanLapisan("jaringan");
        }
        localStorage.setItem("jakaroute-peta", terpasang);
    }

    function aturSaringModa(daftarMati) {
        const mati = new Set(daftarMati);
        elemen.saringModa.querySelectorAll("[data-moda]").forEach((tombol) => tombol.setAttribute("aria-pressed", String(!mati.has(tombol.dataset.moda))));
        peta.aturModa(mati);
        localStorage.setItem("jakaroute-moda-mati", [...mati].join(","));
    }

    function aturPrioritas(kode) {
        const valid = jaringan.preset_prioritas[kode] ? kode : kode === "terlengang" ? "paling_sepi" : "seimbang";
        elemen.pilihPrioritas.value = valid;
        document.getElementById("keterangan-prioritas").textContent = jaringan.preset_prioritas[valid].keterangan;
    }

    const kalender = KalenderJakaRoute.buat(document.getElementById("kalender"), () => {
        perbaruiJam();
        jadwalkanCari(0);
    });
    const pemilihJam = PemilihJamJakaRoute.buat(document.getElementById("pemilih-jam"), {
        keterangan: (jam) => {
            const periode = J.labelPeriode(jam).split(" · ")[0];
            return opsiAktif().dataset.kategori === "hari_kerja" && periode.startsWith("Jam sibuk") ? `${periode}, kendaraan lebih ramai` : "";
        },
        sekarang: () => J.formatJam(waktuJakarta().jam),
        saatDipilih: (jam) => {
            jamAktif = jam;
            jamDipilihSendiri = true;
            perbaruiJam();
            jadwalkanCari(0);
        },
    });
    const opsiTanggal = () => [...elemen.pilihTanggal.options];
    const cuaca = CuacaJakaRoute.buat({
        peta: peta.peta,
        simpul: jaringan.simpul,
        asal: () => {
            const kode = pilihAsal.ambil();
            return kode ? daftarTitikMaster.find((titik) => titik.id === kode) || J.titikDariKodeOsm(kode) : null;
        },
        waktu: () => ({ sekarang: modeWaktu === "sekarang", ...jamDanTanggal() }),
        hariIni: () => waktuJakarta().tanggal,
        teksTanggal: () => opsiAktif().dataset.teks,
        saatWilayahDipilih: (koordinat) => {
            petaDigeser = true;
            peta.sorotKoordinat(koordinat, 12);
        },
    });
    const opsiAktif = () => elemen.pilihTanggal.selectedOptions[0];

    function aturTanggal(tanggal, hari) {
        const daftar = opsiTanggal();
        const tersedia = daftar.find((opsi) => opsi.value === tanggal);
        const waktu = /^\d{4}-\d{2}-\d{2}$/.test(tanggal || "") ? new Date(`${tanggal}T00:00:00Z`) : null;
        const dicari = waktu && !Number.isNaN(waktu.getTime()) ? Object.keys(J.NAMA_HARI)[(waktu.getUTCDay() + 6) % 7] : hari;
        const sejenis = J.NAMA_HARI[dicari]
            ? daftar.find((opsi) => opsi.dataset.hari === dicari && opsi.dataset.kategori === J.kategoriHari(dicari)) || daftar.find((opsi) => opsi.dataset.hari === dicari)
            : daftar.find((opsi) => opsi.dataset.kategori === dicari);
        elemen.pilihTanggal.value = (tersedia || sejenis || daftar[0]).value;
        kalender.segarkan();
    }

    function waktuJakarta() {
        const bagian = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Jakarta", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date()).map((item) => [item.type, item.value]));
        return { jam: Number(bagian.hour) + Number(bagian.minute) / 60, tanggal: `${bagian.year}-${bagian.month}-${bagian.day}` };
    }

    function aturModeWaktu(mode) {
        modeWaktu = mode;
        if (mode === "atur" && !jamDipilihSendiri) jamAktif = J.formatJam(waktuJakarta().jam);
        aturChip(elemen.pilihanWaktu, "waktu", mode);
        elemen.grupAturJam.hidden = mode !== "atur";
        perbaruiInfoSekarang();
        perbaruiJam();
    }

    function perbaruiInfoSekarang() {
        const opsi = opsiTanggal().find((item) => item.value === waktuJakarta().tanggal) || opsiTanggal()[0];
        const libur = modeWaktu === "sekarang" && opsi ? opsi.dataset.libur || "" : "";
        elemen.infoSekarang.textContent = libur ? `Hari libur: ${libur}` : "";
        elemen.infoSekarang.hidden = !libur;
    }

    function tampilkanError(pesan) {
        elemen.pesanError.textContent = pesan;
        elemen.pesanError.hidden = !pesan;
    }

    function jamDanTanggal() {
        if (modeWaktu === "sekarang") {
            const sekarang = waktuJakarta();
            return { jam: J.formatJam(sekarang.jam), tanggal: sekarang.tanggal };
        }
        return { jam: jamAktif, tanggal: elemen.pilihTanggal.value };
    }

    async function perbaruiJam(muatKepadatan = true) {
        pemilihJam.atur(jamAktif);
        cuaca.perbarui();
        if (muatKepadatan) {
            const waktu = jamDanTanggal();
            try {
                const data = await J.ambilJson(`/api/kepadatan?jam=${waktu.jam}&tanggal=${waktu.tanggal}`);
                peta.perbaruiKepadatan(data.simpul, data.kemacetan);
            } catch (galat) {
                tampilkanError(galat.message);
            }
        }
    }

    function tambahSinggah(kode = null, cari = true) {
        if (pemilihSinggah.length >= jaringan.batas_titik_singgah) {
            tampilkanError(`Maksimal ${jaringan.batas_titik_singgah} tujuan tambahan.`);
            return;
        }
        const nomor = pemilihSinggah.length + 1;
        const li = document.createElement("li");
        li.className = "baris-rute-gmaps baris-singgah";
        li.innerHTML = `
            <span class="ikon-jalur-gmaps" aria-hidden="true"><span class="nomor-singgah">${nomor}</span></span>
            <div class="pilih-simpul">
                <input class="isian isian-gmaps" type="text" placeholder="Contoh: Universitas Indonesia" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-label="Tujuan ${nomor}">
                <ul class="daftar-pilihan" role="listbox" hidden></ul>
            </div>
            <div class="aksi-singgah">
                <button type="button" class="tombol-ikon-polos" data-geser="-1" aria-label="Naikkan urutan" title="Naikkan">↑</button>
                <button type="button" class="tombol-ikon-polos" data-geser="1" aria-label="Turunkan urutan" title="Turunkan">↓</button>
                <button type="button" class="tombol-ikon-polos hapus" data-hapus aria-label="Hapus tujuan" title="Hapus">✕</button>
            </div>`;
        elemen.daftarSinggah.appendChild(li);
        const pemilih = J.buatPilihSimpul(li.querySelector(".pilih-simpul"), daftarTitikMaster, () => jadwalkanCari(0));
        pemilih.elemen = li;
        pemilihSinggah.push(pemilih);
        if (kode) pemilih.atur(kode);
        else if (cari) pemilih.input.focus();
        perbaruiNomorSinggah();
    }

    function hapusSemuaSinggah() {
        pemilihSinggah.splice(0).forEach((pemilih) => pemilih.elemen.remove());
        perbaruiNomorSinggah();
    }

    function perbaruiNomorSinggah() {
        pemilihSinggah.forEach((pemilih, indeks) => {
            pemilih.elemen.querySelector(".nomor-singgah").textContent = indeks + 1;
            pemilih.input.setAttribute("aria-label", `Tujuan ${indeks + 1}`);
        });
        elemen.tombolTambahSinggah.disabled = pemilihSinggah.length >= jaringan.batas_titik_singgah;
        elemen.grupAturUrutan.hidden = pemilihSinggah.length < 2;
    }

    elemen.daftarSinggah.addEventListener("click", (kejadian) => {
        const tombol = kejadian.target.closest("button");
        if (!tombol) return;
        const indeks = pemilihSinggah.findIndex((pemilih) => pemilih.elemen.contains(tombol));
        if (indeks < 0) return;
        if (tombol.hasAttribute("data-hapus")) {
            pemilihSinggah[indeks].elemen.remove();
            pemilihSinggah.splice(indeks, 1);
        } else {
            const target = indeks + Number(tombol.dataset.geser);
            if (target < 0 || target >= pemilihSinggah.length) return;
            const [pindah] = pemilihSinggah.splice(indeks, 1);
            pemilihSinggah.splice(target, 0, pindah);
            pemilihSinggah.forEach((pemilih) => elemen.daftarSinggah.appendChild(pemilih.elemen));
        }
        perbaruiNomorSinggah();
        jadwalkanCari(0);
    });

    let dariTautan = false;

    function daftarTitik() {
        return [pilihAsal.ambil(), ...pemilihSinggah.map((pemilih) => pemilih.ambil()).filter(Boolean), pilihTujuan.ambil()];
    }

    function aturIsian(terbuka) {
        elemen.bagianIsian.hidden = !terbuka;
        elemen.ringkasIsian.setAttribute("aria-expanded", String(terbuka));
        document.getElementById("teks-ubah").textContent = terbuka ? "Tutup" : "Ubah";
    }

    function aturMemuat(memuat) {
        elemen.hasil.classList.toggle("memuat", memuat);
        elemen.panelDetail.classList.toggle("memuat", memuat && !elemen.panelDetail.classList.contains("di-hasil"));
    }

    function kosongkanHasil() {
        elemen.hasil.hidden = true;
        tampilkanDetail(false);
        elemen.ringkasIsian.hidden = true;
        aturIsian(true);
        hasilTerakhir = null;
        ["ai", "baseline", "penanda"].forEach((nama) => peta.hapusRute(nama));
    }

    function perbaruiTombolReset() {
        if (!elemen.tombolReset) return;
        const adaIsi = Boolean(pilihAsal.ambil() || pilihTujuan.ambil() || pemilihSinggah.length);
        elemen.tombolReset.hidden = !adaIsi;
    }

    function tandaiPerluCari(perlu) {
        if (elemen.catatanCari) elemen.catatanCari.hidden = !perlu;
        if (elemen.tombolCari) elemen.tombolCari.classList.toggle("perlu-diperbarui", perlu);
    }

    function jadwalkanCari() {
        perbaruiTombolReset();
        cuaca.perbarui();
        if (!pilihAsal.ambil() || !pilihTujuan.ambil()) {
            tandaiPerluCari(false);
            if (hasilTerakhir) kosongkanHasil();
            return;
        }
        tandaiPerluCari(Boolean(hasilTerakhir));
    }

    function simpanKeUrl(titik) {
        const waktu = jamDanTanggal();
        const parameter = new URLSearchParams({ asal: titik[0], tujuan: titik[titik.length - 1], prioritas: elemen.pilihPrioritas.value, ramah: elemen.saklarRamah.checked ? "1" : "0" });
        if (modeWaktu === "atur") {
            parameter.set("jam", waktu.jam);
            parameter.set("tanggal", waktu.tanggal);
        }
        if (titik.length > 2) parameter.set("singgah", titik.slice(1, -1).join("|"));
        if (titik.length > 3 && elemen.saklarAturUrutan.checked) parameter.set("atur", "1");
        history.replaceState(null, "", `?${parameter}`);
    }

    async function cariRute() {
        const titik = daftarTitik();
        if (!titik[0] || !titik[titik.length - 1]) {
            tampilkanError("Isi dulu tempat asal dan tujuan.");
            return;
        }
        tandaiPerluCari(false);
        if (titik.some((kode, indeks) => indeks > 0 && kode === titik[indeks - 1])) {
            tampilkanError("Dua titik berurutan tidak boleh sama.");
            return;
        }
        tampilkanError("");
        const nomor = ++nomorPermintaan;
        const waktu = jamDanTanggal();
        aturMemuat(true);
        if (elemen.statusMemuat) elemen.statusMemuat.hidden = false;
        try {
            const hasil = await J.kirimJson("/api/rute", {
                asal: titik[0],
                tujuan: titik[titik.length - 1],
                singgah: titik.slice(1, -1),
                jam: waktu.jam,
                tanggal: waktu.tanggal,
                berangkat_sekarang: modeWaktu === "sekarang",
                prioritas: elemen.pilihPrioritas.value,
                ramah_disabilitas: elemen.saklarRamah.checked,
                atur_urutan: titik.length > 3 && elemen.saklarAturUrutan.checked,
            });
            if (nomor !== nomorPermintaan) return;
            hasilTerakhir = { ...hasil, teks_tanggal: (opsiTanggal().find((opsi) => opsi.value === waktu.tanggal) || opsiAktif()).dataset.teks };
            const baruTampil = elemen.hasil.hidden;
            tahapAktif = 0;
            alternatifAktif = null;
            pratinjau = null;
            render(hasilTerakhir);
            simpanKeUrl(titik);
            if (dariTautan) dariTautan = false;
            else RiwayatJakaRoute.simpan(hasil, waktu.tanggal, window.location.search);
            if (baruTampil) {
                const fokusDiIsian = elemen.bagianIsian.contains(document.activeElement);
                aturIsian(false);
                if (fokusDiIsian) elemen.ringkasIsian.focus({ preventScroll: true });
                keAtas();
            }
        } catch (galat) {
            if (nomor === nomorPermintaan) tampilkanError(galat.message);
        } finally {
            if (nomor === nomorPermintaan) {
                aturMemuat(false);
                if (elemen.statusMemuat) elemen.statusMemuat.hidden = true;
            }
        }
    }

    function daftarDetailTahap(hasil) {
        return hasil.detail_tahap || [hasil];
    }

    function keAtas() {
        elemen.panel.scrollTop = 0;
        elemen.panelDetail.scrollTop = 0;
        if (!LAYAR_LEBAR.matches) window.scrollTo({ top: 0 });
    }

    function render(hasil) {
        elemen.hasil.hidden = false;
        tampilkanDetail(true);
        petaDigeser = false;
        renderRingkasIsian(hasil);
        renderPeta(hasil, true);
        lengkapiGaris(hasil);
        renderLencana(hasil);
        renderPilihanRute(hasil);
        renderRingkasan(hasil);
        renderPilihanTahap(hasil);
        renderTahap();
        elemen.kabarHasil.textContent = `Rute ditemukan, ${J.formatDurasi(hasil.total.waktu_menit)}, tiba sekitar pukul ${hasil.total.waktu_tiba}.`;
    }

    function renderRingkasIsian(hasil) {
        const p = hasil.permintaan;
        const jumlahSinggah = hasil.titik.length - 2;
        const waktu = modeWaktu === "sekarang" ? `Sekarang, ${p.jam_teks}` : `${hasil.teks_tanggal}, ${p.jam_teks}`;
        document.getElementById("ringkas-rute").textContent = `${p.nama_asal} → ${jumlahSinggah ? `${jumlahSinggah} tujuan → ` : ""}${p.nama_tujuan}`;
        document.getElementById("ringkas-waktu").textContent = [waktu, p.label_prioritas, p.ramah_disabilitas && "Ramah disabilitas"].filter(Boolean).join(" · ");
        elemen.ringkasIsian.hidden = false;
    }

    function penandaTitik(hasil) {
        const titik = hasil.titik;
        return titik.map((item, indeks) => {
            const awal = indeks === 0;
            const akhir = indeks === titik.length - 1;
            const sama = akhir && item.kode === titik[0].kode;
            const kelas = awal || sama ? "asal" : akhir ? "tujuan" : "singgah";
            const label = awal || akhir ? "" : String(indeks);
            return { kode: item.kode, lat: item.lat, lng: item.lng, label, kelas, judul: `${awal ? "Asal" : akhir ? (titik.length > 2 ? "Tujuan akhir" : "Tujuan") : `Tujuan ${indeks}`}: ${item.nama}`, permanen: false };
        }).filter((item, indeks, semua) => indeks === semua.findIndex((lain) => lain.kode === item.kode && lain.kelas === item.kelas && lain.label === item.label));
    }

    function renderPeta(hasil, sorot) {
        const detail = daftarDetailTahap(hasil);
        const alternatif = hasil.alternatif[pratinjau !== null ? pratinjau : alternatifAktif];
        peta.gambarRute("baseline", detail.flatMap((tahap) => tahap.baseline.segmen_peta), "baseline");
        const segmenAi = alternatif ? alternatif.segmen_peta : detail.flatMap((tahap) => tahap.ai.segmen_peta);
        peta.gambarRute("ai", segmenAi, "ai");
        const langkah = alternatif ? alternatif.langkah : detail.flatMap((tahap) => tahap.ai.langkah);
        const naik = langkah.filter((item) => item.jadwal).map((item) => ({ kode: item.kode_naik, kelas: "transit", label: `${namaSingkat(item)} · naik ${item.berangkat_besok ? "besok " : ""}${jamKendaraan(item, item.jam_berangkat)}`, judul: `Naik ${item.nama_line} di ${item.naik_di}` }));
        peta.tandaiTitik("penanda", [...naik, ...penandaTitik(hasil)]);
        peta.aturTampil("baseline", document.getElementById("tampil-baseline").checked);
        peta.aturTampil("ai", document.getElementById("tampil-ai").checked);
        if (sorot) {
            const koordinat = segmenAi.flatMap((item) => item.koordinat);
            if (document.getElementById("tampil-baseline").checked) detail.forEach((tahap) => koordinat.push(...tahap.baseline.koordinat));
            peta.sorotKoordinat(koordinat);
        }
    }

    function lewatTengahMalam(jamMulai, menit) {
        return Math.floor((jamMulai * 60 + menit) / 1440) > Math.floor((jamMulai * 60) / 1440);
    }

    function teksTiba(jamMulai, menit, tiba) {
        return `${lewatTengahMalam(jamMulai, menit) ? "besok " : ""}±${tiba}`;
    }

    function teksPindah(jumlah) {
        return jumlah ? `${jumlah}× pindah` : "tanpa pindah";
    }

    function adaKendaraanUmum(langkah) {
        return langkah.some((item) => item.line !== "OJEK" && item.line !== "JALAN");
    }

    function kunciGaris(segmen) {
        const ujung = (titik) => titik.map((nilai) => nilai.toFixed(6)).join(",");
        return [segmen.moda, ujung(segmen.koordinat[0]), ujung(segmen.koordinat[segmen.koordinat.length - 1])];
    }

    function pasangGaris(segmen, koordinat) {
        segmen.koordinat = koordinat;
        segmen.cari_garis = false;
    }

    async function lengkapiGaris(hasil) {
        const nomor = ++nomorGaris;
        const masihBerlaku = () => nomor === nomorGaris && hasil === hasilTerakhir;
        const detail = daftarDetailTahap(hasil);
        const aktif = alternatifAktif !== null ? hasil.alternatif[alternatifAktif].segmen_peta : detail.flatMap((tahap) => tahap.ai.segmen_peta);
        const semua = [...aktif, ...detail.flatMap((tahap) => tahap.baseline.segmen_peta)];
        for (const jeda of JEDA_COBA_GARIS) {
            const menunggu = new Map();
            semua.filter((segmen) => segmen.cari_garis).forEach((segmen) => {
                const bagian = kunciGaris(segmen);
                const kunci = bagian.join("|");
                if (!menunggu.has(kunci)) menunggu.set(kunci, { bagian, daftar: [] });
                menunggu.get(kunci).daftar.push(segmen);
            });
            if (!menunggu.size) return;
            if (jeda) await new Promise((selesai) => setTimeout(selesai, jeda));
            if (!masihBerlaku()) return;
            for (const [kunci, { bagian, daftar }] of menunggu) {
                if (!garisJalan.has(kunci)) {
                    try {
                        const jawaban = await J.ambilJson(`/api/garis-jalan?${new URLSearchParams({ moda: bagian[0], asal: bagian[1], tujuan: bagian[2] })}`);
                        if (jawaban.koordinat) garisJalan.set(kunci, jawaban.koordinat);
                    } catch (galat) {
                        continue;
                    } finally {
                        if (!masihBerlaku()) return;
                    }
                }
                const koordinat = garisJalan.get(kunci);
                if (!koordinat) continue;
                daftar.forEach((segmen) => pasangGaris(segmen, koordinat));
                const keluar = daftar.some((segmen) => aktif.includes(segmen)) && !peta.terlihat(koordinat);
                renderPeta(hasil, keluar && !petaDigeser);
            }
        }
    }

    function renderLencana(hasil) {
        const live = hasil.lalu_lintas_live || {};
        const wadah = document.getElementById("lencana-ml");
        const chipLive = live.aktif
            ? `<span class="chip-ml live"><span class="label-ml">Live</span> Lalu lintas jalan dari ${J.amankanHtml(live.sumber)} · diperbarui ${J.amankanHtml(live.diperbarui)} WIB</span>`
            : "";
        wadah.innerHTML = chipLive;
        wadah.hidden = !chipLive;
    }

    function warnaLin(langkah) {
        return langkah.moda === "MRT" ? "var(--moda-MRT)" : langkah.warna;
    }

    function namaSingkat(langkah) {
        if (langkah.line === "OJEK") return "Ojek";
        if (langkah.line === "JALAN") return "Jalan kaki";
        if (langkah.line === "LRT_JAKARTA") return "LRT Jakarta";
        if (langkah.moda === "MRT") return "MRT";
        if (langkah.moda === "TJ") return langkah.nama_line.replace("TransJakarta Koridor", "TJ").replace("Transjabodetabek ", "").replace(/\s*\(.*\)/, "");
        return langkah.nama_line.replace("Jabodebek ", "").replace("Lin ", "");
    }

    function chipLangkah(langkah) {
        return langkah.filter((item) => item.line !== "JALAN" || item.akses).map((item) => `<span class="chip-line" style="--warna-line:${warnaLin(item)}">${J.amankanHtml(namaSingkat(item))}</span>`).join('<span class="panah-line" aria-hidden="true">›</span>');
    }

    function batangPerjalanan(langkah) {
        const bagian = langkah.flatMap((item) => {
            const menunggu = item.tunggu_menit + item.transfer_menit;
            return [
                menunggu > 0 && { kelas: "netral", lama: menunggu, teks: `menunggu ${J.formatDurasi(menunggu)}` },
                item.durasi_menit > 0 && { kelas: item.line === "JALAN" ? "jalan" : "", lama: item.durasi_menit, teks: `${namaSingkat(item)} ${J.formatDurasi(item.durasi_menit)}` },
            ].filter(Boolean);
        });
        return `<span class="batang-rute" role="img" aria-label="${J.amankanHtml(bagian.map((item) => item.teks).join(", "))}">${bagian.map((item) => `<span class="${item.kelas}" style="--lama:${item.lama}" title="${J.amankanHtml(item.teks)}"></span>`).join("")}</span>`;
    }

    function kendaraanSaja(langkah) {
        return langkah.filter((item) => item.line !== "OJEK" && item.line !== "JALAN");
    }

    function pembedaRute(item, daftar) {
        const kunci = (rute) => rute.langkah.filter((bagian) => bagian.line !== "JALAN" || bagian.akses).map((bagian) => bagian.line).join(">");
        if (daftar.filter((lain) => kunci(lain) === kunci(item)).length < 2) return "";
        const titik = kendaraanSaja(item.langkah).map((bagian) => bagian.naik_di);
        return titik.length ? `<span class="meta-rute">Naik di ${J.amankanHtml([...new Set(titik)].join(" › "))}</span>` : "";
    }

    function catatanPuncak(kepadatan) {
        return kepadatan.level_puncak === "Padat" && kepadatan.level !== "Padat" ? ` · ada bagian padat (${kepadatan.puncak_persen}%)` : "";
    }

    function renderPilihanRute(hasil) {
        const daftar = hasil.alternatif;
        elemen.pilihanRute.hidden = !daftar.length;
        const indeksUtama = daftar.findIndex((item) => item.aktif);
        elemen.pilihanRute.innerHTML = !daftar.length ? "" : `<h2 class="judul-bagian">Pilihan rute</h2><div class="daftar-pilihan-rute">${[indeksUtama, ...daftar.keys()].filter((indeks, urutan, semua) => semua.indexOf(indeks) === urutan).map((indeks) => {
            const item = daftar[indeks];
            const terpilih = indeks === (alternatifAktif === null ? indeksUtama : alternatifAktif);
            const label = [indeks === indeksUtama && '<span class="lencana-label utama">Rekomendasi</span>', item.label.length && `<span>${J.amankanHtml(item.label.join(", "))}</span>`].filter(Boolean);
            return `<button type="button" class="kartu-rute ${terpilih ? "aktif" : ""}" data-alternatif="${indeks}" aria-pressed="${terpilih}">
                <span class="atas-kartu"><span class="label-rute">${label.join("") || "<span>Alternatif</span>"}</span>${adaKendaraanUmum(item.langkah) ? J.lencanaLevel(item.kepadatan.level) : ""}</span>
                <span class="baris-durasi"><span class="durasi-rute">${J.formatDurasi(item.waktu_menit)}</span><span class="jam-rute">${hasil.permintaan.jam_teks} → ${teksTiba(hasil.permintaan.jam, item.waktu_menit, item.waktu_tiba)}</span></span>
                ${batangPerjalanan(item.langkah)}
                <span class="ringkas-line">${chipLangkah(item.langkah)}</span>
                ${pembedaRute(item, daftar)}
                <span class="meta-rute">${J.formatRupiah(item.tarif)} · ${teksPindah(item.transit)} · ${J.formatAngka(item.jarak_km)} km${adaKendaraanUmum(item.langkah) ? catatanPuncak(item.kepadatan) : ""}</span>
            </button>`;
        }).join("")}</div>`;
    }

    const STATUS_KEPUTUSAN = {
        pindah: "Ambil rute JakaRoute",
        setara: "Dua rute hampir setara",
        sama: "Rute standar sudah terbaik",
    };

    function renderRingkasan(hasil) {
        const total = hasil.total;
        const detail = daftarDetailTahap(hasil);
        const opt = hasil.optimasi_urutan;
        elemen.ringkasan.hidden = detail.length === 1;
        if (detail.length === 1) return;
        const penjelasan = opt
            ? `<p>${opt.hemat_menit >= 1 ? `Urutan baru hemat <strong>${opt.hemat_teks}</strong>, dari ${opt.waktu_awal_teks} menjadi ${opt.waktu_terbaik_teks}.` : "Urutan yang kamu masukkan sudah yang terbaik."}</p>
                <p class="catatan-kecil">Urutan dicari dengan Simulated Annealing (${J.formatAngka(opt.jumlah_iterasi_sa, 0)} percobaan)${opt.sama_dengan_brute_force ? ` dan hasilnya sama dengan pemeriksaan semua ${J.formatAngka(opt.jumlah_urutan_dicek_brute_force, 0)} kemungkinan urutan` : ""}.</p>`
            : `<p class="catatan-kecil">Jam berangkat tiap tahap mengikuti perkiraan tiba di tahap sebelumnya.</p>`;
        elemen.ringkasan.innerHTML = `
            <h2 class="judul-bagian">${opt ? "Urutan diatur otomatis" : `Perjalanan ${detail.length} tahap`}</h2>
            <dl class="angka-ringkasan">
                <div class="utama"><dt>Total perjalanan</dt><dd>${J.formatDurasi(total.waktu_menit)}</dd></div>
                <div><dt>Tiba</dt><dd>${teksTiba(hasil.permintaan.jam, total.waktu_menit, total.waktu_tiba)}</dd></div>
                <div><dt>Ongkos</dt><dd>${J.formatRupiah(total.tarif)}</dd></div>
                <div><dt>Pindah kendaraan</dt><dd>${total.transit}×</dd></div>
            </dl>
            ${penjelasan}`;
    }

    function jamKendaraan(langkah, jam) {
        return langkah.jadwal === "resmi" ? jam : `±${jam}`;
    }

    function renderPilihanTahap(hasil) {
        const banyak = daftarDetailTahap(hasil).length > 1;
        elemen.pilihanTahap.hidden = !banyak;
        elemen.pilihanTahap.innerHTML = !banyak ? "" : `<h2 class="judul-bagian">Tahap perjalanan</h2>${hasil.tahapan.map((tahap, indeks) => `<button type="button" class="kartu-tahap" data-tahap="${indeks}">
            <span class="nomor-tahap">${tahap.nomor}</span>
            <strong>${J.amankanHtml(tahap.asal)} → ${J.amankanHtml(tahap.tujuan)}</strong>
            <span>${indeks ? "±" : ""}${tahap.berangkat} → ±${tahap.tiba} · ${J.formatDurasi(tahap.waktu_menit)} · ${J.formatRupiah(tahap.tarif)}</span>
            <span class="catatan-kecil">${J.amankanHtml(tahap.moda)}</span>
        </button>`).join("")}`;
    }

    function renderTahap() {
        if (!hasilTerakhir) return;
        const tahap = daftarDetailTahap(hasilTerakhir)[tahapAktif];
        elemen.pilihanTahap.querySelectorAll("[data-tahap]").forEach((kartu) => {
            const aktif = Number(kartu.dataset.tahap) === tahapAktif;
            kartu.classList.toggle("aktif", aktif);
            kartu.setAttribute("aria-pressed", String(aktif));
        });
        elemen.pilihLangkah.hidden = alternatifAktif !== null;
        const alternatif = alternatifAktif === null ? null : hasilTerakhir.alternatif[alternatifAktif];
        renderKepalaDetail(tahap, alternatif);
        renderAngka(tahap, alternatif);
        renderBanding(tahap);
        renderLinimasa(tahap);
        renderAlasan(tahap);
        aturDetail(detailAktif);
    }

    function alasanLebihLama(b, a) {
        if (a.kepadatan_rata_persen < b.kepadatan_rata_persen - 0.5) return "lebih sepi";
        if (a.jumlah_transit < b.jumlah_transit) return "lebih sedikit pindah kendaraan";
        if (a.tarif.total < b.tarif.total) return "lebih murah";
        return "sesuai prioritas yang kamu pilih";
    }

    function standarTertunda(b) {
        return J.tungguSampaiPagi(b.tunggu_lama) ? b.tunggu_lama : null;
    }

    function teksStandarTertunda(tunda, a) {
        if (J.tungguSampaiPagi(a.tunggu_lama)) return `Kendaraan umum di rute ini baru beroperasi lagi ${J.teksKapan(a.tunggu_lama)}.`;
        return `Rute standar baru bisa berangkat ${J.teksKapan(tunda)}. JakaRoute memilih rute yang tidak perlu menunggu selama itu.`;
    }

    function renderKepalaDetail(tahap, alternatif) {
        const hemat = tahap.baseline.waktu_total_menit - tahap.ai.waktu_total_menit;
        const banyak = hasilTerakhir.tahapan.length > 1;
        const tunda = standarTertunda(tahap.baseline);
        const teksHemat = tahap.rute_sama ? "Rute JakaRoute sama dengan rute terpendek." : tunda ? teksStandarTertunda(tunda, tahap.ai) : Math.abs(hemat) < 0.5 ? "Sama cepat dengan rute standar." : hemat > 0 ? `Hemat ${J.formatDurasi(hemat)} dibanding rute standar.` : `${J.formatDurasi(-hemat)} lebih lama, tapi ${alasanLebihLama(tahap.baseline, tahap.ai)}.`;
        const judul = alternatif ? "Rute alternatif" : banyak ? `Tahap ${tahapAktif + 1}: ${tahap.permintaan.nama_asal} → ${tahap.permintaan.nama_tujuan}` : STATUS_KEPUTUSAN[tahap.keputusan.status];
        elemen.kepalaDetail.innerHTML = `<h2>${J.amankanHtml(judul)}</h2><p>${alternatif ? "Pilih kartu Rekomendasi untuk kembali ke rute utama." : teksHemat}</p>`;
    }

    function renderAngka(tahap, alternatif) {
        const rute = alternatif || tahap.ai;
        const menit = alternatif ? alternatif.waktu_menit : tahap.ai.waktu_total_menit;
        const tarif = alternatif ? alternatif.tarif : tahap.ai.tarif.total;
        const adaJalan = rute.langkah.some((item) => item.line === "JALAN");
        const jamKe = (bagian) => J.formatJam(tahap.permintaan.jam + (menit * bagian) / 60);
        const durasi = menit < 60 ? `${Math.round(menit)} mnt` : `${Math.floor(Math.round(menit) / 60)}j ${Math.round(menit) % 60}m`;
        elemen.kartuAngka.innerHTML = `
            <dl class="kotak-angka">
                <div><dt>Tiba</dt><dd>${teksTiba(tahap.permintaan.jam, menit, rute.waktu_tiba)}</dd></div>
                <div><dt>Durasi</dt><dd title="${J.formatDurasi(menit)}">${durasi}</dd></div>
                <div><dt>Ongkos</dt><dd>${J.formatRupiah(tarif)}</dd></div>
            </dl>
            <div class="garis-waktu">
                ${batangPerjalanan(rute.langkah)}
                <div class="sumbu-waktu" aria-hidden="true"><span>${jamKe(0)}</span><span>${jamKe(0.5)}</span><span>${jamKe(1)}</span></div>
                <p class="legenda-waktu"><span>Naik kendaraan</span><span class="tunggu">Menunggu</span>${adaJalan ? '<span class="jalan">Jalan kaki</span>' : ""}</p>
            </div>`;
    }

    function aturDetail(nama) {
        detailAktif = nama;
        elemen.tabDetail.querySelectorAll("[data-detail]").forEach((tombol) => {
            const aktif = tombol.dataset.detail === nama;
            tombol.setAttribute("aria-selected", String(aktif));
            tombol.tabIndex = aktif ? 0 : -1;
            document.getElementById(`detail-${tombol.dataset.detail}`).hidden = !aktif;
        });
    }

    function poinBanding(b, a) {
        const hemat = b.waktu_total_menit - a.waktu_total_menit;
        const ongkos = a.tarif.total - b.tarif.total;
        const padat = Math.round(a.kepadatan_rata_persen) - Math.round(b.kepadatan_rata_persen);
        const pindah = b.jumlah_transit - a.jumlah_transit;
        const tunda = standarTertunda(b);
        return [
            tunda ? ["Waktu", `belum bisa dibandingkan, rute standar baru jalan ${J.teksKapan(tunda)}`, ""] : ["Waktu", Math.abs(hemat) < 0.5 ? "sama cepat" : hemat > 0 ? `hemat ${J.formatDurasi(hemat)}` : `${J.formatDurasi(-hemat)} lebih lama`, hemat >= 0.5 ? "baik" : hemat <= -0.5 ? "buruk" : ""],
            ["Ongkos", ongkos === 0 ? "sama" : ongkos > 0 ? `${J.formatRupiah(ongkos)} lebih mahal` : `${J.formatRupiah(-ongkos)} lebih murah`, ongkos < 0 ? "baik" : ongkos > 0 ? "buruk" : ""],
            ["Kepadatan", padat === 0 ? "sama" : padat < 0 ? `lebih sepi (${Math.round(a.kepadatan_rata_persen)}% vs ${Math.round(b.kepadatan_rata_persen)}%)` : `lebih ramai (${Math.round(a.kepadatan_rata_persen)}% vs ${Math.round(b.kepadatan_rata_persen)}%)`, padat < 0 ? "baik" : padat > 0 ? "buruk" : ""],
            ["Pindah kendaraan", pindah === 0 ? "sama" : pindah > 0 ? `${pindah}× lebih sedikit` : `${-pindah}× lebih banyak`, pindah > 0 ? "baik" : pindah < 0 ? "buruk" : ""],
        ];
    }

    function renderAlasan(tahap) {
        const yakin = tahap.keyakinan;
        const xai = tahap.xai;
        const poin = tahap.rute_sama ? "" : `<p class="judul-poin">Dibanding rute standar</p><dl class="poin-alasan">${poinBanding(tahap.baseline, tahap.ai).map(([label, nilai, kelas]) => `<div><dt>${label}</dt><dd class="${kelas}">${nilai}</dd></div>`).join("")}</dl>`;
        elemen.detailAlasan.innerHTML = `${alternatifAktif === null ? "" : '<p class="catatan-kecil">Penjelasan ini untuk rute Rekomendasi.</p>'}
            <p class="inti-alasan">${J.amankanHtml(xai.inti || xai.ringkasan)}</p>
            ${poin}
            ${yakin ? `<p class="catatan-kecil">Rute ini lebih baik di ${J.formatAngka(yakin.peluang_lebih_baik_persen)}% dari ${yakin.jumlah_hari} hari simulasi dengan macet dan kepadatan acak.</p>` : ""}
            ${xai.alasan.length ? `<details class="rincian-alasan"><summary>Lihat rincian</summary><ul>${xai.alasan.map((alasan) => `<li>${J.amankanHtml(alasan)}</li>`).join("")}</ul></details>` : ""}`;
    }

    function selisihSel(nilai, format, lebihKecilLebihBaik = true) {
        if (Math.abs(nilai) < 0.05) return `<span class="chip-selisih netral">sama</span>`;
        const baik = lebihKecilLebihBaik ? nilai < 0 : nilai > 0;
        return `<span class="chip-selisih ${baik ? "baik" : "buruk"}">${nilai < 0 ? "−" : "+"}${format(Math.abs(nilai))}</span>`;
    }

    function selisihNetral(nilai, format) {
        if (Math.abs(nilai) < 0.05) return `<span class="chip-selisih netral">sama</span>`;
        return `<span class="chip-selisih netral">${nilai < 0 ? "−" : "+"}${format(Math.abs(nilai))}</span>`;
    }

    function sebabTungguLama(info) {
        if (info.besok) return "sudah tidak beroperasi malam ini";
        if (J.tungguSampaiPagi(info)) return "belum beroperasi";
        return "jarang datang pada jam ini";
    }

    function teksTungguLama(nama, info) {
        const kapan = J.teksKapan(info);
        const tempat = `${J.amankanHtml(info.nama_line)} di ${J.amankanHtml(info.naik_di)} ${sebabTungguLama(info)}`;
        if (nama === "Rute standar" && J.tungguSampaiPagi(info)) {
            return `<p class="info-tunggu"><strong>Waktu rute standar baru bisa diperkirakan mulai ${kapan}.</strong> ${tempat}, jadi waktunya ditandai “–”.</p>`;
        }
        return `<p class="info-tunggu"><strong>${nama} baru bisa berangkat ${kapan}.</strong> ${tempat}, jadi waktunya termasuk menunggu ${J.formatDurasi(info.tunggu_menit)}.</p>`;
    }

    function selTunggu(data, kosong = false) {
        const info = data.tunggu_lama;
        const catatan = info ? `<span class="catatan-kecil blok">sampai ${info.besok ? "besok " : ""}${info.jam_berangkat}</span>` : "";
        return `${kosong ? '<span class="tunda-standar">–</span>' : J.formatDurasi(data.waktu_tunggu_menit)}${catatan}`;
    }

    function renderBanding(tahap) {
        const b = tahap.baseline;
        const a = tahap.ai;
        const angka = (n) => J.formatAngka(n);
        const tunda = Boolean(standarTertunda(b));
        const strip = '<span class="tunda-standar" title="Belum bisa diperkirakan">–</span>';
        document.getElementById("info-tunggu-lama").innerHTML = [
            b.tunggu_lama ? teksTungguLama("Rute standar", b.tunggu_lama) : "",
            a.tunggu_lama ? teksTungguLama("Rute JakaRoute", a.tunggu_lama) : "",
        ].join("");
        const ramah = tahap.permintaan.ramah_disabilitas;
        const baris = [
            ["Total waktu", tunda ? strip : J.formatDurasi(b.waktu_total_menit), J.formatDurasi(a.waktu_total_menit), tunda ? strip : selisihSel(a.waktu_total_menit - b.waktu_total_menit, J.formatDurasi)],
            ["Menunggu kendaraan", selTunggu(b, tunda), selTunggu(a), tunda ? strip : selisihSel(a.waktu_tunggu_menit - b.waktu_tunggu_menit, J.formatDurasi)],
            ["Ongkos", J.formatRupiah(b.tarif.total), J.formatRupiah(a.tarif.total), selisihSel(a.tarif.total - b.tarif.total, J.formatRupiah)],
            ["Pindah kendaraan", `${b.jumlah_transit}×`, `${a.jumlah_transit}×`, selisihSel(a.jumlah_transit - b.jumlah_transit, (n) => `${n}×`)],
            ["Rata-rata kepadatan", `${angka(b.kepadatan_rata_persen)}%`, `${angka(a.kepadatan_rata_persen)}%`, selisihSel(a.kepadatan_rata_persen - b.kepadatan_rata_persen, (n) => `${angka(n)} poin`)],
            ramah && ["Tangga & JPO dilewati", b.tingkat_tangga, a.tingkat_tangga, selisihSel(a.tingkat_tangga - b.tingkat_tangga, (n) => n)],
            ["Jarak", `${angka(b.jarak_km)} km`, `${angka(a.jarak_km)} km`, selisihNetral(a.jarak_km - b.jarak_km, (n) => `${angka(n)} km`)],
        ].filter(Boolean);
        document.getElementById("tabel-banding").innerHTML = `<thead><tr><th></th><th class="angka">Rute standar</th><th class="angka">JakaRoute</th><th class="angka">Selisih</th></tr></thead>
            <tbody>${baris.map(([label, nb, na, sel]) => `<tr><td>${label}</td><td class="angka">${nb}</td><td class="angka"><strong>${na}</strong></td><td class="angka">${sel}</td></tr>`).join("")}</tbody>`;
        const kendaraan = a.langkah.filter((item) => item.line !== "OJEK" && item.line !== "JALAN");
        document.getElementById("kepadatan-lin").innerHTML = !kendaraan.length ? "" : `<h3 class="judul-kecil">Perkiraan kepadatan di rute JakaRoute</h3><ul class="daftar-batang batang-kepadatan">${kendaraan.map((item) => `<li>
            <span>${J.amankanHtml(item.nama_line)}</span>${J.lencanaKepadatan(item.kepadatan_maks)}
            <span class="batang" aria-hidden="true" style="--lebar:${item.kepadatan_maks}%;--warna-batang:var(--status-${J.tingkatKepadatan(item.kepadatan_maks).kelas})"></span>
        </li>`).join("")}</ul>`;
    }

    function renderLinimasa(tahap) {
        const alternatif = alternatifAktif === null ? null : hasilTerakhir.alternatif[alternatifAktif];
        const data = alternatif || tahap[langkahAktif];
        const totalMenit = alternatif ? alternatif.waktu_menit : data.waktu_total_menit;
        let awalSegmen = 0;
        elemen.linimasa.innerHTML = data.langkah.map((langkah, indeks) => {
            const jalan = langkah.line === "JALAN";
            const ojek = langkah.line === "OJEK";
            const nama = { naik: J.amankanHtml(langkah.naik_di), turun: J.amankanHtml(langkah.turun_di), line: J.amankanHtml(langkah.nama_line) };
            const segmen = `${awalSegmen},${awalSegmen + langkah.jumlah_segmen}`;
            awalSegmen += langkah.jumlah_segmen;
            const jamDasar = langkah.jadwal ? jamKendaraan(langkah, langkah.jam_berangkat) : jalan && indeks === 0 ? langkah.jam_berangkat : `±${langkah.jam_berangkat}`;
            const pertamaBesok = langkah.berangkat_besok && !data.langkah.slice(0, indeks).some((item) => item.berangkat_besok);
            const jam = pertamaBesok ? `<small class="blok">besok</small>${jamDasar}` : jamDasar;
            const judul = jalan ? `Jalan kaki ke ${nama.turun}` : ojek ? `Naik ojek online ke ${nama.turun}` : nama.line;
            const tempat = jalan || ojek ? `dari ${nama.naik}, sampai ±${langkah.jam_turun}` : `Naik di <b>${nama.naik}</b><br>Turun di <b>${nama.turun}</b>, ±${langkah.jam_turun}`;
            const rincian = [J.formatDurasi(langkah.durasi_menit), `${J.formatAngka(langkah.jarak_km)} km`];
            if (langkah.tunggu_menit > 0) rincian.push(`${ojek ? "menunggu pengemudi" : "tunggu"} ±${J.formatDurasi(langkah.tunggu_menit)}${pertamaBesok && langkah.tunggu_menit >= 60 ? " sampai besok pagi" : ""}`);
            if (langkah.transfer_menit > 0) rincian.push(`pindah peron ${J.formatDurasi(langkah.transfer_menit)}`);
            if (langkah.tangga > 0) rincian.push(`${langkah.tangga} tangga/JPO`);
            const berikutnya = langkah.berikutnya.length ? `<span class="rincian-langkah">Berikutnya ${langkah.berikutnya.map((item) => `<span class="chip-jam">${jamKendaraan(langkah, item)}</span>`).join("")}</span>` : "";
            return `<li class="${jalan || ojek ? "jalan" : ""}" style="--warna-line:${warnaLin(langkah)}" data-segmen="${segmen}">
                <span class="ikon-langkah">${J.IKON_MODA[langkah.moda]}</span>
                <div class="isi-langkah">
                    <button type="button" class="judul-langkah" title="Lihat di peta">${jalan || ojek ? "" : '<span class="titik-lin"></span>'}${judul}</button>
                    <span>${tempat}</span>
                    <span class="rincian-langkah">${rincian.join(" · ")}</span>
                    ${berikutnya}
                    ${jalan || ojek ? "" : `<span>${J.lencanaKepadatan(langkah.kepadatan_maks)}</span>`}
                </div>
                <span class="jam-langkah ${langkah.jadwal ? "berangkat" : ""}">${jam}</span>
            </li>`;
        }).join("") + `<li class="selesai"><span class="ikon-langkah">${J.IKON_MODA.TUJUAN}</span><div class="isi-langkah"><strong>Tiba di ${J.amankanHtml(tahap.permintaan.nama_tujuan)}</strong><span class="rincian-langkah">Total ${J.formatDurasi(totalMenit)}</span></div><span class="jam-langkah">${lewatTengahMalam(tahap.permintaan.jam, totalMenit) ? '<small class="blok">besok</small>' : ""}±${data.waktu_tiba}</span></li>`;
        elemen.pilihLangkah.querySelectorAll("[data-langkah]").forEach((tombol) => tombol.setAttribute("aria-pressed", String(tombol.dataset.langkah === langkahAktif)));
    }

    function sorotLangkah(baris) {
        const sumber = alternatifAktif === null ? daftarDetailTahap(hasilTerakhir)[tahapAktif][langkahAktif] : hasilTerakhir.alternatif[alternatifAktif];
        petaDigeser = true;
        peta.sorotKoordinat(sumber.segmen_peta.slice(...baris.dataset.segmen.split(",").map(Number)).flatMap((segmen) => segmen.koordinat), 15);
        if (!LAYAR_LEBAR.matches) window.scrollTo({ top: 0 });
    }

    function jadwalkanPratinjau(sasaran) {
        const kartu = sasaran && sasaran.closest("[data-alternatif]");
        const indeks = kartu ? Number(kartu.dataset.alternatif) : null;
        clearTimeout(jedaPratinjau);
        jedaPratinjau = setTimeout(() => {
            if (!hasilTerakhir || indeks === pratinjau) return;
            pratinjau = indeks;
            renderPeta(hasilTerakhir, false);
        }, 90);
    }

    function tampilkanLapisan(nama) {
        document.getElementById(`tampil-${nama}`).checked = true;
        peta.aturTampil(nama, true);
    }

    function aturPanelLapisan(terbuka) {
        elemen.panelLapisan.hidden = !terbuka;
        elemen.tombolLapisan.setAttribute("aria-expanded", String(terbuka));
    }

    elemen.pilihanRute.addEventListener("click", (kejadian) => {
        const kartu = kejadian.target.closest("[data-alternatif]");
        if (!kartu || !hasilTerakhir) return;
        const indeks = Number(kartu.dataset.alternatif);
        const item = hasilTerakhir.alternatif[indeks];
        if (item.aktif) {
            alternatifAktif = null;
        } else if (item.prioritas.length) {
            aturPrioritas(item.prioritas[0]);
            cariRute();
            return;
        } else {
            alternatifAktif = indeks;
        }
        clearTimeout(jedaPratinjau);
        pratinjau = null;
        renderPilihanRute(hasilTerakhir);
        elemen.pilihanRute.querySelector(`[data-alternatif="${indeks}"]`).focus({ preventScroll: true });
        petaDigeser = false;
        renderPeta(hasilTerakhir, true);
        lengkapiGaris(hasilTerakhir);
        renderRingkasan(hasilTerakhir);
        renderTahap();
    });
    elemen.pilihanRute.addEventListener("pointerover", (kejadian) => { if (kejadian.pointerType === "mouse") jadwalkanPratinjau(kejadian.target); });
    elemen.pilihanRute.addEventListener("pointerleave", (kejadian) => { if (kejadian.pointerType === "mouse") jadwalkanPratinjau(null); });
    elemen.pilihanRute.addEventListener("focusin", (kejadian) => { if (kejadian.target.matches(":focus-visible")) jadwalkanPratinjau(kejadian.target); });
    elemen.pilihanRute.addEventListener("focusout", () => jadwalkanPratinjau(null));
    elemen.ringkasIsian.addEventListener("click", () => {
        aturIsian(elemen.bagianIsian.hidden);
        elemen.panel.scrollTop = 0;
    });
    elemen.linimasa.addEventListener("click", (kejadian) => {
        const baris = kejadian.target.closest("[data-segmen]");
        if (baris && hasilTerakhir) sorotLangkah(baris);
    });
    elemen.tabDetail.addEventListener("click", (kejadian) => {
        const tombol = kejadian.target.closest("[data-detail]");
        if (tombol) aturDetail(tombol.dataset.detail);
    });
    elemen.tabDetail.addEventListener("keydown", (kejadian) => {
        const geser = { ArrowRight: 1, ArrowLeft: -1 }[kejadian.key];
        if (!geser) return;
        const daftar = [...elemen.tabDetail.querySelectorAll("[data-detail]")];
        const tujuan = daftar[(daftar.findIndex((tombol) => tombol.dataset.detail === detailAktif) + geser + daftar.length) % daftar.length];
        aturDetail(tujuan.dataset.detail);
        tujuan.focus();
    });
    elemen.tombolLapisan.addEventListener("click", () => aturPanelLapisan(elemen.panelLapisan.hidden));
    document.getElementById("lapisan-peta").addEventListener("keydown", (kejadian) => {
        if (kejadian.key !== "Escape") return;
        aturPanelLapisan(false);
        elemen.tombolLapisan.focus();
    });
    document.addEventListener("pointerdown", (kejadian) => {
        if (!kejadian.target.closest("#lapisan-peta")) aturPanelLapisan(false);
    });

    document.addEventListener("click", (kejadian) => {
        const tombolAtur = kejadian.target.closest(".aksi-popup button");
        if (!tombolAtur) return;
        const peran = tombolAtur.dataset.atur;
        if (peran === "asal") pilihAsal.atur(tombolAtur.dataset.kode);
        else if (peran === "tujuan") pilihTujuan.atur(tombolAtur.dataset.kode);
        else tambahSinggah(tombolAtur.dataset.kode, false);
        peta.peta.closePopup();
        jadwalkanCari(0);
    });

    elemen.pilihanTahap.addEventListener("click", (kejadian) => {
        const kartu = kejadian.target.closest("[data-tahap]");
        if (!kartu) return;
        tahapAktif = Number(kartu.dataset.tahap);
        renderTahap();
        petaDigeser = true;
        peta.sorotKoordinat(daftarDetailTahap(hasilTerakhir)[tahapAktif].ai.segmen_peta.flatMap((segmen) => segmen.koordinat));
    });
    elemen.pilihLangkah.addEventListener("click", (kejadian) => {
        const tombol = kejadian.target.closest("[data-langkah]");
        if (!tombol) return;
        langkahAktif = tombol.dataset.langkah;
        if (langkahAktif === "baseline") tampilkanLapisan("baseline");
        renderTahap();
    });
    ["baseline", "ai", "jaringan", "tempat"].forEach((nama) => document.getElementById(`tampil-${nama}`).addEventListener("change", (kejadian) => peta.aturTampil(nama, kejadian.target.checked)));

    const tampilCuaca = document.getElementById("tampil-cuaca");
    function aturEfekCuaca(tampil) {
        tampilCuaca.checked = tampil;
        cuaca.tampilkanEfek(tampil);
        localStorage.setItem("jakaroute-efek-cuaca", tampil ? "1" : "0");
    }
    tampilCuaca.addEventListener("change", () => aturEfekCuaca(tampilCuaca.checked));

    elemen.pilihanWaktu.addEventListener("click", (kejadian) => {
        const chip = kejadian.target.closest(".chip");
        if (!chip) return;
        aturModeWaktu(chip.dataset.waktu);
        jadwalkanCari(0);
    });
    document.getElementById("pilih-peta").addEventListener("click", (kejadian) => {
        const tombol = kejadian.target.closest("[data-peta]");
        if (tombol) pilihJenisPeta(tombol.dataset.peta);
    });
    elemen.saringModa.addEventListener("click", (kejadian) => {
        const tombol = kejadian.target.closest("[data-moda]");
        if (!tombol) return;
        tombol.setAttribute("aria-pressed", String(tombol.getAttribute("aria-pressed") !== "true"));
        aturSaringModa([...elemen.saringModa.querySelectorAll('[aria-pressed="false"]')].map((item) => item.dataset.moda));
    });
    elemen.pilihPrioritas.addEventListener("change", () => { aturPrioritas(elemen.pilihPrioritas.value); jadwalkanCari(0); });
    elemen.saklarRamah.addEventListener("change", () => jadwalkanCari(0));
    elemen.saklarAturUrutan.addEventListener("change", () => jadwalkanCari(0));
    elemen.tombolTambahSinggah.addEventListener("click", () => { tambahSinggah(); perbaruiTombolReset(); });
    if (elemen.tombolLokasiSaya) {
        elemen.tombolLokasiSaya.addEventListener("click", () => {
            if (!navigator.geolocation) {
                tampilkanError("Browser tidak mendukung akses lokasi GPS.");
                return;
            }
            const tombol = elemen.tombolLokasiSaya;
            const teksAsli = tombol.textContent;
            tombol.disabled = true;
            tombol.textContent = "Mencari GPS…";
            tampilkanError("");
            navigator.geolocation.getCurrentPosition(
                (posisi) => {
                    tombol.disabled = false;
                    tombol.textContent = teksAsli;
                    const { latitude: lat, longitude: lng } = posisi.coords;
                    if (lat < -6.9 || lat > -5.8 || lng < 106.2 || lng > 107.4) {
                        tampilkanError("Lokasimu terdeteksi di luar wilayah Jabodetabek.");
                        return;
                    }
                    pilihAsal.atur(`osm:${lat.toFixed(6)},${lng.toFixed(6)}:Lokasi saya`);
                    jadwalkanCari(0);
                },
                () => {
                    tombol.disabled = false;
                    tombol.textContent = teksAsli;
                    tampilkanError("Gagal mengambil lokasi GPS. Pastikan izin lokasi diaktifkan.");
                },
                { enableHighAccuracy: true, timeout: 8000 }
            );
        });
    }
    if (elemen.tombolReset) {
        elemen.tombolReset.addEventListener("click", () => {
            pilihAsal.kosongkan();
            pilihTujuan.kosongkan();
            pemilihSinggah.splice(0).forEach((pemilih) => pemilih.elemen.remove());
            perbaruiNomorSinggah();
            tampilkanError("");
            kosongkanHasil();
            tandaiPerluCari(false);
            perbaruiTombolReset();
            cuaca.perbarui();
            history.replaceState(null, "", window.location.pathname);
        });
    }
    elemen.tombolTukar.addEventListener("click", () => {
        const titik = [pilihAsal.ambil(), ...pemilihSinggah.map((pemilih) => pemilih.ambil()), pilihTujuan.ambil()].reverse();
        if (titik[0]) pilihAsal.atur(titik[0]); else pilihAsal.kosongkan();
        if (titik[titik.length - 1]) pilihTujuan.atur(titik[titik.length - 1]); else pilihTujuan.kosongkan();
        pemilihSinggah.forEach((pemilih, indeks) => {
            const kode = titik[indeks + 1];
            if (kode) pemilih.atur(kode); else pemilih.kosongkan();
        });
        jadwalkanCari(0);
    });
    elemen.form.addEventListener("submit", (kejadian) => { kejadian.preventDefault(); cariRute(); });
    document.getElementById("peta").addEventListener("pointerdown", () => { petaDigeser = true; });
    document.getElementById("peta").addEventListener("wheel", () => { petaDigeser = true; }, { passive: true });

    const tanggalDibuka = waktuJakarta().tanggal;
    function perbaruiWaktu() {
        if (waktuJakarta().tanggal !== tanggalDibuka) {
            location.reload();
            return;
        }
        perbaruiInfoSekarang();
    }
    setInterval(perbaruiWaktu, 30000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) perbaruiWaktu(); });
    pilihJenisPeta(localStorage.getItem("jakaroute-peta"));
    aturSaringModa((localStorage.getItem("jakaroute-moda-mati") || "").split(",").filter((kode) => elemen.saringModa.querySelector(`[data-moda="${kode}"]`)));

    aturEfekCuaca(localStorage.getItem("jakaroute-efek-cuaca") !== "0");

    function bacaJamUrl(teks) {
        if (/^([01]?\d|2[0-3]):[0-5]\d$/.test(teks || "")) return teks.padStart(5, "0");
        const angka = Number(teks);
        return teks && angka >= 0 && angka < 24 ? J.formatJam(angka) : null;
    }

    const parameter = J.bacaParameterUrl();
    const kodeValid = (kode) => Boolean(kode) && (daftarTitikMaster.some((titik) => titik.id === kode) || Boolean(J.titikDariKodeOsm(kode)));
    const pecahSinggah = (teks) => (teks.includes("|") || teks.includes("osm:") ? teks.split("|") : teks.split(","));
    if (kodeValid(parameter.asal)) pilihAsal.atur(parameter.asal);
    if (kodeValid(parameter.tujuan)) pilihTujuan.atur(parameter.tujuan);
    pecahSinggah(parameter.singgah || "").filter(kodeValid).slice(0, jaringan.batas_titik_singgah).forEach((kode) => tambahSinggah(kode, false));
    elemen.saklarAturUrutan.checked = parameter.atur === "1";
    jamAktif = bacaJamUrl(parameter.jam) || jamAktif;
    jamDipilihSendiri = Boolean(bacaJamUrl(parameter.jam));
    aturTanggal(parameter.tanggal, parameter.hari);
    aturPrioritas(parameter.prioritas || "seimbang");
    elemen.saklarRamah.checked = parameter.ramah === "1";
    perbaruiNomorSinggah();
    aturModeWaktu(parameter.jam ? "atur" : "sekarang");
    dariTautan = Boolean(pilihAsal.ambil() && pilihTujuan.ambil());
    jadwalkanCari();
    if (dariTautan) cariRute();
})();
