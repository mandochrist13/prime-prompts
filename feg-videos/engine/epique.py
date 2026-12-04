"""Style « épique » FEG : montage cinéma, sobre et informatif (sans barres, sans traits, sans tirets décoratifs).

Usage : python3 engine/epique.py <dossier_video> [--apercu]
Le dossier contient story_epique.py et clips/ (et/ou photos/).

Identité : couleurs exactes du logo (vert profond + or olive), titres Cinzel (capitales gravées),
informations en Barlow Condensed. Clips horizontaux montrés en grand bandeau net sur un fond
du même plan flouté et teinté vert : jamais d'image étirée. Musique épique générée (music_epique.py),
toutes les coupes tombent sur les temps et sont marquées par un impact.
"""
import importlib.util, io, json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ENGINE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(ENGINE)
FONTS = os.path.join(ROOT, "brand", "fonts")
W, H, FPS = 720, 1280, 30
BPM = 90; BEAT = 60 / BPM
# couleurs relevées dans le logo FEG
VERT = (10, 58, 33); NUIT = (5, 22, 14); OR = (214, 210, 150); OR_CLAIR = (229, 227, 184)
BLANC = (246, 245, 238); BRUME = (190, 198, 186)
PANEL = (720, 540)            # bandeau des clips horizontaux (4:3, peu ou pas agrandi)
PANEL_Y = 230
XFADE = 0.3
TON = "sobre"                 # "sobre" (réunions : fondus doux, musique posée) ou "epique" ; fixé par story_epique.py

# ---------------------------------------------------------------- outils
_fc = {}
def font(kind, size):
    k = (kind, size)
    if k not in _fc:
        if kind.startswith("titre"):
            f = ImageFont.truetype(os.path.join(FONTS, "Cinzel-Variable.ttf"), size)
            f.set_variation_by_name({"titre": "Bold", "titre-n": "Black", "titre-r": "Regular"}[kind])
        else:
            f = ImageFont.truetype(os.path.join(FONTS, {"info": "BarlowCondensed-SemiBold.ttf", "info-b": "BarlowCondensed-Bold.ttf",
                                                         "info-m": "BarlowCondensed-Medium.ttf"}[kind]), size)
        _fc[k] = f
    return _fc[k]

def clamp(x): return max(0.0, min(1.0, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)

def tracked_w(text, f, tr): return sum(f.getlength(c) for c in text) + tr * (len(text) - 1)
def fit(kind, size, text, maxw, tr_ratio=0.0):
    while size > 14 and tracked_w(text, font(kind, size), size * tr_ratio) > maxw: size -= 2
    return font(kind, size)
def tracked(d, cx, y, text, f, fill, tr, anchor="ms"):
    """Texte centré sur cx avec interlettrage tr (px)."""
    x = cx - tracked_w(text, f, tr) / 2
    for c in text:
        d.text((x, y), c, font=f, fill=fill, anchor="l" + anchor[1]); x += f.getlength(c) + tr

def probe(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    return int(o[0]), int(o[1])

def media(vdir, f):
    return os.path.join(vdir, "clips", f) if f.lower().endswith((".mp4", ".mov", ".m4v")) else os.path.join(vdir, "photos", f)

def still(vdir, src):
    f, t = src[0], src[1]; path = media(vdir, f)
    if path.lower().endswith((".jpg", ".jpeg", ".png")): return Image.open(path).convert("RGB")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-f", "image2pipe",
                          "-vcodec", "png", "-"], capture_output=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGB")

def cover(im, size, zoom=1.0, cx=0.5, cy=0.5):
    """Recadre im au format exact de size (aucune déformation), zoom >= 1, centre (cx, cy) en 0..1."""
    sw, sh = im.size; tw, th = size
    s = max(tw / sw, th / sh) * zoom
    cw, ch = tw / s, th / s
    x = min(max(cx * sw - cw / 2, 0), sw - cw); y = min(max(cy * sh - ch / 2, 0), sh - ch)
    return im.resize(size, Image.BICUBIC, box=(x, y, x + cw, y + ch))

class Clip:
    """Lecture séquentielle d'un extrait ; chaque image est recadrée au format cible par cover()."""
    def __init__(self, path, start, dur):
        self.sw, self.sh = probe(path)
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-t", str(dur + 1),
                                   "-vf", f"fps={FPS},format=rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
        self.last = None
    def read(self):
        n = self.sw * self.sh * 3; raw = self.p.stdout.read(n)
        if len(raw) == n: self.last = Image.frombuffer("RGB", (self.sw, self.sh), raw)
        return self.last
    def close(self):
        try: self.p.kill()
        except Exception: pass

LOGO_B = Image.open(os.path.join(ROOT, "brand", "logo_blanc.png")).convert("RGBA")
def logo(w):
    return LOGO_B.resize((w, round(LOGO_B.height * w / LOGO_B.width)), Image.LANCZOS)
LOGO_COIN = logo(112)

def paste_alpha(base, im, xy, alpha):
    if alpha <= 0: return
    if im.mode != "RGBA": im = im.convert("RGBA")
    if alpha < 1:
        im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    base.paste(im, xy, im)

def _vignette():
    y, x = np.mgrid[0:H, 0:W]; r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.58)) ** 2)
    return Image.fromarray((np.clip((r - 0.55) / 0.6, 0, 1) ** 1.5 * 200).astype(np.uint8), "L")
