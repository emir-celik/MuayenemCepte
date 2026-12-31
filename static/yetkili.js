"use strict";
const giris = $("#giris"), govde = document.body.dataset, yonetici = govde.gorev === "yonetici";
const ASAMA = {bekliyor: "Bekliyor", iceride: "İçeride", gecti: "Geçti", kaldi: "Kaldı", gelmedi: "Gelmedi", iptal: "İptal"};
if (giris) {
  $("#g-ad").focus();
  giris.addEventListener("submit", e => {
    e.preventDefault();
    gonder(giris, $("button", giris), async () => {
      if (!giris.kullanici.value.trim() || !giris.sifre.value) throw new Error("Kullanıcı adınızı ve şifrenizi yazın.");
      await iste("/api/yetkili/giris", {kullanici: giris.kullanici.value, sifre: giris.sifre.value});
      location.reload();
    });
  });
} else {
  const api = async (yol, veri) => {
    try { return await iste("/api/yetkili/" + yol, veri); } catch (h) { if (h.kod === 401) location.reload(); throw h; }
  };
  const satirDl = l => l.map(([a, b]) => el("div", {}, el("dt", {textContent: a}), el("dd", {textContent: b})));
  const durum = a => el("span", {className: "durum d-" + a, textContent: ASAMA[a]});
  const kay = (t, n) => { const g = new Date(t + "T12:00Z"); g.setUTCDate(g.getUTCDate() + n); return g.toISOString().slice(0, 10); };
  const hucre = (baslik, sinif, ...ic) => { const h = el("td", {className: sinif}, ...ic); h.dataset.b = baslik; return h; };

  /* Bölümler */
  const bolumler = ["randevular", "rapor", "calisanlar", "hesap"];
  const bolumAc = () => {
    const b = bolumler.includes(location.hash.slice(1)) ? location.hash.slice(1) : "randevular";
    bolumler.forEach(x => { $("#b-" + x).hidden = x !== b; });
    $$(".p-ust nav a").forEach(a => { if (a.hash === "#" + b) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    scrollTo(0, 0);
    ({randevular: getir, rapor: raporGetir, calisanlar: calisanGetir})[b]?.();
  };
  addEventListener("hashchange", bolumAc);
  $("#cikis").addEventListener("click", async () => { try { await api("cikis", {}); } finally { location.reload(); } });

  /* Randevular */
  const gun = $("#gun"), ist = $("#istasyon"), ara = $("#ara");
  let liste = [], an = "", suzgec = "", no = 0, calisan = [];
  const getir = async () => {
    if (!gun.value) return;
    const bu = ++no;
    try {
      const j = await api("randevular?" + new URLSearchParams({bas: gun.value, bit: gun.value, ...(ist?.value ? {istasyon: ist.value} : {})}));
      if (bu !== no) return;
      liste = j.randevular; an = j.an; $("#liste-hata").textContent = ""; ciz();
    } catch (h) { if (bu === no) $("#liste-hata").textContent = h.message; }
  };
  const ciz = () => {
    const a = kucuk(ara.value).replace(/\s/g, ""), bulunan = liste.filter(r => kucuk(r.plaka + r.ad + r.kod).replace(/\s/g, "").includes(a));
    $("#gun-ad").textContent = gunAd(gun.value) + (gun.value === govde.bugun ? ", bugün" : "");
    $(".p-sekme").replaceChildren(...[["", "Hepsi"], ...Object.entries(ASAMA)].map(([k, ad]) => {
      const b = el("button", {type: "button", ariaPressed: String(suzgec === k)}, ad, el("b", {textContent: bulunan.filter(r => !k || r.asama === k).length}));
      b.addEventListener("click", () => { suzgec = k; ciz(); $(`.p-sekme [aria-pressed="true"]`).focus(); });
      return b;
    }));
    const l = bulunan.filter(r => !suzgec || r.asama === suzgec), tekIst = !yonetici || !!ist.value;
    $$(".ist-kol").forEach(k => { k.hidden = tekIst; });
    $("#satirlar").replaceChildren(...l.map(r => {
      const b = el("button", {type: "button", className: "dugme kucuk" + (["bekliyor", "iceride"].includes(r.asama) ? "" : " ikinci"), textContent: r.asama === "iceride" ? "Sonuç gir" : r.asama === "bekliyor" && r.tarih <= govde.bugun ? "İşlem yap" : "Ayrıntı"});
      b.append(el("span", {className: "gizli", textContent: ": " + r.plaka}));
      b.addEventListener("click", () => ac(r));
      const d = hucre("Durum", "", el("div", {}, durum(r.asama), ...(r.kusur_ad.length ? [el("small", {textContent: r.kusur_ad.join(", ")})] : [])));
      const i = hucre("İstasyon", "", r.istasyon); i.hidden = tekIst;
      return el("tr", {className: r.asama}, hucre("Saat", "", el("strong", {textContent: r.saat})), hucre("Plaka", "", el("strong", {textContent: r.plaka})), hucre("Araç sahibi", "", r.ad), hucre("Araç", "", r.arac_ad), i, d,
        hucre("Denetleyen", "", r.denetci || "-"), hucre("Alınan ücret", "sag", el("div", {}, r.odeme ? para(r.toplam) : "-", ...(r.odeme ? [el("small", {textContent: r.odeme_ad})] : []))), hucre("", "islem sag", b));
    }));
    $(".p-tablo").hidden = !l.length;
    $("#liste-not").textContent = l.length ? "" : liste.length ? "Bu aramaya veya duruma uyan randevu yok." : "Bu gün için randevu yok.";
  };
  gun.addEventListener("change", getir); ist?.addEventListener("change", getir); ara.addEventListener("input", ciz);
  $$("[data-kay]").forEach(b => b.addEventListener("click", () => { gun.value = kay(gun.value || govde.bugun, Number(b.dataset.kay)); getir(); }));
  $("#bugun").addEventListener("click", () => { gun.value = govde.bugun; getir(); });
  // Başka görevlinin yaptığı işlem de görünsün.
  setInterval(() => { if (!document.hidden && !$("dialog[open]") && !$("#b-randevular").hidden) getir(); }, 60000);

  /* Randevu ayrıntısı */
  const kutu = $("#detay");
  const calisanYukle = async () => { calisan = (await api("calisanlar")).calisanlar; };
  const uygula = r => { liste = liste.map(x => x.id === r.id ? r : x); ciz(); detayCiz(r); };
  const ac = r => { detayCiz(r); kutu.showModal(); kutu.scrollTop = 0; };
  kutu.addEventListener("click", e => { if (e.target === kutu) kutu.close(); });
  const detayCiz = r => {
    const kapat = el("button", {type: "button", className: "dugme ikinci kucuk kapat", textContent: "Kapat"});
    kapat.addEventListener("click", () => kutu.close());
    const ic = [el("div", {className: "p-detay-bas"}, el("h2", {id: "d-bas", textContent: r.plaka}), durum(r.asama), kapat),
      el("div", {className: "p-iki"}, el("dl", {className: "satirlar"}, ...satirDl([["Araç sahibi", r.ad], ["Araç", r.arac_ad], ["Randevu kodu", r.kod]])),
        el("dl", {className: "satirlar"}, ...satirDl([["Randevu", `${r.tarih.split("-").reverse().join(".")} ${r.saat}`], ["İstasyon", r.istasyon], ["Randevu alındı", r.alindi]])))];
    if (r.sonuc) ic.push(el("h3", {textContent: "Muayene sonucu"}), el("dl", {className: "satirlar"}, ...satirDl([["Sonuç", r.sonuc_ad], ["Denetleyen", r.denetci], ["Sonuç saati", r.sonuc_an],
      ...(r.kusur_ad.length ? [["Kusurlar", r.kusur_ad.join(", ")]] : []), ...(r.aciklama ? [["Açıklama", r.aciklama]] : [])])));
    if (r.odeme) ic.push(el("h3", {textContent: "Alınan ücret"}), el("dl", {className: "satirlar p-tutar"}, ...satirDl([["Geliş", r.gelis_an], ["Muayene", r.tekrar ? "Ücretsiz tekrar" : para(r.ucret.muayene)],
      ...(r.ucret.gecikme ? [[`Gecikme (${r.gecikme_ay} ay)`, para(r.ucret.gecikme)]] : []), ...(r.ucret.egzoz ? [["Egzoz ölçümü", para(r.ucret.egzoz)]] : []), ["Ödeme", r.odeme_ad], ["Toplam", para(r.toplam)]])));
    if (r.asama === "bekliyor") ic.push(r.tarih <= govde.bugun ? kabulForm(r) : el("p", {className: "ipucu", textContent: "Randevu günü gelince buradan işlem yapılır."}));
    if (r.asama === "iceride") ic.push(sonucForm(r));
    if (r.islemler.length) ic.push(el("h3", {textContent: "İşlem geçmişi"}), el("ul", {className: "p-gecmis"}, ...r.islemler.map(i => el("li", {}, i.islem, el("span", {textContent: `${i.an}, ${i.kim}`})))));
    if (["iceride", "gecti", "kaldi", "gelmedi"].includes(r.asama)) {
      const ad = r.sonuc ? "Sonucu sil ve yeniden gir" : r.asama === "gelmedi" ? "Gelmedi kaydını geri al" : "Geliş ve ücret kaydını geri al";
      const b = el("button", {type: "button", className: "dugme ikinci tehlike kucuk", textContent: ad}), k = el("div", {className: "p-geri"}, el("p", {className: "hata", role: "alert"}), b);
      let emin = false;
      b.addEventListener("click", () => { if (!emin) { emin = true; b.textContent = "Emin misiniz? Onaylamak için yeniden basın"; return; } gonder(k, b, async () => uygula(await api("geri-al", {id: r.id}))); });
      ic.push(k);
    }
    $("#d-ic").replaceChildren(...ic);
  };
  const kabulForm = r => {
    const f = $("#t-kabul").content.cloneNode(true).firstElementChild;
    let sira = 0;
    f.tekrar.checked = r.tekrar_hakki; $("#k-tekrar", f).hidden = !r.tekrar_hakki;
    const veri = () => ({id: r.id, gecikme_ay: Math.min(600, Math.max(0, Math.trunc(Number(f.ay.value)) || 0)), egzoz: f.egzoz.checked, tekrar: f.tekrar.checked});
    const hesapla = async () => {
      const bu = ++sira;
      f.ay.disabled = f.tekrar.checked;
      try {
        const u = await api("hesap?" + new URLSearchParams(veri()));
        if (bu !== sira) return;
        f.egzoz.closest("label").hidden = !u.egzoz_var; $(".p-odeme", f).hidden = !u.toplam;
        $(".p-tutar", f).replaceChildren(...satirDl([["Muayene", para(u.muayene)], ["Gecikme", para(u.gecikme)], ...(u.egzoz_var ? [["Egzoz", para(u.egzoz)]] : []), ["Alınacak toplam", para(u.toplam)]]));
      } catch (h) { if (bu === sira) $(".hata", f).textContent = h.message; }
    };
    f.addEventListener("input", e => { if (e.target.name !== "odeme") hesapla(); });
    f.addEventListener("submit", e => { e.preventDefault(); gonder(f, $("button", f), async () => uygula(await api("geldi", {...veri(), odeme: f.odeme.value}))); });
    const g = $(".gelmedi", f);
    g.hidden = `${r.tarih}T${r.saat}` > an;
    g.addEventListener("click", () => gonder(f, g, async () => uygula(await api("gelmedi", {id: r.id}))));
    hesapla();
    return f;
  };
  const sonucForm = r => {
    const f = $("#t-sonuc").content.cloneNode(true).firstElementChild, s = f.denetci;
    const doldur = () => {
      const l = calisan.filter(c => c.etkin && c.gorev !== "yonetici" && c.istasyon_id === r.istasyon_id);
      s.replaceChildren(el("option", {value: "", textContent: l.length ? "Çalışan seçin" : "Bu istasyonda çalışan yok, önce ekleyin"}), ...l.map(c => el("option", {value: c.id, textContent: `${c.ad} (${c.gorev_ad})`})));
      if (govde.gorev === "denetci") s.value = govde.no;
    };
    doldur();
    calisanYukle().then(() => { const v = s.value; doldur(); if (v) s.value = v; }).catch(h => { $(".hata", f).textContent = h.message; });
    f.addEventListener("change", () => { $(".p-kusurlar", f).hidden = !f.sonuc.value || f.sonuc.value === "kusursuz"; });
    f.addEventListener("submit", e => { e.preventDefault(); gonder(f, $("button", f), async () => {
      if (!f.sonuc.value) throw new Error("Muayene sonucunu seçin.");
      if (!s.value) throw new Error("Aracı denetleyen çalışanı seçin.");
      uygula(await api("sonuc", {id: r.id, sonuc: f.sonuc.value, denetci: Number(s.value), kusurlar: $$("[name=kusur]:checked", f).map(k => k.value), aciklama: f.aciklama.value}));
    }); });
    return f;
  };

  /* Rapor */
  const rForm = $("#rapor-form"), bas = $("#bas"), bit = $("#bit");
  let rNo = 0;
  const aralik = a => { bit.value = govde.bugun; bas.value = a === "ay" ? govde.bugun.slice(0, 8) + "01" : a === "7" ? kay(govde.bugun, -6) : govde.bugun; raporGetir(); };
  $$("[data-aralik]").forEach(b => b.addEventListener("click", () => aralik(b.dataset.aralik)));
  rForm.addEventListener("change", () => raporGetir()); rForm.addEventListener("submit", e => e.preventDefault());
  const tablo = (baslik, l) => {
    const b = [baslik, "Randevu", "Geçti", "Kaldı", "Gelmedi", "Alınan ücret"];
    return el("table", {className: "p-tablo p-genis-tablo"}, el("thead", {}, el("tr", {}, ...b.map((x, i) => el("th", {textContent: x, className: i ? "sag" : ""})))),
      el("tbody", {}, ...l.map(x => el("tr", {}, ...[x.ad, x.randevu, x.gecti, x.kaldi, x.gelmedi, para(x.toplam)].map((v, i) => hucre(b[i], i ? "sag" : "", el(i ? "span" : "strong", {textContent: v})))))));
  };
  const sayilar = l => el("dl", {className: "p-sayilar"}, ...satirDl(l));
  const raporGetir = async () => {
    if (!bas.value || !bit.value) return;
    const bu = ++rNo;
    try {
      const {ozet: o} = await api("rapor?" + new URLSearchParams({bas: bas.value, bit: bit.value, ...($("#r-istasyon")?.value ? {istasyon: $("#r-istasyon").value} : {})}));
      if (bu !== rNo) return;
      $("#rapor-hata").textContent = "";
      if (!o.randevu && !o.iptal) return $("#rapor").replaceChildren(el("p", {className: "p-bos", textContent: "Bu aralıkta randevu yok."}));
      const biten = o.gecti + o.kaldi, enCok = o.kusurlar[0]?.adet;
      const kusur = o.kusurlar.length ? el("ul", {className: "p-cubuk"}, ...o.kusurlar.map(k => { const c = el("i"); c.style.width = 100 * k.adet / enCok + "%"; return el("li", {}, el("span", {textContent: k.ad}), el("strong", {textContent: `${k.adet} araç`}), c); })) : el("p", {textContent: "Bu aralıkta kalan araç yok."});
      $("#rapor").replaceChildren(
        sayilar([["Randevu", o.randevu], ["Bekliyor", o.bekliyor], ["İçeride", o.iceride], ["Geçti", o.gecti], ["Kaldı", o.kaldi], ["Gelmedi", o.gelmedi], ["İptal", o.iptal], ["Geçme oranı", biten ? "%" + Math.round(100 * o.gecti / biten) : "-"]]),
        el("div", {className: "p-rapor"}, el("div", {className: "p-kutu"}, el("h2", {textContent: "Alınan ücret"}), el("dl", {className: "satirlar p-tutar"}, ...satirDl([["Muayene", para(o.muayene)], ["Gecikme", para(o.gecikme)], ["Egzoz ölçümü", para(o.egzoz)], ["Nakit", para(o.nakit)], ["Kart", para(o.kart)], ["Toplam", para(o.toplam)]]))),
          el("div", {className: "p-kutu"}, el("h2", {textContent: "Araçlar neden kaldı?"}), kusur)),
        el("h2", {textContent: "Denetleyen çalışana göre"}), o.denetciler.length ? tablo("Çalışan", o.denetciler) : el("p", {textContent: "Henüz sonuç girilmedi."}),
        el("h2", {textContent: "Araç türüne göre"}), tablo("Araç", o.araclar),
        ...(o.istasyonlar.length > 1 ? [el("h2", {textContent: "İstasyona göre"}), tablo("İstasyon", o.istasyonlar)] : []));
    } catch (h) { if (bu === rNo) $("#rapor-hata").textContent = h.message; }
  };
  bas.value = bit.value = govde.bugun;

  /* Çalışanlar */
  const cForm = $("#calisan-form"), sKutu = $("#sifre-kutu"), cHata = $("#calisan-hata");
  let sifreNo = 0;
  const calisanGetir = async () => {
    try {
      await calisanYukle(); cHata.textContent = "";
      $("#calisanlar").replaceChildren(...calisan.map(c => {
        const s = el("tr", {className: c.etkin ? "" : "iptal"}, hucre("Ad soyad", "", el("strong", {textContent: c.ad})), hucre("Görev", "", c.gorev_ad), hucre("İstasyon", "", c.istasyon), hucre("Kullanıcı adı", "", c.kullanici), hucre("Giriş", "", c.etkin ? "Açık" : "Kapalı"));
        if (yonetici) {
          const d = el("button", {type: "button", className: "dugme ikinci kucuk" + (c.etkin ? " tehlike" : ""), textContent: c.etkin ? "Girişi kapat" : "Girişi aç"}), p = el("button", {type: "button", className: "dugme ikinci kucuk", textContent: "Şifre ver"});
          d.hidden = c.id === Number(govde.no);
          d.addEventListener("click", async () => { d.disabled = true; try { await api("calisan/durum", {id: c.id, etkin: !c.etkin}); await calisanGetir(); } catch (h) { cHata.textContent = h.message; d.disabled = false; } });
          p.addEventListener("click", () => { sifreNo = c.id; $("#sk-kim").textContent = c.ad; $("form", sKutu).reset(); $(".hata", sKutu).textContent = ""; sKutu.showModal(); });
          s.append(hucre("", "islem", el("div", {className: "dugmeler"}, d, p)));
        }
        return s;
      }));
    } catch (h) { cHata.textContent = h.message; }
  };
  $(".kapat", sKutu).addEventListener("click", () => sKutu.close());
  $("form", sKutu).addEventListener("submit", e => { e.preventDefault(); gonder(sKutu, $("button", sKutu), async () => { await api("calisan/sifre", {id: sifreNo, sifre: $("#sk-sifre").value}); if (sifreNo === Number(govde.no)) location.reload(); sKutu.close(); }); });
  if (cForm) {
    const gorev = () => { $("#c-ist-kutu").hidden = cForm.gorev.value === "yonetici"; };
    cForm.gorev.addEventListener("change", gorev);
    cForm.addEventListener("submit", e => { e.preventDefault(); gonder(cForm, $("button", cForm), async () => {
      await api("calisan", {ad: cForm.ad.value, kullanici: cForm.kullanici.value, sifre: cForm.sifre.value, gorev: cForm.gorev.value, istasyon: Number(cForm.istasyon.value) || null});
      cForm.reset(); gorev(); cForm.closest("details").open = false; await calisanGetir();
    }); });
  }
  const sForm = $("#sifre-form");
  sForm.addEventListener("submit", e => { e.preventDefault(); gonder(sForm, $("button", sForm), async () => { await api("sifre", {eski: sForm.eski.value, yeni: sForm.yeni.value}); location.reload(); }); });
  bolumAc();
}
