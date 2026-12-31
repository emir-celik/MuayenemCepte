"use strict";
/* Menü */
const ham = $(".hamburger"), menu = $("#menu");
function menuAyarla(acik) {
  menu.classList.toggle("acik", acik);
  ham.setAttribute("aria-expanded", acik);
  ham.setAttribute("aria-label", acik ? "Menüyü kapat" : "Menüyü aç");
}
ham.addEventListener("click", () => menuAyarla(ham.getAttribute("aria-expanded") !== "true"));
document.addEventListener("click", e => { if (!e.target.closest(".ust")) menuAyarla(false); });
$(".ust").addEventListener("focusout", e => { if (e.relatedTarget && !e.relatedTarget.closest(".ust")) menuAyarla(false); });

/* Ücret hesabı */
const hesap = $("#hesap");
if (hesap) {
  let son = 0;
  const ay = hesap.gecikme, soru = ad => $(`[data-soru="${ad}"]`, hesap);
  const yenile = async () => {
    const no = ++son, f = new FormData(hesap), arac = $("[name=arac]:checked", hesap), muaf = !arac.dataset.egzoz;
    const gecikti = f.get("gecikti") === "1", elektrikli = !muaf && f.get("elektrikli") === "1";
    $("#gecikme-kutu").hidden = !gecikti;
    soru("elektrikli").hidden = muaf; soru("egzoz_gecerli").hidden = muaf || elektrikli;
    $("#hesap-randevu").href = "/randevu?arac=" + arac.value;
    const q = new URLSearchParams({arac: arac.value, gecikme: gecikti ? Math.min(600, Math.max(1, Number(ay.value) || 1)) : 0, elektrikli, egzoz_gecerli: !muaf && f.get("egzoz_gecerli") === "1"});
    const goster = (k, v) => { $(`[data-o="${k}"]`).textContent = v; };
    try {
      const o = await iste("/api/hesap?" + q);
      if (no !== son) return;
      for (const k of ["arac", "muayene", "gecikme", "toplam", "sure", "ayir"]) goster(k, o[k]);
      goster("egzoz", o.egzoz_muaf ? "Gerekmez" : o.egzoz_var ? o.egzoz : "Ödenmez");
      goster("not", o.kesin ? `${o.yil} resmî fiyatı, KDV dahil.` : `${o.yil} için hesaplanan tutar. Resmî liste çıkınca değişebilir.`);
      $('[data-satir="gecikme"]').hidden = !o.gecikme_ay;
    } catch (h) { if (no === son) goster("not", h.message + " Gösterilen tutar eski seçiminize ait."); }
  };
  ay.addEventListener("input", () => { ay.value = ay.value.replace(/\D/g, "").replace(/^0+/, ""); });
  ay.addEventListener("focus", () => ay.select());
  ay.addEventListener("blur", () => { ay.value ||= "1"; });
  $$("[data-adim]", hesap).forEach(b => b.addEventListener("click", () => { ay.value = Math.min(600, Math.max(1, (Number(ay.value) || 1) + Number(b.dataset.adim))); yenile(); }));
  hesap.addEventListener("input", yenile);
  hesap.addEventListener("submit", e => e.preventDefault());
  yenile(); // Tarayıcı geri dönünce form değerlerini korur.

  const tForm = $("#tarih-form"), sonuc = $(".sonuc", tForm);
  let tNo = 0;
  const tarihYenile = async () => {
    const f = new FormData(tForm), oldu = f.get("oldu"), no = ++tNo;
    $("#son-kutu").hidden = oldu !== "1";
    if (!oldu || (oldu === "1" && !f.get("gun"))) return sonuc.replaceChildren();
    try {
      const t = await iste("/api/tarih?" + new URLSearchParams({arac: f.get("arac"), ...(oldu === "1" ? {gun: f.get("gun")} : {})}));
      if (no !== tNo) return;
      if (oldu === "0") sonuc.replaceChildren(
        el("p", {}, el("strong", {textContent: `İlk muayene ${t.ilk_yil} yıl sonra yapılır.`})),
        el("ul", {className: "yillar"}, ...t.yillar.map(y => el("li", {}, `${y.model} model`, el("strong", {textContent: y.muayene})))),
        el("p", {className: "ipucu", textContent: "Kesin gün ruhsatınızda ve e-Devlet'te yazar."}));
      else sonuc.replaceChildren(el("p", {}, el("strong", {textContent: t.kalan_gun < 0 ? `Muayene süreniz ${t.tarih} tarihinde doldu.` : `Sıradaki muayene: ${t.tarih}`})),
        el("p", {textContent: t.kalan_gun < 0 ? `Gecikme ${t.gecikme} ay sayılır.` : t.kalan_gun ? `${t.kalan_gun} gün var.` : "Son gün bugün."}),
        ...(t.kalan_gun > 0 ? [el("a", {className: "dugme kucuk ikinci", href: `/takvim.ics?ad=muayene&gun=${t.iso}`, textContent: "Takvimime ekle"}),
          el("p", {className: "ipucu", textContent: "30 gün ve 7 gün önce telefonunuz hatırlatır."})] : []));
    } catch (h) { if (no === tNo) sonuc.replaceChildren(el("p", {textContent: h.message})); }
  };
  tForm.addEventListener("change", tarihYenile);
  tForm.addEventListener("submit", e => e.preventDefault());
  tarihYenile();
}

