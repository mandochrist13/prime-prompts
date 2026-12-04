"""Style « magazine éditorial » (référence : references/2026-11-28_JEFIE-Paris-jour2.mp4).

Vidéo verticale 720x1280 à 30 i/s, musique seule, à partir de clips vidéo et/ou de photos.
Usage : python3 engine/magazine.py <dossier_video> [--apercu]
Le dossier contient story_magazine.py, et clips/ et/ou photos/.
"""
import importlib.util, json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ENGINE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(ENGINE)
FONTS = os.path.join(ROOT, "brand", "fonts")
W, H, FPS = 720, 1280, 30
HDR = 128                      # hauteur de l'en-tête blanc
AREA = (W, H - HDR)            # zone image sous l'en-tête
CREAM = (250, 248, 243); GREEN = (11, 61, 32); BRONZE = (178, 144, 78); INK = (26, 26, 26)
GRAY = (118, 118, 112); LIGHT = (222, 218, 208); WHITE = (255, 255, 255)
XFADE = 0.35
PANEL = (W, 720)               # bandeau image pour les clips horizontaux (affichés en largeur, sans agrandissement excessif)

# ---------------------------------------------------------------- utilitaires
_fc = {}
def font(kind, size):
    k = (kind, size)
    if k not in _fc:
        if kind.startswith("serif"):
            f = ImageFont.truetype(f"{FONTS}/PlayfairDisplay-Italic-Variable.ttf", size)
            f.set_variation_by_name({"serif": "Italic", "serif-m": "Medium Italic", "serif-b": "SemiBold Italic"}[kind])
        else:
            f = ImageFont.truetype(f"{FONTS}/Montserrat-Variable.ttf", size)
            f.set_variation_by_name({"black": "Black", "xb": "ExtraBold", "b": "Bold", "sb": "SemiBold", "m": "Medium"}[kind])
        _fc[k] = f
    return _fc[k]

def fit(kind, size, text, maxw):
    while font(kind, size).getlength(text) > maxw and size > 12: size -= 2
    return font(kind, size)

