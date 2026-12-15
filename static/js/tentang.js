(() => {
    const daftarTombol = [...document.querySelectorAll("#tab-tentang [data-halaman]")];

    function buka(nama, perbaruiAlamat = true) {
        if (!daftarTombol.some((tombol) => tombol.dataset.halaman === nama)) nama = daftarTombol[0].dataset.halaman;
        daftarTombol.forEach((tombol) => {
            const aktif = tombol.dataset.halaman === nama;
            tombol.classList.toggle("aktif", aktif);
            tombol.setAttribute("aria-selected", String(aktif));
        });
        document.querySelectorAll(".panel-halaman").forEach((panel) => { panel.hidden = panel.id !== `halaman-${nama}`; });
        if (perbaruiAlamat) history.replaceState(null, "", `#${nama}`);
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
    if (daftarTombol.length) buka(window.location.hash.replace("#", ""), false);
})();