/* Belgeler */
const belge = $("#belge-form");
if (belge) {
  let son = 0;
  const yenile = async () => {
    const no = ++son;
    try {
      const b = await iste("/api/belgeler?" + new URLSearchParams(new FormData(belge)));
      if (no !== son) return;
      $('[data-soru="yakit"]').hidden = !b.yakit_sorulur;
      $$("[data-grup]").forEach(u => u.replaceChildren(...b.liste.filter(x => x.grup === u.dataset.grup).map(x => el("li", {}, el("strong", {textContent: x.ad}), x.aciklama))));
    } catch (h) { if (no === son) $$("[data-grup]").forEach((u, i) => u.replaceChildren(...(i ? [] : [el("li", {textContent: h.message})]))); }
  };
  belge.addEventListener("change", yenile);
  belge.addEventListener("submit", e => e.preventDefault());
  $("#yazdir").addEventListener("click", () => print());
  yenile();
}

/* Konum: ağdan gelen kaba konum onlarca km yanılabilir; onunla istasyon gösterilmez. Net konum 5 saniyede gelmezse
   il seçtirilir, ölçüm arkada 20 saniye daha sürer ve net konum gelirse `sonradan` çağrılır. Konum sunucuya gitmez. */
const YETER = 200, KESKIN = 1000;
let konumDur = () => {};
function konumAl(goster, sonradan) {
  konumDur();
  return new Promise((ok, red) => {
    const g = navigator.geolocation;
    if (!g || !isSecureContext) return red(new Error("Tarayıcınız konum vermiyor. Aşağıdan ilinizi seçin."));
    let en = null, saat, keskinSaat = false, bitti = false, geride = false, hata = 0, izle;
    const dur = konumDur = () => { bitti = true; clearTimeout(saat); g.clearWatch(izle); document.removeEventListener("change", dur, true); };
    const bitir = kod => {
      if (bitti) return;
      if (geride) { dur(); if (en.accuracy <= KESKIN) sonradan(en); return; }
      if (en?.accuracy <= KESKIN) { dur(); return ok(en); }
      if (en && !kod) {
        // Kişi il veya ilçe seçerse arkadaki ölçüm durur, seçimi bozmaz.
        geride = true; saat = setTimeout(dur, 20000); document.addEventListener("change", dur, true);
      } else dur();
      red(new Error(en ? `Cihazınız net konum veremedi (${Math.round(en.accuracy / 1000)} km yanılabilir). Beklemeden aşağıdan ilinizi seçin.`
        : kod === 1 ? "Konum izni verilmedi. Tarayıcı ayarından izin verin veya aşağıdan ilinizi seçin." : "Konumunuz bulunamadı. Cihazın konumunu açın veya aşağıdan ilinizi seçin."));
    };
    const al = p => {
      if (bitti || (en && p.coords.accuracy >= en.accuracy)) return;
      en = p.coords;
      const keskin = en.accuracy <= KESKIN;
      if (!geride) goster(en, keskin);
      if (en.accuracy <= YETER || (geride && keskin)) return bitir();
      if (keskin && !keskinSaat) { keskinSaat = true; clearTimeout(saat); saat = setTimeout(bitir, 2000); }
      else saat ||= setTimeout(bitir, 5000);
    };
    const olmadi = h => { if (h.code === 1 || ++hata > 1 || en?.accuracy <= KESKIN) bitir(h.code); };
    g.getCurrentPosition(al, olmadi, {accuracyMode: "precise", maximumAge: 60000, timeout: 6000});
    izle = g.watchPosition(al, olmadi, {accuracyMode: "precise", enableHighAccuracy: true, maximumAge: 60000, timeout: 15000});
  });
}
const uzaklik = (a, b, c, d) => { const r = Math.PI / 180, x = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2; return 12742 * Math.asin(Math.sqrt(x)); };
const uzakYaz = (k, yaklasik) => (yaklasik ? "yaklaşık " : "") + (k < 1 ? Math.round(k * 100) * 10 + " m" : k.toLocaleString("tr-TR", {maximumFractionDigits: k < 10 ? 1 : 0}) + " km");
const enYakin = (k, liste) => liste.map(o => [uzaklik(k.latitude, k.longitude, Number(o.dataset.enlem), Number(o.dataset.boylam)), o]).sort((a, b) => a[0] - b[0]).slice(0, 3);
const konumBaglan = (liste, ciz) => {
  const b = $("#konum"), not = $("#konum-not");
  const ilceler = el("div", {className: "konum-ilce", hidden: true});
  not.after(ilceler);
  let sira = 0;
  const gizle = () => { sira++; ilceler.hidden = true; };
  const bitti = k => {
    gizle();
    ciz(enYakin(k, liste), true);
    const hata = Math.max(5, Math.round(k.accuracy / 5) * 5) + " m";
    not.className = "ipucu"; not.textContent = `Konumunuz bulundu (hata payı yaklaşık ${hata}). Mesafe, kullandığınız yola göre değişiklik gösterebilir.`;
  };
  // Bazı tarayıcılar yalnız kaba konum verir: çevredeki ilçeler sorulur, seçilen ilçenin merkezi kullanılır.
  const ilceSor = async k => {
    const no = ++sira, veri = await iste("/api/ilceler"), l = [];
    if (no !== sira) return; // Bu arada net konum geldi.
    for (const [il, x] of Object.entries(veri)) for (const [ad, latitude, longitude] of x) l.push({ad: ad === "Merkez" ? il + " Merkez" : ad, latitude, longitude, km: uzaklik(k.latitude, k.longitude, latitude, longitude)});
    ilceler.replaceChildren(...l.sort((a, c) => a.km - c.km).slice(0, 12).map(i => el("button", {type: "button", className: "dugme ikinci kucuk", textContent: i.ad, onclick: () => {
      konumDur(); b.disabled = false; gizle();
      ciz(enYakin(i, liste), true);
      not.className = "ipucu"; not.textContent = `${i.ad} merkezine göre gösteriliyor. Mesafe, kullandığınız yola göre değişiklik gösterebilir.`;
    }})));
    ilceler.hidden = false;
  };
  const sorMetni = "Tarayıcınız yalnız yaklaşık konum verdi. Hangi ilçedesiniz? Listede yoksa aşağıdan ilinizi seçin.";
  b.addEventListener("click", async () => {
    let soruldu = false;
    gizle(); b.disabled = true; not.className = "ipucu"; not.textContent = "Konumunuz bulunuyor. Tarayıcı sorarsa izin verin.";
    try {
      bitti(await konumAl((x, keskin) => {
        if (keskin) { gizle(); ciz(enYakin(x, liste), false); }
        else if (x.accuracy > KESKIN) { if (!soruldu) { soruldu = true; not.textContent = sorMetni; ilceSor(x).catch(() => { soruldu = false; not.textContent = "Tarayıcınız net konum vermedi. Aşağıdan ilinizi seçin."; }); } return; }
        not.textContent = keskin ? "Bulundu, konum netleştiriliyor." : "Konumunuz netleştiriliyor.";
      }, bitti));
    } catch (h) { if (!soruldu) { not.className = "ipucu yanlis"; not.textContent = h.message; } } finally { b.disabled = false; }
  });
};