def clamp(x): return max(0.0, min(1.0, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def back_out(x):
    x = clamp(x); c = 1.5; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def spaced(d, xy, text, f, fill, spacing=2.0, anchor="l"):
    """Texte avec interlettrage. anchor : l (gauche), m (centre), r (droite) ; y = ligne de base haute."""
    w = sum(f.getlength(c) for c in text) + spacing * (len(text) - 1)
    x, y = xy
    if anchor == "m": x -= w / 2
    elif anchor == "r": x -= w
    for c in text:
        d.text((x, y), c, font=f, fill=fill); x += f.getlength(c) + spacing
    return w

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation", "-of", "json", path],
                         capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    w, h = s["width"], s["height"]
    rot = 0
    for sd in s.get("side_data_list", []):
        rot = int(sd.get("rotation", 0))
    return (h, w) if abs(rot) == 90 else (w, h)

class Clip:
    """Lecture séquentielle d'un extrait vidéo, mis à l'échelle pour couvrir la zone (avec marge pour le zoom)."""
    def __init__(self, path, start, dur, size=AREA, margin=1.16, cy=0.5):
        sw, sh = probe(path)
        sc = max(size[0] / sw, size[1] / sh) * margin
        self.w, self.h = int(sw * sc) // 2 * 2, int(sh * sc) // 2 * 2
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-t", str(dur + 1),
                                   "-vf", f"fps={FPS},scale={self.w}:{self.h}:flags=lanczos,format=rgb24",
                                   "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
        self.last = None; self.size = size; self.margin = margin; self.cy = cy
    def read(self):
        raw = self.p.stdout.read(self.w * self.h * 3)
        if len(raw) == self.w * self.h * 3:
            self.last = Image.frombuffer("RGB", (self.w, self.h), raw)
        return self.last
    def frame(self, p, pan=(0.5, 0.5)):
        im = self.read()
        # fenêtre de recadrage au format de la zone cible (jamais au format de la source : pas de déformation)
        z = 1.0 - 0.07 * ease(p)                     # zoom avant lent
        cw, ch = self.size[0] * z, self.size[1] * z
        cw, ch = min(cw, self.w), min(ch, self.h)
        cx = (pan[0] + (pan[1] - pan[0]) * ease(p)) * self.w
        cx = max(cw / 2, min(self.w - cw / 2, cx)); cy = max(ch / 2, min(self.h - ch / 2, self.cy * self.h))
        return im.resize(self.size, Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    def close(self):
        try: self.p.kill()
        except Exception: pass

def still(vdir, src, size=None):
    f, t = src
    path = os.path.join(vdir, "clips", f) if f.lower().endswith((".mp4", ".mov", ".m4v")) else os.path.join(vdir, "photos", f)
    if path.endswith((".jpg", ".jpeg", ".png")):
        im = Image.open(path).convert("RGB")
    else:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-f", "image2pipe",
                              "-vcodec", "png", "-"], capture_output=True).stdout
        import io; im = Image.open(io.BytesIO(raw)).convert("RGB")
    if size:
        sc = max(size[0] / im.width, size[1] / im.height)
        im = im.resize((math.ceil(im.width * sc), math.ceil(im.height * sc)), Image.LANCZOS)
        x, y = (im.width - size[0]) // 2, (im.height - size[1]) // 2
        im = im.crop((x, y, x + size[0], y + size[1]))
    return im

LOGO = Image.open(os.path.join(ROOT, "brand", "logo_couleur.png")).convert("RGBA")
def logo(w):
    return LOGO.resize((w, round(LOGO.height * w / LOGO.width)), Image.LANCZOS)
LOGO_HDR = logo(78)

_grad = None
def bottom_gradient():
    global _grad
    if _grad is None:
        a = np.zeros((AREA[1], AREA[0]), np.uint8)
        y0 = int(AREA[1] * 0.42)
        ramp = (np.linspace(0, 1, AREA[1] - y0) ** 1.6 * 235).astype(np.uint8)
        a[y0:] = ramp[:, None]
        _grad = Image.fromarray(a, "L")
    return _grad

def paste_alpha(base, im, xy, alpha):
    if alpha <= 0: return
    if im.mode != "RGBA": im = im.convert("RGBA")
    if alpha < 1:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    base.paste(im, xy, im)

# ---------------------------------------------------------------- en-tête, bord, blocs texte
def header(img, t, chapters, scene_story):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, HDR), fill=WHITE)
    n = len(chapters); x0, x1, gap = 24, W - 24, 6
    sw = (x1 - x0 - gap * (n - 1)) / n
    for k, (num, a, b) in enumerate(chapters):
        xa = x0 + k * (sw + gap)
        d.rectangle((xa, 12, xa + sw, 15), fill=LIGHT)
        fr = clamp((t - a) / (b - a))
        if fr > 0: d.rectangle((xa, 12, xa + sw * fr, 15), fill=BRONZE)
    img.paste(LOGO_HDR, (22, 30), LOGO_HDR)
    spaced(d, (W - 26, 62), scene_story.HEADER, font("sb", 14), GRAY, 1.6, "r")

def side_text(img, text):
    f = font("m", 12)
    w = int(sum(f.getlength(c) for c in text) + 2.2 * len(text)) + 4
    lay = Image.new("RGBA", (w, 20), (0, 0, 0, 0)); spaced(ImageDraw.Draw(lay), (0, 2), text, f, (255, 255, 255, 170), 2.2)
    lay = lay.rotate(90, expand=True)
    img.paste(lay, (W - 30, HDR + 60), lay)

