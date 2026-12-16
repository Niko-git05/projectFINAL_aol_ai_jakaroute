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
        daftarSinggah: document.getElementById("daftar-singgah"),
        pilihanTahap: document.getElementById("pilihan-tahap"),
        pilihanRute: document.getElementById("pilihan-rute"),
        kartuOptimasi: document.getElementById("kartu-optimasi"),
        pesanError: document.getElementById("pesan-error"),
        hasil: document.getElementById("hasil"),
    };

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
    let pengatur = null;
    let nomorPermintaan = 0;
    let jamAktif = "07:30";
    let modeWaktu = "sekarang";
    let nomorGaris = 0;
    let petaDigeser = false;
    const garisJalan = new Map();
    const JEDA_COBA_GARIS = [0, 1500, 3000, 6000, 12000, 20000];
    const pemilihSinggah = [];

    const peta = PetaJakaRoute.buat("peta", jaringan, { tombolPopup: true, tombolSinggah: true, tempat: daftarTitikMaster.filter((titik) => titik.jenis === "tempat"), saatTemaBerubah: () => hasilTerakhir && renderPeta(hasilTerakhir, false) });
    const pilihAsal = J.buatPilihSimpul(document.querySelector('[data-target="asal"]'), daftarTitikMaster, () => jadwalkanCari(0));
    const pilihTujuan = J.buatPilihSimpul(document.querySelector('[data-target="tujuan"]'), daftarTitikMaster, () => jadwalkanCari(0));

    elemen.pilihPrioritas.innerHTML = Object.entries(jaringan.preset_prioritas).map(([kode, item]) => `<option value="${kode}">${J.amankanHtml(item.label)}</option>`).join("");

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
            document.getElementById("tampil-jaringan").checked = true;
            peta.aturTampil("jaringan", true);
        }
        localStorage.setItem("jakaroute-peta", terpasang);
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
            return opsiAktif().dataset.kategori === "hari_kerja" && periode.startsWith("Jam sibuk") ? periode.toLowerCase() : "";
        },
        sekarang: () => J.formatJam(waktuJakarta().jam),
        saatDipilih: (jam) => {
            jamAktif = jam;
            perbaruiJam();
            jadwalkanCari(0);
        },
    });
    const opsiTanggal = () => [...elemen.pilihTanggal.options];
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
        aturChip(elemen.pilihanWaktu, "waktu", mode);
        elemen.grupAturJam.hidden = mode !== "atur";
        perbaruiInfoSekarang();
        perbaruiJam();
    }

    function perbaruiInfoSekarang() {
        elemen.infoSekarang.hidden = modeWaktu !== "sekarang";
        if (modeWaktu !== "sekarang") {
            elemen.infoSekarang.textContent = "";
            return;
        }
        const sekarang = waktuJakarta();
        const opsi = opsiTanggal().find((item) => item.value === sekarang.tanggal) || opsiTanggal()[0];
        elemen.infoSekarang.textContent = `Pukul ${J.formatJam(sekarang.jam)} WIB · ${opsi.dataset.teks}${opsi.dataset.libur ? ` · ${opsi.dataset.libur}` : ""}`;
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
                <input class="isian isian-gmaps" type="text" placeholder="Perhentian… Contoh: Universitas Indonesia" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-label="Tujuan ${nomor}">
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

    function daftarTitik() {
        return [pilihAsal.ambil(), ...pemilihSinggah.map((pemilih) => pemilih.ambil()).filter(Boolean), pilihTujuan.ambil()];
    }

    function kosongkanHasil() {
        elemen.hasil.hidden = true;
        hasilTerakhir = null;
        ["ai", "baseline", "penanda"].forEach((nama) => peta.hapusRute(nama));
    }

    function perbaruiTombolReset() {
        if (!elemen.tombolReset) return;
        const adaIsi = Boolean(pilihAsal.ambil() || pilihTujuan.ambil() || pemilihSinggah.length);
        elemen.tombolReset.hidden = !adaIsi;
    }

    function jadwalkanCari(jeda = 250) {
        clearTimeout(pengatur);
        perbaruiTombolReset();
        if (!pilihAsal.ambil() || !pilihTujuan.ambil()) {
            kosongkanHasil();
            return;
        }
        pengatur = setTimeout(cariRute, jeda);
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
            kosongkanHasil();
            return;
        }
        if (titik.some((kode, indeks) => indeks > 0 && kode === titik[indeks - 1])) {
            tampilkanError("Dua titik berurutan tidak boleh sama.");
            return;
        }
        tampilkanError("");
        const nomor = ++nomorPermintaan;
        const waktu = jamDanTanggal();
        elemen.hasil.classList.add("memuat");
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
            render(hasilTerakhir);
            simpanKeUrl(titik);
            if (baruTampil && window.innerWidth <= 760) {
                elemen.hasil.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        } catch (galat) {
            if (nomor === nomorPermintaan) tampilkanError(galat.message);
        } finally {
            if (nomor === nomorPermintaan) {
                elemen.hasil.classList.remove("memuat");
                if (elemen.statusMemuat) elemen.statusMemuat.hidden = true;
            }
        }
    }

    function daftarDetailTahap(hasil) {
        return hasil.detail_tahap || [hasil];
    }

    function render(hasil) {
        elemen.hasil.hidden = false;
        petaDigeser = false;
        renderPeta(hasil, true);
        lengkapiGaris(hasil);
        renderLencana(hasil);
        renderPilihanRute(hasil);
        renderKartuOptimasi(hasil);
        renderRingkasan(hasil);
        renderTabelPerjalanan(hasil);
        renderPilihanTahap(hasil);
        renderTahap();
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
        peta.gambarRute("baseline", detail.flatMap((tahap) => tahap.baseline.segmen_peta), "baseline");
        const segmenAi = alternatifAktif !== null ? hasil.alternatif[alternatifAktif].segmen_peta : detail.flatMap((tahap) => tahap.ai.segmen_peta);
        peta.gambarRute("ai", segmenAi, "ai");
        const titikTransit = alternatifAktif !== null ? hasil.alternatif[alternatifAktif].titik_transit : detail.flatMap((tahap) => tahap.ai.titik_transit);
        const transit = titikTransit.map((titik) => ({ kode: titik.simpul, label: "⇄", kelas: "transit", judul: `Transit: ${titik.nama} (${titik.kepadatan}%)` }));
        peta.tandaiTitik("penanda", [...transit, ...penandaTitik(hasil)]);
        peta.aturTampil("baseline", document.getElementById("tampil-baseline").checked);
        peta.aturTampil("ai", document.getElementById("tampil-ai").checked);
        if (sorot) {
            const koordinat = segmenAi.flatMap((item) => item.koordinat);
            if (document.getElementById("tampil-baseline").checked) detail.forEach((tahap) => koordinat.push(...tahap.baseline.koordinat));
            peta.sorotKoordinat(koordinat);
        }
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
                const keluar = daftar.some((segmen) => aktif.includes(segmen)) && !peta.peta.getBounds().contains(L.latLngBounds(koordinat));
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

    function chipLangkah(langkah) {
        return langkah.filter((item) => item.line !== "JALAN" || item.akses).map((item) => {
            const nama = item.line === "OJEK" ? "Ojek" : item.line === "JALAN" ? "Jalan kaki" : item.nama_line.replace("Lin ", "");
            return `<span class="chip-line" style="--warna-line:${item.warna}">${J.IKON_MODA[item.moda] || "•"} ${J.amankanHtml(nama)}</span>`;
        }).join('<span class="panah-line" aria-hidden="true">›</span>');
    }

    function renderPilihanRute(hasil) {
        const daftar = hasil.alternatif || [];
        elemen.pilihanRute.hidden = daftar.length < 2;
        if (daftar.length < 2) {
            elemen.pilihanRute.innerHTML = "";
            return;
        }
        const indeksUtama = daftar.findIndex((item) => item.aktif);
        elemen.pilihanRute.innerHTML = `<h2 class="judul-bagian">Pilihan rute</h2><div class="daftar-pilihan-rute">${daftar.map((item, indeks) => {
            const terpilih = alternatifAktif === null ? indeks === indeksUtama : indeks === alternatifAktif;
            const label = item.label.map((teks) => `<span class="lencana-label">${J.amankanHtml(teks)}</span>`).join("");
            return `<button type="button" class="kartu kartu-rute ${terpilih ? "aktif" : ""}" data-alternatif="${indeks}" aria-pressed="${terpilih}">
                <span class="label-rute">${label || '<span class="lencana-label netral">Alternatif</span>'}</span>
                <span class="durasi-rute">${J.formatDurasi(item.waktu_menit)}</span>
                <span class="catatan-kecil">tiba ±${item.waktu_tiba} · ${J.formatRupiah(item.tarif)} · ${item.transit}× transit</span>
                <span class="ringkas-line">${chipLangkah(item.langkah)}</span>
                ${adaKendaraanUmum(item.langkah) ? J.lencanaLevel(item.kepadatan.level) : ""}
            </button>`;
        }).join("")}</div>`;
    }

    function renderKartuOptimasi(hasil) {
        const opt = hasil.optimasi_urutan;
        elemen.kartuOptimasi.hidden = !opt;
        if (!opt) {
            elemen.kartuOptimasi.innerHTML = "";
            return;
        }
        const total = hasil.total;
        const kartu = [
            { label: "Total durasi", nilai: J.formatDurasi(total.waktu_menit), catatan: `tiba ±${total.waktu_tiba}` },
            { label: "Total jarak", nilai: `${J.formatAngka(total.jarak_km)} km`, catatan: `${total.jumlah_tahap} tahap · ${J.formatRupiah(total.tarif)}` },
            { label: "Jumlah transit", nilai: `${total.transit}×`, catatan: "pindah kendaraan selama perjalanan" },
            {
                label: "Waktu dihemat vs urutan awal",
                nilai: opt.hemat_menit >= 1 ? opt.hemat_teks : "0 menit",
                catatan: opt.hemat_menit >= 1 ? `Urutan awal ${opt.waktu_awal_teks} → urutan terbaik ${opt.waktu_terbaik_teks} (${J.formatAngka(opt.hemat_persen)}% lebih cepat)` : "Urutanmu sudah yang terbaik",
            },
        ];
        elemen.kartuOptimasi.innerHTML = kartu.map((item) => `<article class="kartu kartu-kpi">
            <span class="label-kpi">${item.label}</span>
            <span class="nilai-kpi">${item.nilai}</span>
            <span class="catatan-kecil">${J.amankanHtml(item.catatan)}</span>
        </article>`).join("");
    }

    const STATUS_KEPUTUSAN = {
        pindah: { kelas: "baik", judul: "Ambil rute JakaRoute", teks: () => "Diperkirakan jelas lebih baik daripada rute standar, jadi layak dipilih." },
        setara: { kelas: "netral", judul: "Dua rute hampir setara", teks: () => "Selisihnya kecil. Pilih yang paling nyaman bagimu." },
        sama: { kelas: "netral", judul: "Rute standar sudah terbaik", teks: () => "Rute JakaRoute sama dengan rute jarak terpendek pada jam ini." },
    };

    function renderRingkasan(hasil) {
        const total = hasil.total;
        const detail = daftarDetailTahap(hasil);
        const p = hasil.permintaan;
        const satuTahap = detail.length === 1;
        const tahap = detail[0];
        const opt = hasil.optimasi_urutan;
        const status = satuTahap ? STATUS_KEPUTUSAN[tahap.keputusan.status] : { kelas: "baik", judul: opt ? "Urutan diatur otomatis" : `Perjalanan ${detail.length} tahap` };
        const hemat = detail.reduce((jumlah, item) => jumlah + item.baseline.waktu_total_menit - item.ai.waktu_total_menit, 0);
        const teksHemat = Math.abs(hemat) < 0.5 ? "sama cepat dengan rute standar" : hemat > 0 ? `hemat ${J.formatDurasi(hemat)} dibanding rute standar` : `${J.formatDurasi(-hemat)} lebih lama, tapi lebih nyaman`;
        const keyakinan = satuTahap ? tahap.keyakinan : null;
        const teksKeyakinan = keyakinan ? `<p class="keyakinan">Dalam <strong>${J.formatAngka(keyakinan.peluang_lebih_baik_persen)}%</strong> dari ${keyakinan.jumlah_hari} hari simulasi (macet, kepadatan, dan gangguan acak), rute ini lebih baik.</p>` : "";
        const rute = satuTahap ? `<div class="ringkas-line">${chipLangkah(tahap.ai.langkah)}</div>` : "";
        let penjelasan;
        if (satuTahap) {
            penjelasan = `<p>${status.teks()} ${J.amankanHtml(tahap.xai.ringkasan)}</p>${teksKeyakinan}<details class="alasan-xai"><summary>Kenapa rute ini?</summary><ul>${tahap.xai.alasan.map((alasan) => `<li>${J.amankanHtml(alasan)}</li>`).join("")}</ul></details>`;
        } else if (opt) {
            penjelasan = `<p>${opt.urutan_berubah ? "JakaRoute mengubah urutan tujuanmu" : "Urutan yang kamu masukkan sudah yang tercepat"}: ${hasil.titik.map((titik) => `<strong>${J.amankanHtml(titik.nama)}</strong>`).join(" → ")}.</p>
                <p class="catatan-kecil">Urutan dicari dengan Simulated Annealing (${J.formatAngka(opt.jumlah_iterasi_sa, 0)} percobaan) dan ${opt.sama_dengan_brute_force ? `sudah dicek dengan memeriksa semua ${J.formatAngka(opt.jumlah_urutan_dicek_brute_force, 0)} kemungkinan urutan: hasilnya sama, jadi ini urutan terbaik.` : "hampir sama dengan urutan terbaik dari pemeriksaan semua kemungkinan."} Jam berangkat tiap tahap ikut bergeser sesuai perkiraan tiba.</p>`;
        } else {
            penjelasan = `<p>Rute disusun berurutan: ${hasil.titik.map((titik) => `<strong>${J.amankanHtml(titik.nama)}</strong>`).join(" → ")}. Jam berangkat tiap tahap otomatis digeser sesuai perkiraan tiba di tahap sebelumnya.</p>`;
        }
        const waktuBerangkat = hasil.waktu_berangkat && hasil.waktu_berangkat.sekarang ? `berangkat sekarang (${p.jam_teks})` : `${J.amankanHtml(hasil.teks_tanggal)} ${p.jam_teks}`;
        document.getElementById("ringkasan-hasil").innerHTML = `
            <div class="kepala-ringkasan">
                <span class="lencana-keputusan ${status.kelas}">${status.judul}</span>
                <span class="teks-kedua kecil">${J.amankanHtml(p.nama_asal)} → ${J.amankanHtml(p.nama_tujuan)} · ${waktuBerangkat} · ${J.amankanHtml(p.label_prioritas)}</span>
            </div>
            <div class="angka-ringkasan">
                <div><span class="nilai">${J.formatDurasi(total.waktu_menit)}</span><span class="catatan-kecil">${teksHemat}</span></div>
                <div><span class="nilai kecil">${J.formatRupiah(total.tarif)}</span><span class="catatan-kecil">perkiraan ongkos</span></div>
                <div><span class="nilai kecil">${total.transit}×</span><span class="catatan-kecil">transit</span></div>
                <div><span class="nilai kecil">±${total.waktu_tiba}</span><span class="catatan-kecil">tiba</span></div>
            </div>
            ${rute}
            ${penjelasan}`;
    }

    function namaModaLangkah(langkah) {
        if (langkah.line === "OJEK") return "🛵 Ojek online";
        if (langkah.line === "JALAN") return "🚶 Jalan kaki";
        return `${J.IKON_MODA[langkah.moda] || ""} ${langkah.nama_line}`;
    }

    function jamKendaraan(langkah, jam) {
        return langkah.jadwal === "resmi" ? jam : `±${jam}`;
    }

    function barisDariLangkah(daftarLangkah) {
        return daftarLangkah.map((langkah, indeks) => ({
            nomor: indeks + 1,
            rute: `${langkah.naik_di} → ${langkah.turun_di}`,
            moda: namaModaLangkah(langkah),
            waktu: langkah.durasi_menit + langkah.tunggu_menit + langkah.transfer_menit,
            level: langkah.line === "JALAN" || langkah.line === "OJEK" ? null : J.tingkatKepadatan(langkah.kepadatan_maks).label,
            catatan: langkah.line === "OJEK" ? `termasuk ±${J.formatDurasi(langkah.tunggu_menit)} menunggu pengemudi` : langkah.jadwal ? `berangkat ${jamKendaraan(langkah, langkah.jam_berangkat)}` : "",
        }));
    }

    function renderTabelPerjalanan(hasil) {
        const detail = daftarDetailTahap(hasil);
        let baris;
        let total = hasil.total;
        if (alternatifAktif !== null) {
            const alt = hasil.alternatif[alternatifAktif];
            document.getElementById("judul-tabel-perjalanan").textContent = "Rincian rute alternatif";
            document.getElementById("info-tabel-perjalanan").textContent = "Pratinjau. Perbandingan & langkah di bawah tetap untuk rute utama.";
            baris = barisDariLangkah(alt.langkah);
            total = { jarak_km: alt.jarak_km, transit: alt.transit, tarif: alt.tarif, waktu_menit: alt.waktu_menit, kepadatan_level: alt.kepadatan.level };
        } else if (detail.length === 1) {
            document.getElementById("judul-tabel-perjalanan").textContent = "Rincian perjalanan";
            document.getElementById("info-tabel-perjalanan").textContent = "Per bagian perjalanan · kepadatan dari model ML";
            baris = barisDariLangkah(detail[0].ai.langkah);
        } else {
            document.getElementById("judul-tabel-perjalanan").textContent = hasil.optimasi_urutan ? "Urutan perjalanan terbaik" : "Urutan perjalanan";
            document.getElementById("info-tabel-perjalanan").textContent = `${hasil.optimasi_urutan ? "Urutan diatur otomatis" : "Urutan sesuai pilihanmu"} · ${hasil.tahapan.length} tahap`;
            baris = hasil.tahapan.map((tahap) => ({ nomor: tahap.nomor, rute: `${tahap.asal} → ${tahap.tujuan}`, moda: tahap.moda, waktu: tahap.waktu_menit, level: tahap.kepadatan.level, catatan: `berangkat ±${tahap.berangkat}` }));
        }
        document.getElementById("tabel-perjalanan").innerHTML = `
            <thead><tr><th class="angka">Tahap</th><th>Asal → Tujuan</th><th>Transportasi</th><th class="angka">Estimasi waktu</th><th>Status kepadatan ML</th></tr></thead>
            <tbody>${baris.map((item) => `<tr>
                <td class="angka"><span class="nomor-urut">${item.nomor}</span></td>
                <td><strong>${J.amankanHtml(item.rute)}</strong>${item.catatan ? `<span class="catatan-kecil blok">${J.amankanHtml(item.catatan)}</span>` : ""}</td>
                <td>${J.amankanHtml(item.moda)}</td>
                <td class="angka">${J.formatDurasi(item.waktu)}</td>
                <td>${item.level ? J.lencanaLevel(item.level) : '<span class="catatan-kecil">—</span>'}</td>
            </tr>`).join("")}</tbody>
            <tfoot><tr><td></td><td><strong>Total</strong></td><td>${J.formatAngka(total.jarak_km)} km · ${total.transit}× transit · ${J.formatRupiah(total.tarif)}</td><td class="angka"><strong>${J.formatDurasi(total.waktu_menit)}</strong></td><td>${baris.some((item) => item.level) ? J.lencanaLevel(total.kepadatan_level) : ""}</td></tr></tfoot>`;
    }

    function renderPilihanTahap(hasil) {
        const detail = daftarDetailTahap(hasil);
        elemen.pilihanTahap.hidden = detail.length < 2;
        elemen.pilihanTahap.innerHTML = detail.length < 2 ? "" : hasil.tahapan.map((tahap, indeks) => `<button type="button" class="chip" role="tab" data-tahap="${indeks}">Tahap ${tahap.nomor}: ${J.amankanHtml(tahap.asal)} → ${J.amankanHtml(tahap.tujuan)}</button>`).join("");
    }

    function renderTahap() {
        if (!hasilTerakhir) return;
        const detail = daftarDetailTahap(hasilTerakhir);
        aturChip(elemen.pilihanTahap, "tahap", tahapAktif);
        renderBanding(detail[tahapAktif]);
        renderLinimasa(detail[tahapAktif]);
    }

    function selisihSel(nilai, format, lebihKecilLebihBaik = true) {
        if (Math.abs(nilai) < 0.05) return `<span class="chip-selisih netral">sama</span>`;
        const baik = lebihKecilLebihBaik ? nilai < 0 : nilai > 0;
        return `<span class="chip-selisih ${baik ? "baik" : "buruk"}">${nilai < 0 ? "−" : "+"}${format(Math.abs(nilai))}</span>`;
    }

    function renderBanding(tahap) {
        const b = tahap.baseline;
        const a = tahap.ai;
        const angka = (n) => J.formatAngka(n);
        const baris = [
            ["Waktu tempuh", J.formatDurasi(b.waktu_total_menit), J.formatDurasi(a.waktu_total_menit), selisihSel(a.waktu_total_menit - b.waktu_total_menit, J.formatDurasi)],
            ["Menunggu kendaraan", J.formatDurasi(b.waktu_tunggu_menit), J.formatDurasi(a.waktu_tunggu_menit), selisihSel(a.waktu_tunggu_menit - b.waktu_tunggu_menit, J.formatDurasi)],
            ["Ongkos", J.formatRupiah(b.tarif.total), J.formatRupiah(a.tarif.total), selisihSel(a.tarif.total - b.tarif.total, J.formatRupiah)],
            ["Transit", `${b.jumlah_transit}×`, `${a.jumlah_transit}×`, selisihSel(a.jumlah_transit - b.jumlah_transit, (n) => `${n}×`)],
            ["Kepadatan rata-rata (ML)", `${angka(b.kepadatan_rata_persen)}%`, `${angka(a.kepadatan_rata_persen)}%`, selisihSel(a.kepadatan_rata_persen - b.kepadatan_rata_persen, (n) => `${angka(n)} poin`)],
            ["Jumlah tangga", b.tingkat_tangga, a.tingkat_tangga, selisihSel(a.tingkat_tangga - b.tingkat_tangga, (n) => n)],
            ["Jarak", `${angka(b.jarak_km)} km`, `${angka(a.jarak_km)} km`, selisihSel(a.jarak_km - b.jarak_km, (n) => `${angka(n)} km`, false)],
        ];
        document.getElementById("tabel-banding").innerHTML = `<thead><tr><th></th><th class="angka">Rute standar</th><th class="angka">JakaRoute</th><th class="angka">Selisih</th></tr></thead>
            <tbody>${baris.map(([label, nb, na, sel]) => `<tr><td>${label}</td><td class="angka">${nb}</td><td class="angka"><strong>${na}</strong></td><td class="angka">${sel}</td></tr>`).join("")}</tbody>`;
    }

    function renderLinimasa(tahap) {
        const data = tahap[langkahAktif];
        const daftar = document.getElementById("linimasa");
        daftar.innerHTML = data.langkah.map((langkah, indeks) => {
            const jalan = langkah.line === "JALAN";
            const ojek = langkah.line === "OJEK";
            const tambahan = [];
            if (langkah.tunggu_menit > 0) tambahan.push(`${ojek ? "menunggu pengemudi" : "tunggu"} ±${J.formatDurasi(langkah.tunggu_menit)}`);
            if (langkah.transfer_menit > 0) tambahan.push(`pindah peron ${J.formatDurasi(langkah.transfer_menit)}`);
            if (langkah.tangga > 0) tambahan.push(`${langkah.tangga} tangga/JPO`);
            const sampai = `sampai ±${langkah.jam_turun}`;
            let jam = jalan && indeks === 0 ? langkah.jam_berangkat : `±${langkah.jam_berangkat}`;
            let judul;
            let keterangan;
            if (jalan) {
                judul = `Jalan kaki ke ${J.amankanHtml(langkah.turun_di)}`;
                keterangan = `dari ${J.amankanHtml(langkah.naik_di)} · ${sampai}`;
            } else if (ojek) {
                judul = `Naik ojek online ke ${J.amankanHtml(langkah.turun_di)}`;
                keterangan = `dari ${J.amankanHtml(langkah.naik_di)} · ${sampai}`;
            } else {
                jam = jamKendaraan(langkah, langkah.jam_berangkat);
                judul = J.amankanHtml(langkah.nama_line);
                keterangan = `Naik di <b>${J.amankanHtml(langkah.naik_di)}</b> → turun di <b>${J.amankanHtml(langkah.turun_di)}</b> · ${sampai}`;
                if (langkah.berikutnya.length) tambahan.push(`berikutnya ${langkah.berikutnya.map((item) => jamKendaraan(langkah, item)).join(", ")}`);
            }
            return `<li class="${jalan || ojek ? "jalan" : ""}" style="--warna-line:${langkah.warna}">
                <span class="ikon-langkah" aria-hidden="true">${J.IKON_MODA[langkah.moda] || "•"}</span>
                <div class="isi-langkah">
                    <strong><span class="jam-langkah">${jam}</span> ${judul}</strong>
                    <span>${keterangan}</span>
                    <span class="catatan-kecil">${J.formatDurasi(langkah.durasi_menit)} · ${J.formatAngka(langkah.jarak_km)} km${tambahan.length ? " · " + tambahan.join(" · ") : ""}</span>
                </div>
                ${jalan || ojek ? "" : J.lencanaKepadatan(langkah.kepadatan_maks)}
            </li>`;
        }).join("") + `<li class="selesai"><span class="ikon-langkah" aria-hidden="true">🏁</span><div class="isi-langkah"><strong>Tiba di ${J.amankanHtml(tahap.permintaan.nama_tujuan)}</strong><span class="catatan-kecil">±${data.waktu_tiba} · total ${J.formatDurasi(data.waktu_total_menit)}</span></div></li>`;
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
            jadwalkanCari(0);
            return;
        } else {
            alternatifAktif = indeks;
        }
        renderPilihanRute(hasilTerakhir);
        petaDigeser = false;
        renderPeta(hasilTerakhir, true);
        lengkapiGaris(hasilTerakhir);
        renderTabelPerjalanan(hasilTerakhir);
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
        const chip = kejadian.target.closest(".chip");
        if (!chip) return;
        tahapAktif = Number(chip.dataset.tahap);
        renderTahap();
    });
    document.querySelectorAll("[data-langkah]").forEach((tombol) => tombol.addEventListener("click", () => {
        langkahAktif = tombol.dataset.langkah;
        document.querySelectorAll("[data-langkah]").forEach((lain) => { lain.classList.toggle("aktif", lain === tombol); lain.setAttribute("aria-selected", String(lain === tombol)); });
        renderTahap();
    }));
    ["baseline", "ai", "jaringan", "tempat"].forEach((nama) => document.getElementById(`tampil-${nama}`).addEventListener("change", (kejadian) => peta.aturTampil(nama, kejadian.target.checked)));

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
            perbaruiTombolReset();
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
    aturTanggal(parameter.tanggal, parameter.hari);
    aturPrioritas(parameter.prioritas || "seimbang");
    elemen.saklarRamah.checked = parameter.ramah === "1";
    perbaruiNomorSinggah();
    aturModeWaktu(parameter.jam ? "atur" : "sekarang");
    jadwalkanCari(0);
})();
