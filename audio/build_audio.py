"""Sound design + music + voice mix for the ice cube short. Pure numpy, deterministic (seed 7).
usage: python3 build_audio.py VO.mp3 OUT_PREFIX     -> OUT_PREFIX.wav, .mp3, _blinks.json
Everything except the voice is synthesised here: no samples, no third-party audio.
"""
import sys, json, subprocess, numpy as np, soundfile as sf
SR = 44100; DUR = 45.0; N = int(SR * DUR)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)

def tt(d): return np.arange(int(d * SR)) / SR
def put(sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i < 0: return
    s = sig[:N - i] * gain
    L[i:i + len(s)] += s * np.cos((pan + 1) * np.pi / 4); R[i:i + len(s)] += s * np.sin((pan + 1) * np.pi / 4)
def db(x): return 10 ** (x / 20)
def lp(x, fc):                         # one-pole low-pass
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i, v in enumerate(x): s = (1 - a) * v + a * s; y[i] = s
    return y
def lpf(x, fc, n=2):
    for _ in range(n): x = lp(x, fc)
    return x
def hp(x, fc): return x - lpf(x, fc, 1)
def env(t, a, d): return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / d)

# ------------------------------------------------------------ voice (placed per stage)
vo, vsr = sf.read(sys.argv[1], dtype='float64')
if vo.ndim > 1: vo = vo.mean(1)
assert vsr == SR, 'resample first'
# (start, end) in the voice file, then where it lands in the 45 s timeline
BLOCKS = [((0.00, 0.83), 0.50), ((1.28, 1.93), 2.50),                      # stage 1s   (0 to 5 s)
          ((2.32, 3.10), 5.50), ((3.42, 4.92), 6.60),                       # stage 1m   (5 to 15 s)
          ((5.28, 6.16), 15.50), ((6.45, 7.63), 16.62),                     # stage 10m  (15 to 27 s)
          ((8.00, 9.06), 27.50),                                            # stage 1h   (27 to 38 s)
          ((9.40, 10.69), 38.50), ((10.94, 12.67), 40.04)]                  # reveal     (38 to 45 s)
CUTS = [5.0, 15.0, 27.0, 38.0]
V = np.zeros(N)
for (a, b), t0 in BLOCKS:
    seg = vo[int(a * SR):int(b * SR)].copy(); f = int(0.012 * SR)
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    i = int(t0 * SR); V[i:i + len(seg)] += seg
V = hp(V, 70)                                           # remove rumble
V *= 0.9 / np.abs(V).max()
vo_env = lp(np.abs(V), 6.0) * 2.2; vo_env = np.clip(vo_env / max(vo_env.max(), 1e-6), 0, 1)
vo_active = np.clip(lp(np.clip(np.abs(V) * 20, 0, 1), 5.0) * 1.6, 0, 1)

# ------------------------------------------------------------ room tone (cold studio / freezer)
def room():
    t = np.arange(N) / SR
    n1 = lpf(rng.standard_normal(N), 160, 3); n1 /= np.abs(n1).max()
    n2 = lpf(rng.standard_normal(N), 160, 3); n2 /= np.abs(n2).max()
    air = hp(lpf(rng.standard_normal(N), 4000, 1), 1500) * 0.05
    comp = np.sin(2 * np.pi * (50 + 0.6 * np.sin(2 * np.pi * 0.07 * t)) * t) * 0.5 + 0.25 * np.sin(2 * np.pi * 100 * t + 1.1)
    wob = 0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t)
    fade = np.interp(t, [0, 0.5, 30, 38, 40, 45], [0, 1, 1, 0.55, 0.12, 0.06])
    for (w0, w1) in [(0.6, 1.8), (5.2, 14.0), (15.2, 26.0), (27.2, 37.0)]:
        pass
    gap = np.ones(N)
    for a_, b_ in [(1.9, 5.0), (14.2, 15.0), (26.2, 27.0)]: gap[(t >= a_) & (t <= b_)] = 0.25      # the room drops away between stages
    fade = fade * lp(gap, 4.0)   # leaves almost nothing for the final beat
    return (n1 * 0.55 + comp * 0.35 * wob + air) * fade, (n2 * 0.55 + comp * 0.35 * wob + air[::-1]) * fade
