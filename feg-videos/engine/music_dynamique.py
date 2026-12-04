"""Musique « dynamique » générée (libre de droits) : active, lumineuse, légèrement épique.
Sol majeur, 112 BPM : basse pulsée en croches, cordes staccato syncopées, arpèges lumineux,
batterie (grosse caisse à chaque temps, claps sur 2 et 4, charleston), toms modérés au moment fort.
Transitions = souffle discret (pas d'impact).

Usage : python3 engine/music_dynamique.py plan.json sortie.wav
plan.json : {"bpm": 112, "total": s, "cuts": [t...], "intro": t, "climax": [t0, t1], "fin": t}
"""
import json, sys, wave
import numpy as np
from scipy import signal

SR = 44100
P = json.load(open(sys.argv[1])); out = sys.argv[2]
beat = 60 / P["bpm"]; bar = 4 * beat; total = P["total"]; intro, fin = P["intro"], P["fin"]
c0, c1 = P.get("climax", [fin, fin])
N = int((total + 0.3) * SR); rng = np.random.default_rng(9)
L = {k: np.zeros(N) for k in ("bass", "stac", "pad", "arp", "kick", "perc", "tom", "air")}

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def saw(f, n, ph=0.0): x = (np.arange(n) / SR * f + ph) % 1.0; return 2 * x - 1
def lp(x, fc): return signal.sosfilt(signal.butter(2, min(fc, 18000), "low", fs=SR, output="sos"), x)
def hp(x, fc): return signal.sosfilt(signal.butter(2, fc, "high", fs=SR, output="sos"), x)
def bp(x, lo, hi): return signal.sosfilt(signal.butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
def add(k, t, x, g=1.0):
    s = int(t * SR)
    if s >= N: return
    if s < 0: x = x[-s:]; s = 0
    n = min(len(x), N - s); L[k][s:s + n] += g * x[:n]
def energie(t):
    if t < intro: return 0.55
    if t < c0: return 0.85
    if t < c1: return 1.0
    return 0.85

# sol majeur, progression porteuse : IV - I - V - vi  (C, G, D, Em)
PROG = [[48, 60, 64, 67, 72], [43, 59, 62, 67, 71], [50, 62, 66, 69, 74], [52, 59, 64, 67, 71]]
nb = int(np.ceil(total / bar))
for b in range(nb):
    t = b * bar
    if t >= fin: break
    ch = PROG[b % 4]; e = energie(t)
    # nappe de cordes (toujours)
    n = int((bar + 0.5) * SR); tt = np.arange(n) / SR
    x = sum(saw(hz(m), n, rng.random()) for m in ch[1:4] for _ in (0, 1))
    add("pad", t, lp(x, 1500) * np.minimum(1, tt / 0.25) * np.minimum(1, (n / SR - tt) / 0.5), 0.8 + 0.4 * e)
    # arpèges lumineux en doubles croches (pluck)
    seq = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12]
    for i in range(16):
        n = int(0.25 * SR); tt = np.arange(n) / SR; f = hz(seq[i % 4] + (12 if i % 8 == 7 else 0))
        x = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 14)
        add("arp", t + i * beat / 4, x, (1.0 if i % 4 == 0 else 0.7) * (2.0 if t < intro else 1.0))
    intro_b = t < intro - 0.01
    # basse pulsée en croches (octave sur les contretemps)
    for i in range(8):
        n = int(beat / 2 * SR * 0.9); tt = np.arange(n) / SR; m = ch[0] - 12 + (12 if i % 2 else 0)
        x = lp(saw(hz(m), n) + 0.6 * np.sin(2 * np.pi * hz(m) * tt), 700) * np.exp(-tt * 5) * np.minimum(1, tt / 0.004)
        add("bass", t + i * beat / 2, x, (1.0 if i % 2 == 0 else 0.7) * (0.8 if intro_b else 1.0))
    if intro_b:   # intro : basse + arpèges + pulsation feutrée, la batterie entre à la première coupe
        for k in (0, 2):
            n = int(0.3 * SR); tt = np.arange(n) / SR
            add("kick", t + k * beat, np.sin(2 * np.pi * np.cumsum(50 + 60 * np.exp(-tt * 35)) / SR) * np.exp(-tt * 12), 0.6)
        continue
    # cordes staccato syncopées : x . x . x x . x
    for i in (0, 2, 4, 5, 7):
        n = int(0.16 * SR); tt = np.arange(n) / SR
        x = sum(saw(hz(m), n) for m in ch[1:4]) * np.exp(-tt * 22) * np.minimum(1, tt / 0.003)
        add("stac", t + i * beat / 2, lp(x, 3200), 1.0 if i in (0, 4) else 0.75)
    # batterie
    for k in range(4):
        n = int(0.32 * SR); tt = np.arange(n) / SR
        kick = np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-tt * 35)) / SR) * np.exp(-tt * 10)
        add("kick", t + k * beat, np.tanh(2 * kick))
        if k in (1, 3):   # clap
            n2 = int(0.2 * SR); t2 = np.arange(n2) / SR
            cl = bp(rng.standard_normal(n2), 900, 5000) * (np.exp(-t2 * 30) + 0.5 * np.exp(-np.maximum(t2 - 0.012, 0) * 30) * (t2 > 0.012))
            add("perc", t + k * beat, cl, 0.8)
    for i in range(8):     # charleston
        n = int(0.05 * SR); tt = np.arange(n) / SR
        add("perc", t + i * beat / 2, hp(rng.standard_normal(n), 7000) * np.exp(-tt * 60), 0.35 if i % 2 else 0.2)
    # toms modérés : fin de chaque 4e mesure, et en continu sur le moment fort
    if b % 4 == 3 or c0 <= t < c1:
        for i in range(4 if b % 4 == 3 and not (c0 <= t < c1) else 8):
            st = t + (bar - 2 * beat if not (c0 <= t < c1) else 0) + i * beat / 4 * (1 if not (c0 <= t < c1) else 2)
            n = int(0.4 * SR); tt = np.arange(n) / SR; f0 = 170 - 15 * (i % 4)
            x = np.sin(2 * np.pi * np.cumsum(85 + (f0 - 85) * np.exp(-tt * 20)) / SR) * np.exp(-tt * 8)
            add("tom", st, x, 0.6 + 0.05 * i)

