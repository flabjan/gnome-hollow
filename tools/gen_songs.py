"""Componeert en rendert de gnome-liedjes (volledig origineel). Eigen liedjes toevoegen: zie README."""
import numpy as np, scipy.signal as sg, subprocess, os, wave, json, sys

SR = 32000
OUT = "/home/claude/gnome-hollow/src/main/resources/assets/gnomehollow/sounds/entity/gnome"
TMP = "/home/claude/gen/wav"; os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)

SCALES = {"major": [0,2,4,5,7,9,11], "minor": [0,2,3,5,7,8,10], "dorian": [0,2,3,5,7,9,10], "mixo": [0,2,4,5,7,9,10]}
PC = {"C":0,"C#":1,"Db":1,"D":2,"Eb":3,"E":4,"F":5,"F#":6,"G":7,"Ab":8,"A":9,"Bb":10,"B":11}
mf = lambda m: 440.0*2**((m-69)/12)

# ---------------------------------------------------------------- instrumenten
def smooth_env(n, a, r, peak=1.0):
    e = np.ones(n); na = max(1, int(a*SR)); nr = max(1, int(r*SR))
    e[:na] = np.linspace(0, 1, na)**1.2; e[-nr:] *= np.linspace(1, 0, nr)**1.6
    return e*peak

def whistle(f, d, v, rng):
    n = int((d+0.14)*SR); t = np.arange(n)/SR
    vib = 1 + 0.0045*np.sin(2*np.pi*5.3*t + rng.uniform(0,6))*np.clip((t-0.12)/0.25, 0, 1)
    ph = 2*np.pi*np.cumsum(f*vib*(1-0.012*np.exp(-t*45)))/SR
    x = np.sin(ph) + 0.16*np.sin(2*ph) + 0.05*np.sin(3*ph)
    br = sg.lfilter(*sg.butter(2, [2500/(SR/2), 7500/(SR/2)], "band"), rng.standard_normal(n))*0.035
    return (x + br)*smooth_env(n, 0.035, 0.11)*v*0.5

def fiddle(f, d, v, rng):
    n = int((d+0.16)*SR); t = np.arange(n)/SR
    vib = 1 + 0.008*np.sin(2*np.pi*5.7*t + rng.uniform(0,6))*np.clip((t-0.1)/0.2, 0, 1)
    ph = np.cumsum(f*vib)/SR
    x = sum(np.sin(2*np.pi*h*ph)/h**0.9 for h in range(1, 14) if f*h < SR*0.45)
    x = sg.lfilter(*sg.butter(2, [350/(SR/2), 4200/(SR/2)], "band"), x)
    x += 0.03*sg.lfilter(*sg.butter(2, [1500/(SR/2), 6000/(SR/2)], "band"), rng.standard_normal(n))
    return x*smooth_env(n, 0.06, 0.14)*v*0.32

def ks(f, d, v, rng, decay=0.9965, bright=0.55, tail=0.6):
    P = max(2, int(SR/f)); n = int((d+tail)*SR)
    burst = sg.lfilter([1-bright, bright], [1], rng.uniform(-1, 1, P))
    x = np.zeros(n); x[:P] = burst
    a = np.zeros(P+2); a[0] = 1; a[P] = -decay*0.5; a[P+1] = -decay*0.5
    return sg.lfilter([1.0], a, x)*v*0.6

def lute(f, d, v, rng): return ks(f, d, v, rng, 0.9972, 0.6, 0.5)
def pluck_bass(f, d, v, rng):
    y = ks(f, d, v, rng, 0.9985, 0.85, 0.3)
    t = np.arange(len(y))/SR
    y = sg.lfilter(*sg.butter(2, 900/(SR/2), "low"), y) + 0.25*np.sin(2*np.pi*f*t)*np.exp(-t*3)*v
    return y*1.2