rl, rr = room(); L += rl * db(-31); R += rr * db(-31)

# ------------------------------------------------------------ torch: ignition click, gas hiss, flame roar while on, shut-off
WIN = [(0.6, 1.8), (5.2, 14.0), (15.2, 26.0), (27.2, 37.0)]       # same windows as the render
def roar(d):
    t = tt(d); n = rng.standard_normal(len(t)); x = lpf(n, 900, 2) * 1.6 + hp(lpf(n, 5000, 1), 1800) * 0.25   # low whoosh + hiss on top
    flut = 0.75 + 0.18 * np.sin(2 * np.pi * 7.3 * t) + 0.1 * np.sin(2 * np.pi * 13.1 * t + 1) + 0.06 * lpf(rng.standard_normal(len(t)), 25, 1) * 8
    return x * flut * env(t, 0.25, 1e9) * np.minimum((d - t) / 0.35, 1)
def hiss(d):
    t = tt(d); return hp(rng.standard_normal(len(t)), 2500) * np.minimum(t / 0.12, 1) * np.minimum((d - t) / 0.08, 1)
def ignite():
    t = tt(0.5); click = hp(rng.standard_normal(len(t)), 2000) * np.exp(-t / 0.002) * 1.2 + np.sin(2 * np.pi * 3300 * t) * np.exp(-t / 0.004) * 0.6
    whump = lpf(rng.standard_normal(len(t)), 220, 2) * np.exp(-t / 0.12) * 5.0 * env(t, 0.01, 1e9)
    return click, whump
for (w0, w1) in WIN:
    put(hiss(w1 - w0 + 0.18), w0 - 0.18, db(-30), pan=0.4)                        # gas valve opens just before the spark
    c, wh = ignite(); put(c, w0, db(-20), pan=0.4); put(wh, w0 + 0.01, db(-18), pan=0.3)
    r = roar(w1 - w0 + 0.3); put(r, w0 + 0.02, db(-24 - (3 if w0 < 3 else 0)), pan=0.35)   # roar sits under everything
    put(hiss(0.35) * np.exp(-tt(0.35) / 0.12), w1, db(-31), pan=0.4)               # valve shut, hiss tails off

# ------------------------------------------------------------ ice: ticks and cracks
def tick(f=3200, d=0.03, q=1.0):
    t = tt(0.22); n = hp(rng.standard_normal(len(t)), 1800) * np.exp(-t / 0.002)
    ping = np.sin(2 * np.pi * f * t * (1 + 0.02 * np.exp(-t / 0.01))) * np.exp(-t / d) * 0.6
    return (n * 0.6 + ping) * q
def crack(big=1.0):
    t = tt(0.9); n = rng.standard_normal(len(t))
    burst = hp(n, 900) * np.exp(-t / 0.012)
    zig = np.zeros(len(t))
    for k in range(int(4 + 5 * big)):                     # chain of micro-fractures
        o = int(rng.uniform(0.0, 0.18) * SR); m = hp(rng.standard_normal(2000), 2500) * np.exp(-np.arange(2000) / (SR * 0.0015))
        zig[o:o + 2000] += m[:len(zig) - o] * rng.uniform(0.4, 1.0)
    body = np.sin(2 * np.pi * (260 * np.exp(-t / 0.08) + 90) * t) * np.exp(-t / 0.09) * 0.5 * big
    ring = np.sin(2 * np.pi * 4100 * t) * np.exp(-t / 0.18) * 0.18 + np.sin(2 * np.pi * 6400 * t) * np.exp(-t / 0.10) * 0.1
    return burst * 0.9 + zig * 0.8 + body + ring
def sched(t0, t1, r0, r1):
    out = []; t = t0
    while t < t1:
        r = r0 + (r1 - r0) * (t - t0) / (t1 - t0); t += rng.exponential(1.0 / r) * 0.6 + 0.4 / r
        if t < t1: out.append(t)
    return out
