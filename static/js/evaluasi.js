(async () => {
    const J = JakaRoute;
    let data;
    try {
        data = await J.ambilJson("/api/evaluasi");
    } catch (galat) {
        document.getElementById("grid-kpi").innerHTML = `<article class="kartu"><p class="pesan-error">${J.amankanHtml(galat.message)}</p></article>`;
        return;
    }
    const kpi = data.kpi;
    const IKON_KPI = [
        '<circle cx="12" cy="12" r="9"/><path d="m8 12.3 2.8 2.8L16.2 9.5"/>',
        '<circle cx="9" cy="8" r="3.2"/><path d="M3 19.5c0-3.3 2.7-5.5 6-5.5s6 2.2 6 5.5M15.5 5.2a3.2 3.2 0 0 1 0 5.8M17.5 14.4c2.1.7 3.5 2.6 3.5 5.1"/>',
        '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.2V12l3.2 2"/>',
        '<path d="m3 6.5 6-2.6 6 2.6 6-2.6v13.6l-6 2.6-6-2.6-6 2.6z"/><path d="M9 3.9v13.6M15 6.5v13.6"/>',
    ];
    const tautanSkenario = (skenario) => `/?asal=${skenario.asal}&tujuan=${skenario.tujuan}&jam=${skenario.jam}&prioritas=${skenario.prioritas}&ramah=${skenario.ramah_disabilitas ? 1 : 0}&hari=${skenario.akhir_pekan ? "akhir_pekan" : "hari_kerja"}`;

    function kartuAkurasi(label, persen, jelaskan) {
        if (persen === null || persen === undefined) return null;
        const teks = Number(persen).toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
        return { label, nilai: `${teks}%`, persen, catatan: `Sekitar <strong>${J.formatAngka(persen, 0)} dari 100 kali</strong>, ${jelaskan}` };
    }

    function renderKpi() {
        const kartu = [
            kartuAkurasi("Saran rute yang tepat", kpi.akurasi_keputusan_persen, "JakaRoute benar menentukan kapan perlu pindah rute dan kapan rute standar sudah cukup."),
            kartuAkurasi("Tebakan kepadatan KRL yang tepat", kpi.akurasi_ml_persen, "tebakan Sepi, Sedang, atau Padat sesuai dengan kondisi saat diuji."),
            {
                label: "Rata-rata waktu dihemat",
                nilai: J.formatDurasi(kpi.rata_hemat_menit),
                catatan: `Per perjalanan dibanding rute standar. Lebih cepat di ${kpi.jumlah_skenario_lebih_cepat} dari ${kpi.jumlah_skenario} perjalanan${kpi.jumlah_skenario_lebih_lama ? `, ${kpi.jumlah_skenario_lebih_lama} lebih lama karena dipilih jalur yang lebih sepi` : ""}, sisanya sama.`,
            },
            {
                label: "Cakupan Jabodetabek",
                nilai: `${kpi.jumlah_simpul} titik`,
                catatan: `Stasiun, halte, dan terminal di ${kpi.jumlah_wilayah} kota dan kabupaten, dilayani ${kpi.jumlah_lin} jalur KRL, MRT, LRT, dan bus.`,
            },
        ].filter(Boolean);
        document.getElementById("grid-kpi").innerHTML = kartu.map((item, indeks) => `<article class="kartu kartu-kpi"><span class="ikon-bulat">${J.gambarIkon(IKON_KPI[indeks])}</span><span class="label-kpi">${item.label}</span><div class="nilai-kpi">${item.nilai}</div>${item.persen !== undefined ? `<div class="meter-kpi" aria-hidden="true"><span style="width: ${Number(item.persen)}%"></span></div>` : ""}<p>${item.catatan}</p></article>`).join("");
    }

    const HARI = new Intl.DateTimeFormat("id-ID", { weekday: "long", day: "numeric", month: "short", timeZone: "UTC" });
    const elemen = Object.fromEntries(["pilih-sumber", "ajakan-riwayat", "panel-grafik", "panel-tabel", "keterangan-sumber", "judul-tabel", "hapus-riwayat", "unduh-csv", "ringkas-riwayat", "grafik-skenario", "peringkat-hemat", "tabel-skenario"].map((id) => [id, document.getElementById(id)]));
    let sumber = RiwayatJakaRoute.ambil().length ? "riwayat" : "uji";
    let alamatCsv = null;

    function barisUji() {
        return data.skenario.map((baris, indeks) => ({
            ...baris,
            nomor: indeks + 1,
            tautan: tautanSkenario(data.daftar_skenario[indeks]),
            waktu: `${baris.kategori_hari} ${baris.jam}`,
            keterangan: baris.fokus,
        }));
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

    const namaRute = (baris) => `${J.amankanHtml(baris.asal)} → ${J.amankanHtml(baris.tujuan)}`;

    function renderGrafik(daftar) {
        const tertinggi = Math.max(1, ...daftar.flatMap((baris) => [baris.baseline_waktu, baris.ai_waktu]));
        const tinggi = (menit) => `--tinggi:${((menit / tertinggi) * 100).toFixed(1)}%`;
        elemen["grafik-skenario"].innerHTML = daftar.map((baris) => `<li><a href="${J.amankanHtml(baris.tautan)}" aria-label="${namaRute(baris)}, ${J.amankanHtml(baris.waktu)}. Rute standar ${J.formatDurasi(baris.baseline_waktu)}, JakaRoute ${J.formatDurasi(baris.ai_waktu)}">
                <span class="kolom" style="${tinggi(baris.baseline_waktu)}"></span><span class="kolom utama" style="${tinggi(baris.ai_waktu)}"></span>
                <span class="petunjuk-kolom" aria-hidden="true"><strong>${namaRute(baris)}</strong><span>${J.amankanHtml(baris.waktu)}</span><span>Rute standar ${J.formatDurasi(baris.baseline_waktu)}</span><span>JakaRoute ${J.formatDurasi(baris.ai_waktu)}</span></span>
            </a><span class="kode" aria-hidden="true">${baris.nomor}</span></li>`).join("");
        const teratas = daftar.filter((baris) => baris.hemat_waktu_menit > 0.5).sort((a, b) => b.hemat_waktu_menit - a.hemat_waktu_menit).slice(0, 5);
        const terbesar = teratas.length ? teratas[0].hemat_waktu_menit : 1;
        elemen["peringkat-hemat"].innerHTML = teratas.length ? teratas.map((baris) => `<li class="utama">
            <a href="${J.amankanHtml(baris.tautan)}">${namaRute(baris)}</a><span class="nilai-batang">${J.formatDurasi(baris.hemat_waktu_menit)}</span>
            <span class="batang" aria-hidden="true" style="--lebar:${((baris.hemat_waktu_menit / terbesar) * 100).toFixed(1)}%"></span>
        </li>`).join("") : '<li class="teks-kedua">Rute standar sudah yang terbaik di semua perjalananmu.</li>';
    }

    function teksHemat(baris) {
        const hemat = baris.hemat_waktu_menit;
        if (hemat > 0.5) return `<strong class="teks-hemat">${J.formatDurasi(hemat)}</strong><span class="catatan-kecil blok">${J.formatAngka(baris.hemat_waktu_persen)}% lebih cepat</span>`;
        if (hemat < -0.5) return `<span class="teks-kedua">+${J.formatDurasi(-hemat)}</span><span class="catatan-kecil blok">${baris.turun_kepadatan_persen > 0 ? `${J.formatAngka(baris.turun_kepadatan_persen, 0)}% lebih sepi` : "lebih lama dari rute standar"}</span>`;
        return `<span class="teks-kedua">${baris.moda_ai === baris.moda_baseline ? "Rute sama" : "Sama cepat"}</span>`;
    }

    function teksSelisih(item) {
        if (!item.sebenarnya) return "menit";
        const selisih = Math.round(item.sebenarnya - item.ai_waktu);
        return selisih === 0 ? "menit, tepat" : `menit, ${Math.abs(selisih)} menit lebih ${selisih > 0 ? "lama" : "cepat"} dari perkiraan`;
    }

    function selSebenarnya(baris) {
        return `<td data-label="Waktu sebenarnya"><span class="isian-waktu"><input type="number" inputmode="numeric" min="1" max="600" step="1" value="${Number(baris.sebenarnya) || ""}" data-id="${Number(baris.id)}" aria-label="Lama sebenarnya ${namaRute(baris)} dalam menit"><span class="catatan-kecil">${teksSelisih(baris)}</span></span></td>`;
    }

    function renderTabel(daftar) {
        const riwayat = sumber === "riwayat";
        elemen["tabel-skenario"].innerHTML = `
            <thead><tr><th>Perjalanan</th><th>Rute standar</th><th>Rute JakaRoute</th>${riwayat ? "<th>Waktu sebenarnya</th>" : ""}<th class="angka">Waktu dihemat</th></tr></thead>
            <tbody>${daftar.map((baris) => `<tr>
                <td><strong>${baris.nomor}</strong> · <a href="${J.amankanHtml(baris.tautan)}">${namaRute(baris)}</a><span class="catatan-kecil blok">${[baris.waktu, baris.keterangan].filter(Boolean).map(J.amankanHtml).join(" · ")}</span></td>
                <td data-label="Rute standar"><strong>${J.formatDurasi(baris.baseline_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_baseline)}</span></td>
                <td data-label="Rute JakaRoute"><strong>${J.formatDurasi(baris.ai_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_ai)}</span></td>
                ${riwayat ? selSebenarnya(baris) : ""}
                <td class="angka" data-label="Waktu dihemat">${teksHemat(baris)}</td>
            </tr>`).join("")}</tbody>`;
    }

    function renderRingkasRiwayat() {
        const tercatat = RiwayatJakaRoute.ambil().filter((item) => item.sebenarnya);
        const rata = tercatat.reduce((total, item) => total + Math.abs(item.sebenarnya - item.ai_waktu), 0) / (tercatat.length || 1);
        elemen["ringkas-riwayat"].innerHTML = tercatat.length
            ? `Dari <strong>${tercatat.length} perjalanan</strong> yang kamu catat, perkiraan JakaRoute meleset rata-rata <strong>${J.formatDurasi(rata)}</strong>.`
            : "Sudah sampai? Isi lama perjalanan yang sebenarnya untuk melihat seberapa tepat perkiraan JakaRoute.";
    }

    function perbaruiCsv(daftar) {
        if (alamatCsv) URL.revokeObjectURL(alamatCsv);
        alamatCsv = null;
        if (sumber === "uji") {
            elemen["unduh-csv"].href = "/api/evaluasi.csv";
            elemen["unduh-csv"].download = "";
            return;
        }
        const aman = (nilai) => `"${String(nilai ?? "").replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`;
        const isi = [["asal", "tujuan", "tanggal", "jam", "menit_rute_standar", "menit_jakaroute", "menit_sebenarnya", "rute_standar", "rute_jakaroute"], ...daftar.map((baris) => [baris.asal, baris.tujuan, baris.tanggal, baris.jam, baris.baseline_waktu.toFixed(1), baris.ai_waktu.toFixed(1), baris.sebenarnya, baris.moda_baseline, baris.moda_ai])];
        alamatCsv = URL.createObjectURL(new Blob(["\ufeff" + isi.map((baris) => baris.map(aman).join(",")).join("\r\n")], { type: "text/csv" }));
        elemen["unduh-csv"].href = alamatCsv;
        elemen["unduh-csv"].download = "perjalananku_jakaroute.csv";
    }

    function render() {
        const riwayat = sumber === "riwayat";
        const daftar = riwayat ? barisRiwayat() : barisUji();
        elemen["pilih-sumber"].querySelectorAll("button").forEach((tombol) => {
            const aktif = tombol.dataset.sumber === sumber;
            tombol.classList.toggle("aktif", aktif);
            tombol.setAttribute("aria-pressed", String(aktif));
        });
        elemen["ajakan-riwayat"].hidden = daftar.length > 0;
        elemen["panel-grafik"].hidden = !daftar.length;
        elemen["panel-tabel"].hidden = !daftar.length;
        elemen["hapus-riwayat"].hidden = !riwayat;
        elemen["ringkas-riwayat"].hidden = !riwayat;
        elemen["judul-tabel"].textContent = riwayat ? "Riwayat perjalananmu" : "Semua perjalanan yang diuji";
        elemen["keterangan-sumber"].textContent = riwayat ? "Dari pencarianmu sendiri. Hanya tersimpan di perangkat ini." : "Memakai stasiun, jalur, dan jadwal dari data operator. Lamanya adalah perkiraan AI.";
        if (!daftar.length) return;
        renderGrafik(daftar);
        renderTabel(daftar);
        renderRingkasRiwayat();
        perbaruiCsv(daftar);
    }

    elemen["pilih-sumber"].addEventListener("click", (kejadian) => {
        const tombol = kejadian.target.closest("[data-sumber]");
        if (!tombol) return;
        sumber = tombol.dataset.sumber;
        render();
    });
    elemen["tabel-skenario"].addEventListener("change", (kejadian) => {
        const isian = kejadian.target.closest("input[data-id]");
        if (!isian) return;
        const menit = Math.round(Number(isian.value));
        const id = Number(isian.dataset.id);
        const sah = menit >= 1 && menit <= 600;
        if (!sah) isian.value = "";
        RiwayatJakaRoute.catatWaktu(id, sah ? menit : null);
        const item = RiwayatJakaRoute.ambil().find((baris) => baris.id === id);
        if (item) isian.nextElementSibling.textContent = teksSelisih(item);
        renderRingkasRiwayat();
        perbaruiCsv(barisRiwayat());
    });
    elemen["hapus-riwayat"].addEventListener("click", () => {
        if (!window.confirm("Hapus semua riwayat perjalanan di perangkat ini?")) return;
        RiwayatJakaRoute.kosongkan();
        render();
    });

    renderKpi();
    render();
})();
