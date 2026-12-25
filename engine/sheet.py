"""Potong "character turnaround sheet" (beberapa tampak berjajar dalam satu gambar) menjadi gambar per tampak."""

from __future__ import annotations

import numpy as np
from PIL import Image


def _restore_holes(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Kembalikan bagian badan berwarna pucat (dada/perut krem) yang ikut dihapus rembg.

    Latar sheet putih polos, jadi piksel yang jelas berwarna pasti bagian figur. Piksel netral (bayangan,
    putih) hanya dipulihkan di lubang tertutup; celah asli (lengan-badan) tetap berlubang.
    """
    from scipy import ndimage

    solid = alpha > 200
    lo = rgb.min(2)
    colored = rgb.max(2).astype(int) - lo > 30
    hole = ~solid & (colored | (ndimage.binary_fill_holes(solid) & ((lo < 235) | (alpha > 50))))
    hole = ndimage.binary_opening(hole, iterations=2)  # abaikan garis tipis tepi antialias
    return np.where(hole, 255, alpha).astype(np.uint8)


def split_turnaround(image: Image.Image, expected: int = 4, session=None) -> list[Image.Image]:
    """Kembalikan daftar figur RGBA persegi (latar transparan), urut kiri -> kanan.

    Figur dipisahkan lewat komponen terhubung pada alpha hasil rembg. Bagian kecil yang lepas
    (bulu helm, pedang) digabung ke figur terdekat lewat dilasi horizontal terbatas.
    """
    import rembg
    from scipy import ndimage

    rgba = rembg.remove(image.convert("RGB"), session=session)
    arr = np.asarray(rgba).copy()
    src = np.asarray(image.convert("RGB"))
    alpha = _restore_holes(src, arr[:, :, 3])
    arr[alpha != arr[:, :, 3], :3] = src[alpha != arr[:, :, 3]]
    arr[:, :, 3] = alpha
    a = alpha > 100
    H, W = a.shape
    # Dilasi vertikal kuat (menyatukan bagian satu figur), horizontal lemah (agar figur bertetangga tidak menyatu).
    grown = ndimage.binary_dilation(a, structure=np.ones((max(3, H // 25), max(3, W // 200)), bool))
    labels, n = ndimage.label(grown)
    if n == 0:
        return []
    areas = ndimage.sum(a, labels, index=range(1, n + 1))
    keep = [i + 1 for i in np.argsort(areas)[::-1][:expected] if areas[i] > areas.max() * 0.15]
    figs = []
    for lab in keep:
        ys, xs = np.nonzero((labels == lab) & a)
        figs.append((xs.min(), xs.max(), ys.min(), ys.max(), lab))
    figs.sort(key=lambda f: (f[0] + f[1]) / 2)

    out = []
    for x0, x1, y0, y1, lab in figs:
        crop = arr[y0:y1 + 1, x0:x1 + 1].copy()
        crop[~(labels[y0:y1 + 1, x0:x1 + 1] == lab), 3] = 0  # buang bagian figur tetangga
        h, w = crop.shape[:2]
        side = int(max(h, w) * 1.1)
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(Image.fromarray(crop, "RGBA"), ((side - w) // 2, (side - h) // 2))
        out.append(canvas)
    return out