ice = []
ice += [(t, 'tick') for t in sched(5.8, 14.0, 0.5, 1.0)]              # only while the torch is on: stage 2, sweating
ice += [(t, 'tick') for t in sched(15.4, 26.0, 1.0, 2.2)]              # stage 3: more often
ice += [(t, 'crack') for t in (18.3, 22.1, 25.6)]
ice += [(t, 'tick') for t in sched(27.4, 37.0, 1.8, 0.5)]              # stage 4: thinning as the ice goes
ice += [(28.4, 'crack'), (31.0, 'crack'), (34.2, 'crack')]
for t, k in ice:
    if k == 'tick': put(tick(f=rng.uniform(2400, 4200), q=rng.uniform(0.4, 1.0)), t, db(-24), pan=rng.uniform(-0.4, 0.4))
    else: put(crack(rng.uniform(0.7, 1.2)), t, db(-20), pan=rng.uniform(-0.3, 0.3))

# ------------------------------------------------------------ drips
def drip(f0=900, size=1.0):
    t = tt(0.5); f = f0 * (1 + 1.6 * (1 - np.exp(-t / 0.035)))        # rising 'bloop' of a drop hitting water
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07) * env(t, 0.002, 1e9)
    sp = hp(rng.standard_normal(len(t)), 3000) * np.exp(-t / 0.003) * 0.3
    return (s + sp) * size
drips = [t for t in sched(8.0, 15, 0.5, 1.0)] + sched(15, 27, 1.3, 4.2) + sched(27, 37.5, 3.0, 1.1)
for t in drips: put(drip(rng.uniform(650, 1500), rng.uniform(0.5, 1.0)), t, db(-23), pan=rng.uniform(-0.5, 0.5))

# ------------------------------------------------------------ stage thumps (HUD change you can feel)
def thump(big=1.0):
    t = tt(0.9); f = 38 + 60 * np.exp(-t / 0.05)
    s = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR) * np.exp(-t / 0.12)) * np.exp(-t / 0.28) * env(t, 0.003, 1e9)
    clk = hp(rng.standard_normal(len(t)), 800) * np.exp(-t / 0.004) * 0.3
    return (s + clk) * big
for t, g in ((5.0, 1.0), (15.0, 1.0), (27.0, 1.15)):
    if g: put(thump(g), t, db(-9)); put(np.sin(2 * np.pi * 1320 * tt(0.2)) * np.exp(-tt(0.2) / 0.04) * 0.3, t + 0.005, db(-26))

# ------------------------------------------------------------ LED: hum + blink ticks (blink schedule is shared with the render)
BLINK_START, BLINK_PERIOD, BLINK_ON = 25.0, 1.0, 0.12
blinks = [round(BLINK_START + k * BLINK_PERIOD, 3) for k in range(int((DUR - BLINK_START) / BLINK_PERIOD))]
t = np.arange(N) / SR
lev = np.interp(t, [0, 24, 27, 33, 38.5, 45], [0.0, 0.0, 0.08, 0.3, 1.0, 1.0])   # swells as the camera closes in
hum = (np.sin(2 * np.pi * 100 * t) * 0.25 + np.sin(2 * np.pi * 200 * t + 0.4) * 0.35 + np.sin(2 * np.pi * 300 * t + 1.3) * 0.3 + np.sin(2 * np.pi * 500 * t + 0.7) * 0.18
       + np.sin(2 * np.pi * 2650 * t) * 0.07 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.3 * t)))   # faint electrical whine on top
hum *= (0.85 + 0.15 * np.sin(2 * np.pi * 3.1 * t)) * lev
L += hum * db(-26); R += hum * db(-26)
for b in blinks:                                       # soft electronic 'tik' under each blink
    tk = np.sin(2 * np.pi * 2100 * tt(0.08)) * np.exp(-tt(0.08) / 0.012) * 0.5
    put(tk, b, db(-31) * float(np.interp(b, [25, 33, 38.5], [0.3, 0.6, 1.0])))

# ------------------------------------------------------------ music: light, curious, playful (120 BPM, bar = 2 s, cuts land on bars)
BEAT = 0.5
def mnote(f, d=0.5, v=1.0):                            # marimba-ish pluck
    t = tt(d + 0.2); s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.22) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / 0.04) + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / 0.01)
    return s * v * env(t, 0.002, 1e9)
def bass(f, d=0.45):
    t = tt(d + 0.15); return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t / 0.16) * env(t, 0.004, 1e9)
