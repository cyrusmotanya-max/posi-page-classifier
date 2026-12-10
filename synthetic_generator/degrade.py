"""Make a clean rendered page look like a real upload.

Four capture modes, each with random strength:
  clean      the rendered page as is (a PDF export, say)
  scan       flatbed scan: slight tilt, grey noise, softened edges
  photocopy  high contrast, toner speckle, streaks, uneven darkness
  photo      phone photo on a surface: perspective, lighting fall-off,
             shadow, blur, colour cast and JPEG compression

The mode and strength are written into the manifest, so results can be broken
down by capture quality.
"""

import io

import cv2
import numpy as np
from PIL import Image, ImageFilter

MODES = ["clean", "scan", "photocopy", "photo"]
MODE_WEIGHTS = [0.15, 0.25, 0.2, 0.4]   # most real uploads are phone photos

SURFACES = [(118, 86, 58), (170, 140, 105), (60, 60, 64), (200, 198, 190), (92, 110, 128),
            (140, 30, 30), (230, 228, 220)]


def _to_np(img):
    return np.asarray(img.convert("RGB"), dtype=np.float32)


def _to_pil(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _jpeg(img, q):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=int(q))
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def scan(img, rng, s):
    a = _to_np(img)
    a = a * (1 - 0.06 * s) + 255 * 0.06 * s                       # paper brightening
    a += np.random.default_rng(rng.randint(0, 10**9)).normal(0, 4 + 8 * s, a.shape)
    out = _to_pil(a).convert("L").convert("RGB")
    out = out.rotate(rng.uniform(-1.5, 1.5) * s, expand=True, fillcolor=(250, 250, 250))
    return out.filter(ImageFilter.GaussianBlur(0.3 + 0.5 * s))


def photocopy(img, rng, s):
    g = np.asarray(img.convert("L"), dtype=np.float32)
    nrng = np.random.default_rng(rng.randint(0, 10**9))
    g = (g - 128) * (1.3 + 0.6 * s) + 128 - 15 * s                 # harsher contrast, darker
    h, w = g.shape
    g *= np.linspace(1.0, 1.0 - 0.18 * s, w)[None, :]               # one side darker
    for _ in range(rng.randint(1, 4)):                               # vertical toner streaks
        x = rng.randint(0, w - 3)
        g[:, x:x + rng.randint(1, 3)] -= rng.uniform(40, 110) * s
    speck = nrng.random(g.shape) < 0.002 * (0.5 + s)
    g[speck] = 30
    out = _to_pil(np.stack([g] * 3, axis=-1))
    return out.rotate(rng.uniform(-2, 2) * s, expand=True, fillcolor=(235, 235, 235))


def photo(img, rng, s):
    page = _to_np(img)
    h, w = page.shape[:2]
    nrng = np.random.default_rng(rng.randint(0, 10**9))
    pad = int(0.12 * max(h, w))
    H, W = h + 2 * pad, w + 2 * pad
    bg = np.ones((H, W, 3), np.float32) * np.array(rng.choice(SURFACES), np.float32)
    bg += nrng.normal(0, 6, bg.shape)

    # Perspective: move each corner inward by a random amount.
    j = 0.03 + 0.09 * s
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[pad + rng.uniform(-j, j) * w, pad + rng.uniform(-j, j) * h],
                      [pad + w + rng.uniform(-j, j) * w, pad + rng.uniform(-j, j) * h],
                      [pad + w + rng.uniform(-j, j) * w, pad + h + rng.uniform(-j, j) * h],
                      [pad + rng.uniform(-j, j) * w, pad + h + rng.uniform(-j, j) * h]])
    M = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(page, M, (W, H), borderValue=(0, 0, 0))
    mask = cv2.warpPerspective(np.ones((h, w), np.float32), M, (W, H))[..., None]
    a = warped * mask + bg * (1 - mask)

    # Lighting: a broad gradient plus, sometimes, a hard-edged shadow.
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ang = rng.uniform(0, 2 * np.pi)
    grad = (np.cos(ang) * xx / W + np.sin(ang) * yy / H)
    grad = (grad - grad.min()) / (grad.max() - grad.min() + 1e-6)
    a *= (1 - (0.15 + 0.3 * s) * grad)[..., None]
    if rng.random() < 0.5 * (0.4 + s):
        x0 = rng.uniform(0.2, 0.8) * W
        slope = rng.uniform(-1.5, 1.5)
        shadow = (xx > x0 + slope * (yy - H / 2)).astype(np.float32)
        shadow = cv2.GaussianBlur(shadow, (0, 0), 25)
        a *= (1 - rng.uniform(0.2, 0.45) * shadow)[..., None]

    # Warm or cool cast, sensor noise.
    cast = np.array([rng.uniform(0.9, 1.08), 1.0, rng.uniform(0.85, 1.05)], np.float32)
    a = a * cast + nrng.normal(0, 3 + 5 * s, a.shape)
    out = _to_pil(a)
    if rng.random() < 0.6:
        out = out.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 0.6 + 1.6 * s)))
    scale = rng.uniform(0.55, 0.9)
    out = out.resize((int(out.width * scale), int(out.height * scale)), Image.BILINEAR)
    return _jpeg(out, rng.uniform(95 - 50 * s, 95 - 20 * s))


def degrade(img, rng, mode=None, strength=None):
    """Return (image, mode, strength)."""
    mode = mode or rng.choices(MODES, MODE_WEIGHTS)[0]
    s = rng.uniform(0.2, 1.0) if strength is None else strength
    if mode == "clean":
        return img.convert("RGB"), mode, 0.0
    return {"scan": scan, "photocopy": photocopy, "photo": photo}[mode](img, rng, s), mode, round(s, 2)
