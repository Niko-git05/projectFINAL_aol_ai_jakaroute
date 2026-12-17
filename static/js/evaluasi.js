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
            kartuAkurasi("Tebakan kepadatan yang tepat", kpi.akurasi_ml_persen, "tebakan Sepi, Sedang, atau Padat sesuai dengan kondisi saat diuji."),
            {
                label: "Rata-rata waktu dihemat",
                nilai: J.formatDurasi(kpi.rata_hemat_menit),
                catatan: `Per perjalanan dibanding rute standar. Lebih cepat di ${kpi.jumlah_skenario_lebih_cepat} dari ${kpi.jumlah_skenario} contoh; sisanya rute standar memang sudah terbaik.`,
            },
            {
                label: "Cakupan Jabodetabek",
                nilai: `${kpi.jumlah_simpul} titik`,
                catatan: `${kpi.jumlah_lin} lin KRL, MRT, LRT, dan bus di ${kpi.jumlah_wilayah} kota/kabupaten. Satu rute dihitung dalam ±${J.formatAngka(kpi.rata_ms_komputasi, 1)} milidetik.`,
            },
        ].filter(Boolean);
        document.getElementById("grid-kpi").innerHTML = kartu.map((item, indeks) => `<article class="kartu kartu-kpi"><span class="ikon-bulat">${J.gambarIkon(IKON_KPI[indeks])}</span><span class="label-kpi">${item.label}</span><div class="nilai-kpi">${item.nilai}</div>${item.persen !== undefined ? `<div class="meter-kpi" aria-hidden="true"><span style="width: ${Number(item.persen)}%"></span></div>` : ""}<p>${item.catatan}</p></article>`).join("");
    }

    function renderGrafik() {
        const tertinggi = Math.max(...data.skenario.flatMap((baris) => [baris.baseline_waktu, baris.ai_waktu]));
        const tinggi = (menit) => `--tinggi:${((menit / tertinggi) * 100).toFixed(1)}%`;
        document.getElementById("grafik-skenario").innerHTML = data.skenario.map((baris, indeks) => {
            const rute = `${J.amankanHtml(baris.asal)} → ${J.amankanHtml(baris.tujuan)}`;
            return `<li><a href="${tautanSkenario(data.daftar_skenario[indeks])}" aria-label="${baris.kode}, ${rute}. Rute standar ${J.formatDurasi(baris.baseline_waktu)}, JakaRoute ${J.formatDurasi(baris.ai_waktu)}">
                <span class="kolom" style="${tinggi(baris.baseline_waktu)}"></span><span class="kolom utama" style="${tinggi(baris.ai_waktu)}"></span>
                <span class="petunjuk-kolom" aria-hidden="true"><strong>${rute}</strong><span>${J.amankanHtml(baris.kategori_hari)} ${baris.jam}</span><span>Rute standar ${J.formatDurasi(baris.baseline_waktu)}</span><span>JakaRoute ${J.formatDurasi(baris.ai_waktu)}</span></span>
            </a><span class="kode" aria-hidden="true">${baris.kode.replace("S0", "").replace("S", "")}</span></li>`;
        }).join("");
        const teratas = data.skenario.map((baris, indeks) => ({ baris, skenario: data.daftar_skenario[indeks] })).filter((item) => item.baris.hemat_waktu_menit > 0.5).sort((a, b) => b.baris.hemat_waktu_menit - a.baris.hemat_waktu_menit).slice(0, 5);
        const terbesar = teratas.length ? teratas[0].baris.hemat_waktu_menit : 1;
        document.getElementById("peringkat-hemat").innerHTML = teratas.map(({ baris, skenario }) => `<li class="utama">
            <a href="${tautanSkenario(skenario)}">${J.amankanHtml(baris.asal)} → ${J.amankanHtml(baris.tujuan)}</a><span class="nilai-batang">${J.formatDurasi(baris.hemat_waktu_menit)}</span>
            <span class="batang" aria-hidden="true" style="--lebar:${((baris.hemat_waktu_menit / terbesar) * 100).toFixed(1)}%"></span>
        </li>`).join("");
    }

    function renderTabel() {
        document.getElementById("tabel-skenario").innerHTML = `
            <thead><tr><th>Skenario</th><th>Rute standar</th><th>Rute JakaRoute</th><th class="angka">Waktu dihemat</th></tr></thead>
            <tbody>${data.skenario.map((baris, indeks) => {
                const skenario = data.daftar_skenario[indeks];
                const tautan = tautanSkenario(skenario);
                const hemat = baris.hemat_waktu_menit;
                const teksHemat = hemat > 0.5 ? `<strong class="teks-hemat">${J.formatDurasi(hemat)}</strong><span class="catatan-kecil blok">${J.formatAngka(baris.hemat_waktu_persen)}% lebih cepat</span>` : hemat < -0.5 ? `<span class="teks-kedua">+${J.formatDurasi(-hemat)}</span><span class="catatan-kecil blok">lebih lama, tapi lebih sepi</span>` : `<span class="teks-kedua">Rute sama</span>`;
                return `<tr>
                    <td><strong>${baris.kode}</strong> · <a href="${tautan}">${J.amankanHtml(baris.asal)} → ${J.amankanHtml(baris.tujuan)}</a><span class="catatan-kecil blok">${J.amankanHtml(baris.kategori_hari)} ${baris.jam} · ${J.amankanHtml(baris.fokus)}</span></td>
                    <td data-label="Rute standar"><strong>${J.formatDurasi(baris.baseline_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_baseline)}</span></td>
                    <td data-label="Rute JakaRoute"><strong>${J.formatDurasi(baris.ai_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_ai)}</span></td>
                    <td class="angka" data-label="Waktu dihemat">${teksHemat}</td>
                </tr>`;
            }).join("")}</tbody>`;
    }

    renderKpi();
    renderGrafik();
    renderTabel();
})();
