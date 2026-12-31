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

/* Uzun seçim listeleri (il, istasyon) arama kutusuyla açılır. Değer yine <select> içinde durur; betik çalışmazsa olağan liste kullanılır. */
$$("select").filter(s => s.options.length > 15 || "ara" in s.dataset).forEach((s, no) => {
  const ara = el("input", {type: "search", placeholder: "Yazarak arayın", autocomplete: "off", maxLength: 40});
  const liste = el("ul", {id: "secici-" + no}), pencere = el("div", {className: "secici-pencere", hidden: true}, ara, liste), kap = el("div", {className: "secici"});
  const ad = s.labels[0]?.textContent || "";
  for (const [k, v] of Object.entries({role: "combobox", "aria-label": ad + " ara", "aria-expanded": "true", "aria-autocomplete": "list", "aria-controls": liste.id})) ara.setAttribute(k, v);
  liste.setAttribute("role", "listbox"); liste.setAttribute("aria-label", ad); s.setAttribute("aria-haspopup", "listbox");
  s.replaceWith(kap); kap.append(s, pencere);
  let etkin = null;
  const secenekler = () => $$("[role=option]", liste);
  const isaretle = o => {
    etkin?.classList.remove("etkin"); etkin = o || null;
    if (!etkin) return ara.removeAttribute("aria-activedescendant");
    etkin.classList.add("etkin"); ara.setAttribute("aria-activedescendant", etkin.id);
    // Yalnız liste kayar, sayfa yerinde kalır.
    const alt = etkin.offsetTop + etkin.offsetHeight;
    if (etkin.offsetTop < liste.scrollTop) liste.scrollTop = etkin.offsetTop - 40; else if (alt > liste.scrollTop + liste.clientHeight) liste.scrollTop = alt - liste.clientHeight;
  };
  const ciz = () => {
    const kelime = kucuk(ara.value).split(/\s+/).filter(Boolean), l = [];
    let grup = null;
    [...s.options].forEach((o, i) => {
      const g = o.parentElement.label || "", m = kucuk(g + " " + o.text);
      if (kelime.length && (!o.value || !kelime.every(k => m.includes(k)))) return;
      if (g && g !== grup) l.push(Object.assign(el("li", {className: "grup", textContent: g}), {role: "presentation"}));
      grup = g;
      const li = el("li", {id: `${liste.id}-${i}`, textContent: o.text, onclick: () => sec(i)});
      li.setAttribute("role", "option"); li.setAttribute("aria-selected", String(o.selected)); l.push(li);
    });
    liste.replaceChildren(...(l.length ? l : [el("li", {className: "yok", textContent: "Sonuç yok"})]));
    liste.scrollTop = 0; etkin = null;
    isaretle((!kelime.length && $("[aria-selected=true]", liste)) || secenekler()[0]);
  };
  const kapat = odak => { pencere.hidden = true; if (odak) s.focus(); };
  const ac = (harf = "") => { ara.value = harf; pencere.hidden = false; ciz(); ara.focus(); pencere.scrollIntoView({block: "nearest"}); };
  const sec = i => {
    const degisti = s.selectedIndex !== i;
    s.selectedIndex = i; kapat(true);
    if (degisti) ["input", "change"].forEach(t => s.dispatchEvent(new Event(t, {bubbles: true})));
  };
  // Seçim kutusu tıklama almaz (site.css), tıklama kaba düşer; böylece telefonda da olağan liste açılmaz.
  kap.addEventListener("mousedown", e => { if (e.target !== ara) e.preventDefault(); });
  kap.addEventListener("click", e => { if (!pencere.contains(e.target) && !s.disabled) pencere.hidden ? ac() : kapat(true); });
  s.addEventListener("keydown", e => {
    if (e.ctrlKey || e.metaKey || (e.altKey && !e.key.startsWith("Arrow"))) return;
    const harf = e.key.length === 1 && e.key !== " ";
    if (harf || ["Enter", " ", "ArrowDown", "ArrowUp", "F4"].includes(e.key)) { e.preventDefault(); ac(harf ? e.key : ""); }
  });
  ara.addEventListener("keydown", e => {
    const l = secenekler(), i = l.indexOf(etkin);
    if (e.key === "ArrowDown") isaretle(l[Math.min(l.length - 1, i + 1)]);
    else if (e.key === "ArrowUp") isaretle(l[Math.max(0, i - 1)]);
    else if (e.key === "Enter") etkin?.click();
    else if (e.key === "Escape") kapat(true);
    else return;
    e.preventDefault(); e.stopPropagation();
  });
  // Arama kutusunun olayları forma karışmaz.
  ["input", "change"].forEach(t => ara.addEventListener(t, e => { e.stopPropagation(); if (t === "input") ciz(); }));
  kap.addEventListener("focusout", e => { if (!pencere.hidden && !kap.contains(e.relatedTarget)) kapat(); });
});
