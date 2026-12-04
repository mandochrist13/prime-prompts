"""Musique « sobre » générée (libre de droits) pour réunions et rencontres institutionnelles :
piano en arpèges, nappe douce, basse ronde, pulsation légère ; transitions = souffle discret.

Usage : python3 engine/music_sobre.py plan.json sortie.wav
plan.json : {"bpm": 90, "total": s, "cuts": [t...], "intro": t, "fin": t}
"""
import json, sys, wave
import numpy as np
from scipy import signal

SR = 44100
P = json.load(open(sys.argv[1])); out = sys.argv[2]
beat = 60 / P["bpm"]; bar = 4 * beat; total = P["total"]; intro, fin = P["intro"], P["fin"]
N = int((total + 0.2) * SR); rng = np.random.default_rng(5)
L = {k: np.zeros(N) for k in ("piano", "pad", "bass", "pulse", "air")}

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, fc): return signal.sosfilt(signal.butter(2, fc, "low", fs=SR, output="sos"), x)
def bp(x, lo, hi): return signal.sosfilt(signal.butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
def add(k, t, x, g=1.0):
    s = int(t * SR)
    if s >= N: return
    if s < 0: x = x[-s:]; s = 0
    n = min(len(x), N - s); L[k][s:s + n] += g * x[:n]

# ré majeur : I - V - vi - IV  (D, A, Bm, G)
PROG = [[50, 62, 66, 69, 74], [45, 61, 64, 69, 73], [47, 62, 66, 71, 74], [43, 62, 67, 71, 74]]

def piano(m, dur=1.6):
    n = int(dur * SR); tt = np.arange(n) / SR; f = hz(m)
    x = sum(a * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * tt) * np.exp(-tt * (1.4 + 1.3 * k))
            for k, a in ((1, 1.0), (2, 0.45), (3, 0.18), (4, 0.08)))
    return x * np.minimum(1, tt / 0.003)

nbars = int(np.ceil(total / bar))
arp = [1, 2, 3, 4, 3, 2, 3, 4]
for b in range(nbars):
    t = b * bar
    if t >= fin: break
    ch = PROG[b % 4]
    # nappe (douce, toujours là)
    n = int((bar + 0.8) * SR); tt = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * hz(m - 12) * d * tt) for m in ch[1:4] for d in (0.998, 1.002))
    e = np.minimum(1, tt / 0.8) * np.minimum(1, (n / SR - tt) / 0.8)
    add("pad", t, lp(pad, 900) * e)
    # piano en croches (dès le début, plus présent après l'intro)
    for i, k in enumerate(arp):
        v = (0.75 if i % 2 else 1.0) * (0.7 if t < intro else 1.0) * rng.uniform(0.85, 1.0)
        add("piano", t + i * beat / 2, piano(ch[k]), v)
    if t >= intro:
        # basse ronde sur 1 et 3
        for k in (0, 2):
            n = int(beat * 1.9 * SR); tt = np.arange(n) / SR
            add("bass", t + k * beat, np.sin(2 * np.pi * hz(ch[0] - 12) * tt) * np.exp(-tt * 1.8) * np.minimum(1, tt / 0.01))
        # pulsation légère : grosse caisse feutrée sur 1 et 3, shaker en croches
        for k in range(8):
            if k % 4 == 0:
                n = int(0.3 * SR); tt = np.arange(n) / SR
                add("pulse", t + k * beat / 2, np.sin(2 * np.pi * np.cumsum(55 + 50 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 12), 1.0)
            n = int(0.06 * SR); tt = np.arange(n) / SR
            add("pulse", t + k * beat / 2, bp(rng.standard_normal(n), 5000, 11000) * np.exp(-tt * 70), 0.10 if k % 2 else 0.06)

# transitions : léger souffle d'air centré sur la coupe (pas d'impact)
for c in P["cuts"]:
    d = 0.7; n = int(d * SR); tt = np.arange(n) / SR
    e = np.sin(np.pi * tt / d) ** 3
    add("air", c - d * 0.6, bp(rng.standard_normal(n), 900, 4500) * e)

# fin : accord de ré tenu au piano
for m in (50, 62, 66, 69, 74):
    add("piano", fin, piano(m, total - fin + 0.2), 0.9)

g = dict(piano=0.11, pad=0.03, bass=0.16, pulse=0.18, air=0.035)
dry = sum(L[k] * v for k, v in g.items())
def ir(seed):
    r = np.random.default_rng(seed); n = int(1.8 * SR); tt = np.arange(n) / SR
    return lp(r.standard_normal(n), 5000) * np.exp(-tt * 3.2) * 0.05
st = np.stack([dry + 0.45 * signal.fftconvolve(dry - L["pulse"] * g["pulse"], ir(s))[:N] for s in (1, 2)], 1)
fi = int(0.8 * SR); st[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(1.5 * SR); st[int(total * SR) - fo:int(total * SR)] *= np.linspace(1, 0, fo)[:, None] ** 2
st = np.tanh(st / np.max(np.abs(st)) * 1.1) * 0.89
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st[:int(total * SR)] * 32767).astype(np.int16).tobytes()); w.close()
print("ok", out)