def chapter_block(img, t, sc, dark=True, y_bottom=None):
    """Bloc bas-gauche : n° — LIBELLÉ / amorce serif (machine à écrire) / mots forts en gras."""
    d = ImageDraw.Draw(img, "RGBA")
    x = 52
    tcol = WHITE if dark else INK; bcol = WHITE if dark else GREEN; lcol = (235, 235, 235) if dark else GRAY
    bold = sc.get("bold", []); serif = sc.get("serif", "")
    bf = [fit("black", 58, b, W - x - 40) for b in bold]
    bh = [f.size * 1.08 for f in bf]
    sf = fit("serif-m", 40, serif, W - x - 40)
    y_bottom = y_bottom or H - 110
    y_bold = y_bottom - sum(bh)
    y_serif = y_bold - sf.size * 1.25
    y_label = y_serif - 40
    # filet vertical bronze
    g = ease_out((t - 0.15) / 0.6)
    if g > 0: d.rectangle((x - 16, y_label + 2, x - 13, y_label + 2 + (y_bottom - y_label) * g), fill=BRONZE + (255,))
    # libellé
    a = int(255 * ease_out((t - 0.2) / 0.4))
    if a > 0 and sc.get("num"):
        fl = font("xb", 17); w = spaced(d, (x, y_label), sc["num"], fl, BRONZE + (a,), 1.0)
        d.rectangle((x + w + 10, y_label + 10, x + w + 34, y_label + 11), fill=lcol + (a,))
        spaced(d, (x + w + 44, y_label + 2), sc["label"], font("sb", 13), lcol + (a,), 2.4)
    # amorce serif, tapée lettre par lettre
    n = int(len(serif) * clamp((t - 0.45) / max(0.4, len(serif) / 32)))
    if n > 0: d.text((x, y_serif), serif[:n], font=sf, fill=tcol + (255,))
    t_b = 0.45 + max(0.4, len(serif) / 32) + 0.05
    for k, (b, f) in enumerate(zip(bold, bf)):
        p = ease_out((t - t_b - k * 0.15) / 0.4)
        if p <= 0: continue
        col = BRONZE if (sc.get("accent") == k) else bcol
        d.text((x, y_bold + sum(bh[:k]) + 18 * (1 - p)), b, font=f, fill=col + (int(255 * p),))

# ---------------------------------------------------------------- icônes de fin
def icon(d, ic, cx, cy, s):
    d.ellipse((cx - 46 * s, cy - 46 * s, cx + 46 * s, cy + 46 * s), fill=(255, 255, 255, 255), outline=BRONZE + (255,), width=max(1, int(4 * s)))
    u = 21 * s; G = GREEN + (255,)
    if ic == "heart":
        col = (205, 40, 60, 255)
        d.ellipse((cx - u, cy - u * 0.8, cx, cy + u * 0.2), fill=col); d.ellipse((cx, cy - u * 0.8, cx + u, cy + u * 0.2), fill=col)
        d.polygon([(cx - u * 0.98, cy - u * 0.15), (cx + u * 0.98, cy - u * 0.15), (cx, cy + u)], fill=col)
    else:  # cloche
        d.chord((cx - u * 0.8, cy - u, cx + u * 0.8, cy + u * 0.6), 180, 360, fill=G)
        d.rectangle((cx - u * 0.8, cy - u * 0.2, cx + u * 0.8, cy + u * 0.5), fill=G)
        d.polygon([(cx - u * 0.8, cy + u * 0.4), (cx - u * 1.05, cy + u * 0.75), (cx + u * 1.05, cy + u * 0.75), (cx + u * 0.8, cy + u * 0.4)], fill=G)
        d.ellipse((cx - u * 0.25, cy + u * 0.7, cx + u * 0.25, cy + u * 1.1), fill=G)

# ---------------------------------------------------------------- scènes
class Scene:
    def __init__(self, sc, vdir):
        self.sc, self.vdir = sc, vdir
        self.clips = []
    def path(self, src): return os.path.join(self.vdir, "clips", src[0])
    def landscape(self, src):
        w, h = probe(self.path(src)); return w > h
    def open_clip(self, src, dur, size=AREA, panel=False):
        # src = (fichier, début) ou (fichier, début, zoom, cy) : zoom > 1.16 permet de descendre le cadrage (cy) vers les personnes.
        # panel=True : clip horizontal montré en bandeau (PANEL) ; on n'applique alors que 60 % du zoom demandé.
        zoom = src[2] if len(src) > 2 else 1.16; cy = src[3] if len(src) > 3 else 0.5
        if panel: size, zoom = PANEL, max(1.08, 1.0 + (zoom - 1.0) * 0.6)
        c = Clip(self.path(src), src[1], dur, size=size, margin=zoom, cy=cy); self.clips.append(c); return c
    def close(self):
        for c in self.clips: c.close()