VIGNETTE = _vignette()
def _glow(rgb, rx, ry, peak):
    y, x = np.mgrid[0:H, 0:W]; r = np.sqrt(((x - W / 2) / rx) ** 2 + ((y - H * 0.42) / ry) ** 2)
    a = (np.exp(-r ** 2 * 2.2) * peak).astype(np.uint8)
    g = Image.new("RGBA", (W, H), rgb + (0,)); g.putalpha(Image.fromarray(a, "L")); return g
GLOW = _glow(VERT, 520, 620, 255); HALO = _glow(OR, 300, 240, 46)

def fond_nuit(t):
    img = Image.new("RGB", (W, H), NUIT); img.paste(GLOW, (0, 0), GLOW)
    h = HALO.copy(); h.putalpha(h.split()[3].point(lambda v: int(v * (0.75 + 0.25 * math.sin(t * 1.3))))); img.paste(h, (0, 0), h)
    return img

def fond_flou(frame):
    """Le même plan, très flouté et teinté vert profond : remplit le cadre vertical sans déformer."""
    small = cover(frame, (45, 80)).filter(ImageFilter.GaussianBlur(2.2))
    big = small.resize((W, H), Image.BICUBIC)
    return Image.blend(big, Image.new("RGB", (W, H), NUIT), 0.62)

RNG = random.Random(11)
DUST = [(RNG.uniform(0, W), RNG.uniform(0, H), RNG.uniform(10, 34), RNG.uniform(0.8, 2.6), RNG.uniform(0, 6.28), RNG.randint(40, 120)) for _ in range(46)]
def poussiere(img, T):
    if TON != "epique": return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, y, v, r, ph, a in DUST:
        px = x + 14 * math.sin(T * 0.4 + ph); py = (y - v * T) % H
        d.ellipse((px - r, py - r, px + r, py + r), fill=OR_CLAIR + (int(a * (0.6 + 0.4 * math.sin(T * 2 + ph))),))
    img.paste(lay, (0, 0), lay)

def finition(img):
    noir = Image.new("RGB", (W, H), (0, 0, 0)); return Image.composite(noir, img, VIGNETTE)