/* İstasyonlar */
const istForm = $("#ist-form");
if (istForm) {
  const kalem = $$("#ist-liste li"), il = $("#i-il"), ilce = $("#i-ilce"), gruplar = $$("optgroup", ilce);
  const suz = () => {
    const [ad, yer] = ilce.value.split("|");
    let l = kalem.filter(li => yer ? li.dataset.il === ad && li.dataset.ilce === yer : li.dataset.il === il.value), yakinlar = [];
    if (yer && !l.length) {
      const [latitude, longitude] = ilce.selectedOptions[0].dataset.k.split(",").map(Number);
      yakinlar = enYakin({latitude, longitude}, kalem); l = yakinlar.map(k => k[1]);
    }
    $$(".uzak", $("#ist-liste")).forEach(u => u.remove());
    kalem.forEach(li => { li.hidden = !l.includes(li); li.style.order = ""; });
    yakinlar.forEach(([k, li], i) => { li.style.order = i; $("h3", li).after(el("p", {className: "uzak", textContent: uzakYaz(k, "yaklasik" in li.dataset)})); });
    $("#ist-liste").classList.toggle("bekle", !l.length);
    $("#ist-sayi").textContent = yakinlar.length ? `${yer === "Merkez" ? ad + " Merkez" : yer} ilçe sınırlarında istasyon yok. En yakın 3 istasyon:` : l.length ? `${l.length} istasyon` : "İl veya ilçe seçin.";
  };
  // İl seçilince yalnız o ilin ilçeleri kalır; il boşken bütün ilçeler aranır.
  const ilceDoldur = () => { ilce.replaceChildren(ilce.options[0], ...gruplar.filter(g => !il.value || g.label === il.value)); ilce.value = ""; };
  il.addEventListener("change", () => { ilceDoldur(); suz(); });
  ilce.addEventListener("change", () => {
    if (ilce.value && !il.value) { const v = ilce.value; il.value = v.split("|")[0]; ilceDoldur(); ilce.value = v; }
    suz();
  });
  istForm.addEventListener("submit", e => e.preventDefault());
  ilceDoldur(); suz();
  const yakin = $("#yakin"), bosGun = new Map();
  konumBaglan(kalem, (l, son) => {
    yakin.hidden = false;
    yakin.replaceChildren(...l.map(([k, li]) => {
      const y = li.cloneNode(true), ilk = el("p", {className: "ilk-gun"});
      y.hidden = false; y.style.order = ""; $(".uzak", y)?.remove(); $("h3", y).after(el("p", {className: "uzak", textContent: uzakYaz(k, "yaklasik" in li.dataset)})); $(".dugmeler", y).before(ilk);
      if (son) {
        const no = li.dataset.id;
        if (!bosGun.has(no)) bosGun.set(no, iste("/api/takvim?istasyon=" + no).then(t => t.gunler.find(g => g.bos)?.tarih));
        bosGun.get(no).then(t => { ilk.textContent = t ? "İlk boş gün: " + gunAd(t) : "Yakında boş gün yok."; }).catch(() => bosGun.delete(no));
      }
      return y;
    }));
  });
}

