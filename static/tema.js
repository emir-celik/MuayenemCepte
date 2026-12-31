/* Sayfa çizilmeden çalışır; koyu seçilmişse beyaz parlama olmaz. */
try { const t = localStorage.getItem("tema"); if (t === "koyu" || t === "acik") document.documentElement.dataset.tema = t; } catch { /* Sistem ayarı kullanılır. */ }
