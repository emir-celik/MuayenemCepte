"""Yeni üretilen görsellerde gölgeyi kenara doğru yumuşatır: uv run --no-project --with pillow --with numpy python gorsel/kenar.py dosya..."""

import sys

import numpy as np
from PIL import Image

for yol in sys.argv[1:]:
    a = np.asarray(Image.open(yol).convert("RGBA")).astype(float)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    kenar = np.minimum(np.minimum(x, w - 1 - x) / (w * .2), np.minimum(y, h - 1 - y) / (h * .2)).clip(0, 1)
    kenar = kenar * kenar * (3 - 2 * kenar)
    golge = (a[..., :3].max(-1) < 45) & (a[..., 3] < 235)  # Yalnız gölge pikselleri; nesneler değişmez.
    a[..., 3] = np.where(golge, a[..., 3] * kenar * .8, a[..., 3])
    Image.fromarray(a.astype("uint8")).save(yol, quality=86, method=6)
