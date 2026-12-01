import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "icons")
S = 2048
TOP = (246, 64, 50)
BOTTOM = (176, 16, 10)
WHITE = (255, 255, 255)
GLASS = (122, 10, 8)
LAMP = (255, 214, 102)


def gradient():
    img = Image.new("RGB", (S, S))
    px = img.load()
    for y in range(S):
        for x in range(S):
            t = (x * 0.35 + y) / (S * 1.35)
            px[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM))
    return img


def draw_icon(bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    u = S / 100

    wire_y = 17 * u
    d.rounded_rectangle((8 * u, wire_y - 1.6 * u, 92 * u, wire_y + 1.6 * u), radius=1.6 * u, fill=WHITE)

    body_top, body_bot = 32 * u, 81 * u
    bx0, bx1 = 23 * u, 77 * u
    cx = 50 * u
    stroke = int(3.4 * u)
    d.line((cx - 9 * u, body_top, cx, wire_y + 1 * u), fill=WHITE, width=stroke)
    d.line((cx + 9 * u, body_top, cx, wire_y + 1 * u), fill=WHITE, width=stroke)
    d.line((cx - 7 * u, wire_y + 1 * u, cx + 7 * u, wire_y + 1 * u), fill=WHITE, width=stroke)

    d.rounded_rectangle((bx0, body_top, bx1, body_bot), radius=11 * u, fill=WHITE)

    d.rounded_rectangle((bx0 + 5 * u, body_top + 6 * u, bx1 - 5 * u, body_top + 25 * u), radius=5 * u, fill=GLASS)
    d.rounded_rectangle((cx - 8 * u, body_top + 2.2 * u, cx + 8 * u, body_top + 4.2 * u), radius=1 * u, fill=GLASS)

    lr = 4.2 * u
    for lx in (bx0 + 9.5 * u, bx1 - 9.5 * u):
        ly = body_bot - 10 * u
        d.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=LAMP)

    rail_y = 89 * u
    d.rounded_rectangle((14 * u, rail_y - 2 * u, 86 * u, rail_y + 2 * u), radius=2 * u, fill=WHITE)
    leg = int(4 * u)
    for sx in (-1, 1):
        d.line((cx + sx * 15 * u, body_bot - 1 * u, cx + sx * 19 * u, rail_y), fill=WHITE, width=leg)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    icon = draw_icon(gradient())
    for size, name in ((192, "icon-192.png"), (512, "icon-512.png"), (512, "icon-maskable-512.png"), (180, "apple-touch-icon.png")):
        icon.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name), optimize=True)
    preview = Image.new("RGB", (180 * 3 + 60 * 2 + 80, 220), (30, 30, 34))
    mask = Image.new("L", (180, 180), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 179, 179), radius=40, fill=255)
    big = icon.resize((180, 180), Image.LANCZOS)
    preview.paste(big, (20, 20), mask)
    small = icon.resize((60, 60), Image.LANCZOS)
    m60 = Image.new("L", (60, 60), 0)
    ImageDraw.Draw(m60).rounded_rectangle((0, 0, 59, 59), radius=14, fill=255)
    preview.paste(small, (230, 80), m60)
    preview.save(os.path.join(ROOT, "out", "icon-preview.png"))
    print("icons written to", OUT)


if __name__ == "__main__":
    main()
