"""Musique « épique » générée (libre de droits) : percussions graves, cordes en ostinato, nappes, montées et impacts.

Usage : python3 engine/music_epique.py plan.json sortie.wav
plan.json : {"bpm": 90, "total": s, "hits": [t...], "risers": [t...], "intro": t, "climax": [t0, t1], "fin": t}
Toutes les durées de scènes sont calées sur la grille des temps : les impacts tombent sur les coupes.
"""
import json, sys, wave
import numpy as np
from scipy import signal

SR = 44100
P = json.load(open(sys.argv[1])); out = sys.argv[2]
bpm = P["bpm"]; beat = 60 / bpm; bar = 4 * beat
total = P["total"]; N = int((total + 0.2) * SR)
intro, (c0, c1), fin = P["intro"], P["climax"], P["fin"]
rng = np.random.default_rng(4)
L = {k: np.zeros(N) for k in ("drone", "pad", "osti", "drum", "fx", "brass")}

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def saw(f, n, ph=0.0):
    x = (np.arange(n) / SR * f + ph) % 1.0; return 2 * x - 1
def lp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, min(fc, SR / 2.2), "low", fs=SR, output="sos"), x)
def hp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, "high", fs=SR, output="sos"), x)
def add(layer, t, x, g=1.0):
    s = int(t * SR)
    if s >= N or s + len(x) <= 0: return
    if s < 0: x = x[-s:]; s = 0
    n = min(len(x), N - s); L[layer][s:s + n] += g * x[:n]
def env(n, a, r):
    e = np.ones(n); na = min(int(a * SR), n); nr = min(int(r * SR), n - na)
    e[:na] = np.linspace(0, 1, na) ** 1.5
    if nr > 0: e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e
def level(t):   # intensité globale 0..1 : intro calme, montée, sommet au climax, apaisement final
    if t < intro: return 0.35
    if t < c0: return 0.55 + 0.3 * (t - intro) / max(1, c0 - intro)
    if t < c1: return 1.0
    if t < fin: return 0.8
    return 0.0

# ré mineur : i - VI - III - VII  (Dm, Bb, F, C)
PROG = [[50, 57, 62, 65, 69], [46, 53, 58, 62, 65], [41, 48, 53, 57, 60], [48, 55, 60, 64, 67]]

# 1. bourdon grave (ré + la) sur toute la durée
n = N; e = env(n, 2.5, 1.0)
L["drone"] += lp(sum(saw(hz(m) * d, n) for m in (38, 45) for d in (1.0, 1.004)), 320) * e

# 2. nappes de cordes (3 voix désaccordées par note), par mesure
for b in range(int(np.ceil(total / bar))):
    t = b * bar
    if t >= fin + bar: break
    ch = PROG[b % 4]; n = int((bar + 0.6) * SR)
    x = sum(saw(hz(m) * d, n, rng.random()) for m in ch[1:] for d in (0.997, 1.0, 1.003))
    vib = 1 + 0.0 * np.arange(n)
    add("pad", t, lp(x * vib, 1400 if t < c0 else 2200) * env(n, 0.35, 0.7), 0.5 + 0.5 * level(t + 0.01))

# 3. ostinato de cordes en doubles croches (après l'intro)
pat = [0, 0, 2, 0, 3, 0, 2, 0, 0, 0, 2, 0, 3, 2, 1, 2]
step = beat / 4
for i in range(int(total / step)):
    t = i * step
    if t < intro or t >= fin: continue
    ch = PROG[int(t / bar) % 4]; m = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24][pat[i % 16]]
    n = int(0.22 * SR); tt = np.arange(n) / SR
    x = (saw(hz(m), n) + saw(hz(m) * 1.005, n)) * np.exp(-tt * 16) * np.minimum(1, tt / 0.004)
    acc = 1.25 if i % 4 == 0 else 0.85
    add("osti", t, lp(x, 2600 if t >= c0 else 1700), acc * level(t))

# 4. percussions : grosse caisse « taiko » + toms
def boom(f0=88, f1=40, dec=4.0, nlen=1.4):
    n = int(nlen * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 18)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * dec)
    skin = lp(rng.standard_normal(n), 900) * np.exp(-tt * 40) * 0.6
    return np.tanh(1.6 * (body + skin))