class Opening(Scene):
    def render(self, t):
        sc = self.sc; img = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(img, "RGBA")
        lg = logo(230); p = ease_out((t - 0.1) / 0.7)
        paste_alpha(img, lg, ((W - lg.width) // 2, int(220 + 20 * (1 - p))), p)
        a = int(255 * ease_out((t - 0.6) / 0.5))
        spaced(d, (W / 2, 540), sc["small"], font("xb", 24), GREEN + (a,), 3.0, "m")
        for k, (word, col) in enumerate(zip(sc["big"], (INK, BRONZE))):
            p = ease_out((t - 0.85 - k * 0.2) / 0.5)
            if p > 0:
                f = fit("black", 122, word, W - 80)
                d.text((W / 2, 640 + k * 128 + 25 * (1 - p)), word, font=f, fill=col + (int(255 * p),), anchor="mt")
        g = ease_out((t - 1.4) / 0.5)
        if g > 0: d.rectangle((W / 2 - 70 * g, 922, W / 2 + 70 * g, 924), fill=BRONZE + (255,))
        a = int(255 * ease_out((t - 1.6) / 0.5))
        d.text((W / 2, 952), sc["serif"], font=font("serif", 32), fill=GRAY + (a,), anchor="mt")
        a = int(255 * ease_out((t - 1.9) / 0.5))
        spaced(d, (W / 2, 1120), sc["foot"], font("sb", 15), GRAY + (a,), 2.2, "m")
        return img

class Chapter(Scene):
    def render(self, t):
        sc = self.sc
        if not self.clips:
            self.panel = self.landscape(sc["src"]); self.open_clip(sc["src"], sc["dur"], panel=self.panel)
        fr = self.clips[0].frame(t / sc["dur"], sc.get("pan", (0.5, 0.5)))
        if self.panel:   # page magazine : image en bandeau, texte sur crème
            img = Image.new("RGB", (W, H), CREAM); img.paste(fr, (0, HDR))
            d = ImageDraw.Draw(img); g = ease_out((t - 0.1) / 0.6)
            d.rectangle((0, HDR + PANEL[1], W * g, HDR + PANEL[1] + 5), fill=BRONZE)
            chapter_block(img, t, sc, dark=False)
            return img
        img = Image.new("RGB", (W, H), WHITE); img.paste(fr, (0, HDR))
        dark = Image.new("RGB", AREA, (0, 0, 0)); area = img.crop((0, HDR, W, H))
        area = Image.composite(dark, area, bottom_gradient()); img.paste(area, (0, HDR))
        side_text(img, STORY.SIDE)
        chapter_block(img, t, sc, dark=True)
        return img

class Collage(Scene):
    def prepare(self):
        sc = self.sc; self.pol = []
        rnd = random.Random(7)
        slots = [(70, 190, -7), (330, 250, 5), (110, 560, 4), (360, 610, -5), (220, 380, -2)]
        for k, src in enumerate(sc["stills"]):
            f = src[0]
            vertical = probe(os.path.join(self.vdir, "clips", f))[1] > probe(os.path.join(self.vdir, "clips", f))[0] if f.endswith(".mp4") else False
            size = (250, 330) if vertical else (330, 250)
            ph = still(self.vdir, src, size)
            card = Image.new("RGBA", (size[0] + 24, size[1] + 60), (255, 255, 255, 255))
            card.paste(ph, (12, 12))
            sh = Image.new("RGBA", (card.width + 40, card.height + 40), (0, 0, 0, 0))
            sh.paste(Image.new("RGBA", card.size, (0, 0, 0, 90)), (20, 26)); sh = sh.filter(ImageFilter.GaussianBlur(9))
            sh.paste(card, (20, 20), card)
            x, y, r = slots[k % len(slots)]
            self.pol.append((sh.rotate(r, resample=Image.BICUBIC, expand=True), x, y))
    def render(self, t):
        if not hasattr(self, "pol"): self.prepare()
        img = Image.new("RGB", (W, H), CREAM)
        for k, (pc, x, y) in enumerate(self.pol):
            p = (t - 0.15 - k * 0.5) / 0.45
            if p <= 0: continue
            s = 1.25 - 0.25 * ease_out(p)
            im = pc.resize((int(pc.width * s), int(pc.height * s)), Image.BICUBIC) if s != 1 else pc
            cx, cy = x + pc.width / 2, y + pc.height / 2
            paste_alpha(img, im, (int(cx - im.width / 2), int(cy - im.height / 2)), clamp(p * 2))
        chapter_block(img, t, self.sc, dark=False)
        return img

class Keywords(Scene):
    def render(self, t):
        sc = self.sc; per = sc["per"]; k = min(int(t / per), len(sc["words"]) - 1); lt = t - k * per
        word, src = sc["words"][k]
        while len(self.clips) <= k:
            s2 = sc["words"][len(self.clips)][1]; self.open_clip(s2, per, panel=self.landscape(s2))
        fr = self.clips[k].frame(lt / per, (0.4, 0.6))
        if fr.size == PANEL:   # clip horizontal : bandeau net sur fond sombre, mot géant dessous
            img = Image.new("RGB", (W, H), (14, 24, 18)); img.paste(fr, (0, HDR))
            d = ImageDraw.Draw(img, "RGBA"); d.rectangle((0, HDR + PANEL[1], W, HDR + PANEL[1] + 5), fill=BRONZE + (255,))
            f = fit("black", 104, word, W - 60); y = HDR + PANEL[1] + 150
            n = int(len(word) * clamp(lt / 0.45)); x = (W - f.getlength(word)) / 2
            if n: d.text((x, y), word[:n], font=f, fill=WHITE + (255,), anchor="ls")
            if n < len(word):
                cx = x + f.getlength(word[:n]) + 4; d.rectangle((cx, y - f.size * 0.72, cx + 5, y), fill=BRONZE + (255,))
            chapter_block(img, t, dict(sc, bold=[]), dark=True)
            return img
        fr = Image.blend(fr, Image.new("RGB", AREA, (0, 0, 0)), 0.45)
        img = Image.new("RGB", (W, H), WHITE); img.paste(fr, (0, HDR))
        area = Image.composite(Image.new("RGB", AREA, (0, 0, 0)), img.crop((0, HDR, W, H)), bottom_gradient()); img.paste(area, (0, HDR))
        d = ImageDraw.Draw(img, "RGBA")
        f = fit("black", 112, word, W - 60)
        n = int(len(word) * clamp(lt / 0.45))
        full_w = f.getlength(word); x = (W - full_w) / 2
        if n: d.text((x, H * 0.47), word[:n], font=f, fill=WHITE + (255,), anchor="ls")
        if n < len(word):  # curseur
            cx = x + f.getlength(word[:n]) + 4
            d.rectangle((cx, H * 0.47 - f.size * 0.72, cx + 5, H * 0.47), fill=BRONZE + (255,))
        side_text(img, STORY.SIDE)
        chapter_block(img, t, dict(sc, bold=[]), dark=True)
        return img

class Quote(Scene):
    def render(self, t):
        sc = self.sc
        if not self.clips: self.open_clip(sc["src"], sc["dur"])
        fr = self.clips[0].frame(t / sc["dur"])
        fr = Image.blend(fr, Image.new("RGB", AREA, CREAM), 0.8)
        img = Image.new("RGB", (W, H), WHITE); img.paste(fr, (0, HDR)); d = ImageDraw.Draw(img, "RGBA")
        a = int(255 * ease_out((t - 0.1) / 0.5))
        d.text((W / 2, 300), "“", font=font("serif-b", 170), fill=BRONZE + (a,), anchor="mt")
        y = 470; tt = 0.5
        for line in sc["lines"]:
            f = fit("serif-m", 50, line, W - 90); dur = max(0.35, len(line) / 30)
            n = int(len(line) * clamp((t - tt) / dur))
            if n: d.text((W / 2, y), line[:n], font=f, fill=INK + (255,), anchor="mt")
            y += 66; tt += dur + 0.05
        y += 14
        for k, b in enumerate(sc["bold"]):
            p = ease_out((t - tt - k * 0.18) / 0.4)
            f = fit("black", 74, b, W - 80)
            if p > 0: d.text((W / 2, y + 20 * (1 - p)), b, font=f, fill=GREEN + (int(255 * p),), anchor="mt")
            y += 84
        p = ease_out((t - tt - 0.6) / 0.5)
        lg = logo(92); paste_alpha(img, lg, ((W - lg.width) // 2, int(y + 30)), p)
        return img

class Mosaic(Scene):
    def render(self, t):
        if not hasattr(self, "tiles"):
            cols, rows, g = 3, 4, 8
            tw = (W - 32 - g * (cols - 1)) // cols; th = (H - HDR - 32 - g * (rows - 1)) // rows
            self.tiles = []
            for k, src in enumerate(self.sc["stills"][:cols * rows]):
                x = 16 + (k % cols) * (tw + g); y = HDR + 16 + (k // cols) * (th + g)
                self.tiles.append((still(self.vdir, src, (tw, th)), x, y))
            self.order = list(range(len(self.tiles))); random.Random(3).shuffle(self.order)
        img = Image.new("RGB", (W, H), CREAM)
        for rank, k in enumerate(self.order):
            im, x, y = self.tiles[k]
            p = (t - 0.1 - rank * 0.12) / 0.35
            if p <= 0: continue
            s = 0.8 + 0.2 * back_out(p)
            r = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
            paste_alpha(img, r, (int(x + (im.width - r.width) / 2), int(y + (im.height - r.height) / 2)), clamp(p * 2))
        return img

class Merci(Scene):
    def render(self, t):
        sc = self.sc
        if not self.clips: self.open_clip(sc["src"], sc["dur"])
        fr = Image.blend(self.clips[0].frame(t / sc["dur"]), Image.new("RGB", AREA, CREAM), 0.84)
        img = Image.new("RGB", (W, H), WHITE); img.paste(fr, (0, HDR)); d = ImageDraw.Draw(img, "RGBA")
        a = int(255 * ease_out((t - 0.1) / 0.4))
        fl = font("xb", 17); w1 = font("xb", 17).getlength(sc["num"])
        spaced(d, (W / 2 - 60, 470), sc["num"], fl, BRONZE + (a,), 1.0, "m")
        d.rectangle((W / 2 - 40, 480, W / 2 - 16, 481), fill=GRAY + (a,))
        spaced(d, (W / 2 + 30, 472), sc["label"], font("sb", 13), GRAY + (a,), 2.4, "m")
        p = ease_out((t - 0.35) / 0.6)
        d.text((W / 2, 520 + 20 * (1 - p)), sc["big"], font=font("serif-b", 150), fill=INK + (int(255 * p),), anchor="mt")
        p = ease_out((t - 0.9) / 0.5)
        d.text((W / 2, 720 + 16 * (1 - p)), sc["bold"], font=fit("black", 46, sc["bold"], W - 80), fill=GREEN + (int(255 * p),), anchor="mt")
        for k, line in enumerate(sc["serif"]):
            p = ease_out((t - 1.3 - k * 0.2) / 0.5)
            d.text((W / 2, 800 + k * 44), line, font=font("serif", 32), fill=GRAY + (int(255 * p),), anchor="mt")
        return img

class End(Scene):
    def render(self, t):
        sc = self.sc; img = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(img, "RGBA")
        lg = logo(250); p = ease_out((t - 0.1) / 0.6)
        paste_alpha(img, lg, ((W - lg.width) // 2, int(150 + 20 * (1 - p))), p)
        a = int(255 * ease_out((t - 0.5) / 0.5))
        d.text((W / 2, 440), sc["title"], font=fit("xb", 34, sc["title"], W - 80), fill=GREEN + (a,), anchor="mt")
        d.text((W / 2, 492), sc["serif"], font=font("serif", 32), fill=GRAY + (a,), anchor="mt")
        g = ease_out((t - 0.8) / 0.5)
        if g > 0: d.rectangle((W / 2 - 60 * g, 556, W / 2 + 60 * g, 558), fill=BRONZE + (255,))
        a = int(255 * ease_out((t - 1.0) / 0.5))
        spaced(d, (W / 2, 586), sc["tags"], font("sb", 17), BRONZE + (a,), 1.0, "m")
        return img

KINDS = dict(opening=Opening, chapter=Chapter, collage=Collage, keywords=Keywords, quote=Quote, mosaic=Mosaic, merci=Merci, end=End)

# ---------------------------------------------------------------- montage
def main():
    global STORY
    vdir = os.path.abspath(sys.argv[1]); preview = "--apercu" in sys.argv
    spec = importlib.util.spec_from_file_location("story_magazine", os.path.join(vdir, "story_magazine.py"))
    STORY = importlib.util.module_from_spec(spec); spec.loader.exec_module(STORY)
    story = STORY.story
    for sc in story:
        if sc["kind"] == "keywords": sc["dur"] = sc["per"] * len(sc["words"])
    t0 = 0; num = None; chapters = []
    for sc in story:
        sc["start"] = t0; t0 += sc["dur"]
        if sc["kind"] in ("opening", "end"): continue
        num = sc.get("num") or num
        if chapters and chapters[-1][0] == num: chapters[-1][2] = t0
        else: chapters.append([num, sc["start"], t0])
    total = t0
    build = os.path.join(vdir, "build"); out_dir = os.path.join(vdir, "sortie"); os.makedirs(build, exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    scenes = [KINDS[sc["kind"]](sc, vdir) for sc in story]

    def frame_at(i, t):
        sc = story[i]; img = scenes[i].render(t - sc["start"])
        if sc["kind"] not in ("opening", "end"): header(img, t, chapters, STORY)
        return img

    if preview:
        times = [sc["start"] + sc["dur"] * 0.85 for sc in story]
        ims = []
        for i, tt in enumerate(times):
            # avance la lecture vidéo jusqu'à tt
            sc = story[i]; n = int((tt - sc["start"]) * FPS)
            for f in range(n): im = frame_at(i, sc["start"] + f / FPS)
            ims.append(frame_at(i, tt).resize((240, 427))); scenes[i].close()
        cols = 5; rows = math.ceil(len(ims) / cols); sheet = Image.new("RGB", (240 * cols, 427 * rows), (0, 0, 0))
        for k, im in enumerate(ims): sheet.paste(im, ((k % cols) * 240, (k // cols) * 427))
        p = os.path.join(build, "preview_magazine.jpg"); sheet.save(p, quality=85); print("Aperçu :", p); return

    noaudio = os.path.join(build, "magazine_noaudio.mp4")
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", noaudio], stdin=subprocess.PIPE)
    nf = int(total * FPS); cur = 0; prev_last = None; last = None
    for f in range(nf):
        t = f / FPS
        while cur + 1 < len(story) and t >= story[cur + 1]["start"]:
            scenes[cur].close(); cur += 1; prev_last = last
        img = frame_at(cur, t); last = img
        lt = t - story[cur]["start"]
        if cur > 0 and lt < XFADE and prev_last is not None:
            img = Image.blend(prev_last, img, ease(lt / XFADE))
        if t > total - 0.6: img = Image.blend(img, Image.new("RGB", (W, H), CREAM), clamp((t - (total - 0.6)) / 0.6))
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait(); scenes[cur].close()

    music = os.path.join(build, "magazine_music.wav")
    subprocess.run([sys.executable, os.path.join(ENGINE, "music.py"), str(total), "[]", music], check=True)
    out = os.path.join(out_dir, f"{os.path.basename(vdir)}_magazine.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", noaudio, "-i", music, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-ar", "44100", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out], check=True)
    print("Vidéo prête :", out, f"({total:.1f} s)")

if __name__ == "__main__":
    main()
