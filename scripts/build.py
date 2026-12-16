"""Profil görsellerini üretir.

  python scripts/build.py          tüm görseller
  python scripts/build.py --daily  yalnızca GitHub verisine bağlı olanlar (oyuncu kartı, bölüm)

Veri için GITHUB_TOKEN ortam değişkeni gerekir.
"""
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

from piksel import Layer, document, text_width
from sprites import BIRD_A, BIRD_B, COIN, CURSOR, HERO_A, HERO_B, ICONS, MINI_A, MINI_B

USER = "MetinKizil"
OUT = Path(__file__).resolve().parent.parent / "assets"
XP_PER_LEVEL = 50

# Ekran tonları (koyudan açığa)
G = ["#10241a", "#3d6b3a", "#8fb04a", "#d3e29a"]
PAL = dict(zip("0123", G))
AYLAR = ["OCA", "ŞUB", "MAR", "NİS", "MAY", "HAZ", "TEM", "AĞU", "EYL", "EKİ", "KAS", "ARA"]

# a/b: iki karelik koşu animasyonu
RUN = """
.a{animation:fa .32s steps(1) infinite}.b{animation:fb .32s steps(1) infinite;opacity:0}
@keyframes fa{0%{opacity:1}50%{opacity:0}}@keyframes fb{0%{opacity:0}50%{opacity:1}}
.blink{animation:bl 1.2s steps(1) infinite}@keyframes bl{0%{opacity:1}60%{opacity:0}}
"""


def save(name, svg):
    (OUT / name).write_text(svg, encoding="utf-8", newline="\n")
    print(f"{name:28}{len(svg) // 1024:4} KB")


def screen(w, h, title):
    """Ortak panel: çift çerçeveli ekran, üst kenarda başlık."""
    p = Layer().box(0, 0, w, h, G[0], G[0]).box(1, 1, w - 2, h - 2, G[0], G[3]).box(4, 6, w - 8, h - 10, G[0])
    return p.rect(12, 5, text_width(title) + 10, 3, G[3]).text(title, 17, 4, G[0])


def two_frames(a, b, x, y, pal=PAL, scale=1):
    return Layer("a").sprite(a, x, y, pal, scale).svg() + Layer("b").sprite(b, x, y, pal, scale).svg()


# --- GitHub verisi -----------------------------------------------------------

