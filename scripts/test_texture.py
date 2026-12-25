"""Uji cepat penyelarasan foto & pemulihan lubang alpha. Pakai: .venv/bin/python scripts/test_texture.py"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.sheet import _restore_holes  # noqa: E402
from engine.texture import _fit_view, _match_rows  # noqa: E402

R = 256
yy, xx = np.mgrid[0:R, 0:R]


def ellipse(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


# Foto 7% lebih besar dari siluet mesh (kasus nyata gambar depan TripoSR) harus ditemukan.
score, (s, _, _) = _fit_view(ellipse(128, 128, 50, 100), ellipse(130, 126, 53.5, 107))
assert score > 0.97 and abs(s - 1.07) < 0.03, (score, s)

# Mesh yang terlalu tebal: tepi mesh harus jatuh di tepi foto, tengah tetap di tengah.
photo = ellipse(140, 128, 40, 100)
u = _match_rows(np.array([58, 128, 198]) / R, np.full(3, 128 / R), photo)
assert np.allclose(u * R, [100, 140, 180], atol=3), u * R

# Dada krem yang dihapus rembg dipulihkan; celah putih & bayangan abu-abu di luar badan tidak.
body, chest, gap, shadow = ellipse(128, 110, 80, 90), ellipse(128, 90, 20, 20), ellipse(128, 160, 15, 15), yy > 235
rgb = np.full((R, R, 3), 255, np.uint8)
rgb[shadow] = 180
rgb[body] = (240, 140, 40)
rgb[chest] = (240, 225, 185)
rgb[gap] = 255
out = _restore_holes(rgb, np.where(body & ~chest & ~gap, 255, 0).astype(np.uint8))
assert out[90, 128] == 255 and out[160, 128] == 0 and out[245, 128] == 0
print("OK")
