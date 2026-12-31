"""8 bit ağırlıkları -64..64 aralığına çeker.

VNNI komutu olmayan işlemcilerde (bazı sunucular) iki çarpımın toplamı 16 bite sığmaz ve sonuç sessizce bozulur.
Bu aralıkta en büyük toplam 2 * 255 * 64 = 32640 olur ve her işlemcide sığar.
"""

from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper as nh


def tasmaz_yap(dosya: Path) -> int:
    m = onnx.load(dosya)
    ilk = {i.name: i for i in m.graph.initializer}
    degisen = 0
    for ad in {n.input[1] for n in m.graph.node if n.op_type == "MatMulInteger" and n.input[1] in ilk}:
        w, olcek = nh.to_array(ilk[ad]), ilk[ad.removesuffix("_quantized") + "_scale"]
        assert w.dtype == np.int8 and not nh.to_array(ilk[ad.removesuffix("_quantized") + "_zero_point"]).any(), ad
        if np.abs(w.astype(int)).max() <= 64:
            continue
        ilk[ad].CopyFrom(nh.from_array(np.rint(w / 2).astype(np.int8), ad))
        olcek.CopyFrom(nh.from_array((nh.to_array(olcek) * 2).astype(np.float32), olcek.name))
        degisen += 1
    onnx.save(m, dosya)
    return degisen


if __name__ == "__main__":
    print(tasmaz_yap(Path(__file__).resolve().parent.parent / "model" / "niyet.onnx"), "ağırlık değişti")
