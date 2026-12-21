(() => {
    const dialog = document.getElementById("dialog-rincian");
    const isi = document.getElementById("isi-rincian");
    let sudahDimuat = false;

    function pasangTab() {
        const daftarTombol = [...isi.querySelectorAll("#tab-rincian [data-halaman]")];

        function buka(nama) {
            daftarTombol.forEach((tombol) => {
                const aktif = tombol.dataset.halaman === nama;
                tombol.classList.toggle("aktif", aktif);
                tombol.setAttribute("aria-selected", String(aktif));
                tombol.tabIndex = aktif ? 0 : -1;
            });
            isi.querySelectorAll(".panel-halaman").forEach((panel) => { panel.hidden = panel.id !== `halaman-${nama}`; });
            isi.scrollTop = 0;
        }

        daftarTombol.forEach((tombol, indeks) => {
            tombol.addEventListener("click", () => buka(tombol.dataset.halaman));
            tombol.addEventListener("keydown", (kejadian) => {
                if (kejadian.key !== "ArrowRight" && kejadian.key !== "ArrowLeft") return;
                const geser = kejadian.key === "ArrowRight" ? 1 : -1;
                const berikut = daftarTombol[(indeks + geser + daftarTombol.length) % daftarTombol.length];
                berikut.focus();
                buka(berikut.dataset.halaman);
            });
        });
        buka(daftarTombol[0].dataset.halaman);
    }

    async function muat() {
        if (sudahDimuat) return;
        try {
            const respons = await fetch(dialog.dataset.alamat);
            if (!respons.ok) throw new Error();
            const teks = await respons.text();
            if (sudahDimuat) return;
            isi.innerHTML = teks;
            sudahDimuat = true;
            pasangTab();
        } catch {
            isi.innerHTML = '<p class="pesan-error">Rincian belum bisa dimuat. Tutup lalu coba buka lagi.</p>';
        }
    }

    document.querySelectorAll("[data-buka-rincian]").forEach((tombol) => tombol.addEventListener("click", () => {
        dialog.showModal();
        muat();
    }));
    document.getElementById("tutup-rincian").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (kejadian) => { if (kejadian.target === dialog) dialog.close(); });
})();