/* Evde ön kontrol: işaretler yalnız bu cihazda durur. */
const onForm = $("#on-kontrol");
if (onForm) {
  const sorular = $$(".on-soru", onForm), sakla = v => { try { v ? localStorage.setItem("onkontrol", JSON.stringify(v)) : localStorage.removeItem("onkontrol"); } catch { /* Depolama kapalıysa sayfada kalır. */ } };
  const goster = () => {
    const f = new FormData(onForm), sorun = sorular.filter(s => $("[value='0']", s).checked), kalan = sorular.length - [...f].length;
    sorular.forEach(s => s.classList.toggle("sorunlu", sorun.includes(s)));
    $("#on-bas").textContent = kalan === sorular.length ? "Kontrole başlayın" : kalan ? `${kalan} madde kaldı` : sorun.length ? "Önce bunları giderin" : "Belirgin bir sorun yok";
    $("#on-metin").textContent = kalan === sorular.length ? "Her maddeyi deneyip işaretleyin." : sorun.length ? `Sorunlu ${sorun.length} madde:` : kalan ? "Şimdiye kadar sorun yok." : "Randevunuzu alabilirsiniz.";
    $("#on-sorun").replaceChildren(...sorun.map(s => el("li", {textContent: s.dataset.ad})));
    sakla(kalan === sorular.length ? null : Object.fromEntries(f));
  };
  try { for (const [k, v] of Object.entries(JSON.parse(localStorage.getItem("onkontrol")) || {})) { const r = $$("input", onForm).find(x => x.name === k && x.value === v); if (r) r.checked = true; } } catch { /* Bozuk kayıt yok sayılır. */ }
  onForm.addEventListener("change", goster); onForm.addEventListener("submit", e => e.preventDefault());
  onForm.addEventListener("reset", () => setTimeout(goster)); goster();
}

/* Sorular: bir anda tek konu görünür, arama bütün konulara bakar. */
const konular = $$(".konu");
if (konular.length) {
  const ara = $("#s-ara"), baglar = $$(".konular a");
  const goster = () => {
    const a = kucuk(ara.value.trim()), sec = konular.find(k => "#" + k.id === location.hash) || konular[0];
    let n = 0;
    konular.forEach((k, i) => {
      $$(".soru", k).forEach(s => { s.hidden = !!a && !kucuk(s.textContent).includes(a); s.open = !!a && !s.hidden; n += !s.hidden; });
      k.hidden = a ? !$(".soru:not([hidden])", k) : k !== sec;
      if (!a && k === sec) baglar[i].setAttribute("aria-current", "true"); else baglar[i].removeAttribute("aria-current");
    });
    $("#s-sayi").textContent = a ? (n ? `${n} soru bulundu` : "Bu kelimeyle soru bulunamadı. Daha kısa bir kelime deneyin.") : "";
  };
  ara.addEventListener("input", goster);
  baglar.forEach(b => b.addEventListener("click", e => { e.preventDefault(); ara.value = ""; history.replaceState(null, "", b.hash); goster(); }));
  addEventListener("hashchange", goster);
  goster();
}

/* Takvim ve saat seçimi */
function tarihSecici(kok, degisti) {
  let istasyon, gunler = [], ay = "", tarih = "", saat = "", no = 0;
  const bas = el("strong"), geri = el("button", {type: "button", textContent: "‹", ariaLabel: "Önceki ay"}), ileri = el("button", {type: "button", textContent: "›", ariaLabel: "Sonraki ay"});
  const izgara = el("div", {className: "gunler"}), durum = el("p", {className: "ipucu"}), saatler = el("div", {className: "saat-kutu"});
  durum.setAttribute("role", "status");
  kok.replaceChildren(el("div", {className: "takvim"}, el("div", {className: "takvim-bas"}, geri, bas, ileri), el("div", {className: "hafta", ariaHidden: "true"}, ..."Pzt Sal Çar Per Cum Cmt Paz".split(" ").map(g => el("span", {textContent: g}))), izgara), el("div", {}, durum, saatler));
  const aylar = () => [...new Set(gunler.map(g => g.tarih.slice(0, 7)))];
  const ciz = () => {
    const l = aylar(), i = l.indexOf(ay), [y, a] = ay.split("-").map(Number), bilgi = new Map(gunler.map(g => [g.tarih, g]));
    bas.textContent = new Date(y, a - 1, 1).toLocaleDateString("tr-TR", {month: "long", year: "numeric"});
    geri.disabled = i <= 0; ileri.disabled = i === l.length - 1;
    izgara.replaceChildren(...Array.from({length: new Date(y, a, 0).getDate()}, (_, n) => {
      const t = `${ay}-${String(n + 1).padStart(2, "0")}`, g = bilgi.get(t), b = el("button", {type: "button", textContent: n + 1, disabled: !g?.bos, ariaPressed: String(t === tarih)});
      b.setAttribute("aria-label", gunAd(t) + (g?.bos ? "" : ", seçilemez"));
      if (g?.neden) b.title = g.neden;
      if (!n) b.style.gridColumnStart = (new Date(y, a - 1, 1).getDay() + 6) % 7 + 1;
      b.addEventListener("click", () => { tarih = t; saat = ""; ciz(); $(`[aria-pressed="true"]`, izgara)?.focus(); saatGetir(); degisti(tarih, saat); });
      return b;
    }));
  };
  const saatGetir = async () => {
    const bu = ++no;
    saatler.replaceChildren();
    if (!tarih) { durum.textContent = "Takvimden bir gün seçin. Soluk günler kapalı veya dolu."; return; }
    durum.textContent = "Saatler yükleniyor.";
    try {
      const {saatler: s} = await iste("/api/saatler?" + new URLSearchParams({istasyon, tarih}));
      if (bu !== no) return;
      if (saat && !s.includes(saat)) { saat = ""; degisti(tarih, saat); }
      durum.textContent = s.length ? `${gunAd(tarih)} için saat seçin.` : "Bu gün boş saat kalmadı. Başka bir gün seçin.";
      for (const [ad, l] of [["Sabah", s.filter(x => x < "12:00")], ["Öğleden sonra", s.filter(x => x >= "12:00")]]) if (l.length) saatler.append(el("h3", {textContent: ad}), el("div", {className: "saatler"}, ...l.map(x => {
        const b = el("button", {type: "button", textContent: x, ariaPressed: String(x === saat)});
        b.addEventListener("click", () => { saat = x; $$("button", saatler).forEach(d => { d.ariaPressed = String(d === b); }); degisti(tarih, saat); });
        return b;
      })));
    } catch (h) { if (bu === no) durum.textContent = h.message; }
  };
  const kaydir = y => { const l = aylar(); ay = l[l.indexOf(ay) + y]; ciz(); };
  geri.addEventListener("click", () => kaydir(-1)); ileri.addEventListener("click", () => kaydir(1));
  return async (yeniIstasyon, t = "", s = "") => {
    istasyon = yeniIstasyon; tarih = saat = ""; no++; saatler.replaceChildren(); durum.textContent = "Takvim yükleniyor.";
    const bu = no;
    try {
      const g = (await iste("/api/takvim?istasyon=" + istasyon)).gunler;
      if (bu !== no) return;
      gunler = g;
      if (gunler.find(x => x.tarih === t)?.bos) { tarih = t; saat = s; }
      ay = (tarih || gunler.find(x => x.bos)?.tarih || gunler[0].tarih).slice(0, 7);
      ciz(); degisti(tarih, saat); await saatGetir();
    } catch (h) { if (bu === no) durum.textContent = h.message; }
  };
}

