(async () => {
    const J = JakaRoute;
    const elemen = {
        form: document.getElementById("form-rute"),
        sliderJam: document.getElementById("slider-jam"),
        labelJam: document.getElementById("label-jam"),
        labelPeriode: document.getElementById("label-periode"),
        presetJam: document.getElementById("preset-jam"),
        pilihanHari: document.getElementById("pilihan-hari"),
        pilihanWaktu: document.getElementById("pilihan-waktu"),
        grupAturJam: document.getElementById("grup-atur-jam"),
        infoSekarang: document.getElementById("info-sekarang"),
        pilihPrioritas: document.getElementById("pilih-prioritas"),
        saklarRamah: document.getElementById("saklar-ramah"),
        saklarAturUrutan: document.getElementById("saklar-atur-urutan"),
        grupAturUrutan: document.getElementById("grup-atur-urutan"),
        tombolTukar: document.getElementById("tombol-tukar"),
        tombolTambahSinggah: document.getElementById("tombol-tambah-singgah"),
        daftarSinggah: document.getElementById("daftar-singgah"),
        pilihanTahap: document.getElementById("pilihan-tahap"),
        pilihanRute: document.getElementById("pilihan-rute"),
        kartuOptimasi: document.getElementById("kartu-optimasi"),
        keadaanKosong: document.getElementById("keadaan-kosong"),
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
    let hariAktif = "hari_kerja";
    let modeWaktu = "sekarang";
    const pemilihSinggah = [];

    const peta = PetaJakaRoute.buat("peta", jaringan, { tombolPopup: true, tombolSinggah: true, saatTemaBerubah: () => hasilTerakhir && renderPeta(hasilTerakhir, false) });
    const pilihAsal = J.buatPilihSimpul(document.querySelector('[data-target="asal"]'), daftarTitikMaster, () => jadwalkanCari(0));
    const pilihTujuan = J.buatPilihSimpul(document.querySelector('[data-target="tujuan"]'), daftarTitikMaster, () => jadwalkanCari(0));

    elemen.presetJam.innerHTML = jaringan.jam_preset.map((item) => `<button type="button" class="chip" role="radio" data-jam="${item.jam}">${item.label}</button>`).join("");
    elemen.pilihPrioritas.innerHTML = Object.entries(jaringan.preset_prioritas).map(([kode, item]) => `<option value="${kode}">${J.amankanHtml(item.label)}</option>`).join("");

    function aturChip(wadah, atribut, nilai) {
        wadah.querySelectorAll(".chip").forEach((chip) => {
            const aktif = chip.dataset[atribut] === String(nilai);
            chip.classList.toggle("aktif", aktif);
            chip.setAttribute("aria-checked", String(aktif));
        });
    }

    function aturPrioritas(kode) {
        const valid = jaringan.preset_prioritas[kode] ? kode : kode === "terlengang" ? "paling_sepi" : "seimbang";
        elemen.pilihPrioritas.value = valid;
        document.getElementById("keterangan-prioritas").textContent = jaringan.preset_prioritas[valid].keterangan;
    }

    function aturHari(kode) {
        hariAktif = kode;
        aturChip(elemen.pilihanHari, "hari", kode);
    }

    function waktuJakarta() {
        const bagian = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Jakarta", hour: "2-digit", minute: "2-digit", weekday: "short", hourCycle: "h23" }).formatToParts(new Date()).map((item) => [item.type, item.value]));
        const jam = Number(bagian.hour) + Number(bagian.minute) / 60;
        return { jam, akhirPekan: bagian.weekday === "Sat" || bagian.weekday === "Sun" };
    }

    function aturModeWaktu(mode) {
        modeWaktu = mode;
        aturChip(elemen.pilihanWaktu, "waktu", mode);
        elemen.grupAturJam.hidden = mode !== "atur";
        perbaruiInfoSekarang();
        perbaruiJam();
    }

    function perbaruiInfoSekarang() {
        if (modeWaktu !== "sekarang") {
            elemen.infoSekarang.textContent = "";
            return;
        }
        const sekarang = waktuJakarta();
        elemen.infoSekarang.textContent = `Pukul ${J.formatJam(sekarang.jam)} WIB · ${sekarang.akhirPekan ? "akhir pekan" : "hari kerja"} · ${J.labelPeriode(sekarang.jam)}`;
    }

    function tampilkanError(pesan) {
        elemen.pesanError.textContent = pesan;
        elemen.pesanError.hidden = !pesan;
    }

    function labelPeriodeHari(jam) {
        if (hariAktif === "akhir_pekan") return jam >= 21 || jam < 5 ? "Akhir pekan · malam sepi" : "Akhir pekan · tanpa arus pekerja kantoran, ramai siang–sore";
        return J.labelPeriode(jam);
    }

    function jamDanHari() {
        if (modeWaktu === "sekarang") {
            const sekarang = waktuJakarta();
            return { jam: Math.round(sekarang.jam * 4) / 4 % 24, hari: sekarang.akhirPekan ? "akhir_pekan" : "hari_kerja" };
        }
        return { jam: Number(elemen.sliderJam.value), hari: hariAktif };
    }

    async function perbaruiJam(muatKepadatan = true) {
        const jam = Number(elemen.sliderJam.value);
        elemen.labelJam.textContent = J.formatJam(jam);
        elemen.labelPeriode.textContent = labelPeriodeHari(jam);
        elemen.presetJam.querySelectorAll(".chip").forEach((chip) => {
            const aktif = Number(chip.dataset.jam) === jam;
            chip.classList.toggle("aktif", aktif);
            chip.setAttribute("aria-checked", String(aktif));
        });
        if (muatKepadatan) {
            const waktu = jamDanHari();
            try {
                const data = await J.ambilJson(`/api/kepadatan?jam=${waktu.jam}&kategori_hari=${waktu.hari}`);
                peta.perbaruiKepadatan(data.simpul);
            } catch (galat) {
                tampilkanError(galat.message);
            }
        }
    }

    function tambahSinggah(kode = null, cari = true) {
        if (pemilihSinggah.length >= jaringan.batas_titik_singgah) {
            tampilkanError(`Maksimal ${jaringan.batas_titik_singgah} titik singgah.`);
            return;
        }
        const nomor = pemilihSinggah.length + 1;
        const li = document.createElement("li");
        li.className = "baris-singgah";
        li.innerHTML = `
            <span class="nomor-singgah" aria-hidden="true">${nomor}</span>
            <div class="pilih-simpul">
                <input class="isian" type="text" placeholder="Mampir ke… Contoh: Universitas Indonesia" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-label="Titik singgah ${nomor}">
                <ul class="daftar-pilihan" role="listbox" hidden></ul>
            </div>
            <div class="aksi-singgah">
                <button type="button" class="tombol-ikon" data-geser="-1" aria-label="Naikkan urutan" title="Naikkan">↑</button>
                <button type="button" class="tombol-ikon" data-geser="1" aria-label="Turunkan urutan" title="Turunkan">↓</button>
                <button type="button" class="tombol-ikon" data-hapus aria-label="Hapus singgah" title="Hapus">✕</button>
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
            pemilih.input.setAttribute("aria-label", `Titik singgah ${indeks + 1}`);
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

    function aturKeadaanKosong(kosong) {
        elemen.keadaanKosong.hidden = !kosong;
        if (kosong) {
            elemen.hasil.hidden = true;
            hasilTerakhir = null;
            ["ai", "baseline", "penanda"].forEach((nama) => peta.hapusRute(nama));
        }
    }

    function jadwalkanCari(jeda = 250) {
        clearTimeout(pengatur);
        if (!pilihAsal.ambil() || !pilihTujuan.ambil()) {
            aturKeadaanKosong(true);
            return;
        }
        pengatur = setTimeout(cariRute, jeda);
    }

    function simpanKeUrl(titik) {
        const waktu = jamDanHari();
        const parameter = new URLSearchParams({ asal: titik[0], tujuan: titik[titik.length - 1], prioritas: elemen.pilihPrioritas.value, ramah: elemen.saklarRamah.checked ? "1" : "0" });
        if (modeWaktu === "atur") {
            parameter.set("jam", String(waktu.jam));
            parameter.set("hari", waktu.hari);
        }
        if (titik.length > 2) parameter.set("singgah", titik.slice(1, -1).join("|"));
        if (titik.length > 3 && elemen.saklarAturUrutan.checked) parameter.set("atur", "1");
        history.replaceState(null, "", `?${parameter}`);
    }

    async function cariRute() {
        const titik = daftarTitik();
        if (!titik[0] || !titik[titik.length - 1]) {
            aturKeadaanKosong(true);
            return;
        }
        if (titik.some((kode, indeks) => indeks > 0 && kode === titik[indeks - 1])) {
            tampilkanError("Dua titik berurutan tidak boleh sama.");
            return;
        }
        tampilkanError("");
        aturKeadaanKosong(false);
        const nomor = ++nomorPermintaan;
        const waktu = jamDanHari();
        elemen.hasil.classList.add("memuat");
        try {
            const hasil = await J.kirimJson("/api/rute", {
                asal: titik[0],
                tujuan: titik[titik.length - 1],
                singgah: titik.slice(1, -1),
                jam: waktu.jam,
                kategori_hari: waktu.hari,
                berangkat_sekarang: modeWaktu === "sekarang",
                prioritas: elemen.pilihPrioritas.value,
                ramah_disabilitas: elemen.saklarRamah.checked,
                atur_urutan: titik.length > 3 && elemen.saklarAturUrutan.checked,
            });
            if (nomor !== nomorPermintaan) return;
            hasilTerakhir = hasil;
            tahapAktif = 0;
            alternatifAktif = null;
            render(hasil);
            simpanKeUrl(titik);
        } catch (galat) {
            if (nomor === nomorPermintaan) tampilkanError(galat.message);
        } finally {
            if (nomor === nomorPermintaan) elemen.hasil.classList.remove("memuat");
        }
    }

    function daftarDetailTahap(hasil) {
        return hasil.detail_tahap || [hasil];
    }

    function render(hasil) {
        elemen.hasil.hidden = false;
        renderPeta(hasil, true);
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
            return { kode: item.kode, lat: item.lat, lng: item.lng, label: awal ? "A" : akhir ? (sama ? "A" : "B") : String(indeks), kelas: awal || sama ? "asal" : akhir ? "tujuan" : "singgah", judul: `${awal ? "Asal" : akhir ? "Tujuan" : `Singgah ${indeks}`}: ${item.nama}`, permanen: true };
        }).filter((item, indeks, semua) => indeks === semua.findIndex((lain) => lain.kode === item.kode && lain.label === item.label));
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

    function renderLencana(hasil) {
        const ml = hasil.prediksi_ml || {};
        const live = hasil.lalu_lintas_live || {};
        const wadah = document.getElementById("lencana-ml");
        const p = hasil.permintaan;
        const periode = p.akhir_pekan ? "Akhir Pekan" : p.periode.startsWith("jam sibuk") ? "Jam Sibuk" : "Jam Normal";
        const level = hasil.total.kepadatan_level;
        const kelas = J.tingkatKepadatan({ Sepi: 0, Lengang: 0, Sedang: 60, Padat: 90 }[level]).kelas;
        const chipMl = ml.aktif
            ? `<span class="chip-ml ${kelas}"><span class="label-ml">Prediksi ML</span> (${periode}, ${J.amankanHtml(p.jam_teks)}): Kepadatan <strong>${J.amankanHtml(level)}</strong> • Akurasi model ${J.formatAngka(ml.akurasi_level_persen)}% · ${J.amankanHtml((ml.model_kepadatan || "").replace(" (Gradient Boosting)", ""))}</span>`
            : "";
        let chipLive = "";
        if (live.aktif) chipLive = `<span class="chip-ml live"><span class="label-ml">Live</span> Lalu lintas jalan dari ${J.amankanHtml(live.sumber)} · diperbarui ${J.amankanHtml(live.diperbarui)} WIB</span>`;
        wadah.innerHTML = chipMl + chipLive;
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
                ${J.lencanaLevel(item.kepadatan.level)}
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
            penjelasan = `<p>${opt.urutan_berubah ? "JakaRoute mengubah urutan mampirmu" : "Urutan yang kamu masukkan sudah yang tercepat"}: ${hasil.titik.map((titik) => `<strong>${J.amankanHtml(titik.nama)}</strong>`).join(" → ")}.</p>
                <p class="catatan-kecil">Urutan dicari dengan Simulated Annealing (${J.formatAngka(opt.jumlah_iterasi_sa, 0)} percobaan) dan ${opt.sama_dengan_brute_force ? `sudah dicek dengan memeriksa semua ${J.formatAngka(opt.jumlah_urutan_dicek_brute_force, 0)} kemungkinan urutan: hasilnya sama, jadi ini urutan terbaik.` : "hampir sama dengan urutan terbaik dari pemeriksaan semua kemungkinan."} Jam berangkat tiap tahap ikut bergeser sesuai perkiraan tiba.</p>`;
        } else {
            penjelasan = `<p>Rute disusun berurutan: ${hasil.titik.map((titik) => `<strong>${J.amankanHtml(titik.nama)}</strong>`).join(" → ")}. Jam berangkat tiap tahap otomatis digeser sesuai perkiraan tiba di tahap sebelumnya.</p>`;
        }
        const waktuBerangkat = hasil.waktu_berangkat && hasil.waktu_berangkat.sekarang ? `berangkat sekarang (${p.jam_teks})` : `${J.amankanHtml(p.kategori_hari)} ${p.jam_teks}`;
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

    function barisDariLangkah(daftarLangkah) {
        return daftarLangkah.map((langkah, indeks) => ({
            nomor: indeks + 1,
            rute: `${langkah.naik_di} → ${langkah.turun_di}`,
            moda: namaModaLangkah(langkah),
            waktu: langkah.durasi_menit + langkah.tunggu_menit + langkah.transfer_menit,
            level: langkah.line === "JALAN" || langkah.line === "OJEK" ? null : J.tingkatKepadatan(langkah.kepadatan_maks).label,
            catatan: langkah.line === "OJEK" ? `termasuk ±${J.formatDurasi(langkah.tunggu_menit)} menunggu pengemudi` : "",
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
            <thead><tr><th class="angka">Tahap</th><th>Asal → Tujuan</th><th>Moda / Koridor</th><th class="angka">Estimasi waktu</th><th>Status kepadatan ML</th></tr></thead>
            <tbody>${baris.map((item) => `<tr>
                <td class="angka"><span class="nomor-urut">${item.nomor}</span></td>
                <td><strong>${J.amankanHtml(item.rute)}</strong>${item.catatan ? `<span class="catatan-kecil blok">${J.amankanHtml(item.catatan)}</span>` : ""}</td>
                <td>${J.amankanHtml(item.moda)}</td>
                <td class="angka">${J.formatDurasi(item.waktu)}</td>
                <td>${item.level ? J.lencanaLevel(item.level) : '<span class="catatan-kecil">—</span>'}</td>
            </tr>`).join("")}</tbody>
            <tfoot><tr><td></td><td><strong>Total</strong></td><td>${J.formatAngka(total.jarak_km)} km · ${total.transit}× transit · ${J.formatRupiah(total.tarif)}</td><td class="angka"><strong>${J.formatDurasi(total.waktu_menit)}</strong></td><td>${J.lencanaLevel(total.kepadatan_level)}</td></tr></tfoot>`;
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
        daftar.innerHTML = data.langkah.map((langkah) => {
            const jalan = langkah.line === "JALAN";
            const ojek = langkah.line === "OJEK";
            const tambahan = [];
            if (langkah.tunggu_menit > 0) tambahan.push(`${ojek ? "menunggu pengemudi" : "tunggu"} ±${J.formatDurasi(langkah.tunggu_menit)}`);
            if (langkah.transfer_menit > 0) tambahan.push(`pindah peron ${J.formatDurasi(langkah.transfer_menit)}`);
            if (langkah.tangga > 0) tambahan.push(`${langkah.tangga} tangga/JPO`);
            let judul;
            let keterangan;
            if (jalan) {
                judul = `Jalan kaki ke ${J.amankanHtml(langkah.turun_di)}`;
                keterangan = `dari ${J.amankanHtml(langkah.naik_di)}`;
            } else if (ojek) {
                judul = `Naik ojek online ke ${J.amankanHtml(langkah.turun_di)}`;
                keterangan = `dari ${J.amankanHtml(langkah.naik_di)} · waktu tempuh mengikuti kondisi jalan`;
            } else {
                judul = J.amankanHtml(langkah.nama_line);
                keterangan = `Naik di <b>${J.amankanHtml(langkah.naik_di)}</b> → turun di <b>${J.amankanHtml(langkah.turun_di)}</b>`;
            }
            return `<li class="${jalan || ojek ? "jalan" : ""}" style="--warna-line:${langkah.warna}">
                <span class="ikon-langkah" aria-hidden="true">${J.IKON_MODA[langkah.moda] || "•"}</span>
                <div class="isi-langkah">
                    <strong>${judul}</strong>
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
        renderPeta(hasilTerakhir, true);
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

    document.getElementById("contoh-rute").addEventListener("click", (kejadian) => {
        const chip = kejadian.target.closest(".chip");
        if (!chip) return;
        hapusSemuaSinggah();
        pilihAsal.atur(chip.dataset.asal);
        pilihTujuan.atur(chip.dataset.tujuan);
        (chip.dataset.singgah || "").split(",").filter(Boolean).forEach((kode) => tambahSinggah(kode, false));
        elemen.saklarAturUrutan.checked = chip.dataset.atur === "1";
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
    ["baseline", "ai", "jaringan"].forEach((nama) => document.getElementById(`tampil-${nama}`).addEventListener("change", (kejadian) => peta.aturTampil(nama, kejadian.target.checked)));

    elemen.pilihanWaktu.addEventListener("click", (kejadian) => {
        const chip = kejadian.target.closest(".chip");
        if (!chip) return;
        aturModeWaktu(chip.dataset.waktu);
        jadwalkanCari(0);
    });
    elemen.presetJam.addEventListener("click", (kejadian) => {
        const chip = kejadian.target.closest(".chip");
        if (!chip) return;
        elemen.sliderJam.value = chip.dataset.jam;
        perbaruiJam();
        jadwalkanCari(0);
    });
    elemen.pilihanHari.addEventListener("click", (kejadian) => {
        const chip = kejadian.target.closest(".chip");
        if (!chip) return;
        aturHari(chip.dataset.hari);
        perbaruiJam();
        jadwalkanCari(0);
    });
    elemen.sliderJam.addEventListener("input", () => { perbaruiJam(); jadwalkanCari(); });
    elemen.pilihPrioritas.addEventListener("change", () => { aturPrioritas(elemen.pilihPrioritas.value); jadwalkanCari(0); });
    elemen.saklarRamah.addEventListener("change", () => jadwalkanCari(0));
    elemen.saklarAturUrutan.addEventListener("change", () => jadwalkanCari(0));
    elemen.tombolTambahSinggah.addEventListener("click", () => tambahSinggah());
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
    setInterval(perbaruiInfoSekarang, 30000);

    const parameter = J.bacaParameterUrl();
    const kodeValid = (kode) => Boolean(kode) && (daftarTitikMaster.some((titik) => titik.id === kode) || Boolean(J.titikDariKodeOsm(kode)));
    const pecahSinggah = (teks) => (teks.includes("|") || teks.includes("osm:") ? teks.split("|") : teks.split(","));
    if (kodeValid(parameter.asal)) pilihAsal.atur(parameter.asal);
    if (kodeValid(parameter.tujuan)) pilihTujuan.atur(parameter.tujuan);
    pecahSinggah(parameter.singgah || "").filter(kodeValid).slice(0, jaringan.batas_titik_singgah).forEach((kode) => tambahSinggah(kode, false));
    elemen.saklarAturUrutan.checked = parameter.atur === "1";
    if (parameter.jam && !Number.isNaN(Number(parameter.jam))) elemen.sliderJam.value = parameter.jam;
    aturHari(parameter.hari === "akhir_pekan" ? "akhir_pekan" : "hari_kerja");
    aturPrioritas(parameter.prioritas || "seimbang");
    elemen.saklarRamah.checked = parameter.ramah === "1";
    perbaruiNomorSinggah();
    aturModeWaktu(parameter.jam ? "atur" : "sekarang");
    jadwalkanCari(0);
})();
