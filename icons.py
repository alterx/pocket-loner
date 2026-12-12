"""Draws Pocket Loner's icons in the Taped-in look: two dice on felt, one taped down.

Run once after changing the design; the PNGs and icon.svg land in src/ and build.py copies them.
    python3 icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

SRC = Path(__file__).parent / "src"
FELT, FELT2, FELT3 = (15, 61, 58), (20, 80, 73), (10, 43, 41)
IVORY, INK, RED, BRASS = (244, 239, 227), (16, 22, 20), (196, 61, 43), (217, 164, 65)
S = 4  # supersampling

# Geometry on a 512 grid: (centre x, centre y, size, rotation, face, pips colour, pips)
DICE = [
    (196, 236, 206, -12, IVORY, INK, [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)]),
    (330, 318, 176, 11, RED, IVORY, [(1, 1), (2, 2), (3, 3)]),
]
TAPE = (196, 128, 120, 40, -12)  # centre x, centre y, width, height, rotation


def felt(size: int, rounded: bool) -> Image.Image:
    img = Image.new("RGBA", (size, size), FELT3 + (255,))
    grad = Image.radial_gradient("L").resize((size, size))  # 0 centre → 255 edge
    centre = Image.new("RGBA", (size, size), FELT2 + (255,))
    edge = Image.new("RGBA", (size, size), FELT3 + (255,))
    img = Image.composite(edge, centre, grad.point(lambda v: min(255, int(v * 1.25))))
    if rounded:
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=int(size * 0.215), fill=255)
        img.putalpha(mask)
    return img


def die_layer(size: int, scale: float, d) -> Image.Image:
    cx, cy, w, rot, face, pip, pips = d
    k = size / 512
    off = (1 - scale) * 256
    w2 = w * scale * k
    tile = Image.new("RGBA", (int(w2 * 1.6), int(w2 * 1.6)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(tile)
    o = (tile.width - w2) / 2
    dr.rounded_rectangle((o, o, o + w2, o + w2), radius=w2 * 0.2, fill=face + (255,),
                         outline=BRASS + (255,) if face == IVORY else None, width=max(1, int(w2 * 0.035)) if face == IVORY else 0)
    for px, py in pips:
        x, y = o + w2 * px / 4, o + w2 * py / 4
        r = w2 * 0.085
        dr.ellipse((x - r, y - r, x + r, y + r), fill=pip + (255,))
    tile = tile.rotate(-rot, resample=Image.BICUBIC, expand=False)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = (off + cx * scale) * k - tile.width / 2
    py = (off + cy * scale) * k - tile.height / 2
    layer.alpha_composite(tile, (int(px), int(py)))
    return layer


def tape_layer(size: int, scale: float) -> Image.Image:
    cx, cy, w, h, rot = TAPE
    k = size / 512
    off = (1 - scale) * 256
    w2, h2 = w * scale * k, h * scale * k
    tile = Image.new("RGBA", (int(w2 * 1.5), int(w2 * 1.5)), (0, 0, 0, 0))
    o = ((tile.width - w2) / 2, (tile.height - h2) / 2)
    ImageDraw.Draw(tile).rectangle((o[0], o[1], o[0] + w2, o[1] + h2), fill=BRASS + (190,))
    tile = tile.rotate(-rot, resample=Image.BICUBIC)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    layer.alpha_composite(tile, (int((off + cx * scale) * k - tile.width / 2), int((off + cy * scale) * k - tile.height / 2)))
    return layer


def icon(px: int, *, rounded: bool, scale: float) -> Image.Image:
    size = px * S
    img = felt(size, rounded)
    for d in DICE:
        layer = die_layer(size, scale, d)
        shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        shadow.putalpha(layer.getchannel("A").point(lambda a: int(a * 0.45)))
        shadow = shadow.filter(ImageFilter.GaussianBlur(size * 0.018))
        img.alpha_composite(shadow, (0, int(size * 0.02)))
        img.alpha_composite(layer)
    img.alpha_composite(tape_layer(size, scale))
    if rounded:
        a = img.getchannel("A")
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=int(size * 0.215), fill=255)
        img.putalpha(Image.composite(a, mask, mask))
    return img.resize((px, px), Image.LANCZOS)


def svg() -> str:
    parts = []
    for cx, cy, w, rot, face, pip, pips in DICE:
        x, y = cx - w / 2, cy - w / 2
        stroke = ' stroke="#d9a441" stroke-width="7"' if face == IVORY else ""
        dots = "".join(f'<circle cx="{x + w * a / 4:.0f}" cy="{y + w * b / 4:.0f}" r="{w * 0.085:.0f}"/>' for a, b in pips)
        parts.append(f'<g transform="rotate({rot} {cx} {cy})" filter="url(#s)"><rect x="{x:.0f}" y="{y:.0f}" width="{w}" height="{w}" rx="{w * 0.2:.0f}" fill="#{bytes(face).hex()}"{stroke}/>'
                     f'<g fill="#{bytes(pip).hex()}">{dots}</g></g>')
    tx, ty, tw, th, tr = TAPE
    parts.append(f'<rect x="{tx - tw / 2}" y="{ty - th / 2}" width="{tw}" height="{th}" fill="#d9a441" fill-opacity=".75" transform="rotate({tr} {tx} {ty})"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>'
            '<radialGradient id="f" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="#145049"/><stop offset=".6" stop-color="#0f3d3a"/><stop offset="1" stop-color="#0a2b29"/></radialGradient>'
            '<filter id="s" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="10" stdDeviation="9" flood-opacity=".45"/></filter></defs>'
            '<rect width="512" height="512" rx="110" fill="url(#f)"/>' + "".join(parts) + "</svg>\n")


if __name__ == "__main__":
    icon(512, rounded=True, scale=1).save(SRC / "icon-512.png", optimize=True)
    icon(192, rounded=True, scale=1).save(SRC / "icon-192.png", optimize=True)
    icon(512, rounded=False, scale=0.78).save(SRC / "icon-maskable-512.png", optimize=True)  # inside Android's safe zone
    icon(180, rounded=False, scale=0.9).save(SRC / "apple-touch-icon.png", optimize=True)  # iOS rounds it itself
    (SRC / "icon.svg").write_text(svg())
    print("icons written to", SRC)