def reed(freqs, d, v, rng):
    n = int((d+0.15)*SR); t = np.arange(n)/SR; x = np.zeros(n)
    for f in freqs:
        for det in (-0.0035, 0.0035):
            ph = np.cumsum(np.full(n, f*(1+det)))/SR
            x += (2*(ph % 1.0) - 1)*0.25
    x = sg.lfilter(*sg.butter(2, [220/(SR/2), 2600/(SR/2)], "band"), x)*(1 + 0.05*np.sin(2*np.pi*5.5*t))
    return x*smooth_env(n, 0.05, 0.14)*v*0.16
def bell(f, d, v, rng):
    n = int(1.4*SR); t = np.arange(n)/SR
    x = sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for a, r, k in ((1, 1, 2.6), (0.5, 2.76, 4.0), (0.3, 5.4, 6.5), (0.15, 8.9, 9.0)))
    return x*v*0.28
def kick(v, rng):
    n = int(0.28*SR); t = np.arange(n)/SR; f = 48 + 110*np.exp(-t*28)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*11)*v*0.9
def snare(v, rng):
    n = int(0.22*SR); t = np.arange(n)/SR
    nz = sg.lfilter(*sg.butter(2, [1200/(SR/2), 7000/(SR/2)], "band"), rng.standard_normal(n))
    return (nz*np.exp(-t*22)*0.7 + np.sin(2*np.pi*190*t)*np.exp(-t*30)*0.5)*v*0.7
def hat(v, rng):
    n = int(0.06*SR); t = np.arange(n)/SR
    return sg.lfilter(*sg.butter(2, 7500/(SR/2), "high"), rng.standard_normal(n))*np.exp(-t*70)*v*0.35
def wood(v, rng):
    n = int(0.12*SR); t = np.arange(n)/SR
    return (np.sin(2*np.pi*880*t)*np.exp(-t*50) + 0.4*np.sin(2*np.pi*1320*t)*np.exp(-t*70))*v*0.5
def shaker(v, rng):
    n = int(0.09*SR); t = np.arange(n)/SR
    return sg.lfilter(*sg.butter(2, [4000/(SR/2), 9000/(SR/2)], "band"), rng.standard_normal(n))*np.exp(-t*35)*v*0.3

# ---------------------------------------------------------------- muziektheorie
def degree_midi(tonic_pc, mode, deg, octv=0):
    s = SCALES[mode]; idx = (deg-1) % 7; extra = (deg-1)//7
    return 60 + tonic_pc + s[idx] + 12*(extra + octv)
def parse_mel(text, tonic_pc, mode):
    out = []
    for tok in text.replace("|", " ").split():
        name, _, dur = tok.partition(":"); dur = float(dur) if dur else 1.0
        if name == "r": out.append((None, dur)); continue
        octv = name.count("+") - name.count("-"); acc = name.count("#") - name.count("b")
        deg = int(name.strip("+-#b"))
        out.append((degree_midi(tonic_pc, mode, deg, octv) + acc, dur))
    return out
ROMAN = {"I": (1, "M"), "ii": (2, "m"), "iii": (3, "m"), "III": (3, "M"), "IV": (4, "M"), "iv": (4, "m"), "V": (5, "M"), "V7": (5, "7"), "v": (5, "m"),
         "vi": (6, "m"), "VI": (6, "M"), "VII": (7, "M"), "i": (1, "m"), "II": (2, "M"), "I7": (1, "7")}
QUAL = {"M": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10)}
def chord_notes(sym, tonic_pc, mode, octave_shift=-1):
    deg, q = ROMAN[sym]
    root = degree_midi(tonic_pc, mode, deg, octave_shift)
    return root, [root + i for i in QUAL[q]]

