"use strict";
const $ = (s, k = document) => k.querySelector(s), $$ = (s, k = document) => [...k.querySelectorAll(s)];
const el = (ad, ozellik = {}, ...cocuk) => { const e = Object.assign(document.createElement(ad), ozellik); e.append(...cocuk); return e; };
const kucuk = s => s.toLocaleLowerCase("tr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i");
const oku = k => { try { return JSON.parse(sessionStorage.getItem(k)); } catch { return null; } };
const yaz = (k, v) => { try { v ? sessionStorage.setItem(k, JSON.stringify(v)) : sessionStorage.removeItem(k); } catch { /* Depolama kapalıysa hafızasız devam eder. */ } };
const gunAd = t => new Date(t + "T12:00").toLocaleDateString("tr-TR", {weekday: "long", day: "numeric", month: "long", year: "numeric"});

async function iste(adres, veri) {
  let y;
  try {
    y = await fetch(adres, veri ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(veri)} : {});
  } catch { throw new Error("Bağlantı kurulamadı. İnternetinizi kontrol edip yeniden deneyin."); }
  const j = await y.json().catch(() => ({}));
  if (!y.ok) throw Object.assign(new Error(j.hata || "İşlem yapılamadı. Biraz sonra yeniden deneyin."), {kod: y.status});
  return j;
}
/* Düğmeyi kilitler, hatayı kutuya yazar. */
async function gonder(kutu, dugme, is) {
  const h = $(".hata", kutu);
  h.textContent = ""; dugme.disabled = true;
  try { await is(); } catch (x) { h.textContent = x.message; } finally { dugme.disabled = false; }
}
const para = n => n.toLocaleString("tr-TR", {minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2}) + "\u00a0TL";

/* Sayı kutuları: baştaki sıfır yazarken silinir, kutuya girince eski sayı seçilir. */
const sayiKutusu = e => e.target.matches?.("input[inputmode=numeric]");
document.addEventListener("input", e => {
  if (!sayiKutusu(e)) return;
  const y = e.target.value.replace(/\D/g, "").replace(/^0+(?=\d)/, "");
  if (y !== e.target.value) e.target.value = y;
}, true);
document.addEventListener("focusin", e => { if (sayiKutusu(e)) e.target.select(); });

/* Koyu görünüm: tema.js açılışta uygular, düğmeler değiştirir. */
const koyuMu = () => (document.documentElement.dataset.tema || (matchMedia("(prefers-color-scheme:dark)").matches ? "koyu" : "acik")) === "koyu";
const temaAdi = () => $$(".gorunum").forEach(b => {
  const ad = koyuMu() ? "Açık görünüm" : "Koyu görünüm";
  if (b.classList.contains("simge")) { b.setAttribute("aria-label", ad); b.title = ad; b.textContent = koyuMu() ? "\u2600\ufe0e" : "\u263e\ufe0e"; } else b.textContent = ad;
});
$$(".gorunum").forEach(b => b.addEventListener("click", () => {
  const t = document.documentElement.dataset.tema = koyuMu() ? "acik" : "koyu";
  try { localStorage.setItem("tema", t); } catch { /* Seçim bu sayfada geçerli kalır. */ }
  temaAdi();
}));
matchMedia("(prefers-color-scheme:dark)").addEventListener("change", temaAdi);
temaAdi();
