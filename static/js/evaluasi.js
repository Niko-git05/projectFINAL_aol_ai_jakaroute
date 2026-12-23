(async () => {
    const J = JakaRoute;
    const BATAS_HAMPIR_TEPAT = 5;
    const DURASI_BUKA_AMPLOP = 560;
    const BATAS_JAM = 10;
    const ikon = (isi) => J.gambarIkon(isi);
    const IKON = {
        tepat: '<circle cx="12" cy="12" r="9"/><path d="m8 12.3 2.8 2.8L16.2 9.5"/>',
        orang: '<circle cx="9" cy="8" r="3.2"/><path d="M3 19.5c0-3.3 2.7-5.5 6-5.5s6 2.2 6 5.5M15.5 5.2a3.2 3.2 0 0 1 0 5.8M17.5 14.4c2.1.7 3.5 2.6 3.5 5.1"/>',
        jam: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.2V12l3.2 2"/>',
        peta: '<path d="m3 6.5 6-2.6 6 2.6 6-2.6v13.6l-6 2.6-6-2.6-6 2.6z"/><path d="M9 3.9v13.6M15 6.5v13.6"/>',
        daftar: '<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>',
        sasaran: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="0.8"/>',
        pena: '<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
    };
    const HARI = new Intl.DateTimeFormat("id-ID", { weekday: "long", day: "numeric", month: "short", timeZone: "UTC" });
    const elemen = Object.fromEntries([
        "grid-kpi", "ajakan-riwayat", "panel-grafik", "panel-tabel", "hapus-riwayat", "unduh-csv", "ringkas-riwayat",
        "grafik-skenario", "peringkat-hemat", "tabel-skenario", "buka-amplop", "dialog-uji", "tutup-uji",
        "grid-kpi-uji", "grafik-uji", "peringkat-uji", "tabel-uji",
    ].map((id) => [id, document.getElementById(id)]));
    let alamatCsv = null;
    let data = null;

    const kapan = (tunda) => `${tunda.besok ? "besok " : ""}${tunda.jam}`;
    const bisaDibandingkan = (baris) => !baris.tunda_standar;
    const namaRute = (baris) => `${J.amankanHtml(baris.asal)} → ${J.amankanHtml(baris.tujuan)}`;
    const tautanSkenario = (skenario) => `/?asal=${skenario.asal}&tujuan=${skenario.tujuan}&jam=${skenario.jam}&prioritas=${skenario.prioritas}&ramah=${skenario.ramah_disabilitas ? 1 : 0}&hari=${skenario.akhir_pekan ? "akhir_pekan" : "hari_kerja"}`;

    function kartuKpi(daftar) {
        return daftar.filter(Boolean).map((item) => `<article class="kartu kartu-kpi"><span class="ikon-bulat">${ikon(item.ikon)}</span><span class="label-kpi">${item.label}</span><div class="nilai-kpi">${item.nilai}</div>${item.persen !== undefined ? `<div class="meter-kpi" aria-hidden="true"><span style="width: ${Number(item.persen)}%"></span></div>` : ""}<p>${item.catatan}</p></article>`).join("");
    }

    function kartuAkurasi(label, persen, jelaskan, gambar) {
        if (persen === null || persen === undefined) return null;
        const teks = Number(persen).toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
        return { ikon: gambar, label, nilai: `${teks}%`, persen, catatan: `Sekitar <strong>${J.formatAngka(persen, 0)} dari 100 kali</strong>, ${jelaskan}` };
    }

    function barisRiwayat() {
        return RiwayatJakaRoute.ambil().map((item, indeks) => ({
            ...item,
            nomor: indeks + 1,
            tujuan: item.singgah > 0 ? `${item.singgah} tujuan → ${item.tujuan}` : item.tujuan,
            tautan: `/?${item.parameter}`,
            waktu: `${HARI.format(new Date(`${item.tanggal}T00:00:00Z`))}, ${item.jam}`,
            hemat_waktu_menit: item.baseline_waktu - item.ai_waktu,
            hemat_waktu_persen: item.baseline_waktu ? ((item.baseline_waktu - item.ai_waktu) / item.baseline_waktu) * 100 : 0,
        }));
    }

    function barisUji() {
        return data.skenario.map((baris, indeks) => ({
            ...baris,
            nomor: indeks + 1,
            tautan: tautanSkenario(data.daftar_skenario[indeks]),
            waktu: `${baris.kategori_hari} ${baris.jam}`,
            keterangan: baris.fokus,
        }));
    }

    function ketepatanRiwayat() {
        const tercatat = RiwayatJakaRoute.ambil().filter((item) => item.sebenarnya && !item.tunda_ai);
        const selisih = tercatat.map((item) => Math.abs(item.sebenarnya - item.ai_waktu));
        return {
            jumlah: tercatat.length,
            rata: selisih.reduce((total, nilai) => total + nilai, 0) / (tercatat.length || 1),
            dekat: selisih.filter((nilai) => Math.round(nilai) <= BATAS_HAMPIR_TEPAT).length,
        };
    }

    function renderKpiRiwayat(daftar) {
        const banding = daftar.filter(bisaDibandingkan);
        const hemat = banding.map((baris) => baris.hemat_waktu_menit);
        const rata = hemat.reduce((total, nilai) => total + nilai, 0) / (hemat.length || 1);
        const cepat = hemat.filter((nilai) => nilai > 0.5).length;
        const lama = hemat.filter((nilai) => nilai < -0.5).length;
        const tepat = ketepatanRiwayat();
        elemen["grid-kpi"].innerHTML = kartuKpi([
            { ikon: IKON.daftar, label: "Perjalanan dicari", nilai: `${daftar.length}`, catatan: "Tersimpan di perangkat ini saja, paling banyak 30 perjalanan terakhir." },
            banding.length
                ? { ikon: IKON.jam, label: "Rata-rata waktu dihemat", nilai: rata < 0 ? `+${J.formatDurasi(-rata)}` : J.formatDurasi(rata), catatan: `Dibanding rute standar. Lebih cepat di ${cepat} dari ${banding.length} perjalanan${lama ? `, ${lama} lebih lama karena dipilih jalur yang lebih sepi atau lebih sedikit pindah` : ""}.` }
                : { ikon: IKON.jam, label: "Rata-rata waktu dihemat", nilai: "–", catatan: "Rute standar di perjalananmu baru bisa berangkat besok pagi, jadi belum bisa dibandingkan." },
            tepat.jumlah
                ? { ikon: IKON.sasaran, label: "Perkiraan meleset rata-rata", nilai: J.formatDurasi(tepat.rata), catatan: `Dari ${tepat.jumlah} perjalanan yang kamu catat, ${tepat.dekat} selisihnya ${BATAS_HAMPIR_TEPAT} menit atau kurang.` }
                : { ikon: IKON.sasaran, label: "Perkiraan meleset rata-rata", nilai: "–", catatan: "Isi kolom <strong>Waktu sebenarnya</strong> di tabel bawah setelah kamu sampai." },
        ]);
    }

    function renderGrafik(daftar, idGrafik, idPeringkat, teksKosong) {
        const tertinggi = Math.max(1, ...daftar.flatMap((baris) => [baris.baseline_waktu, baris.ai_waktu]));
        const tinggi = (menit) => `--tinggi:${((menit / tertinggi) * 100).toFixed(1)}%`;
        elemen[idGrafik].innerHTML = daftar.map((baris) => `<li><a href="${J.amankanHtml(baris.tautan)}" aria-label="${namaRute(baris)}, ${J.amankanHtml(baris.waktu)}. Rute standar ${J.formatDurasi(baris.baseline_waktu)}, JakaRoute ${J.formatDurasi(baris.ai_waktu)}">
                <span class="kolom" style="${tinggi(baris.baseline_waktu)}"></span><span class="kolom utama" style="${tinggi(baris.ai_waktu)}"></span>
                <span class="petunjuk-kolom" aria-hidden="true"><strong>${namaRute(baris)}</strong><span>${J.amankanHtml(baris.waktu)}</span><span>Rute standar ${J.formatDurasi(baris.baseline_waktu)}</span><span>JakaRoute ${J.formatDurasi(baris.ai_waktu)}</span></span>
            </a><span class="kode" aria-hidden="true">${baris.nomor}</span></li>`).join("");
        const teratas = daftar.filter((baris) => baris.hemat_waktu_menit > 0.5).sort((a, b) => b.hemat_waktu_menit - a.hemat_waktu_menit).slice(0, 5);
        const terbesar = teratas.length ? teratas[0].hemat_waktu_menit : 1;
        elemen[idPeringkat].innerHTML = teratas.length ? teratas.map((baris) => `<li class="utama">
            <a href="${J.amankanHtml(baris.tautan)}">${namaRute(baris)}</a><span class="nilai-batang">${J.formatDurasi(baris.hemat_waktu_menit)}</span>
            <span class="batang" aria-hidden="true" style="--lebar:${((baris.hemat_waktu_menit / terbesar) * 100).toFixed(1)}%"></span>
        </li>`).join("") : `<li class="teks-kedua">${teksKosong}</li>`;
    }

    function teksHemat(baris) {
        if (baris.tunda_standar) return `<span class="teks-kedua">–</span><span class="catatan-kecil blok">Tidak dibandingkan</span>`;
        const hemat = baris.hemat_waktu_menit;
        if (hemat > 0.5) return `<strong class="teks-hemat">${J.formatDurasi(hemat)}</strong><span class="catatan-kecil blok">${J.formatAngka(baris.hemat_waktu_persen)}% lebih cepat</span>`;
        if (hemat < -0.5) return `<span class="teks-kedua">+${J.formatDurasi(-hemat)}</span><span class="catatan-kecil blok">${baris.turun_kepadatan_persen > 0 ? `${J.formatAngka(baris.turun_kepadatan_persen, 0)}% lebih sepi` : "lebih lama dari rute standar"}</span>`;
        return `<span class="teks-kedua">${baris.moda_ai === baris.moda_baseline ? "Rute sama" : "Sama cepat"}</span>`;
    }

    function selStandar(baris) {
        if (baris.tunda_standar) return `<strong class="teks-kedua">–</strong><span class="catatan-kecil blok">Baru jalan ${kapan(baris.tunda_standar)} · ${J.amankanHtml(baris.moda_baseline)}</span>`;
        return `<strong>${J.formatDurasi(baris.baseline_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_baseline)}</span>`;
    }

    function hasilSelisih(item) {
        if (!item.sebenarnya) return { teks: "Sudah sampai? Isi lama perjalananmu.", kelas: "" };
        const selisih = Math.round(item.sebenarnya - item.ai_waktu);
        if (selisih === 0) return { teks: "Tepat sesuai perkiraan", kelas: "tepat" };
        const arah = selisih > 0 ? "lebih lama" : "lebih cepat";
        const besar = Math.abs(selisih);
        if (besar <= BATAS_HAMPIR_TEPAT) return { teks: `Hampir tepat, ${besar} menit ${arah}`, kelas: "tepat" };
        return { teks: `${J.formatDurasi(besar)} ${arah} dari perkiraan`, kelas: "meleset" };
    }

    function selSebenarnya(baris) {
        if (baris.tunda_ai) return `<td data-label="Waktu sebenarnya"><span class="catatan-kecil">Tidak dinilai, karena perkiraannya termasuk menunggu kendaraan sampai ${kapan(baris.tunda_ai)}.</span></td>`;
        const hasil = hasilSelisih(baris);
        const total = Number(baris.sebenarnya) || 0;
        const jam = total >= 60 ? Math.floor(total / 60) : "";
        const menit = total ? total % 60 : "";
        const id = Number(baris.id);
        return `<td data-label="Waktu sebenarnya (isi sendiri)"><div class="isian-waktu">
            <div class="kotak-menit" role="group" aria-label="Lama sebenarnya ${namaRute(baris)}">${ikon(IKON.pena)}
                <input type="number" inputmode="numeric" min="0" max="${BATAS_JAM}" step="1" placeholder="0" value="${jam}" data-id="${id}" data-bagian="jam" aria-label="Jam, boleh dikosongkan"><span>jam</span>
                <input type="number" inputmode="numeric" min="0" max="59" step="1" placeholder="00" value="${menit}" data-id="${id}" data-bagian="menit" aria-label="Menit, 0 sampai 59"><span>menit</span>
            </div>
            <span class="hasil-selisih ${hasil.kelas}">${hasil.teks}</span>
        </div></td>`;
    }

    function bacaIsian(isian) {
        const teks = isian.value.trim();
        if (teks === "") return null;
        const angka = Math.floor(Number(teks));
        return Number.isFinite(angka) && angka >= 0 ? angka : null;
    }

    function ambilTotalMenit(kotak) {
        const isianJam = kotak.querySelector('[data-bagian="jam"]');
        const isianMenit = kotak.querySelector('[data-bagian="menit"]');
        let jam = bacaIsian(isianJam);
        let menit = bacaIsian(isianMenit);
        if (jam === null && menit === null) return null;
        jam = jam || 0;
        menit = menit || 0;
        if (menit > 59) {
            jam += Math.floor(menit / 60);
            menit %= 60;
        }
        const total = jam * 60 + menit;
        if (total < 1 || total > BATAS_JAM * 60) {
            isianJam.value = "";
            isianMenit.value = "";
            return null;
        }
        isianJam.value = jam ? jam : "";
        isianMenit.value = menit;
        return total;
    }

    function renderTabel(daftar, idTabel, riwayat) {
        elemen[idTabel].innerHTML = `
            <thead><tr><th>Perjalanan</th><th>Rute standar</th><th>Rute JakaRoute</th>${riwayat ? '<th>Waktu sebenarnya <span class="catatan-kecil blok">isi sendiri</span></th>' : ""}<th class="angka">Waktu dihemat</th></tr></thead>
            <tbody>${daftar.map((baris) => `<tr>
                <td><strong>${baris.nomor}</strong> · <a href="${J.amankanHtml(baris.tautan)}">${namaRute(baris)}</a><span class="catatan-kecil blok">${[baris.waktu, baris.keterangan].filter(Boolean).map(J.amankanHtml).join(" · ")}</span></td>
                <td data-label="Rute standar">${selStandar(baris)}</td>
                <td data-label="Rute JakaRoute"><strong>${J.formatDurasi(baris.ai_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_ai)}</span></td>
                ${riwayat ? selSebenarnya(baris) : ""}
                <td class="angka" data-label="Waktu dihemat">${teksHemat(baris)}</td>
            </tr>`).join("")}</tbody>`;
    }

    function renderAjakanIsi() {
        const tepat = ketepatanRiwayat();
        const adaTunda = RiwayatJakaRoute.ambil().some((item) => item.tunda_ai);
        const catatanTunda = adaTunda ? '<span class="catatan-kecil blok">Perjalanan yang perkiraannya termasuk menunggu kendaraan sampai pagi tidak dinilai.</span>' : "";
        const isi = tepat.jumlah
            ? "<strong>Terima kasih sudah mencatat.</strong> Isi juga perjalanan lainnya di kolom <strong>Waktu sebenarnya</strong> agar ketepatan perkiraan JakaRoute makin teliti."
            : "<strong>Bantu nilai ketepatan JakaRoute.</strong> Setelah sampai, isi kolom <strong>Waktu sebenarnya</strong> dengan lama perjalananmu dalam menit. Selisihnya dengan perkiraan langsung muncul.";
        elemen["ringkas-riwayat"].innerHTML = `<span class="ikon-ajakan">${ikon(IKON.pena)}</span><p>${isi}${catatanTunda}</p>`;
    }

    function perbaruiCsv(daftar) {
        if (alamatCsv) URL.revokeObjectURL(alamatCsv);
        const aman = (nilai) => `"${String(nilai ?? "").replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`;
        const isi = [["asal", "tujuan", "tanggal", "jam", "menit_rute_standar", "menit_jakaroute", "menit_sebenarnya", "rute_standar", "rute_jakaroute", "catatan"], ...daftar.map((baris) => [
            baris.asal, baris.tujuan, baris.tanggal, baris.jam,
            baris.tunda_standar ? "" : baris.baseline_waktu.toFixed(1), baris.ai_waktu.toFixed(1), baris.sebenarnya, baris.moda_baseline, baris.moda_ai,
            [baris.tunda_standar ? `rute standar baru jalan ${kapan(baris.tunda_standar)}` : "", baris.tunda_ai ? `JakaRoute menunggu sampai ${kapan(baris.tunda_ai)}` : ""].filter(Boolean).join("; "),
        ])];
        alamatCsv = URL.createObjectURL(new Blob(["\ufeff" + isi.map((baris) => baris.map(aman).join(",")).join("\r\n")], { type: "text/csv" }));
        elemen["unduh-csv"].href = alamatCsv;
    }

    function renderRiwayat() {
        const daftar = barisRiwayat();
        const banding = daftar.filter(bisaDibandingkan);
        elemen["ajakan-riwayat"].hidden = daftar.length > 0;
        elemen["grid-kpi"].hidden = !daftar.length;
        elemen["panel-grafik"].hidden = !banding.length;
        elemen["panel-tabel"].hidden = !daftar.length;
        if (!daftar.length) return;
        renderKpiRiwayat(daftar);
        if (banding.length) renderGrafik(banding, "grafik-skenario", "peringkat-hemat", "Rute standar sudah yang terbaik di semua perjalananmu.");
        renderTabel(daftar, "tabel-skenario", true);
        renderAjakanIsi();
        perbaruiCsv(daftar);
    }

    function renderUji() {
        const kpi = data.kpi;
        elemen["grid-kpi-uji"].innerHTML = kartuKpi([
            kartuAkurasi("Saran rute yang tepat", kpi.akurasi_keputusan_persen, "JakaRoute benar menentukan kapan perlu pindah rute dan kapan rute standar sudah cukup.", IKON.tepat),
            kartuAkurasi("Tebakan kepadatan KRL yang tepat", kpi.akurasi_ml_persen, "tebakan Sepi, Sedang, atau Padat sesuai dengan kondisi saat diuji.", IKON.orang),
            { ikon: IKON.jam, label: "Rata-rata waktu dihemat", nilai: J.formatDurasi(kpi.rata_hemat_menit), catatan: `Per perjalanan uji dibanding rute standar. Lebih cepat di ${kpi.jumlah_skenario_lebih_cepat} dari ${kpi.jumlah_skenario} perjalanan${kpi.jumlah_skenario_lebih_lama ? `, ${kpi.jumlah_skenario_lebih_lama} lebih lama karena dipilih jalur yang lebih sepi` : ""}, sisanya sama.` },
            { ikon: IKON.peta, label: "Cakupan Jabodetabek", nilai: `${kpi.jumlah_simpul} titik`, catatan: `Stasiun, halte, dan terminal di ${kpi.jumlah_wilayah} kota dan kabupaten, dilayani ${kpi.jumlah_lin} jalur KRL, MRT, LRT, dan bus.` },
        ]);
        const daftar = barisUji();
        renderGrafik(daftar, "grafik-uji", "peringkat-uji", "Rute standar sudah yang terbaik di semua perjalanan uji.");
        renderTabel(daftar, "tabel-uji", false);
    }

    async function muatUji() {
        if (data) return;
        try {
            data = await J.ambilJson("/api/evaluasi");
            renderUji();
        } catch (galat) {
            data = null;
            elemen["grid-kpi-uji"].innerHTML = `<article class="kartu"><p class="pesan-error">Hasil uji belum bisa dimuat. Tutup lalu coba buka lagi.</p></article>`;
        }
    }

    function bukaAmplop() {
        const tanpaAnimasi = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        elemen["buka-amplop"].classList.add("terbuka");
        muatUji();
        setTimeout(() => {
            if (!elemen["dialog-uji"].open) elemen["dialog-uji"].showModal();
        }, tanpaAnimasi ? 0 : DURASI_BUKA_AMPLOP);
    }

    elemen["buka-amplop"].addEventListener("click", bukaAmplop);
    elemen["tutup-uji"].addEventListener("click", () => elemen["dialog-uji"].close());
    elemen["dialog-uji"].addEventListener("click", (kejadian) => { if (kejadian.target === elemen["dialog-uji"]) elemen["dialog-uji"].close(); });
    elemen["dialog-uji"].addEventListener("close", () => elemen["buka-amplop"].classList.remove("terbuka"));

    elemen["tabel-skenario"].addEventListener("change", (kejadian) => {
        const isian = kejadian.target.closest("input[data-id]");
        if (!isian) return;
        const id = Number(isian.dataset.id);
        RiwayatJakaRoute.catatWaktu(id, ambilTotalMenit(isian.closest(".kotak-menit")));
        const item = RiwayatJakaRoute.ambil().find((baris) => baris.id === id);
        const keluaran = isian.closest("td").querySelector(".hasil-selisih");
        if (item && keluaran) {
            const hasil = hasilSelisih(item);
            keluaran.textContent = hasil.teks;
            keluaran.className = `hasil-selisih ${hasil.kelas}`;
        }
        const daftar = barisRiwayat();
        renderKpiRiwayat(daftar);
        renderAjakanIsi();
        perbaruiCsv(daftar);
    });
    elemen["hapus-riwayat"].addEventListener("click", () => {
        if (!window.confirm("Hapus semua riwayat perjalanan di perangkat ini?")) return;
        RiwayatJakaRoute.kosongkan();
        renderRiwayat();
    });

    renderRiwayat();
})();