# ---------------------------------------------------------------- arrangeren
class Song:
    def __init__(self, title, tonic, mode, bpm, meter, style, sections, order, lead="whistle", alt="fiddle", seed=1, swing=0.0):
        self.title, self.tonic, self.mode, self.bpm, self.meter, self.style = title, PC[tonic], mode, bpm, meter, style
        self.sections, self.order, self.lead, self.alt, self.seed, self.swing = sections, order, lead, alt, seed, swing

def third_below(m, tonic, mode):
    sc = {(tonic + x) % 12 for x in SCALES[mode]}
    for d in (4, 3, 5):
        if (m - d) % 12 in sc: return m - d
    return m - 3

def render(song, path_wav):
    rng = np.random.default_rng(song.seed)
    spb = 60.0/song.bpm; bar_beats = song.meter
    mel_all = []
    for si, name in enumerate(song.order):
        sec = song.sections[name]
        mel_all.append((name, parse_mel(sec["mel"], song.tonic, song.mode), sec["prog"].split()))
    total_bars = sum(len(p) for _, _, p in mel_all) + 2
    total_sec = total_bars*bar_beats*spb + 4.0
    track = np.zeros(int(total_sec*SR))
    def put(sig, t, gain=1.0):
        i = int(max(0, t)*SR); j = min(len(track), i+len(sig))
        if i < len(track): track[i:j] += sig[:j-i]*gain
    jit = lambda: rng.uniform(-0.007, 0.007)
    inst = {"whistle": whistle, "fiddle": fiddle, "lute": lute}
    bar = 1
    for idx, (name, mel, prog) in enumerate(mel_all):
        last = idx == len(mel_all)-1
        beat = 0.0
        use = song.lead if (idx % 2 == 0 or idx == 0) else song.alt
        for (m, dur) in mel:
            t = (bar*bar_beats + beat)*spb
            if m is not None:
                d = dur*spb*0.96
                put(inst[use](mf(m), d, 0.9 + rng.uniform(-0.08, 0.08), rng), t + jit(), 1.0)
                if idx >= 2 and name != "B" and not last:
                    put(inst[song.alt if use == song.lead else song.lead](mf(third_below(m, song.tonic, song.mode)), d, 0.45, rng), t + jit(), 0.7)
                if last:
                    put(inst[song.alt if use == song.lead else song.lead](mf(m), d, 0.5, rng), t + jit(), 0.8)
            beat += dur
        for b, sym in enumerate(prog):
            root, notes = chord_notes(sym, song.tonic, song.mode)
            t0 = (bar + b)*bar_beats*spb
            accompany(song, rng, put, t0, spb, root, notes, b, name)
        bar += len(prog)
    root, notes = chord_notes(mel_all[0][2][0], song.tonic, song.mode)
    accompany(song, rng, put, 0.0, spb, root, notes, 0, "A")
    t_end = bar*bar_beats*spb
    put(lute(mf(root+12), 2.0, 0.9, rng), t_end); put(bell(mf(root+24), 1.0, 0.8, rng), t_end + 0.02)
    put(whistle(mf(degree_midi(song.tonic, song.mode, 1, 1)), 1.8, 0.8, rng), t_end - 0.0)
    ir_n = int(0.9*SR); ir = rng.standard_normal(ir_n)*np.exp(-np.arange(ir_n)/SR*5.0); ir[0] = 1.0
    wet = sg.fftconvolve(track, ir*0.04)[:len(track)]
    mix = track*0.5 + wet*0.3
    mix = sg.lfilter(*sg.butter(2, 55/(SR/2), "high"), mix)
    mix = np.tanh(mix*0.9)
    end = int((t_end + 2.6)*SR)
    mix = mix[:end]; fade = int(0.8*SR); mix[-fade:] *= np.linspace(1, 0, fade)
    mix = mix/np.max(np.abs(mix))*0.88
    with wave.open(path_wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype("<i2").tobytes())
    return len(mix)/SR