# légère montée avant l'entrée de la batterie et avant le moment fort
for tr in (intro, c0):
    d = 1.5; n = int(d * SR); tt = np.arange(n) / SR
    add("air", tr - d, hp(rng.standard_normal(n), 2000) * (tt / d) ** 2.5, 0.9)
# transitions : souffle discret
for c in P["cuts"]:
    d = 0.6; n = int(d * SR); tt = np.arange(n) / SR
    add("air", c - d * 0.6, bp(rng.standard_normal(n), 1200, 5000) * np.sin(np.pi * tt / d) ** 3, 0.6)
# accord final lumineux
n = int((total - fin + 0.3) * SR); tt = np.arange(n) / SR
x = sum(saw(hz(m), n, rng.random()) for m in (43, 55, 59, 62, 67, 71, 74))
add("pad", fin, lp(x, 2500) * np.exp(-tt * 0.8), 2.2)
for m in (67, 71, 74, 79):
    f = hz(m); add("arp", fin, (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 1.5), 1.2)
n = int(0.32 * SR); tt = np.arange(n) / SR
add("kick", fin, np.tanh(2 * np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-tt * 35)) / SR) * np.exp(-tt * 6)))

# effet de pompe (sidechain) sur nappe, basse et staccato à chaque grosse caisse
duck = np.ones(N)
for k in range(int(total / beat) + 1):
    tk = k * beat
    if tk < intro or tk >= fin: continue
    s = int(tk * SR); n = min(int(beat * SR), N - s); tt = np.arange(n) / SR
    duck[s:s + n] = 1 - 0.45 * np.exp(-tt * 9)
g = dict(bass=0.20, stac=0.045, pad=0.018, arp=0.05, kick=0.42, perc=0.22, tom=0.16, air=0.03)
dry = sum(L[k] * v * (duck if k in ("bass", "stac", "pad") else 1) for k, v in g.items())
def ir(seed):
    r = np.random.default_rng(seed); n = int(1.6 * SR); tt = np.arange(n) / SR
    return lp(r.standard_normal(n), 6000) * np.exp(-tt * 3.5) * 0.05
wet_src = dry - L["kick"] * g["kick"] - L["bass"] * g["bass"] * duck
st = np.stack([dry + 0.4 * signal.fftconvolve(wet_src, ir(s))[:N] for s in (1, 2)], 1)
fi = int(0.5 * SR); st[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(1.5 * SR); e = int(total * SR); st[e - fo:e] *= np.linspace(1, 0, fo)[:, None] ** 2
st = np.tanh(st / np.max(np.abs(st)) * 1.2) * 0.89
w = wave.open(out, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st[:e] * 32767).astype(np.int16).tobytes()); w.close()
print("ok", out)
