"""Niyet modelini eğitir, ölçer ve siteye uygun küçük ONNX dosyasına çevirir.

Kullanım: python -m egitim.egit
"""

import json
import random
import shutil
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import confusion_matrix, f1_score
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

from egitim.tasma import tasmaz_yap
from egitim.veri import kabul, kumeler

KOK = Path(__file__).resolve().parent.parent
CIKTI = KOK / "model"
# distilbert-base-turkish-cased de denendi: geliştirme kümesinde 0,884, bu model 0,963.
ADAYLAR = {"dbmdz/bert-base-turkish-cased": 6}
UZUNLUK = 48


def tohumla(n):
    random.seed(n), np.random.seed(n), torch.manual_seed(n)


def olasilik(model, tok, metinler):
    model.eval()
    parca = []
    with torch.no_grad():
        for i in range(0, len(metinler), 256):
            g = tok(metinler[i:i + 256], padding=True, truncation=True, max_length=UZUNLUK, return_tensors="pt").to(model.device)
            g.pop("token_type_ids", None)
            parca.append(model(**g).logits.float().softmax(-1).cpu())
    return torch.cat(parca).numpy()


def egit(ad, egitim, etiketler, tur, parti=32, hiz=4e-5):
    tohumla(7)
    tok = AutoTokenizer.from_pretrained(ad)
    no = {e: i for i, e in enumerate(etiketler)}
    model = AutoModelForSequenceClassification.from_pretrained(
        ad, num_labels=len(etiketler), id2label=dict(enumerate(etiketler)), label2id=no).cuda()
    y = np.array([no[n] for _, n in egitim])
    agirlik = torch.tensor(1 / np.sqrt(np.bincount(y, minlength=len(etiketler))), dtype=torch.float32)
    kayip = torch.nn.CrossEntropyLoss(weight=(agirlik / agirlik.mean()).cuda(), label_smoothing=0.05)
    opt = torch.optim.AdamW(model.parameters(), lr=hiz, weight_decay=0.01)
    adim = tur * (len(egitim) // parti + 1)
    plan = get_linear_schedule_with_warmup(opt, adim // 10, adim)
    for t in range(tur):
        model.train()
        sira, toplam = np.random.permutation(len(egitim)), 0.0
        for i in range(0, len(sira), parti):
            s = sira[i:i + parti]
            g = tok([egitim[j][0] for j in s], padding=True, truncation=True, max_length=UZUNLUK, return_tensors="pt").to("cuda")
            g.pop("token_type_ids", None)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                l = kayip(model(**g).logits.float(), torch.tensor(y[s]).cuda())
            opt.zero_grad(), l.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(), plan.step()
            toplam += l.item() * len(s)
        print(f"  tur {t + 1}: kayıp {toplam / len(sira):.3f}", flush=True)
    return model, tok


def dogruluk(p, kume, etiketler):
    return float(np.mean([kabul(etiketler[i], n) for i, (_, n) in zip(p.argmax(1), kume)]))


def esik_sec(p_alan, alan, p_disi, etiketler):
    """Alan içi doğru cevapla konu dışını geri çevirmeyi dengeleyen eşik."""
    disi = np.array([kabul(e, "konu_disi") for e in etiketler])
    en_iyi = (-1.0, 0.5)
    for e in np.arange(0.30, 0.91, 0.02):
        ustunde = (p_alan.max(1) >= e)
        dogru = np.mean([k and kabul(etiketler[i], n) for k, i, (_, n) in zip(ustunde, p_alan.argmax(1), alan) if n != "konu_disi"])
        red = np.mean((p_disi.max(1) < e) | disi[p_disi.argmax(1)])
        en_iyi = max(en_iyi, (float(dogru + red) / 2, float(e)))
    return round(en_iyi[1], 2)


def onnx_yaz(model, tok, etiketler, esik):
    from onnxruntime.quantization import QuantType, quantize_dynamic
    shutil.rmtree(CIKTI, ignore_errors=True)
    CIKTI.mkdir(exist_ok=True)
    model = model.cpu().eval()
    g = tok(["deneme cümlesi", "bir"], padding=True, return_tensors="pt")
    ham = CIKTI / "ham.onnx"

    class Sade(torch.nn.Module):
        def __init__(s, m): super().__init__(); s.m = m
        def forward(s, input_ids, attention_mask): return s.m(input_ids=input_ids, attention_mask=attention_mask).logits

    torch.onnx.export(Sade(model), (g["input_ids"], g["attention_mask"]), str(ham), input_names=["input_ids", "attention_mask"],
                      output_names=["logits"], opset_version=17, dynamo=False,
                      dynamic_axes={"input_ids": {0: "b", 1: "n"}, "attention_mask": {0: "b", 1: "n"}, "logits": {0: "b"}})
    quantize_dynamic(ham, CIKTI / "niyet.onnx", weight_type=QuantType.QInt8, per_channel=True)
    ham.unlink()
    tasmaz_yap(CIKTI / "niyet.onnx")
    tok.backend_tokenizer.save(str(CIKTI / "tokenizer.json"))
    (CIKTI / "ayar.json").write_text(json.dumps({"etiketler": etiketler, "esik": esik, "uzunluk": UZUNLUK}, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    egitim, gel, gel_disi, sinav, atilan = kumeler()
    etiketler = sorted({n for _, n in egitim})
    print(f"eğitim {len(egitim)}, geliştirme {len(gel)}+{len(gel_disi)}, niyet {len(etiketler)}, sızıntı için atılan {len(atilan)}")
    sonuc = {}
    for ad, tur in ADAYLAR.items():
        t = time.time()
        print(ad, flush=True)
        model, tok = egit(ad, egitim, etiketler, tur)
        p, pd = olasilik(model, tok, [c for c, _ in gel]), olasilik(model, tok, [c for c, _ in gel_disi])
        sonuc[ad] = (dogruluk(p, gel, etiketler), dogruluk(pd, gel_disi, etiketler), model.cpu(), tok, esik_sec(p, gel, pd, etiketler))
        print(f"  geliştirme {sonuc[ad][0]:.3f}, konu dışı {sonuc[ad][1]:.3f}, eşik {sonuc[ad][4]}, {time.time() - t:.0f} sn", flush=True)
    ad = max(sonuc, key=lambda a: sonuc[a][0])
    _, _, model, tok, esik = sonuc[ad]
    print("seçilen:", ad)
    onnx_yaz(model, tok, etiketler, esik)

    # Sınav, sitede çalışacak küçültülmüş dosyayla ve yalnız seçilen modelle yapılır.
    from app.kartlar import KARTLAR
    from app.model import NiyetModeli
    m = NiyetModeli()
    rapor = {"temel_model": ad, "esik": esik, "egitim_cumlesi": len(egitim), "niyet_sayisi": len(etiketler), "sinav": {}}
    hatalar = []
    for k, kume in sinav.items():
        t = [m.tahmin(c) for c, _ in kume]
        alan = [(x, n) for x, (_, n) in zip(t, kume) if n != "konu_disi"]
        disi = [(x, n) for x, (_, n) in zip(t, kume) if n == "konu_disi"]
        s = {"cumle": len(kume)}
        if alan:
            s["alan_ici_dogruluk"] = round(np.mean([kabul(x.ham_niyet, n) for x, n in alan]), 3)
            s["macro_f1"] = round(f1_score([n for _, n in alan], [n if kabul(x.ham_niyet, n) else KARTLAR[x.ham_niyet].ust[0] if x.ham_niyet in KARTLAR else x.ham_niyet for x, n in alan], average="macro", zero_division=0, labels=sorted({n for _, n in alan})), 3)
            s["esik_ustu_yanlis_cevap"] = round(np.mean([x.niyet != "konu_disi" and not kabul(x.niyet, n) for x, n in alan]), 3)
            s["cevapsiz"] = round(np.mean([x.niyet == "konu_disi" for x, _ in alan]), 3)
        if disi:
            s["konu_disi_yakalama"] = round(np.mean([kabul(x.niyet, "konu_disi") for x, _ in disi]), 3)
        rapor["sinav"][k] = s
        hatalar += [f"{k}: {c} | beklenen {n} | {x.ham_niyet} {x.guven:.2f}" for x, (c, n) in zip(t, kume) if not kabul(x.ham_niyet, n)]
    (CIKTI / "rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rapor, ensure_ascii=False, indent=1))
    print(f"dosya {(CIKTI / 'niyet.onnx').stat().st_size / 1e6:.0f} MB\nHATALAR ({len(hatalar)})", *hatalar[:45], sep="\n")


if __name__ == "__main__":
    main()
