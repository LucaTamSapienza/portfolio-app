"""Luca's CV in the third year, as it was sent: two layouts, dry and soaked, and the back of each. One sheet of pictures for
the ninety papers in the rain, and a small one for how much they shine.   python papers.py outdir
Everything written here is true, and nothing else may be added."""
import sys

import cv2
import numpy as np
import skia
from PIL import Image
from scipy.ndimage import gaussian_filter

W, H = 1024, 1448; NAME, MAIL, HUB = "Luca Tam", "luca.tam04@gmail.com", "github.com/LucaTamSapienza"
face = lambda family, bold=False, italic=False: skia.Typeface(family, skia.FontStyle(skia.FontStyle.kBold_Weight if bold else skia.FontStyle.kNormal_Weight, skia.FontStyle.kNormal_Width, skia.FontStyle.kItalic_Slant if italic else skia.FontStyle.kUpright_Slant))


class Page:
    def __init__(self): self.s = skia.Surface(W, H); self.c = self.s.getCanvas(); self.c.clear(skia.ColorWHITE)
    def text(self, t, x, y, size, f, grey=30, align=0, track=0):
        font = skia.Font(f, size); font.setSubpixel(True); font.setEdging(skia.Font.Edging.kAntiAlias); p = skia.Paint(AntiAlias=True, Color=skia.Color(grey, grey, grey)); w = font.measureText(t) + track * (len(t) - 1); x -= w * align
        if not track: self.c.drawString(t, x, y, font, p); return w
        for ch in t: self.c.drawString(ch, x, y, font, p); x += font.measureText(ch) + track
        return w
    def rule(self, x0, x1, y, h=1.6, grey=40): self.c.drawRect(skia.Rect.MakeLTRB(x0, y, x1, y + h), skia.Paint(AntiAlias=True, Color=skia.Color(grey, grey, grey)))
    def dot(self, x, y, r=3): self.c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color=skia.Color(30, 30, 30)))
    def ink(self): return 1 - (self.s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., 0].astype(np.float32) / 255) ** 2.2


def classic():
    """The one everybody makes in the first year, centred, with rules."""
    p, r, b, i = Page(), face("Times New Roman"), face("Times New Roman", True), face("Times New Roman", False, True); L, R = 112, W - 112; y = 164; p.text(NAME, W / 2, y, 58, r, align=.5); p.text(f"Rome  |  {MAIL}  |  {HUB}", W / 2, y + 44, 23, r, align=.5); y += 128
    def part(t): nonlocal y; p.text(t, L, y, 29, b); p.rule(L, R, y + 10); y += 52
    def item(a, right, sub, *points):
        nonlocal y; p.text(a, L + 14, y, 25, b); p.text(right, R, y, 24, r, align=1); y += 32
        if sub: p.text(sub, L + 14, y, 24, i); y += 34
        for q in points: p.dot(L + 36, y - 7); p.text(q, L + 54, y, 24, r); y += 32
        y += 28
    part("Education"); item("Sapienza, Rome", "Third year", "BSc in Computer Engineering"); part("Experience"); item("Google Summer of Code, OpenVINO", "2024", "PyTorch adapter", "One line changes: import torch_adapter as torch"); part("Open source"); item("openvinotoolkit/openvino", "GitHub", None, "Merged pull requests"); part("Hackathons"); item("Hackathon24", "April 2024", None, "3rd place"); return p.ink()


def plain():
    """The second attempt: a narrow column on the left, more air."""
    f, b, l = face("Helvetica Neue"), face("Helvetica Neue", True), 100; p = Page(); p.text(NAME, l, 178, 74, b, 22); p.text("Computer Engineering student", l + 3, 224, 27, f, 95); p.rule(l, W - l, 268, 3, 22); y = 334; X = 372
    def row(label, *lines):
        nonlocal y; p.text(label, l, y, 21, b, 22)
        for k, (t, bold) in enumerate(lines): p.text(t, X, y, 25, b if bold else f, 25 if bold else 70); y += 36
        y += 40
    row("Contact", (MAIL, 0), (HUB, 0), ("Rome", 0)); row("Education", ("BSc in Computer Engineering", 1), ("Sapienza, third year", 0)); row("Experience", ("Google Summer of Code 2024", 1), ("OpenVINO, PyTorch adapter", 0)); row("Open source", ("Merged pull requests", 1), ("openvinotoolkit/openvino", 0)); row("Hackathons", ("Hackathon24, April 2024", 1), ("3rd place", 0)); return p.ink()