def fetch():
    q = """{user(login:"%s"){repositories(privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false){totalCount}
    contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount}}}}}}""" % USER
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        user = json.load(r)["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    best = run = 0
    for _, n in (d for w in weeks for d in w):
        run = run + 1 if n else 0
        best = max(best, run)
    return {"repos": user["repositories"]["totalCount"], "total": cal["totalContributions"], "streak": best, "weeks": weeks}


# --- Sabit görseller ---------------------------------------------------------

def header():
    W, H, sx, sy, sw, sh = 320, 164, 60, 16, 200, 120
    shell, hi, lo, dark, red, red_lo, ink = "#cfcbc0", "#e9e6dc", "#98948a", "#45434d", "#b4213c", "#74122a", "#1b1a20"

    body = Layer()
    for inset, c in ((0, "#2a2930"), (1, lo), (2, shell)):
        for j in range(inset, H - inset):
            e = min(j - inset, H - 1 - inset - j)
            cut = [9, 6, 4, 3, 2, 2, 1, 1, 1][e] if e < 9 else 0
            body.rect(inset + cut, j, W - 2 * (inset + cut), 1, c)
    body.rect(13, 2, W - 26, 1, hi)
    body.box(sx - 11, sy - 8, sw + 22, sh + 25, "#2a2930", dark).rect(sx - 1, sy - 1, sw + 2, sh + 2, ink)
    body.text("KIZIL", 123, sy + sh + 5, "#e9e6dc").text("POCKET", 156, sy + sh + 5, "#a5a1ac")
    # Yön tuşu
    body.rect(19, 58, 12, 34, ink).rect(8, 69, 34, 12, ink).rect(20, 59, 10, 31, dark).rect(9, 70, 32, 9, dark)
    for x, y in ((24, 62), (24, 85), (12, 74), (35, 74)):
        body.rect(x, y, 2, 2, "#77747f")
    # A / B, hoparlör, seç / başla
    for cx, cy, t in ((303, 62, "A"), (284, 80, "B")):
        body.disc(cx, cy + 1, 8, red_lo).disc(cx, cy, 8, red).text(t, cx, cy - 3, "#f3c9c6", align="c")
    for k in range(5):
        body.line(278 + k * 6, 142, 284 + k * 6, 130, lo, 2)
    for x in (10, 27):
        body.box(x, 134, 13, 5, ink, dark)
    led = Layer("led").rect(53, 66, 4, 4, "#ff4a4a")

    sky = Layer().rect(0, 0, sw, sh, G[3])
    clouds, hills, ground = Layer("cloud"), Layer("hill"), Layer("grnd")
    for off in (0, 220):
        for x, y in ((4, 60), (120, 64), (180, 20)):
            clouds.rect(off + x, y, 20, 3, G[2]).rect(off + x + 4, y - 2, 11, 2, G[2])
    for x in range(440):
        k = x % 220
        h = int(max(26 - abs(k - 40) * 0.6, 18 - abs(k - 100) * 0.5, 30 - abs(k - 168) * 0.6, 6))
        hills.rect(x, 102 - h, 1, h, G[2])
    for x in range(0, 440, 20):
        ground.rect(x, 102, 20, 18, G[1]).rect(x, 102, 20, 2, G[0])
        ground.rect(x + 3, 107, 6, 2, G[2]).rect(x + 13, 112, 4, 2, G[2]).rect(x + 15, 100, 1, 2, G[0]).rect(x + 17, 99, 1, 3, G[0])
    crate = Layer("crate").box(0, 91, 11, 11, G[0], G[2]).line(2, 93, 8, 99, G[0]).line(8, 93, 2, 99, G[0])
    title = Layer("drop").text("MUHAMMED", 100, 8, G[1], align="c")
    title.text("METİN KIZIL", 100, 23, G[0], 2, "c").text("OYUN GELİŞTİRİCİ", 100, 45, G[0], align="c")
    start = Layer("blink").sprite(CURSOR, 80, 60, PAL).text("BAŞLA", 89, 60, G[0])

    # Zemin 4 saniyede 220 px kayar; kutu karaktere 2.9. saniyede ulaşır, zıplama buna göre
    css = RUN + """
.led{animation:led 2.4s steps(1) infinite}@keyframes led{0%{opacity:1}88%{opacity:.35}}
.grnd{animation:g 4s linear infinite}.hill{animation:g 16s linear infinite}.cloud{animation:g 40s linear infinite}
@keyframes g{to{transform:translateX(-220px)}}
.crate{transform:translateX(110px);animation:c 4s linear infinite}@keyframes c{from{transform:translateX(200px)}to{transform:translateX(-20px)}}
.jump{animation:j 4s infinite}
@keyframes j{0%,61%{transform:none;animation-timing-function:cubic-bezier(.2,.6,.4,1)}72%{transform:translateY(-27px);animation-timing-function:cubic-bezier(.6,0,.8,.4)}83.5%,to{transform:none}}
.bird{transform:translate(150px,78px);animation:bx 13s linear infinite}@keyframes bx{from{transform:translate(205px,78px)}to{transform:translate(-20px,78px)}}
.flap{animation:by 1.3s ease-in-out infinite alternate}@keyframes by{from{transform:translateY(-3px)}to{transform:translateY(4px)}}
.drop{animation:d 1.6s cubic-bezier(.3,.9,.5,1) both}@keyframes d{from{transform:translateY(-75px)}to{transform:none}}"""
    defs = (f'<clipPath id="s"><rect width="{sw}" height="{sh}"/></clipPath>'
            '<pattern id="lcd" width="1" height="1" patternUnits="userSpaceOnUse"><path d="M0 0h1v.16h-1zM0 0h.16v1h-.16z" fill="#10241a" opacity=".13"/></pattern>')
    parts = [body, led, f'<g transform="translate({sx} {sy})"><g clip-path="url(#s)">', sky, clouds, hills,
             f'<g class="bird"><g class="flap">{two_frames(BIRD_A, BIRD_B, 0, 0)}</g></g>', ground, crate,
             f'<g class="jump">{two_frames(HERO_A, HERO_B, 40, 86)}</g>', title, start,
             f'<rect width="{sw}" height="{sh}" fill="url(#lcd)" shape-rendering="auto"/></g></g>']
    save("konsol.svg", document(W, H, "Muhammed Metin Kızıl, oyun geliştirici. El konsolunda çalışan bir platform oyununun açılış ekranı.", parts, css, defs))


def inventory():
    W, H, step, x0 = 336, 74, 40, 9
    p = screen(W, H, "ENVANTER")
    for k, (name, rows) in enumerate(ICONS.items()):
        x = x0 + k * step
        p.box(x + 2, 17, 34, 34, G[1], "#bfd283").sprite(rows, x + 7, 22, PAL, 2)
        p.text(name, x + 19, 56, G[0], align="c")
    sel = Layer("sel")
    for x, y, mx, my in ((x0, 15, 1, 1), (x0 + 37, 15, -1, 1), (x0, 52, 1, -1), (x0 + 37, 52, -1, -1)):
        for t in range(2):
            sel.line(x, y + my * t, x + mx * 7, y + my * t, G[0]).line(x + mx * t, y, x + mx * t, y + my * 7, G[0])
    n = len(ICONS)
    frames = "".join(f"{100 * k / n:.2f}%{{transform:translateX({k * step}px)}}" for k in range(n))
    css = f".sel{{animation:s {n * 0.9:.1f}s steps(1) infinite}}@keyframes s{{{frames}}}"
    save("envanter.svg", document(W, H, "Envanter: C#, Unity, Java, Spring Boot, Docker, InfluxDB, Python, OpenCV", [p, sel], css))


def quest():
    W, H = 320, 150
    # Sıcak tonlu palet: kahvehanenin içi
    c = ["#2b1710", "#7a4526", "#cf9350", "#f5dfae"]
    pal = dict(zip("0123", c))
    p = Layer().box(0, 0, W, H, c[0], c[0]).rect(2, 2, W - 4, 92, c[2])
    p.rect(2, 54, W - 4, 2, c[0]).rect(2, 56, W - 4, 28, c[1])
    for x in range(2, W - 2, 12):                      # lambri
        p.rect(x, 56, 1, 28, c[0])
    p.rect(2, 84, W - 4, 10, c[2]).rect(2, 84, W - 4, 1, c[0])
    # Pencere ve tabela
    p.box(20, 12, 46, 34, c[0], c[3]).rect(26, 22, 6, 6, c[2]).rect(50, 18, 8, 10, c[2]).rect(34, 25, 5, 3, c[2])
    p.rect(42, 12, 2, 34, c[0]).rect(20, 28, 46, 2, c[0])
    p.box(112, 12, 96, 19, c[0], c[3]).text("KIRAATHANE", 160, 18, c[0], align="c").rect(128, 2, 1, 10, c[0]).rect(191, 2, 1, 10, c[0])
    # Soba ve boru
    p.rect(87, 2, 5, 48, c[0]).box(78, 50, 23, 34, c[0], c[0]).rect(81, 54, 17, 2, c[1]).box(82, 62, 15, 12, c[1])
    p.rect(80, 84, 3, 3, c[0]).rect(96, 84, 3, 3, c[0])
    # Raf, tezgâh, çaydanlık
    p.rect(240, 30, 70, 2, c[0])
    for k in range(6):
        p.rect(244 + k * 11, 22, 5, 8, c[3]).rect(244 + k * 11, 25, 5, 5, c[1])
    p.box(236, 52, 78, 34, c[0], c[1]).rect(234, 49, 82, 5, c[0]).rect(236, 50, 78, 1, c[2])
    p.rect(250, 41, 14, 8, c[3]).rect(252, 36, 10, 5, c[3]).rect(255, 34, 4, 2, c[0]).rect(264, 44, 3, 2, c[3]).rect(267, 41, 2, 4, c[3])
    # Masa, sandalyeler, bardaklar
    p.rect(22, 64, 44, 4, c[0]).rect(42, 68, 4, 18, c[0]).rect(34, 86, 20, 2, c[0])
    for x in (30, 52):
        p.rect(x, 57, 5, 7, c[3]).rect(x, 59, 5, 4, "#a8321f")
    for x, back in ((8, 8), (68, 76)):
        p.rect(x, 74, 10, 2, c[0]).rect(x, 76, 2, 11, c[0]).rect(x + 8, 76, 2, 11, c[0]).rect(back, 60, 2, 15, c[0])
    fire = Layer("fire").rect(85, 68, 9, 5, "#e8642c").rect(87, 65, 5, 4, "#f5c04a")
    steam = Layer("steam")
    for x, y in ((31, 52), (33, 49), (53, 52), (55, 49)):
        steam.rect(x, y, 1, 3, c[0])
    tray = ["..3..3...", "..3..3...", "000000000"]
    frames = "".join(Layer(k).sprite(s, 0, 72, pal).sprite(tray, 11, 78, pal).svg() for k, s in (("a", HERO_A), ("b", HERO_B)))
    # Konuşma kutusu
    box = Layer().rect(2, 94, W - 4, 54, c[0]).box(4, 96, W - 8, 50, c[3], c[0])
    lines = ["İZBE BİR KIRAATHANEYİ YENİDEN AYAĞA KALDIR.", "ÇAY SERVİSİ, İTİBAR, MAHALLEDE MÜLK...", "POLİS VE MAFYA DA KAPIDA."]
    rows = [Layer(f"t t{i}").text(s, 13, 105 + i * 13, c[3]) for i, s in enumerate(lines)]
    tag = Layer().text("UNITY 6", 308, 131, c[2], align="r")
    css = RUN + """
.fire{animation:f .5s steps(1) infinite}@keyframes f{50%{transform:translateX(1px)}}
.steam{animation:st 1.6s steps(4) infinite}@keyframes st{from{transform:none;opacity:1}to{transform:translateY(-6px);opacity:0}}
.walk{transform:translateX(150px);animation:w 12s linear infinite}
@keyframes w{0%{transform:translateX(230px) scaleX(-1)}45%{transform:translateX(126px) scaleX(-1)}50%{transform:translateX(126px) scaleX(-1)}50.01%{transform:translateX(106px)}95%{transform:translateX(210px)}99.99%{transform:translateX(210px)}to{transform:translateX(230px) scaleX(-1)}}
.t{animation:ty0 14s linear infinite both}.t1{animation-name:ty1}.t2{animation-name:ty2}
@keyframes ty0{0%{clip-path:inset(-4px 100% -4px 0);animation-timing-function:steps(42)}16%,to{clip-path:inset(-4px 0 -4px 0)}}
@keyframes ty1{0%,16%{clip-path:inset(-4px 100% -4px 0);animation-timing-function:steps(38)}30%,to{clip-path:inset(-4px 0 -4px 0)}}
@keyframes ty2{0%,30%{clip-path:inset(-4px 100% -4px 0);animation-timing-function:steps(25)}40%,to{clip-path:inset(-4px 0 -4px 0)}}"""
    save("kahvehane.svg", document(W, H, "Kahvehane Simülasyonu: izbe bir kıraathaneyi yeniden ayağa kaldırdığın hikâyeli işletme oyunu. Unity 6 ile geliştiriliyor.",
                                   [p, fire, steam, f'<g class="walk">{frames}</g>', box, *rows, tag], css))


# Kartuş etiketleri: 84x46 alana çizer, hareketli katmanı döndürür

def art_flappy(l, c, pal):
    l.rect(0, 0, 84, 46, c[3]).rect(0, 40, 84, 6, c[1]).rect(0, 40, 84, 1, c[0]).rect(6, 10, 14, 3, c[2]).rect(62, 7, 12, 3, c[2])
    for x, top, bot in ((20, 10, 30), (60, 18, 35)):
        l.box(x, -1, 12, top, c[0], c[2]).box(x - 2, top - 2, 16, 5, c[0], c[2])
        l.box(x, bot, 12, 41 - bot, c[0], c[2]).box(x - 2, bot, 16, 5, c[0], c[2])
    return Layer("flap").sprite(BIRD_A, 39, 20, pal)


def art_farm(l, c, pal):
    l.rect(0, 0, 84, 46, c[3]).rect(0, 39, 84, 7, c[2]).rect(0, 39, 84, 1, c[0])
    # 6x6 parsel haritası: kuru parseller toprak renginde
    l.box(4, 3, 39, 39, c[0], c[0])
    dry = {(1, 1), (2, 1), (4, 3), (1, 4)}
    for x in range(6):
        for y in range(6):
            l.rect(6 + x * 6, 5 + y * 6, 5, 5, c[2] if (x, y) in dry else c[1])
            if (x, y) not in dry:
                l.rect(8 + x * 6, 7 + y * 6, 1, 1, c[3])
    # Zeytin ağacı
    l.rect(62, 26, 4, 14, c[0]).line(60, 24, 63, 29, c[0], 2).line(68, 24, 65, 29, c[0], 2).rect(60, 38, 8, 2, c[0])
    for r, f in ((1, c[0]), (0, c[1])):
        for x, y, d in ((57, 19, 6), (70, 19, 6), (64, 13, 8)):
            l.disc(x, y, d + r, f)
    for x, y in ((55, 18), (60, 12), (66, 9), (65, 17), (71, 20), (58, 23), (70, 14)):
        l.rect(x, y, 2, 3, c[0])
    for x, y in ((62, 8), (68, 13), (54, 15), (73, 17)):
        l.rect(x, y, 2, 1, c[3])
    # Sulama için seçilen parsel
    return Layer("blink").box(29, 22, 7, 7, c[3]).rect(32, 24, 1, 1, c[3]).rect(31, 25, 3, 2, c[3])


def art_energy(l, c, pal):
    l.rect(0, 0, 84, 46, c[0])
    for y in range(6, 42, 8):
        l.rect(4, y, 76, 1, c[1])
    for k, h in enumerate((8, 14, 11, 20, 17, 26, 22, 30)):
        l.rect(6 + k * 9, 42 - h, 6, h, c[1]).rect(6 + k * 9, 42 - h, 6, 2, c[2])
    bolt = [(8, 9), (7, 9), (7, 9), (6, 9), (6, 9), (5, 9), (5, 9), (4, 9), (4, 14), (3, 14), (3, 13), (8, 7),
            (8, 7), (7, 7), (7, 6), (6, 6), (6, 5), (5, 5), (5, 4), (4, 4), (4, 3), (3, 3), (3, 2)]
    for x, w in ((1, 2), (0, 0)):
        for j, (bx, bw) in enumerate(bolt):
            l.rect(30 + bx - x, 8 + j - x, bw + w, 1 + w, c[0] if x else c[3])
    return Layer("blink").rect(71, 5, 4, 4, c[3])


def art_news(l, c, pal):
    l.rect(0, 0, 84, 46, c[2]).box(6, 5, 34, 36, c[0], c[3]).text("AI", 23, 9, c[0], align="c").rect(10, 19, 26, 1, c[0])
    for y in (22, 25, 28, 31, 34, 37):
        l.rect(10, y, 12 if y < 32 else 26, 1, c[1])
    l.rect(25, 22, 11, 8, c[1])
    env = Layer("flap").box(46, 15, 32, 21, c[0], c[3]).line(47, 16, 61, 27, c[0]).line(76, 16, 62, 27, c[0])
    return env.disc(77, 15, 4, c[0]).rect(77, 13, 1, 3, c[3]).rect(77, 17, 1, 1, c[3])


def art_algo(l, c, pal):
    l.rect(0, 0, 84, 46, c[3])
    for x in range(4, 84, 8):
        for y in range(4, 46, 8):
            l.rect(x, y, 1, 1, c[2])
    for x, y, w, f in ((8, 6, 40, c[1]), (14, 17, 30, c[2]), (8, 33, 40, c[1])):
        l.box(x, y, w, 10, c[0], f).rect(x + 6, y, 5, 2, c[0]).rect(x + 15, y + 4, w - 21, 2, c[3] if f == c[1] else c[0])
    drag = Layer("flap").box(50, 22, 28, 10, c[0], c[2]).rect(56, 22, 5, 2, c[0]).rect(64, 26, 9, 2, c[0])
    for j, w in enumerate((1, 2, 3, 4, 5, 6, 7, 4, 2)):
        drag.rect(69, 29 + j, w + 2, 1, c[0])
        if 1 < w < 7:
            drag.rect(70, 29 + j, w - 1, 1, c[3])
    return drag


def art_chat(l, c, pal):
    l.rect(0, 0, 84, 46, c[1])
    l.box(6, 5, 44, 15, c[0], c[3]).rect(10, 19, 5, 4, c[0]).rect(11, 18, 3, 3, c[3]).text("SELAM", 28, 9, c[0], align="c")
    l.box(38, 25, 40, 15, c[0], c[2]).rect(69, 39, 5, 4, c[0]).rect(70, 38, 3, 3, c[2])
    dots = Layer("blink")
    for x in (49, 56, 63):
        dots.rect(x, 31, 3, 3, c[0])
    return dots


CARTS = [
    ("flappy-unity", "FLAPPY BIRD", "UNITY 6 / C#", art_flappy, ["#14233a", "#3f6f8f", "#8ec06a", "#dff0f2"]),
    ("akilli-tarim", "AKILLI TARIM", "GEMINI / C#", art_farm, ["#22301a", "#55762c", "#d9a24a", "#eef0d0"]),
    ("sohbet", "SOHBET", "TCP / C#", art_chat, ["#0f2d33", "#2d7f80", "#8fd0a8", "#ecf7e4"]),
    ("akilli-enerji", "AKILLI ENERJİ", "JAVA / SPRING", art_energy, ["#15202e", "#35597a", "#f0a63a", "#ffe9a8"]),
    ("haber-ajani", "HABER AJANI", "PYTHON / AI", art_news, ["#2e1522", "#a34a5e", "#e8a58c", "#fbeede"]),
    ("algomacera", "ALGOMACERA", "OYUNLA ÖĞREN", art_algo, ["#1e2a16", "#b5562f", "#e9bf52", "#f7f0d4"]),
]


def carts():
    W, H, s = 104, 112, ["#55535c", "#8d8a92", "#b9b6bb", "#d8d6d6"]
    for name, title, tech, art, c in CARTS:
        l = Layer().rect(3, 0, 98, 1, s[0]).rect(2, 1, 100, 2, s[0]).rect(1, 3, 102, 108, s[0]).rect(2, 111, 100, 1, s[0])
        l.rect(3, 1, 98, 2, s[3]).rect(2, 3, 100, 108, s[2]).rect(2, 3, 1, 107, s[3]).rect(100, 4, 2, 107, s[1])
        for y in (5, 8, 11):
            l.rect(6, y, 15, 1, s[1]).rect(83, y, 15, 1, s[1])
        l.box(24, 3, 56, 12, s[1], s[3]).text("KIZIL", 52, 6, s[1], align="c").box(8, 18, 88, 78, c[0], c[3])
        a = Layer()
        top = art(a, c, dict(zip("0123", c)))
        for layer in (a, top):
            layer.px = {(x + 10, y + 20): v for (x, y), v in layer.px.items() if 0 <= x < 84 and 0 <= y < 46}
        l.rect(9, 66, 86, 1, c[0]).text(title, 52, 71, c[0], align="c").text(tech, 52, 84, c[1], align="c")
        for j in range(5):
            l.rect(47 + j, 101 + j, 10 - 2 * j, 1, s[1])
        css = RUN + ".flap{animation:y 1s steps(3) infinite alternate}@keyframes y{from{transform:none}to{transform:translateY(-3px)}}"
        save(f"kartus-{name}.svg", document(W, H, f"{title} kartuşu, {tech}", [l, a, top], css))


def footer():
    W, H = 320, 70
    pal = {**PAL, "0": G[1], "1": G[2], "2": G[1]}
    p = Layer().box(0, 0, W, H, G[0], G[0])
    p.text("DEVAM?", 160, 10, G[3], 2, "c").text("ZİYARETİN İÇİN TEŞEKKÜRLER", 160, 54, G[2], align="c")
    nums = [Layer("n", f"animation-delay:{i}s" + (";opacity:1" if i == 0 else "")).text(str(9 - i), 160, 31, G[3], 2, "c") for i in range(10)]
    coin = Layer("spin").sprite(COIN, 271, 23, {**PAL, "0": G[1]}, 4)
    css = RUN + """
.n{opacity:0;animation:n 10s steps(1) infinite}@keyframes n{0%{opacity:1}10%,to{opacity:0}}
.spin{transform-origin:281px 0;animation:sp 1.2s steps(4) infinite alternate}@keyframes sp{from{transform:none}to{transform:scaleX(.2)}}"""
    save("devam.svg", document(W, H, "Devam? Ziyaretin için teşekkürler.", [p, *nums, two_frames(HERO_A, HERO_B, 24, 19, pal, 2), coin], css))


# --- Veriyle üretilen görseller ----------------------------------------------

def player(d):
    W, H = 320, 106
    p = screen(W, H, "OYUNCU")
    p.box(13, 17, 70, 78, G[0], G[2]).rect(14, 82, 68, 12, G[1]).rect(14, 82, 68, 1, G[0])
    for k, (a, b) in enumerate((("SINIF", "OYUN GELİŞTİRİCİ"), ("LONCA", "FIRAT ÜNİVERSİTESİ"), ("BÖLÜM", "YAZILIM MÜHENDİSLİĞİ"))):
        p.text(a, 94, 19 + k * 13, G[1]).text(b, 134, 19 + k * 13, G[0])
    level, xp = d["total"] // XP_PER_LEVEL + 1, d["total"] % XP_PER_LEVEL
    p.text(str(level), 305, 17, G[0], 2, "r").text("SV", 301 - text_width(str(level), 2), 24, G[1], align="r")
    p.text("XP", 94, 60, G[1]).box(110, 58, 195, 11, G[0], G[3])
    for k in range(round(xp / XP_PER_LEVEL * 32)):
        p.rect(112 + k * 6, 60, 5, 7, G[1])
    for x, lab, val in ((94, "KATKI", d["total"]), (180, "REPO", d["repos"]), (246, "SERİ", d["streak"])):
        p.text(lab, x, 84, G[1]).text(str(val), x + text_width(lab) + 5, 78, G[0], 2)
    label = (f"Oyuncu kartı: oyun geliştirici, Fırat Üniversitesi Yazılım Mühendisliği. Seviye {level}. "
             f"Son bir yılda {d['total']} katkı, {d['repos']} açık repo, en uzun seri {d['streak']} gün.")
    save("oyuncu.svg", document(W, H, label, [p, two_frames(HERO_A, HERO_B, 24, 19, scale=4)], RUN))


def level(d):
    """Her sütun bir hafta, her blok katkı yapılan bir gün."""
    W, H, T, base = 320, 112, 6, 92
    weeks = d["weeks"][-53:]
    n_w = len(weeks)
    x0 = (W - n_w * T) // 2
    p = Layer().rect(0, 0, W, H, G[3])
    for x, y in ((30, 34), (96, 24), (160, 42), (222, 22)):
        p.rect(x, y, 22, 3, G[2]).rect(x + 5, y - 2, 11, 2, G[2])
    p.rect(0, base, W, H - base, G[1]).rect(0, base, W, 2, G[0])
    heights, month = [], None
    for i, w in enumerate(weeks):
        x, active = x0 + i * T, sorted((n for _, n in w if n), reverse=True)     # yoğun günler altta
        heights.append(len(active) * T)
        for j, n in enumerate(active):
            f = "#24492f" if n >= 10 else G[1] if n >= 4 else G[2]
            p.rect(x, base - (j + 1) * T, T, T, G[0]).rect(x, base - (j + 1) * T + 1, T - 1, T - 1, f)
        first = date.fromisoformat(w[0][0])
        if first.month != month and first.day <= 7 and i < n_w - 3:
            p.text(AYLAR[first.month - 1], x, 99, G[3])
        month = first.month
    fx = x0 + (n_w - 1) * T + 2
    ftop = base - heights[-1] - 24
    p.rect(fx, ftop, 1, 24, G[0])
    flag = Layer("flag").rect(fx - 9, ftop, 9, 6, G[0]).rect(fx - 7, ftop + 2, 3, 2, G[3])
    p.text("BÖLÜM 1-1", 8, 8, G[0]).text(f"KATKI {d['total']}", W - 8, 8, G[0], align="r")

    # Koşucu: bloklara hiç girmeyen parabol zarfı, böylece her engelde doğal zıplar
    def floor(x):
        return max((heights[i] for i in range(n_w) if x0 + i * T < x + 7 and x0 + (i + 1) * T > x + 1), default=0)
    xs = list(range(-10, fx - 6, 2))
    ys = [base - 10 - max(floor(x + k) - 0.3 * k * k for k in range(-14, 15)) for x in xs]
    secs, n, end = len(xs) * 0.09, len(xs) - 1, 94              # son %6: bayrakta bekler
    pos = [f"transform:translate({x}px,{y:.1f}px)" for x, y in zip(xs, ys)]
    keys = "".join(f"{end * k / n:.2f}%{{{t}}}" for k, t in enumerate(pos)) + f"to{{{pos[-1]}}}"
    css = RUN + f".run{{{pos[n // 3]};animation:run {secs:.1f}s linear infinite}}@keyframes run{{{keys}}}"
    css += ".flag{animation:fl 1s steps(2) infinite alternate}@keyframes fl{to{transform:translateY(2px)}}"
    # Altınlar en yoğun haftaların üstünde; koşucu değince kaybolur
    coins, taken = [], []
    for i in sorted(range(n_w - 2), key=lambda i: -sum(n for _, n in weeks[i])):
        if len(taken) == 6 or not heights[i]:
            break
        if any(abs(i - t) < 2 for t in taken):
            continue
        taken.append(i)
        cx = x0 + i * T
        k = min(range(len(xs)), key=lambda k: abs(xs[k] + 1 - cx))
        css += f".c{i}{{animation:c{i} {secs:.1f}s steps(1) infinite}}@keyframes c{i}{{0%{{opacity:1}}{end * k / n:.2f}%,to{{opacity:0}}}}"
        coins.append(Layer(f"c{i}").sprite(COIN, cx, int(ys[k]) + 1, PAL))
    frame = Layer().box(0, 0, W, H, G[0]).box(1, 1, W - 2, H - 2, G[0])
    save("bolum.svg", document(W, H, f"Katkı grafiğinden üretilen platform bölümü: son bir yılda {d['total']} katkı.",
                               [p, flag, *coins, f'<g class="run">{two_frames(MINI_A, MINI_B, 0, 0)}</g>', frame], css))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = fetch()
    player(data)
    level(data)
    if "--daily" not in sys.argv:
        for make in (header, inventory, quest, carts, footer):
            make()
