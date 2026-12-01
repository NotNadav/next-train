import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "icons")
S = 2048
BG = (247, 244, 238)
INK = (17, 17, 19)
RED = (232, 52, 44)
GLASS = (170, 240, 245)
GREY = (150, 150, 156)
LAMP = (255, 200, 40)


def draw_icon(scale=1.0):
    img = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(img)
    u = S / 100 * scale
    off = S / 2 - 50 * u

    def P(x, y):
        return off + x * u, off + y * u

    def box(x0, y0, x1, y1):
        return (*P(x0, y0), *P(x1, y1))

    w = max(1, int(2.8 * u))

    def line(x0, y0, x1, y1, width=w):
        d.line((*P(x0, y0), *P(x1, y1)), fill=INK, width=width)
        r = width / 2
        for x, y in ((x0, y0), (x1, y1)):
            cx, cy = P(x, y)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=INK)

    line(8, 15, 92, 15)
    line(10, 86, 90, 86)

    line(36, 17, 56, 36)
    d.rounded_rectangle(box(25, 10.5, 47, 19.5), radius=2 * u, fill=RED, outline=INK, width=w)

    for wx in (27, 73):
        d.ellipse(box(wx - 6.5, 72, wx + 6.5, 85), fill=GREY, outline=INK, width=w)

    for sx in (8.5, 85):
        d.rounded_rectangle(box(sx, 63, sx + 6.5, 69), radius=1.5 * u, fill=INK)

    d.rounded_rectangle(box(30, 32, 72, 42), radius=5 * u, fill=RED, outline=INK, width=w)
    d.ellipse(box(52.5, 32.5, 59.5, 39.5), fill=GREY, outline=INK, width=w)

    d.rounded_rectangle(box(12, 39, 88, 79), radius=7 * u, fill=RED, outline=INK, width=w)

    for x0, x1 in ((16, 27), (37.5, 48.5), (51.5, 62.5), (73, 84)):
        d.rectangle(box(x0, 45, x1, 62), fill=GLASS, outline=INK, width=w)
    for x0, x1 in ((28.5, 35.5), (64.5, 71.5)):
        d.rectangle(box(x0, 45, x1, 77), fill=GLASS, outline=INK, width=w)

    for lx in (14.5, 85.5):
        d.ellipse(box(lx - 1.8, 68, lx + 1.8, 71.6), fill=LAMP)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    icon = draw_icon(0.94)
    mask_icon = draw_icon(0.74)
    for size, name, img in (
        (192, "icon-192.png", icon),
        (512, "icon-512.png", icon),
        (512, "icon-maskable-512.png", mask_icon),
        (180, "apple-touch-icon.png", icon),
    ):
        img.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name), optimize=True)

    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    preview = Image.new("RGB", (420, 220), (28, 28, 32))
    for size, x, y, rad in ((180, 20, 20, 40), (60, 230, 80, 14), (40, 320, 90, 9)):
        m = Image.new("L", (size, size), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=rad, fill=255)
        preview.paste(icon.resize((size, size), Image.LANCZOS), (x, y), m)
    preview.save(os.path.join(ROOT, "out", "icon-preview.png"))
    print("icons written to", OUT)


if __name__ == "__main__":
    main()