def tom(f0=180, f1=95):
    n = int(0.5 * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 25)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) + lp(rng.standard_normal(n), 1500) * np.exp(-tt * 50) * 0.4
B = boom(); BS = boom(70, 38, 5.0)
for b in range(int(np.ceil(total / bar))):
    t = b * bar
    if t < intro or t >= fin: continue
    for k, g in ((0, 1.0), (1.5, 0.45), (2, 0.8), (3.5, 0.4)):
        add("drum", t + k * beat, B if g > 0.6 else BS, g * level(t))
    if c0 <= t < c1 or (t + bar >= c0 - 0.01 and t < c0):   # roulement de toms vers et pendant le climax
        for k in range(8):
            add("drum", t + k * beat / 2, tom(190 - 12 * (k % 4), 95), 0.35 + 0.05 * k)

# 5. impacts sur les coupes + montées (bruit filtré + glissando)
def hit():
    n = int(3.0 * SR); tt = np.arange(n) / SR
    low = boom(95, 36, 2.2, 3.0)
    shimmer = hp(rng.standard_normal(n), 3000) * np.exp(-tt * 3.2) * 0.35
    chord = sum(saw(hz(m), n) for m in (62, 69, 74, 77)) * np.exp(-tt * 1.6) * 0.18
    return low + shimmer + lp(chord, 3000)
H = hit()
for t in P["hits"]:
    add("fx", t, H, 0.9 if t < fin else 1.1)
for t in P["risers"]:
    d = 1.6; n = int(d * SR); tt = np.arange(n) / SR
    noise = hp(rng.standard_normal(n), 1200) * (tt / d) ** 2.2 * 0.5
    sweep = np.sin(2 * np.pi * np.cumsum(200 + 900 * (tt / d) ** 2) / SR) * (tt / d) ** 3 * 0.15
    add("fx", t - d, noise + sweep)

# 6. cuivres (saw grave qui s'ouvre) sur le climax
n = int((c1 - c0 + 1.0) * SR)
if n > 0:
    x = sum(saw(hz(m) * d, n) for m in (38, 50, 57) for d in (1.0, 1.006))
    seg = 2048; y = np.zeros(n)
    for i in range(0, n, seg):
        fc = 300 + 2400 * min(1, i / n * 1.5); zz = lp(x[max(0, i - 4096):i + seg], fc)
        y[i:i + seg] = zz[-len(y[i:i + seg]):]
    add("brass", c0, y * env(n, 0.6, 1.2), 0.9)

# 7. accord final tenu après le dernier impact
n = int((total - fin + 0.2) * SR)
if n > 0:
    x = sum(saw(hz(m) * d, n) for m in (38, 50, 57, 62, 65) for d in (0.998, 1.002))
    add("pad", fin, lp(x, 1600) * np.exp(-np.arange(n) / SR * 0.9) * env(n, 0.01, 0.8), 1.2)

g = dict(drone=0.10, pad=0.035, osti=0.05, drum=0.55, fx=0.45, brass=0.05)
dry = sum(lp(L[k], 9000) * v for k, v in g.items())

# réverbération (salle) : réponse impulsionnelle à décroissance exponentielle, stéréo
def ir(seed):
    r = np.random.default_rng(seed); n = int(2.4 * SR); tt = np.arange(n) / SR
    return lp(r.standard_normal(n), 6000) * np.exp(-tt * 2.6) * 0.06
wetsrc = dry - 0.7 * L["drum"] * g["drum"]   # moins de réverbe sur les percussions
st = np.stack([dry + 0.5 * signal.fftconvolve(wetsrc, ir(s))[:N] for s in (1, 2)], 1)
st[:, 0] += 0.02 * np.roll(dry, 300); st[:, 1] += 0.02 * np.roll(dry, 520)
fo = int(1.2 * SR); st[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 2
st = np.tanh(st / np.max(np.abs(st)) * 1.3) * 0.89
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st[:int(total * SR)] * 32767).astype(np.int16).tobytes()); w.close()
print("ok", out)