def titre_anime(img, cx, y, text, kind, size, col, t, maxw=W - 70, sweep=False):
    """Capitales qui se resserrent (interlettrage large -> serré) en apparaissant ; reflet lumineux optionnel."""
    p = ease_out(t / 0.9)
    if p <= 0: return
    f = fit(kind, size, text, maxw, 0.05)
    tr = f.size * (0.05 + (0.45 if TON == "epique" else 0.12) * (1 - p))
    sweep = sweep and TON == "epique"
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tracked(ImageDraw.Draw(lay), cx, y, text, f, col + (255,), tr)
    a = lay.split()[3].point(lambda v: int(v * clamp(t / 0.45)))
    if sweep and 0.6 < t < 1.8:   # reflet : bande claire diagonale qui traverse les lettres
        pos = -200 + (W + 400) * ((t - 0.6) / 1.2)
        yy, xx = np.mgrid[0:H, 0:W]
        band = np.clip(1 - np.abs(xx + 0.35 * (yy - y) - pos) / 70, 0, 1)
        m = np.asarray(a, np.float32) / 255 * band
        hl = Image.new("RGBA", (W, H), (255, 252, 230, 0)); hl.putalpha(Image.fromarray((m * 220).astype(np.uint8), "L"))
        lay.putalpha(a); lay.alpha_composite(hl)
    else:
        lay.putalpha(a)
    img.paste(lay, (0, 0), lay)

def info(img, cx, y, text, t, kind="info", size=28, col=OR, tr_ratio=0.22, maxw=W - 90):
    p = ease_out(t / 0.6)
    if p <= 0: return
    f = fit(kind, size, text, maxw, tr_ratio)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tracked(ImageDraw.Draw(lay), cx, y + 14 * (1 - p), text, f, col + (int(255 * p),), f.size * tr_ratio)
    img.paste(lay, (0, 0), lay)

def phrase(img, cx, y, text, t, size=34, col=BRUME):
    """Phrase en casse normale, mots qui montent un à un."""
    f = font("info-m", size); words = text.split(); x = cx - f.getlength(text) / 2
    d = ImageDraw.Draw(img, "RGBA")
    for k, w in enumerate(words):
        p = ease_out((t - k * 0.07) / 0.45)
        if p > 0: d.text((x, y + 12 * (1 - p)), w, font=f, fill=col + (int(255 * p),), anchor="ls")
        x += f.getlength(w + " ")

# ---------------------------------------------------------------- scènes
class Scene:
    def __init__(self, sc, vdir): self.sc, self.vdir, self.clips = sc, vdir, []
    def clip(self, k, src, dur):
        while len(self.clips) <= k: self.clips.append(None)
        if self.clips[k] is None: self.clips[k] = Clip(media(self.vdir, src[0]), src[1], dur)
        return self.clips[k]
    def close(self):
        for c in self.clips:
            if c: c.close()