def accompany(song, rng, put, t0, spb, root, notes, b, secname):
    st = song.style; low = root - 12; chordn = [n for n in notes]
    def strum(t, vel=0.7, spread=0.012, up=False):
        for k, n in enumerate(chordn if not up else chordn[::-1]):
            put(lute(mf(n), 0.4, vel*(1 - 0.08*k), rng), t + k*spread + rng.uniform(-0.004, 0.004), 0.8)
    def bass(t, n, vel=0.9, d=0.4): put(pluck_bass(mf(n), d, vel, rng), t + rng.uniform(-0.004, 0.004))
    D = lambda f, t, v=0.8: put(f(v, rng), t + rng.uniform(-0.005, 0.005))
    if st == "waltz":
        bass(t0, low); strum(t0 + spb, 0.65); strum(t0 + 2*spb, 0.6)
        if b % 2 == 0: put(reed(chordn[:3], 3*spb*0.9, 0.7, rng), t0, 0.7)
        if secname != "A": D(shaker, t0 + spb); D(shaker, t0 + 2*spb)
    elif st == "polka":
        bass(t0, low); strum(t0 + 0.5*spb, 0.7); bass(t0 + spb, low + 7); strum(t0 + 1.5*spb, 0.7)
        D(kick, t0, 0.7); D(snare, t0 + spb, 0.5); D(hat, t0 + 0.5*spb, 0.5); D(hat, t0 + 1.5*spb, 0.5)
    elif st == "jig":
        bass(t0, low); strum(t0 + spb, 0.55); strum(t0 + 2*spb, 0.55); bass(t0 + 3*spb, low + 7); strum(t0 + 4*spb, 0.55); strum(t0 + 5*spb, 0.55)
        D(wood, t0, 0.6); D(wood, t0 + 3*spb, 0.5)
    elif st == "ballad":
        arp = [notes[0], notes[1], notes[2], notes[1]]
        for k in range(8):
            put(lute(mf(arp[k % 4] + (12 if k % 4 == 2 else 0)), 0.5, 0.55, rng), t0 + k*0.5*spb, 0.8)
        bass(t0, low, 0.8, 1.6); bass(t0 + 2*spb, low + 7, 0.6, 1.2)
        put(reed(chordn[:3], 4*spb*0.95, 0.6, rng), t0, 0.6)
    elif st == "march":
        bass(t0, low); bass(t0 + 2*spb, low + 7); strum(t0 + spb, 0.65); strum(t0 + 3*spb, 0.65)
        D(kick, t0, 0.8); D(kick, t0 + 2*spb, 0.7); D(snare, t0 + spb, 0.6); D(snare, t0 + 3*spb, 0.6); D(snare, t0 + 3.5*spb, 0.4)
    elif st == "lullaby":
        for k, n in enumerate(chordn[:3]): put(lute(mf(n + (12 if k else 0)), 0.8, 0.5, rng), t0 + k*spb, 0.8)
        bass(t0, low, 0.6, 1.5); put(reed(chordn[:3], 3*spb*0.95, 0.5, rng), t0, 0.55)
        if b % 2 == 0: put(bell(mf(chordn[2] + 12), 1.0, 0.5, rng), t0 + 1.5*spb, 0.7)
    elif st == "shanty":
        bass(t0, low); bass(t0 + 2*spb, low + 7); strum(t0 + spb, 0.65, up=True); strum(t0 + 3*spb, 0.65)
        D(kick, t0, 0.75); D(wood, t0 + spb, 0.7); D(kick, t0 + 2*spb, 0.6); D(wood, t0 + 3*spb, 0.7); D(shaker, t0 + 2.5*spb, 0.5)
    else:
        for k in range(4): bass(t0 + k*spb, low if k % 2 == 0 else low + 7, 0.75, 0.3)
        for k in range(4): strum(t0 + (k + 0.5)*spb, 0.55)
        D(kick, t0, 0.8); D(snare, t0 + spb, 0.6); D(kick, t0 + 2*spb, 0.7); D(snare, t0 + 3*spb, 0.6)
        for k in range(8): D(hat, t0 + k*0.5*spb, 0.5)