def noise(seed, s, h=H, w=W): a = gaussian_filter(np.random.default_rng(seed).standard_normal((h // 4, w // 4)).astype(np.float32), s / 4, mode="wrap"); a /= a.std(); return cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC)
def ramp(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def dry(ink, seed, back=False):
    """Copy paper: not white, a little fibre, toner that is not black."""
    base = 0.80 + noise(seed, 5) * .004 + noise(seed + 1, 60) * .006; k = ink * .94 if not back else gaussian_filter(ink[:, ::-1], 2.2) * .035; c = np.array([1, .985, .945], np.float32) * base[..., None]; return c * (1 - k[..., None]) + np.array([.035, .035, .04]) * k[..., None], np.full((H, W), .84, np.float32) - ink * .12 * (not back)


def soaked(ink, seed, back=False):
    """Water makes paper see-through and grey, carries the ink down, leaves a brown line where it stopped."""
    ink = ink[:, ::-1] if back else ink; n = noise(seed, 70) * .8 + noise(seed + 1, 22) * .4 + noise(seed + 2, 7) * .1; pool = .35 + .65 * ramp(-1.5, .9, n); line = np.exp(-((n + 1.35) / .07) ** 2) * .7 + np.exp(-((n - 1.5) / .07) ** 2) * .4; run = np.zeros_like(ink); acc = np.zeros(W, np.float32)
    for y in range(H): acc = np.maximum(acc * .978, ink[y] * .9); run[y] = acc
    run = gaussian_filter(run, (4, 3.2)); streak = np.clip(noise(seed + 3, 16) * .6 + .35, 0, 1) * pool; body = gaussian_filter(ink, 1.1) * (1 - pool * .35) + gaussian_filter(ink, 4) * pool * .55; k = np.clip(body + run * streak * .42, 0, 1) * (.86 if not back else .3); through = gaussian_filter(ink[:, ::-1], 3) * .09 * pool * (not back)
    base = .72 - pool * .20 + noise(seed + 4, 4) * .008; c = np.stack([base, base * .985, base * .93], -1); grit = ramp(2.6, 3.2, noise(seed + 5, 2.6) + noise(seed + 6, 60) * .5) * .4; dirt = np.clip(line * .28 + through + grit + ramp(.6, 2.2, noise(seed + 7, 90)) * .25, 0, .8)[..., None]
    c = c * (1 - dirt) + np.array([.17, .135, .095]) * dirt; c = c * (1 - k[..., None]) + np.array([.05, .052, .075]) * k[..., None]; return c, .5 - pool * .32 + grit * .3


if __name__ == "__main__":
    from paint import srgb
    A, B = classic(), plain(); C = np.zeros((2 * H, 2 * W + 512, 3), np.float32); R = np.zeros((2 * H, 2 * W + 512), np.float32)
    for i, ink in enumerate((A, B)):
        for j, f in enumerate((dry, soaked)):
            c, r = f(ink, 10 + i * 20 + j * 7); C[j * H:(j + 1) * H, i * W:(i + 1) * W], R[j * H:(j + 1) * H, i * W:(i + 1) * W] = c, r; c, r = f(ink, 50 + i * 20 + j * 7, True); y = (j * 2 + i) * 724; C[y:y + 724, 2 * W:], R[y:y + 724, 2 * W:] = cv2.resize(c.astype(np.float32), (512, 724), interpolation=cv2.INTER_AREA), cv2.resize(r.astype(np.float32), (512, 724), interpolation=cv2.INTER_AREA)
    d = sys.argv[1]; Image.fromarray((srgb(np.clip(C, .021, .84)) * 255 + .5).astype(np.uint8)).save(f"{d}/papers.png"); r = cv2.resize(R, (640, 724), interpolation=cv2.INTER_AREA); Image.fromarray((np.dstack([np.ones_like(r), np.clip(r, .1, 1), np.zeros_like(r)]) * 255 + .5).astype(np.uint8)).save(f"{d}/papers_orm.png")