def plan(frame, src, p, T, push=0.06):
    """Fond flou + bandeau net (clip horizontal) ou plein cadre (clip vertical). Renvoie (image, bas du bandeau)."""
    zoom = src[2] if len(src) > 2 else 1.0; cy = src[3] if len(src) > 3 else 0.5; cx = src[4] if len(src) > 4 else 0.5
    z = zoom * (1 + push * ease(p))
    if frame.width > frame.height:
        img = fond_flou(frame)
        sh = Image.new("RGBA", (W + 80, PANEL[1] + 80), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle((40, 52, W + 40, PANEL[1] + 52), fill=(0, 0, 0, 150))
        sh = sh.filter(ImageFilter.GaussianBlur(18)); img.paste(sh, (-40, PANEL_Y - 40), sh)
        img.paste(cover(frame, PANEL, z, cx, cy), (0, PANEL_Y))
        return img, PANEL_Y + PANEL[1]
    img = cover(frame, (W, H), z, cx, cy)
    grad = Image.new("L", (1, H)); grad.putdata([int(clamp((y - H * 0.45) / (H * 0.5)) ** 1.4 * 235) for y in range(H)])
    return Image.composite(Image.new("RGB", (W, H), NUIT), img, grad.resize((W, H))), int(H * 0.62)

class Ouverture(Scene):
    def render(self, t, T):
        sc = self.sc; img = fond_nuit(T); poussiere(img, T)
        info(img, W / 2, 470, sc["haut"], t - 0.3, size=30)
        titre_anime(img, W / 2, 610, sc["titre"][0], "titre-n", 112, BLANC, t - 0.6)
        titre_anime(img, W / 2, 740, sc["titre"][1], "titre-n", 112, OR, t - 0.9, sweep=True)
        info(img, W / 2, 850, sc["sous"], t - 1.7, kind="info-m", size=30, col=BRUME, tr_ratio=0.12)
        info(img, W / 2, 905, sc["date"], t - 2.0, kind="info-b", size=32, col=OR, tr_ratio=0.25)
        return img

class Plan(Scene):
    def render(self, t, T):
        sc = self.sc; fr = self.clip(0, sc["src"], sc["dur"]).read()
        img, bas = plan(fr, sc["src"], t / sc["dur"], T)
        y = bas + 92
        info(img, W / 2, y, sc["amorce"], t - 0.25, size=28)
        for k, line in enumerate(sc["titre"]):
            titre_anime(img, W / 2, y + 86 + k * 78, line, "titre", 62, OR if k in sc.get("or", []) else BLANC, t - 0.45 - k * 0.18,
                        sweep=k in sc.get("or", []))
        return img

class Mots(Scene):
    def render(self, t, T):
        sc = self.sc; per = sc["per"]; k = min(int(t / per), len(sc["mots"]) - 1); lt = t - k * per
        mot, src = sc["mots"][k]
        fr = self.clip(k, src, per).read()
        img, bas = plan(fr, src, lt / per, T, push=0.1)
        titre_anime(img, W / 2, bas + 40, mot, "titre-n", 100, BLANC, lt, maxw=W - 120, sweep=True)
        info(img, W / 2, bas + 130, sc["legende"], t - 0.2, size=27)
        return img

class Triptyque(Scene):
    def prepare(self):
        self.ims = [still(self.vdir, s) for s in self.sc["images"]]
    def render(self, t, T):
        if not hasattr(self, "ims"): self.prepare()
        sc = self.sc; img = fond_nuit(T)
        hh, gap, y0 = 250, 16, 200
        for k, im in enumerate(self.ims):
            p = ease_out((t - 0.1 - k * 0.3) / 0.7)
            if p <= 0: continue
            drift = 0.42 + 0.16 * (t / sc["dur"]) if k % 2 == 0 else 0.58 - 0.16 * (t / sc["dur"])
            src = sc["images"][k]
            tile = cover(im, (W, hh), src[2] if len(src) > 2 else 1.15, drift, src[3] if len(src) > 3 else 0.5)
            x = int((1 - p) * (W if k % 2 == 0 else -W))
            img.paste(tile, (x, y0 + k * (hh + gap)))
        y = y0 + 3 * (hh + gap) + 80
        info(img, W / 2, y, sc["amorce"], t - 0.9, size=28)
        for k, line in enumerate(sc["titre"]):
            titre_anime(img, W / 2, y + 84 + k * 76, line, "titre", 60, OR if k in sc.get("or", []) else BLANC, t - 1.1 - k * 0.18)
        return img

class Rafale(Scene):
    """Montage rapide d'images fixes, une par temps, sur fond flou."""
    def prepare(self):
        self.ims = []
        for s in self.sc["images"]:
            im = still(self.vdir, s); self.ims.append((im, fond_flou(im)))
    def render(self, t, T):
        if not hasattr(self, "ims"): self.prepare()
        per = self.sc["dur"] / len(self.ims); k = min(int(t / per), len(self.ims) - 1); lt = (t - k * per) / per
        im, bg = self.ims[k]; img = bg.copy()
        img.paste(cover(im, PANEL, 1.12 - 0.08 * ease_out(lt)), (0, PANEL_Y))
        if TON != "epique" and k > 0 and lt < 0.3:   # fondu doux entre les images
            pim, pbg = self.ims[k - 1]; prev = pbg.copy(); prev.paste(cover(pim, PANEL, 1.04), (0, PANEL_Y))
            img = Image.blend(prev, img, ease(lt / 0.3))
        return img

class Citation(Scene):
    def render(self, t, T):
        sc = self.sc; img = fond_nuit(T); poussiere(img, T)
        y = 420; tt = 0.2
        for line in sc["lignes"]:
            f = fit("titre-r", 50, line, W - 90); ws = line.split(); x = W / 2 - f.getlength(line) / 2
            d = ImageDraw.Draw(img, "RGBA")
            for w in ws:
                p = ease_out((t - tt) / 0.5)
                if p > 0: d.text((x, y + 16 * (1 - p)), w, font=f, fill=BLANC + (int(255 * p),), anchor="ls")
                x += f.getlength(w + " "); tt += 0.16
            y += 74
        y += 70
        for k, b in enumerate(sc["fort"]):
            titre_anime(img, W / 2, y + k * 100, b, "titre-n", 84, OR, t - sc["impact"] - k * 0.15, sweep=True)
        lg = logo(120); paste_alpha(img, lg, ((W - lg.width) // 2, y + 190), ease_out((t - sc["impact"] - 1.0) / 0.6))
        return img

class Merci(Scene):
    def render(self, t, T):
        sc = self.sc; fr = self.clip(0, sc["src"], sc["dur"]).read()
        img, bas = plan(fr, sc["src"], t / sc["dur"], T)
        titre_anime(img, W / 2, bas + 150, sc["grand"], "titre-n", 130, OR, t - 0.2, sweep=True)
        info(img, W / 2, bas + 230, sc["fort"], t - 0.8, kind="info-b", size=34, col=BLANC, tr_ratio=0.2)
        for k, line in enumerate(sc["phrase"]):
            phrase(img, W / 2, bas + 290 + k * 44, line, t - 1.2 - k * 0.3)
        return img

class Portrait(Scene):
    """Met une personne en avant : plan large (tout le monde), puis resserrage progressif qui suit la personne
    (piste = [(t, x, y), ...] en 0..1 dans l'image source). Sans texte par défaut : la mise en avant se fait
    uniquement par le cadrage ; lumiere=True ajoute un léger assombrissement autour de la personne."""
    def render(self, t, T):
        sc = self.sc; src = sc["src"]; fr = self.clip(0, src, sc["dur"]).read()
        tr = sc["piste"]; ts = [p[0] for p in tr]
        px = float(np.interp(t, ts, [p[1] for p in tr])); py = float(np.interp(t, ts, [p[2] for p in tr]))
        z0, z1 = sc.get("zoom", (1.0, 1.7)); ta, tb = sc.get("resserrage", (1.0, sc["dur"] - 0.6))
        k = ease((t - ta) / (tb - ta)); z = z0 + (z1 - z0) * k
        cx = 0.5 + (px - 0.5) * k; cy = 0.5 + (py - 0.5) * k          # large au début, centré sur la personne à la fin
        size = sc.get("taille", (W, 640)); y0 = 200 if sc.get("titre") else (H - size[1]) // 2 + 20
        img = fond_flou(fr)
        pan = cover(fr, size, z, cx, cy)
        # lumière douce sur la personne (le reste du bandeau légèrement assombri)
        sw, sh = fr.size; s_ = max(size[0] / sw, size[1] / sh) * z; cw, ch = size[0] / s_, size[1] / s_
        x0 = min(max(cx * sw - cw / 2, 0), sw - cw); yy0 = min(max(cy * sh - ch / 2, 0), sh - ch)
        hx, hy = (px * sw - x0) * s_, (py * sh - yy0) * s_
        if k > 0 and sc.get("lumiere"):
            yg, xg = np.mgrid[0:size[1], 0:size[0]]
            r = np.sqrt(((xg - hx) / (size[0] * 0.33)) ** 2 + ((yg - hy) / (size[1] * 0.45)) ** 2)
            m = (np.clip(r - 0.6, 0, 1.2) / 1.2 * 150 * k).astype(np.uint8)
            pan = Image.composite(Image.new("RGB", size, NUIT), pan, Image.fromarray(m, "L"))
        img.paste(pan, (0, y0)); bas = y0 + size[1]
        if sc.get("amorce"): info(img, W / 2, bas + 92, sc["amorce"], t - sc.get("texte", 2.2), size=28)
        for j, line in enumerate(sc.get("titre", [])):
            titre_anime(img, W / 2, bas + 178 + j * 78, line, "titre", 62, OR if j in sc.get("or", []) else BLANC, t - sc.get("texte", 2.2) - 0.2 - j * 0.18)
        return img

class Fin(Scene):
    def render(self, t, T):
        sc = self.sc; img = fond_nuit(T); poussiere(img, T)
        lg = logo(270); p = ease_out(t / 0.8)
        s = 1.08 - 0.08 * p; l2 = lg.resize((int(lg.width * s), int(lg.height * s)), Image.LANCZOS)
        paste_alpha(img, l2, ((W - l2.width) // 2, 300 - (l2.height - lg.height) // 2), p)
        titre_anime(img, W / 2, 700, sc["titre"], "titre", 46, BLANC, t - 0.5, maxw=W - 80)
        info(img, W / 2, 770, sc["date"], t - 0.9, kind="info-b", size=32, col=OR, tr_ratio=0.25)
        info(img, W / 2, 860, sc["tags"], t - 1.3, kind="info-m", size=27, col=BRUME, tr_ratio=0.06)
        return img

KINDS = dict(ouverture=Ouverture, plan=Plan, portrait=Portrait, mots=Mots, triptyque=Triptyque, rafale=Rafale, citation=Citation, merci=Merci, fin=Fin)
SANS_LOGO_COIN = ("fin",)

# ---------------------------------------------------------------- montage
def main():
    vdir = os.path.abspath(sys.argv[1]); apercu = "--apercu" in sys.argv
    spec = importlib.util.spec_from_file_location("story_epique", os.path.join(vdir, "story_epique.py"))
    S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S); story = S.story
    global TON, XFADE
    TON = getattr(S, "TON", "sobre")
    # MUSIQUE : "dynamique" (active, lumineuse, un peu épique — par défaut), "sobre" (piano posé) ou "epique" (impacts)
    global BPM, BEAT
    musique = getattr(S, "MUSIQUE", "epique" if TON == "epique" else "dynamique")
    BPM = getattr(S, "TEMPO", {"dynamique": 112, "sobre": 90, "epique": 90}[musique]); BEAT = 60 / BPM
    if TON != "epique": XFADE = 0.5
    # durées calées sur la grille musicale (en temps)
    for sc in story:
        if sc["kind"] == "mots": sc["per"] = round(sc["per"] / BEAT) * BEAT; sc["dur"] = sc["per"] * len(sc["mots"])
        else: sc["dur"] = max(2, round(sc["dur"] / BEAT)) * BEAT
        if "impact" in sc: sc["impact"] = round(sc["impact"] / BEAT) * BEAT
    t0 = 0
    for sc in story: sc["start"] = t0; t0 += sc["dur"]
    total = t0 + 1.5      # queue : fondu au noir pendant l'accord final
    build = os.path.join(vdir, "build"); out_dir = os.path.join(vdir, "sortie"); os.makedirs(build, exist_ok=True); os.makedirs(out_dir, exist_ok=True)
    scenes = [KINDS[sc["kind"]](sc, vdir) for sc in story]

    def frame_at(i, T):
        sc = story[i]; t = T - sc["start"]; img = scenes[i].render(t, T)
        img = finition(img)
        if sc["kind"] not in SANS_LOGO_COIN: img.paste(LOGO_COIN, (30, 34), LOGO_COIN)
        if TON == "epique" and sc.get("impact_flash", True) and t < 0.3 and i > 0:   # éclair doré à la coupe
            img = Image.blend(img, Image.new("RGB", (W, H), OR_CLAIR), 0.45 * (1 - t / 0.3) ** 2)
        if sc["kind"] == "mots" and TON == "epique":
            lt = t % sc["per"]
            if lt < 0.25 and t > 0.1: img = Image.blend(img, Image.new("RGB", (W, H), OR_CLAIR), 0.35 * (1 - lt / 0.25) ** 2)
        return img

    if apercu:
        ims = []
        for i, sc in enumerate(story):
            tt = sc["start"] + sc["dur"] * 0.8; n = int((tt - sc["start"]) * FPS)
            for f in range(n): frame_at(i, sc["start"] + f / FPS)
            ims.append(frame_at(i, tt).resize((240, 427))); scenes[i].close()
        cols = 5; rows = math.ceil(len(ims) / cols); sheet = Image.new("RGB", (240 * cols, 427 * rows))
        for k, im in enumerate(ims): sheet.paste(im, ((k % cols) * 240, (k // cols) * 427))
        p = os.path.join(build, "preview_epique.jpg"); sheet.save(p, quality=85); print("Aperçu :", p); return

    noaudio = os.path.join(build, "epique_noaudio.mp4")
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", noaudio], stdin=subprocess.PIPE)
    nf = int(total * FPS); cur = 0; prev_last = None; last = None
    for fi in range(nf):
        T = fi / FPS
        if cur < len(story) - 1 and T >= story[cur + 1]["start"]:
            prev_last = last; scenes[cur].close(); cur += 1
        if T >= t0:   # fondu au noir final
            img = Image.blend(last, Image.new("RGB", (W, H), (0, 0, 0)), clamp((T - t0) / 1.2))
        else:
            img = frame_at(cur, T); last = img
            # pas de fondu enchaîné sur les coupes avec impact ; fondu doux sinon
            dt = T - story[cur]["start"]
            if prev_last is not None and dt < XFADE and (TON != "epique" or not story[cur].get("impact_flash", True)):
                img = Image.blend(prev_last, img, ease(dt / XFADE))
        proc.stdin.write(img.tobytes())
        if fi % 150 == 0: print(f"{T:5.1f}/{total:.1f} s", file=sys.stderr)
    proc.stdin.close(); proc.wait(); scenes[cur].close()

    # musique : impacts sur chaque coupe, montées avant les moments forts
    hits = [sc["start"] for sc in story[1:]]
    for sc in story:
        if sc["kind"] == "mots": hits += [sc["start"] + k * sc["per"] for k in range(1, len(sc["mots"]))]
        if sc["kind"] == "citation": hits.append(sc["start"] + sc["impact"])
    cit = next((sc for sc in story if sc["kind"] == "citation"), story[len(story) // 2])
    fin = story[-1]["start"]
    plan_m = dict(bpm=BPM, total=total, hits=sorted(hits), intro=story[1]["start"],
                  risers=[story[1]["start"], cit["start"] + cit.get("impact", 0), fin],
                  climax=[cit["start"], cit["start"] + cit["dur"]], fin=fin)
    plan_m["cuts"] = [sc["start"] for sc in story[1:]] + [sc["start"] + k * sc["per"] for sc in story if sc["kind"] == "mots" for k in range(1, len(sc["mots"]))]
    if TON != "epique": plan_m["fin"] = t0   # la musique accompagne aussi la carte de fin, accord final sur le fondu au noir
    pj = os.path.join(build, "epique_musique.json"); json.dump(plan_m, open(pj, "w"))
    mw = os.path.join(build, "epique_musique.wav")
    script = f"music_{musique}.py"
    subprocess.run([sys.executable, os.path.join(ENGINE, script), pj, mw], check=True)
    out = os.path.join(out_dir, f"{os.path.basename(vdir)}_epique.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", noaudio, "-i", mw, "-filter_complex", "[1:a]loudnorm=I=-14:TP=-1.2:LRA=9[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest",
                    "-movflags", "+faststart", out], check=True)
    print(f"Vidéo prête : {out} ({total:.1f} s)")

if __name__ == "__main__":
    main()
