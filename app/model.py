"""Eğitilmiş niyet modelini çalıştırır (egitim/egit.py üretir)."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from app.metin import duzelt

KLASOR = Path(__file__).resolve().parent.parent / "model"


@dataclass(frozen=True)
class Tahmin:
    niyet: str  # Güven eşiğin altındaysa "konu_disi"
    ham_niyet: str
    guven: float
    adaylar: tuple[str, ...]


class NiyetModeli:
    def __init__(self, klasor: Path = KLASOR):
        ayar = json.loads((klasor / "ayar.json").read_text(encoding="utf-8"))
        self.etiketler, self.esik = ayar["etiketler"], ayar["esik"]
        self.tok = Tokenizer.from_file(str(klasor / "tokenizer.json"))
        self.tok.enable_truncation(ayar["uzunluk"])
        self.tok.no_padding()
        secenek = ort.SessionOptions()
        secenek.intra_op_num_threads = 2
        self.oturum = ort.InferenceSession(str(klasor / "niyet.onnx"), secenek, providers=["CPUExecutionProvider"])

    def tahmin(self, metin: str) -> Tahmin:
        kod = self.tok.encode(duzelt(metin))
        logit = self.oturum.run(None, {
            "input_ids": np.array([kod.ids], dtype=np.int64),
            "attention_mask": np.array([kod.attention_mask], dtype=np.int64),
        })[0][0]
        p = np.exp(logit - logit.max())
        p /= p.sum()
        sira = p.argsort()[::-1]
        ham, guven = self.etiketler[sira[0]], float(p[sira[0]])
        return Tahmin(ham if guven >= self.esik else "konu_disi", ham, guven,
                      tuple(self.etiketler[i] for i in sira[:4] if self.etiketler[i] != "konu_disi")[:3])


@lru_cache(maxsize=1)
def model() -> NiyetModeli:
    return NiyetModeli()
