"""Mock-up of the English title screen (no ROM changes): logo in Lato Black Italic, white letters with
a black outline (as on the PC Engine version), on the title's light background; credit line at the bottom.
usage: title_mock.py <screenshot.png> <out.png>"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixfont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'Lato-BlackItalic.ttf')
SHADES = None  # filled from screenshot


def fit(dr, text, box, size, thresh=120):
    x0, y0, x1, y1 = box
    while True:
        f = ImageFont.truetype(FONT, size)
        bb = dr.textbbox((0, 0), text, font=f)
        if bb[2] - bb[0] <= x1 - x0 and bb[3] - bb[1] <= y1 - y0:
            return f, bb
        size -= 1


def logo(W, H, line1_box, line2_box, s1, s2):
    """-> 2D list of shade indices: 0 = transparent, 'w' white, 'k' black outline."""
    img = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(img)
    for text, box, size in (('SPACE BATTLESHIP', line1_box, s1), ('YAMATO', line2_box, s2)):
        f, bb = fit(dr, text, box, size)
        x0, y0, x1, y1 = box
        tx = x0 + (x1 - x0 - (bb[2] - bb[0])) // 2 - bb[0]
        ty = y0 + (y1 - y0 - (bb[3] - bb[1])) // 2 - bb[1]
        dr.text((tx, ty), text, font=f, fill=255)
    g = img.point(lambda v: 255 if v >= 120 else 0).load()
    out = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if g[x, y]:
                out[y][x] = 'w'
            elif any(0 <= x + dx < W and 0 <= y + dy < H and g[x + dx, y + dy]
                     for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                out[y][x] = 'k'
    return out


def main(shot, outp):
    im = Image.open(shot).convert('RGB')
    cols = sorted(set(im.getdata()), key=lambda c: -sum(c))  # lightest first
    white, light, dark, black = (cols + cols[-1:] * 4)[:4] if len(cols) >= 4 else (cols[0], cols[0], cols[-1], cols[-1])
    bg = im.getpixel((2, 2))
    # clear logo rows 1-8 (y 8..71)
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 8, 159, 71], fill=bg)
    L = logo(144, 56, (2, 0, 142, 14), (0, 15, 144, 55), 16, 48)
    for y in range(56):
        for x in range(144):
            v = L[y][x]
            if v:
                im.putpixel((8 + x, 12 + y), white if v == 'w' else black)
    # credit line on row 17 (y 136..143)
    w, rows = pixfont.render('Translation by shadwolf-labs')
    x0 = (160 - w) // 2
    for y in range(8):
        for x in range(w):
            if rows[y][x]:
                im.putpixel((x0 + x, 136 + y), black)
    im.resize((640, 576), Image.NEAREST).save(outp)
    print('credit width', w)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