/* Plaka: kural sunucuda tek yerde durur. */
function plakaDenetle(giris, not) {
  const ilk = not.textContent;
  let zaman, no = 0;
  const denetle = async () => {
    clearTimeout(zaman);
    const bu = ++no;
    try {
      const p = await iste("/api/plaka", {plaka: giris.value});
      if (bu === no) { giris.value = p.plaka; giris.removeAttribute("aria-invalid"); not.className = "ipucu dogru"; not.textContent = `${p.il} plakası, biçimi doğru.`; }
      return p.plaka;
    } catch (h) {
      if (bu === no) { giris.setAttribute("aria-invalid", "true"); not.className = "ipucu yanlis"; not.textContent = h.message; }
      return null;
    }
  };
  giris.addEventListener("input", () => {
    const k = giris.selectionStart;
    giris.value = giris.value.toUpperCase().replace(/[^\p{L}\d ]/gu, ""); giris.setSelectionRange(k, k);
    no++; giris.removeAttribute("aria-invalid"); not.className = "ipucu"; not.textContent = ilk;
    clearTimeout(zaman);
    if (giris.value.trim()) zaman = setTimeout(denetle, 800);
  });
  return denetle;
}

/* Randevu sihirbazı */
const rForm = $("#randevu-form");
if (rForm) {
  const q = new URLSearchParams(location.search), adimlar = $$("[data-adim]", rForm), asama = $$("[data-git]"), il = $("#r-il"), hata = $(".hata", rForm);
  const d = {arac: "", istasyon: "", tarih: "", saat: "", plaka: "", adim: 1, ...oku("randevu")};
  for (const k of ["arac", "istasyon", "tarih", "saat", "plaka"]) if (q.get(k)) d[k] = q.get(k);
  const secili = ad => $(`[name=${ad}]:checked`, rForm), radyo = (ad, v) => $$(`[name=${ad}]`, rForm).find(x => x.value === v);
  const plakaDogrula = rForm.plaka && plakaDenetle(rForm.plaka, $("#r-plaka-not"));
  let yuklenen = "", ucretNo = 0;
  const tamamMi = n => n === 1 ? !!d.arac : n === 2 ? !!d.istasyon : n === 3 ? !!(d.tarih && d.saat) : true;
  const enIleri = () => [1, 2, 3].find(n => !tamamMi(n)) || 4;
  const ozet = async () => {
    const a = secili("arac"), i = secili("istasyon"), no = ++ucretNo;
    $("#o-arac").textContent = a?.dataset.ad || "Seçilmedi";
    $("#o-istasyon").textContent = i?.dataset.ad || "Seçilmedi";
    $("#o-gun").textContent = d.tarih ? gunAd(d.tarih) : "Seçilmedi";
    $("#o-saat").textContent = d.saat || "Seçilmedi";
    if (a) $("#o-gorsel").src = `/static/gorsel/arac-${a.value}.webp?v=${$("#o-gorsel").dataset.surum}`;
    yaz("randevu", d);
    asama.forEach((b, n) => { b.disabled = n + 1 > enIleri(); b.classList.toggle("bitti", n + 1 < 4 && tamamMi(n + 1)); });
    if (!a) return;
    try {
      const o = await iste("/api/hesap?" + new URLSearchParams({arac: a.value, ...(d.tarih ? {gun: d.tarih} : {})}));
      if (no !== ucretNo) return;
      $("#o-ucret").textContent = o.muayene; $("#o-ucret-satir").hidden = $("#o-not").hidden = false;
      $("#o-not").textContent = (o.egzoz_muaf ? "" : `Geçerli egzoz ölçümünüz yoksa ${o.egzoz} eklenir. `) + "Ücret istasyonda ödenir." + (o.kesin ? "" : ` ${o.yil} tutarı hesaplanmıştır, değişebilir.`);
    } catch { /* Ücret gösterilemezse randevu yine alınır. */ }
  };
  const takvimAc = tarihSecici($("#r-tarih"), (t, s) => { d.tarih = t; d.saat = s; hata.textContent = ""; ozet(); });
  const git = (n, odak = true) => {
    d.adim = Math.min(n, enIleri());
    adimlar.forEach(a => { a.hidden = Number(a.dataset.adim) !== d.adim; });
    asama.forEach((b, i) => { if (i + 1 === d.adim) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current"); });
    $("#geri").hidden = d.adim === 1;
    $("#ileri").hidden = d.adim === 4 && !rForm.plaka;
    $("#ileri").textContent = d.adim === 4 ? "Randevuyu onayla" : "Devam et";
    hata.textContent = "";
    if (d.adim === 3 && yuklenen !== d.istasyon) { yuklenen = d.istasyon; takvimAc(d.istasyon, d.tarih, d.saat); }
    ozet();
    if (odak) { adimlar[d.adim - 1].focus({preventScroll: true}); $(".randevu").scrollIntoView({block: "start"}); }
  };
  const ilSec = () => {
    let n = 0;
    $$(".ist-sec label").forEach(l => { l.hidden = l.dataset.il !== il.value; n += !l.hidden; });
    $$(".ist-sec label").forEach(l => { l.style.order = ""; $(".uzak", l).textContent = ""; });
    $("#r-ist-not").textContent = n ? `${il.value} ilinde ${n} istasyon var.` : "İl seçince istasyonlar burada görünür.";
  };
  const istasyonDegis = v => { if (v !== d.istasyon) { d.istasyon = v; d.tarih = d.saat = ""; yuklenen = ""; } };
  if (radyo("arac", d.arac)) radyo("arac", d.arac).checked = true; else d.arac = "";
  const ri = radyo("istasyon", d.istasyon);
  if (ri) { ri.checked = true; il.value = ri.closest("label").dataset.il; } else { d.istasyon = ""; il.value = ""; }
  if (!/^\d{4}-\d\d-\d\d$/.test(d.tarih)) d.tarih = d.saat = "";
  if (rForm.plaka) { rForm.plaka.value = d.plaka; rForm.plaka.addEventListener("input", () => { d.plaka = rForm.plaka.value; hata.textContent = ""; yaz("randevu", d); }); }
  ilSec();
  il.addEventListener("change", () => {
    ilSec();
    const s = secili("istasyon"), l = $$(".ist-sec label:not([hidden]) input");
    if (s) s.checked = false;
    if (l.length === 1) l[0].checked = true;
    istasyonDegis(l.length === 1 ? l[0].value : ""); ozet();
  });
  konumBaglan($$(".ist-sec label"), l => {
    const yakin = new Map(l.map(([k, o], i) => [o, [k, i]]));
    il.value = ""; $("#r-ist-not").textContent = "Size en yakın 3 istasyon:";
    $$(".ist-sec label").forEach(o => {
      const y = yakin.get(o);
      o.hidden = !y; o.style.order = y ? y[1] : ""; $(".uzak", o).textContent = y ? uzakYaz(y[0], "yaklasik" in o.dataset) : "";
      if (!y && $("input", o).checked) { $("input", o).checked = false; istasyonDegis(""); ozet(); }
    });
  });
  $$(".kayitli button").forEach(b => b.addEventListener("click", () => {
    radyo("arac", b.dataset.arac).checked = true; d.arac = b.dataset.arac; d.plaka = rForm.plaka.value = b.dataset.plaka; git(2);
  }));
  rForm.addEventListener("change", e => {
    // Plaka hatası yazarken silinir; burada silinirse düğme, tıklanırken yerinden kayar.
    if (e.target === rForm.plaka) return;
    hata.textContent = "";
    if (e.target.name === "arac") d.arac = e.target.value;
    if (e.target.name === "istasyon") istasyonDegis(e.target.value);
    ozet();
  });
  asama.forEach(b => b.addEventListener("click", () => git(Number(b.dataset.git))));
  $("#geri").addEventListener("click", () => git(d.adim - 1));
  rForm.addEventListener("submit", e => {
    e.preventDefault();
    if (d.adim < 4) {
      if (tamamMi(d.adim)) return git(d.adim + 1);
      hata.textContent = {1: "Devam etmek için aracınızı seçin.", 2: $(".ist-sec label:not([hidden])") ? "Bir istasyon seçin." : "İlinizi seçin veya konumunuzu kullanın.", 3: d.tarih ? "Bir saat seçin." : "Bir gün seçin."}[d.adim];
      return;
    }
    if (!rForm.plaka) return;
    gonder(rForm, $("#ileri"), async () => {
      const plaka = await plakaDogrula();
      if (!plaka) { rForm.plaka.focus(); throw new Error("Plakayı düzeltin."); }
      let r;
      try { r = await iste("/api/randevu", {istasyon: Number(d.istasyon), arac: d.arac, plaka, tarih: d.tarih, saat: d.saat}); }
      catch (h) {
        if (h.kod === 401) { location.href = "/giris?sonra=/randevu"; return; }
        yuklenen = ""; throw h; // Takvime dönülürse boş saatler yeniden okunur.
      }
      yaz("randevu");
      $("#tamam-takvim").href = "/takvim.ics?" + new URLSearchParams({ad: "randevu", gun: r.tarih, saat: r.saat, istasyon: r.istasyon.id});
      $("#tamam-liste").replaceChildren(...[["Gün", gunAd(r.tarih)], ["Saat", r.saat], ["İstasyon", r.istasyon.ad], ["Adres", r.istasyon.adres], ["Araç", r.arac_ad], ["Plaka", r.plaka]].map(([a, b]) => el("div", {}, el("dt", {textContent: a}), el("dd", {textContent: b}))));
      $(".randevu-ic").hidden = $(".asama").hidden = true;
      const t = $("#randevu-tamam"); t.hidden = false; t.focus({preventScroll: true}); scrollTo(0, 0);
    });
  });
  // Bağlantıyla gelen saat seçimi doğrulansın diye takvim üçüncü adımda açılır.
  git(q.has("arac") || q.has("istasyon") ? Math.min(3, enIleri()) : Math.max(1, Math.min(d.adim, enIleri())), false);
  if (q.size) history.replaceState(null, "", "/randevu");
}

/* Üyelik */
const uForm = $("#uye-form");
if (uForm) {
  const g = $(".goster", uForm);
  g.addEventListener("click", () => { const a = uForm.sifre.type === "password"; uForm.sifre.type = a ? "text" : "password"; g.textContent = a ? "Gizle" : "Göster"; g.setAttribute("aria-pressed", a); });
  uForm.addEventListener("submit", e => {
    e.preventDefault();
    gonder(uForm, $("[type=submit]", uForm), async () => {
      const v = {eposta: uForm.eposta.value, sifre: uForm.sifre.value};
      if (uForm.ad) Object.assign(v, {ad: uForm.ad.value, onay: uForm.onay.checked});
      if (!v.eposta || !v.sifre) throw new Error(uForm.ad ? "E-posta ve şifrenizi yazın." : "E-posta veya kullanıcı adınızı ve şifrenizi yazın.");
      // Kullanıcı adında @ olmaz; yazan kişi istasyon çalışanı veya yöneticidir.
      if (!uForm.ad && !v.eposta.includes("@")) { await iste("/api/yetkili/giris", {kullanici: v.eposta.trim(), sifre: v.sifre}); return location.replace("/yetkili"); }
      await iste(uForm.dataset.adres, v);
      location.replace(uForm.dataset.sonra);
    });
  });
}

/* Hesabım */
const cikis = $("#cikis");
if (cikis) {
  const kutu = $("#iptal-kutu");
  let iptalKod = "";
  cikis.addEventListener("click", async () => { try { await iste("/api/cikis", {}); yaz("randevu"); yaz("sohbet"); location.replace("/"); } catch (h) { cikis.textContent = h.message; } });
  $$("[data-kod]").forEach(li => {
    const degis = $(".degis", li), ac = $(".degistir", li);
    let secim = ["", ""], yukle;
    const ayarla = a => { degis.hidden = !a; ac.setAttribute("aria-expanded", a); };
    ac.addEventListener("click", () => { ayarla(degis.hidden); if (!degis.hidden) (yukle ||= tarihSecici($(".tarih-sec", li), (t, s) => { secim = [t, s]; }))(li.dataset.istasyon); });
    $(".vazgec", li).addEventListener("click", () => { ayarla(false); ac.focus(); });
    $(".kaydet", li).addEventListener("click", e => gonder(degis, e.currentTarget, async () => {
      if (!secim[0] || !secim[1]) throw new Error("Yeni gün ve saati seçin.");
      try { await iste("/api/randevu/degistir", {kod: li.dataset.kod, tarih: secim[0], saat: secim[1]}); } catch (h) { yukle(li.dataset.istasyon, ...secim); throw h; }
      location.reload();
    }));
    $(".iptal", li).addEventListener("click", () => { iptalKod = li.dataset.kod; $(".hata", kutu).textContent = ""; kutu.showModal(); });
  });
  $(".hayir", kutu).addEventListener("click", () => kutu.close());
  $(".evet", kutu).addEventListener("click", e => gonder(kutu, e.currentTarget, async () => { await iste("/api/randevu/iptal", {kod: iptalKod}); location.reload(); }));
  const aForm = $("#arac-form"), aKutu = $("#arac-kutu"), aPlaka = plakaDenetle(aForm.plaka, $("#a-plaka-not"));
  const egzozGoster = () => { aForm.egzoz.closest(".soru-kutu").hidden = !aForm.arac.selectedOptions[0].dataset.egzoz; };
  aForm.arac.addEventListener("change", egzozGoster); egzozGoster();
  aForm.addEventListener("submit", e => { e.preventDefault(); gonder(aForm, $("button", aForm), async () => {
    const plaka = await aPlaka();
    if (!plaka) { aForm.plaka.focus(); throw new Error("Plakayı düzeltin."); }
    await iste("/api/arac", {plaka, arac: aForm.arac.value, ...Object.fromEntries(["muayene", "sigorta", "egzoz"].map(k => [k, aForm[k].value || null]))});
    location.reload();
  }); });
  $$("[data-arac]").forEach(li => {
    const a = JSON.parse(li.dataset.arac), sil = $(".arac-sil", li);
    let emin = false;
    $(".arac-duzenle", li).addEventListener("click", () => {
      for (const k of ["plaka", "arac", "muayene", "sigorta", "egzoz"]) aForm[k].value = a[k];
      aForm.plaka.readOnly = true; $("summary", aKutu).textContent = a.plaka + " bilgilerini düzenle"; aKutu.open = true; egzozGoster();
      aKutu.scrollIntoView({block: "center"}); aForm.muayene.focus({preventScroll: true});
    });
    sil.addEventListener("click", () => { if (!emin) { emin = true; sil.textContent = "Emin misiniz?"; return; } gonder(li, sil, async () => { await iste("/api/arac/sil", {id: a.id}); location.reload(); }); });
  });
  const sif = $("#sifre-form"), sil = $("#sil-form");
  sif.addEventListener("submit", e => { e.preventDefault(); $(".tamam-not", sif).textContent = ""; gonder(sif, $(".dugme", sif), async () => { await iste("/api/sifre", {eski: sif.eski.value, yeni: sif.yeni.value}); sif.reset(); $(".tamam-not", sif).textContent = "Şifreniz değişti. Diğer cihazlardaki oturumlar kapandı."; }); });
  sil.addEventListener("submit", e => { e.preventDefault(); gonder(sil, $(".dugme", sil), async () => { await iste("/api/hesap-sil", {sifre: sil.sifre.value}); yaz("randevu"); location.replace("/"); }); });
}

/* Asistan */
const sohbet = $("#sohbet"), ac = $(".sohbet-ac"), kutu = $(".mesajlar"), sForm = $("form", sohbet);
let hafiza = oku("sohbet") || {durum: {}, mesajlar: []}, mesgul = false;
function mesajEkle(m, canli) {
  const b = el("div", {className: "mesaj" + (m.ben ? " ben" : "")}, ...m.metin.map(t => el("p", {textContent: t})));
  if (m.kaynak) b.append(el("p", {className: "kay"}, "Kaynak: ", el("a", {href: m.kaynak[1], rel: "noopener", target: "_blank", textContent: m.kaynak[0]})));
  $$(".secim-dugmeler", kutu).forEach(x => x.remove());
  kutu.append(b);
  if (m.dugmeler?.length) kutu.append(el("div", {className: "secim-dugmeler"}, ...m.dugmeler.map(d => {
    if (d.adres) return el("a", {href: d.adres, textContent: d.etiket, ...(d.adres.startsWith("http") ? {target: "_blank", rel: "noopener"} : {})});
    const x = el("button", {type: "button", textContent: d.etiket}); x.addEventListener("click", () => sor(d.mesaj, d.etiket)); return x;
  })));
  if (canli) { hafiza.mesajlar = [...hafiza.mesajlar, m].slice(-40); yaz("sohbet", hafiza); }
  if (m.ben) kutu.scrollTop = kutu.scrollHeight; else b.scrollIntoView({block: "nearest"}), kutu.scrollTop = Math.min(kutu.scrollHeight, b.offsetTop - kutu.offsetTop - 60);
}
async function sor(mesaj, gorunen) {
  if (mesgul) return;
  mesgul = true;
  mesajEkle({ben: true, metin: [gorunen || mesaj]}, true);
  const bekle = el("div", {className: "mesaj", textContent: "Yazıyor…"}); kutu.append(bekle); kutu.scrollTop = kutu.scrollHeight;
  const kimlik = hafiza;
  try {
    const c = await iste("/api/sohbet", {mesaj, durum: hafiza.durum});
    bekle.remove();
    if (kimlik === hafiza) { hafiza.durum = c.durum; mesajEkle({metin: c.metin, dugmeler: c.dugmeler, kaynak: c.kaynak}, true); }
  } catch (h) { bekle.remove(); mesajEkle({metin: [h.message]}); if (!gorunen) sForm.mesaj.value = mesaj; }
  finally { mesgul = false; if (!sohbet.hidden) sForm.mesaj.focus({preventScroll: true}); }
}
const KARSILAMA = {metin: ["Merhaba. Ücret, belge, süre, istasyon ve randevu sorularınızı yazın.", "Kişisel bilgi yazmayın; plaka gerekmiyor."], dugmeler: [["Ne kadar öderim?", "ucret"], ["Ne götüreyim?", "belgeler"], ["Ne kadar sürer?", "sure"], ["Muayenem gecikti", "gecikme"]].map(([etiket, k]) => ({etiket, mesaj: "#" + k}))};
function sohbetAyarla(acik) {
  if (acik && !kutu.children.length) { mesajEkle(KARSILAMA); hafiza.mesajlar.forEach(m => mesajEkle(m)); }
  sohbet.hidden = !acik; ac.hidden = acik; ac.setAttribute("aria-expanded", acik);
  document.documentElement.classList.toggle("sohbet-acik", acik);
  if (acik) { menuAyarla(false); kutu.scrollTop = hafiza.mesajlar.length ? kutu.scrollHeight : 0; sForm.mesaj.focus(); } else ac.focus();
}
ac.addEventListener("click", () => sohbetAyarla(true));
$(".sohbet-kapat").addEventListener("click", () => sohbetAyarla(false));
$(".sohbet-sil").addEventListener("click", () => { hafiza = {durum: {}, mesajlar: []}; yaz("sohbet"); kutu.replaceChildren(); mesajEkle(KARSILAMA); sForm.mesaj.focus(); });
sForm.addEventListener("submit", e => { e.preventDefault(); const m = sForm.mesaj.value.trim(); if (m && !mesgul) { sForm.reset(); sor(m); } });
document.addEventListener("keydown", e => {
  if (e.key === "Escape") { if (!sohbet.hidden) sohbetAyarla(false); else if (menu.classList.contains("acik")) { menuAyarla(false); ham.focus(); } }
  if (e.key === "Tab" && !sohbet.hidden && matchMedia("(max-width:47.99rem)").matches) {
    const o = $$("button,a,input,[tabindex]", sohbet), i = o.indexOf(document.activeElement);
    if (e.shiftKey ? i <= 0 : i === o.length - 1) { e.preventDefault(); o[e.shiftKey ? o.length - 1 : 0].focus(); }
  }
});

/* Ana ekrana ekleme: yalnız tarayıcı uygunsa görünür. */
addEventListener("beforeinstallprompt", e => {
  e.preventDefault();
  const b = $("#ekle");
  b.hidden = false; b.onclick = async () => { b.hidden = true; await e.prompt(); };
});