def block(v=1.0):
    t = tt(0.1); return np.sin(2 * np.pi * 1750 * t) * np.exp(-t / 0.014) * v
def bell(f):
    t = tt(2.5); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.5)) * np.exp(-t / 0.9) * env(t, 0.003, 1e9)
midi = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = [(48, (60, 64, 67)), (45, (57, 60, 64)), (41, (60, 65, 69)), (43, (59, 62, 67))]    # C, Am, F, G
MEL = [(76, 0), (79, 1), (81, 1.5), (79, 2.5), (76, 3), (74, 3.5), (72, 4.5), (74, 5)]   # call, in beats from bar start (2 bars)
M = [np.zeros(N), np.zeros(N)]
def mput(sig, t0, g, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    s = sig[:N - i] * g
    M[0][i:i + len(s)] += s * np.cos((pan + 1) * np.pi / 4); M[1][i:i + len(s)] += s * np.sin((pan + 1) * np.pi / 4)
def music_gain(t0):                                    # arrangement over time
    return float(np.interp(t0, [0, 4.9, 5.0, 14.9, 15.0, 26.0, 31.0, 32.0], [0.55, 0.55, 0.8, 0.8, 1.0, 0.9, 0.12, 0.0]))
nb = int(DUR / 2)
for bar in range(nb):
    t0 = 1.0 + bar * 2.0; root, tri = CH[bar % 4]; g = music_gain(t0)
    if t0 >= 32: break
    for k in range(4): mput(block(0.5 if k % 2 else 0.8), t0 + k * BEAT, 0.35 * g, pan=-0.3 if k % 2 else 0.3)   # clock ticks, 'experiment' feel
    if t0 >= 5:
        mput(bass(midi(root)), t0, 0.5 * g); mput(bass(midi(root)), t0 + 1.0, 0.32 * g)
        for k in range(8):                                  # arpeggio, 8ths
            n_ = tri[[0, 1, 2, 1, 0, 1, 2, 1][k]] + (12 if k == 7 else 0)
            mput(mnote(midi(n_), 0.4, 0.55), t0 + k * 0.25, g, pan=((k % 3) - 1) * 0.35)
    if t0 >= 15 and bar % 2 == 0:
        for (m, b) in MEL: mput(mnote(midi(m), 0.6, 0.7), t0 + b * BEAT + 0.0, 0.9 * g, pan=0.15)
    if 5 <= t0 < 15 and bar % 2 == 1:                       # gentle answer notes in stage 2
        mput(mnote(midi(tri[2] + 12), 0.5, 0.6), t0 + 1.5, 0.7 * g, pan=-0.2)
mput(bell(midi(88)), 32.0, 0.18)                           # one tiny bell as the music leaves
ML, MR = M
mrms = np.sqrt(np.mean(ML[:int(26 * SR)] ** 2) + 1e-12)
duck = 1.0 - 0.55 * vo_active                              # music steps down under the voice
ML *= duck * db(-27) / mrms; MR *= duck * db(-27) / mrms
L += ML; R += MR

# ------------------------------------------------------------ voice on top, then master
vo_pan = 0.0
L += V * db(-3.0); R += V * db(-3.0)
mix = np.stack([L, R], 1)
mix = np.tanh(mix * 0.9) / np.tanh(0.9)                    # gentle limiter
peak = np.abs(mix).max(); mix *= db(-1.0) / peak
fade = int(0.02 * SR); mix[:fade] *= np.linspace(0, 1, fade)[:, None]; mix[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
out = sys.argv[2]
sf.write(out + '.wav', mix, SR, subtype='PCM_16')
subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-i', out + '.wav', '-c:a', 'libmp3lame', '-b:a', '256k', out + '.mp3'])
json.dump({'blink_times': blinks, 'blink_on': BLINK_ON, 'voice_blocks_in_timeline': [[t0, t0 + b - a] for (a, b), t0 in BLOCKS],
           'thumps': [5.0, 15.0, 27.0], 'stage_cuts': CUTS}, open(out + '_blinks.json', 'w'), indent=1)
print('peak dBFS', round(20 * np.log10(np.abs(mix).max()), 2), 'dur', round(len(mix) / SR, 2))
