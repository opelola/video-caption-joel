"""Synthesize a mellow, royalty-free lo-fi music bed (warm pad chords + soft
kick + subtle hats + light vinyl warmth). Fully generated -> no copyright.
Sits UNDER the voiceover at low level. Swap for any track later.

Usage: python generate_music.py <out.wav> <duration_seconds>
"""
import sys, wave, numpy as np

SR = 44100
BPM = 84
BEAT = 60.0 / BPM
BAR = BEAT * 4

# mellow mid voicings: Am7 - Fmaj7 - Cmaj7 - G
CHORDS = [
    [220.00, 261.63, 329.63, 392.00],
    [174.61, 220.00, 261.63, 329.63],
    [196.00, 246.94, 329.63, 392.00],
    [196.00, 246.94, 293.66, 392.00],
]

def add(buf, i, seg):
    """Add seg into buf at sample i, clipped to buffer bounds (robust to overruns)."""
    if i < 0: seg = seg[-i:]; i = 0
    m = min(len(seg), len(buf) - i)
    if m > 0: buf[i:i+m] += seg[:m]

def env(n, atk, rel, sr=SR):
    e = np.ones(n)
    a = int(atk*sr); r = int(rel*sr)
    if a > 0: e[:a] = 0.5 - 0.5*np.cos(np.linspace(0, np.pi, a))
    if r > 0: e[-r:] = 0.5 + 0.5*np.cos(np.linspace(0, np.pi, r))
    return e

def pad_chord(freqs, dur):
    n = int(dur*SR)
    t = np.arange(n)/SR
    sig = np.zeros(n)
    for f in freqs:
        for det in (-0.0025, 0.0025):                 # subtle chorus
            ff = f*(1+det)
            sig += np.sin(2*np.pi*ff*t)
            sig += 0.28*np.sin(2*np.pi*2*ff*t)        # warm 2nd harmonic
        sig += 0.35*np.sin(2*np.pi*(f/2)*t)           # sub octave
    sig /= (len(freqs)*2.6)
    return sig * env(n, 0.45, 0.6)

def kick(dur=0.20):
    n = int(dur*SR); t = np.arange(n)/SR
    fsw = 95*np.exp(-t*22) + 45
    ph = 2*np.pi*np.cumsum(fsw)/SR
    return np.sin(ph)*np.exp(-t*9)

def hat(dur=0.05):
    n = int(dur*SR)
    noise = np.random.randn(n)
    # crude highpass: subtract a smoothed copy
    k = np.ones(20)/20
    noise = noise - np.convolve(noise, k, mode="same")
    return noise*np.exp(-np.arange(n)/SR*60)*0.5

def fir_lowpass(x, taps=48, fc=3800):
    m = (np.arange(taps)-(taps-1)/2)
    h = np.sinc(2*fc/SR*m)*np.hanning(taps)
    h /= h.sum()
    return np.convolve(x, h, mode="same")

def main():
    out = sys.argv[1]; dur = float(sys.argv[2])
    N = int(dur*SR)
    buf = np.zeros(N + int((BAR + 1.0) * SR))          # headroom tail for pad release

    # pads (overlap-add per bar)
    bar = 0; t = 0.0
    while t < dur:
        seg = pad_chord(CHORDS[bar % len(CHORDS)], BAR + 0.6)
        add(buf, int(t*SR), seg*0.5)
        t += BAR; bar += 1

    # kick on beats 1 & 3, soft hat on offbeats
    k = kick(); h = hat()
    b = 0.0
    while b < dur:
        beat_idx = int(round(b/BEAT))
        i = int(b*SR)
        if beat_idx % 2 == 0:                          # beats 1 & 3
            add(buf, i, k*0.5)
        add(buf, i+int(BEAT/2*SR), h*0.16)
        b += BEAT

    buf = buf[:N]
    buf += np.random.randn(N)*0.0025                   # vinyl warmth
    buf = fir_lowpass(buf)
    buf = np.tanh(buf*1.1)                              # glue / soft clip
    buf /= np.max(np.abs(buf))+1e-9
    buf *= 0.9
    # gentle 0.3s fade in/out
    fi = int(0.3*SR)
    buf[:fi] *= np.linspace(0,1,fi); buf[-fi:] *= np.linspace(1,0,fi)

    pcm = (buf*32767).astype(np.int16)
    stereo = np.repeat(pcm[:,None], 2, axis=1)         # simple stereo
    with wave.open(out, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(stereo.tobytes())
    print(f"wrote {out}  {dur:.2f}s")

if __name__ == "__main__":
    main()
