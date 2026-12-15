"""Küçük piksel motoru: 5x7 yazı tipi, sprite çizimi ve SVG çıktısı."""

# Her harf 5 sütun; her sütunda en düşük bit en üst piksel.
_F = {
    "!": "00005F0000", "#": "147F147F14", "%": "2313086462", "'": "0000070000",
    "(": "001C224100", ")": "0041221C00", "+": "08083E0808", ",": "0080700000", "-": "0808080808",
    ".": "0000606000", "/": "2010080402", "0": "3E5149453E", "1": "00427F4000", "2": "7249494946",
    "3": "2141494D33", "4": "1814127F10", "5": "2745454539", "6": "3C4A494931", "7": "4121110907",
    "8": "3649494936", "9": "464949291E", ":": "0000360000", "?": "0201590906", "A": "7C1211127C",
    "B": "7F49494936", "C": "3E41414122", "D": "7F4141413E", "E": "7F49494941", "F": "7F09090901",
    "G": "3E41415132", "H": "7F0808087F", "I": "00417F4100", "J": "2040413F01", "K": "7F08142241",
    "L": "7F40404040", "M": "7F021C027F", "N": "7F0408107F", "O": "3E4141413E", "P": "7F09090906",
    "Q": "3E4151215E", "R": "7F09192946", "S": "2649494932", "T": "01017F0101", "U": "3F4040403F",
    "V": "0718601807", "W": "3F4038403F", "X": "6314081463", "Y": "0304780403", "Z": "6159494D43",
}
# Türkçe harfler: gövde + ek pikseller (sütun, satır)
_TR = {
    "İ": ("I", [(2, -2)]), "Ö": ("O", [(1, -2), (3, -2)]), "Ü": ("U", [(1, -2), (3, -2)]),
    "Ğ": ("G", [(1, -3), (3, -3), (2, -2)]), "Ş": ("S", [(2, 7), (1, 8), (2, 8)]),
    "Ç": ("C", [(2, 7), (1, 8), (2, 8)]),
}


def glyph(ch):
    """Harfin piksellerini ve genişliğini döndürür."""
    if ch == " ":
        return [], 3
    base, extra = _TR.get(ch, (ch, []))
    h = _F[base]
    pts = [(c, r) for c in range(5) for r in range(8) if int(h[c * 2:c * 2 + 2], 16) >> r & 1] + extra
    left = min(c for c, _ in pts)
    return [(c - left, r) for c, r in pts], max(c for c, _ in pts) - left + 1


def text_width(s, scale=1):
    return (sum(glyph(c)[1] + 1 for c in s) - 1) * scale


class Layer:
    """Piksel ızgarası. Renkler doğrudan hex değeridir."""

    def __init__(self, cls="", style=""):
        self.px, self.cls, self.style = {}, cls, style

    def rect(self, x, y, w, h, c):
        for j in range(int(y), int(y + h)):
            for i in range(int(x), int(x + w)):
                self.px[i, j] = c
        return self

    def box(self, x, y, w, h, line, fill=None):
        """Köşeleri kırık çerçeve."""
        if fill:
            self.rect(x + 1, y + 1, w - 2, h - 2, fill)
        self.rect(x + 1, y, w - 2, 1, line).rect(x + 1, y + h - 1, w - 2, 1, line)
        return self.rect(x, y + 1, 1, h - 2, line).rect(x + w - 1, y + 1, 1, h - 2, line)

    def disc(self, cx, cy, r, c):
        for j in range(cy - r, cy + r + 1):
            for i in range(cx - r, cx + r + 1):
                if (i - cx) ** 2 + (j - cy) ** 2 <= r * r + r * 0.4:
                    self.px[i, j] = c
        return self

    def line(self, x0, y0, x1, y1, c, t=1):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(n + 1):
            self.rect(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), t, t, c)
        return self

    def sprite(self, rows, x, y, pal, scale=1):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in pal:
                    self.rect(x + i * scale, y + j * scale, scale, scale, pal[ch])
        return self

    def text(self, s, x, y, c, scale=1, align="l"):
        w = text_width(s, scale)
        x = int(x - (w // 2 if align == "c" else w if align == "r" else 0))
        for ch in s:
            pts, gw = glyph(ch)
            for i, j in pts:
                self.rect(x + i * scale, y + j * scale, scale, scale, c)
            x += (gw + 1) * scale
        return self

    def svg(self):
        """Aynı renkli komşu pikselleri dikdörtgenlere birleştirip yazar."""
        rows = {}
        for (x, y), c in self.px.items():
            rows.setdefault(c, {}).setdefault(y, []).append(x)
        out = []
        for c, lines in rows.items():
            rects, live = [], {}
            for y in range(min(lines), max(lines) + 2):
                cur, xs, k = set(), sorted(lines.get(y, [])), 0
                while k < len(xs):
                    s = k
                    while k + 1 < len(xs) and xs[k + 1] == xs[k] + 1:
                        k += 1
                    cur.add((xs[s], k - s + 1))
                    k += 1
                for key in [q for q in live if q not in cur]:
                    top = live.pop(key)
                    rects.append((top, key[0], key[1], y - top))
                for key in cur:
                    live.setdefault(key, y)
            d = "".join(f"M{x} {y}h{w}v{h}h-{w}z" for y, x, w, h in sorted(rects))
            out.append(f'<path fill="{c}" d="{d}"/>')
        a = (f' class="{self.cls}"' if self.cls else "") + (f' style="{self.style}"' if self.style else "")
        return f"<g{a}>{''.join(out)}</g>"


def document(w, h, label, parts, css="", defs="", scale=4):
    """Katmanları tek SVG yapar. Hareket azaltma tercihi açıksa animasyonlar durur."""
    body = "\n".join(p.svg() if isinstance(p, Layer) else p for p in parts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * scale}" height="{h * scale}" '
        f'shape-rendering="crispEdges" role="img" aria-label="{label}">\n<title>{label}</title>\n'
        f"<style>{css}\n@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>\n"
        f"<defs>{defs}</defs>\n{body}\n</svg>\n"
    )