# ---------------------------------------------------------------- de liedjes
S = []
S.append(Song("Heuvelwals", "G", "major", 108, 3, "waltz", {
 "A": dict(prog="I I IV I vi IV V7 I", mel="1:1 3:1 5:1 | 1+:2 7:1 | 6:1 1+:1 4:1 | 3:1.5 2:.5 1:1 | 6-:1 1:1 3:1 | 4:2 6:1 | 5:1.5 4:.5 3:1 | 1:3"),
 "B": dict(prog="IV I vi V7 IV I V7 I", mel="6:2 1+:1 | 5:2 3:1 | 6:1 1+:1 3+:1 | 2+:2 7:1 | 6:1 1+:1 6:1 | 5:1 3:1 1:1 | 2:1 4:1 2:1 | 1:3"),
 "C": dict(prog="vi IV I V vi IV V7 I", mel="3+:2 1+:1 | 6:2 4:1 | 5:2 3:1 | 2:2 r:1 | 3:1 5:1 1+:1 | 6:1 1+:1 6:1 | 5:1.5 7:.5 2+:1 | 1+:3"),
}, ["A", "B", "A", "C"], "whistle", "fiddle", 11))
S.append(Song("Paddenstoelpolka", "D", "major", 138, 2, "polka", {
 "A": dict(prog="I I V I I IV V7 I", mel="1:.5 3:.5 5:.5 3:.5 | 1+:1 5:1 | 7:.5 5:.5 2+:.5 5:.5 | 3:1 1:1 | 1:.5 3:.5 5:.5 3:.5 | 4+:.5 6:.5 1+:.5 6:.5 | 5:.5 7:.5 2+:.5 4+:.5 | 1+:2"),
 "B": dict(prog="vi IV I V vi IV V7 I", mel="3+:.5 3+:.5 2+:.5 1+:.5 | 2+:1 3+:1 | 1+:.5 1+:.5 7:.5 6:.5 | 5:1 r:1 | 6:.5 6:.5 5:.5 4:.5 | 4:1 6:1 | 5:.5 7:.5 2+:.5 7:.5 | 1+:2"),
 "C": dict(prog="IV I V I IV I V7 I", mel="4+:1 1+:.5 4+:.5 | 3+:1 1+:1 | 2+:.5 7:.5 5:.5 7:.5 | 1+:1 r:1 | 6:.5 1+:.5 3+:.5 1+:.5 | 5+:1 3+:1 | 2+:.5 4+:.5 2+:.5 7:.5 | 1+:2"),
}, ["A", "A", "B", "C", "A", "B"], "fiddle", "whistle", 12))
S.append(Song("Kabouterreel", "A", "dorian", 126, 6, "jig", {
 "A": dict(prog="i i VII i i iv VII i", mel="1:.5 3:.5 5:.5 1+:1 5:.5 3:.5 | 1:.5 3:.5 5:.5 1+:1.5 r:1 | 7:.5 2+:.5 4+:.5 7+:1 5:1 | 5:.5 3:.5 1:.5 3:1.5 r:1 | 1:.5 3:.5 5:.5 1+:1 5:.5 3:.5 | 4:.5 6:.5 1+:.5 4+:1 1+:.5 6:.5 | 7:.5 6:.5 5:.5 3:1 2:1 | 1:3"),
 "B": dict(prog="iv i VII i iv i VII i", mel="6:1 6:.5 1+:1 6:.5 4:1 | 3:1 3:.5 5:1 3:.5 1:1 | 7:1 7:.5 2+:1 7:.5 5:1 | 5:.5 3:.5 5:.5 1+:2 r:.5 | 6:1 6:.5 1+:1 3+:.5 1+:1 | 5:1 5:.5 1+:1 5:.5 3:1 | 2:.5 4:.5 7:.5 2+:1 7:1 | 1:3"),
 "C": dict(prog="i VII i iv i VII i i", mel="1+:1.5 5:.5 3:.5 5:.5 1+:.5 3+:.5 | 5+:1.5 3+:1.5 r:3 | 1+:.5 7:.5 6:.5 5:.5 6:.5 7:.5 | 1+:3 r:3 | 3+:1 1+:.5 3+:1 5+:.5 3+:1 | 4+:1.5 3+:.5 2+:1 1+:1 | 7:.5 6:.5 7:.5 2+:.5 7:.5 5:.5 | 1+:3"),
}, ["A", "B", "A", "C", "B"], "whistle", "fiddle", 13))
S.append(Song("Maanlicht", "E", "minor", 72, 4, "ballad", {
 "A": dict(prog="i i VI VII i iv VII i", mel="5:1.5 3:.5 1+:2 | 7:3 r:1 | 6:1.5 5:.5 3:2 | 2:1 4:1 7:2 | 5:1.5 3:.5 1+:2 | 6:2 4+:2 | 2+:1.5 7:.5 5:2 | 1:4"),
 "B": dict(prog="VI VII i i VI VII i i", mel="3+:2 1+:1 7:1 | 5+:2 3+:2 | 1+:1.5 7:.5 5:2 | 3:4 | 6:1 1+:1 3+:2 | 2+:2 7:2 | 5:1 7:1 2+:2 | 1+:4"),
 "C": dict(prog="iv i VII i iv i VII i", mel="4:2 6:1 1+:1 | 3:2 5:1 1+:1 | 2:2 4:1 7:1 | 5:4 | 6:1.5 1+:.5 4+:2 | 3+:3 1+:1 | 2+:1 7:1 5:1 7:1 | 1+:4"),
}, ["A", "B", "C", "A"], "whistle", "fiddle", 14))
S.append(Song("Bosmars", "C", "major", 110, 4, "march", {
 "A": dict(prog="I I IV V I I V7 I", mel="1:1 1:.5 3:.5 5:1 5:1 | 1+:1 5:1 3:2 | 4:1 4:.5 6:.5 1+:1 6:1 | 5:2 r:2 | 1:1 3:.5 5:.5 1+:1 5:1 | 3+:1 1+:1 5:2 | 2+:1 7:.5 5:.5 2+:1 4+:1 | 1+:4"),
 "B": dict(prog="vi IV I V vi IV V7 I", mel="6:1 6:.5 1+:.5 3+:1 1+:1 | 4+:1 4+:.5 6:.5 1+:2 | 5:1 5:.5 1+:.5 3+:1 1+:1 | 2+:2 7:2 | 3+:1 3+:.5 5+:.5 3+:1 1+:1 | 4+:1 6+:1 1+:2 | 5:1 7:.5 2+:.5 4+:1 2+:1 | 1+:4"),
 "C": dict(prog="I IV I V I IV V7 I", mel="5:.5 5:.5 5:1 1+:2 | 4+:.5 4+:.5 4+:1 3+:2 | 2+:.5 2+:.5 2+:1 7:2 | 1+:3 r:1 | 5:.5 5:.5 5:1 3+:2 | 6:.5 6:.5 6:1 1+:2 | 5:1 7:1 2+:1 7:1 | 1+:4"),
}, ["A", "B", "A", "C", "B"], "fiddle", "whistle", 15))
S.append(Song("Slaaplied", "F", "major", 84, 3, "lullaby", {
 "A": dict(prog="I vi IV V7 I vi V7 I", mel="3:2 5:1 | 1+:2 r:1 | 6:2 4:1 | 5:3 | 3:2 1:1 | 6:2 5:1 | 2:2 7:1 | 1:3"),
 "B": dict(prog="IV I vi V7 IV I V7 I", mel="4:2 6:1 | 3:2 5:1 | 6:2 1+:1 | 7:2 5:1 | 4:2 6:1 | 5:2 3:1 | 2:1 4:1 7:1 | 1:3"),
}, ["A", "B", "A", "B"], "whistle", "fiddle", 16))
S.append(Song("Visserslied", "D", "mixo", 100, 4, "shanty", {
 "A": dict(prog="I I VII I I IV VII I", mel="1:1 1:.5 3:.5 5:1 5:1 | 1+:2 5:2 | 7:1 7:.5 2+:.5 4+:1 2+:1 | 1+:3 r:1 | 1:1 1:.5 3:.5 5:1 5:1 | 4+:1 6:1 1+:2 | 7:1 6:.5 5:.5 4:1 3:1 | 1:4"),
 "B": dict(prog="IV I VII I IV I VII I", mel="6:1 6:.5 1+:.5 3+:2 | 5:1 5:.5 1+:.5 5+:2 | 7:1 7:.5 2+:.5 4+:2 | 3+:3 1+:1 | 6:1 6:.5 1+:.5 3+:1 5+:1 | 3+:2 1+:2 | 7:1 2+:1 4+:1 2+:1 | 1+:4"),
}, ["A", "B", "A", "B", "A"], "fiddle", "whistle", 17))
S.append(Song("Feestdans", "A", "minor", 132, 4, "dance", {
 "A": dict(prog="i i VI VII i iv VII i", mel="1:.5 1:.5 3:.5 5:.5 1+:1 5:1 | 7:.5 7:.5 5:.5 3:.5 5:2 | 6:.5 6:.5 1+:.5 3+:.5 1+:1 6:1 | 5:.5 7:.5 2+:.5 7:.5 5:2 | 1:.5 1:.5 3:.5 5:.5 1+:1 5:1 | 4:.5 6:.5 1+:.5 4+:.5 6:2 | 7:.5 2+:.5 4+:.5 2+:.5 7:1 5:1 | 1+:4"),
 "B": dict(prog="VI VII i i VI VII i i", mel="3+:1 3+:.5 5+:.5 3+:1 1+:1 | 2+:1 2+:.5 4+:.5 2+:1 7:1 | 1+:.5 3+:.5 5+:.5 3+:.5 1+:2 | 5:1 7:1 5:2 | 3+:1 3+:.5 5+:.5 6+:1 5+:1 | 4+:1 2+:1 7:1 5:1 | 1+:.5 7:.5 6:.5 5:.5 6:1 7:1 | 1+:4"),
 "C": dict(prog="iv i VII i iv i VII i", mel="4+:1 1+:.5 4+:.5 6+:2 | 3+:1 7:.5 3+:.5 5+:2 | 2+:1 5:.5 2+:.5 4+:2 | 1+:2 r:2 | 6:.5 1+:.5 3+:.5 1+:.5 6:.5 1+:.5 3+:1 | 4+:.5 2+:.5 7:.5 2+:.5 4+:2 | 7:.5 1+:.5 2+:.5 7:.5 5:1 7:1 | 1+:4"),
}, ["A", "B", "A", "C", "B", "A"], "fiddle", "whistle", 18))

if __name__ == "__main__":
    songs_json = []
    for n, song in enumerate(S, 1):
        wav = f"{TMP}/song_{n}.wav"
        secs = render(song, wav)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "4", "-ac", "1", "-ar", "32000", f"{OUT}/song_{n}.ogg"], check=True)
        print(n, song.title, "%.1f s" % secs, os.path.getsize(f"{OUT}/song_{n}.ogg")//1024, "KB", flush=True)
        songs_json.append({"id": f"song_{n}", "title": song.title, "seconds": round(secs, 2)})
    json.dump({"songs": songs_json}, open("/home/claude/gnome-hollow/src/main/resources/assets/gnomehollow/gnome_songs.json", "w"), indent=2, ensure_ascii=False)
