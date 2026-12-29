"""Gym-specific sound effects the engine lacks, plus music analysis (tempo, beats, drops)."""
import numpy as np
from common import *
import audio_chain as A

SR = 48000


def _ring(freqs, taus, amps, d, rng):
    t = np.arange(int(d * SR)) / SR
    y = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / tau) for f, tau, a in zip(freqs, taus, amps))
    return y, t


def plate_clank(rng):
    y, t = _ring([412, 987, 1643, 2391, 3460, 5120], [.16, .22, .15, .1, .07, .04], [.5, .7, .6, .45, .3, .2], 0.7, rng)
    y += rng.normal(size=len(t)) * np.exp(-t / 0.006) * 1.2 + 0.9 * np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.05)
    return y


def barbell_drop(rng):
    d = int(0.9 * SR); y = np.zeros(d)
    for at, g in ((0, 1.0), (0.13, 0.4), (0.21, 0.2)):
        k = int(at * SR); c = plate_clank(rng) * 0.5; n = min(len(c), d - k); y[k:k + n] += g * c[:n]
    t = np.arange(d) / SR
    return y + 1.6 * np.sin(2 * np.pi * (48 * t + 6 * (1 - np.exp(-t * 14)))) * np.exp(-t / 0.13)


def build_pack():
    out = path("assets", "sound-effects", mk=True)
    rng = np.random.default_rng(7)
    for name, fn in (("plate-clank", plate_clank), ("barbell-drop", barbell_drop)):
        p = f"{out}/{name}.wav"
        if not os.path.exists(p):
            y = np.tanh(fn(rng)); y = y / np.abs(y).max() * 0.6
            y[-480:] *= np.linspace(1, 0, 480)
            A.write_wav(p, np.stack([y, np.roll(y, 12)], 1), SR)
    for kind in ("impact", "hit-hard", "boom", "thud", "sub-drop", "bass-drop", "riser", "riser-long", "reverse-cymbal", "whoosh", "whoosh-short", "heartbeat"):
        p = f"{out}/{kind}.wav"
        if not os.path.exists(p):
            A.render_sfx(kind, p)
    return sorted(f[:-4] for f in os.listdir(out) if f.endswith(".wav"))


def sfx_file(kind):
    build_pack()
    p = path("assets", "sound-effects", kind + ".wav")
    if not os.path.exists(p):
        A.render_sfx(kind, p)
    return p


def sfx_peak(kind):
    y = np.abs(A.decode(sfx_file(kind), sr=8000, ch=1)[:, 0])
    if kind.startswith(("riser", "reverse")):
        return len(y) / 8000
    e = np.convolve(y, np.ones(80) / 80, "same")
    return float(np.argmax(e) / 8000)


def on_kick(b, y, sr=22050, hop=128):
    """Trackers can lock onto off-beat hats: slide the whole grid to where low-frequency attacks really are."""
    import librosa
    beats = np.array(b["beats"])
    if len(beats) < 8:
        return {}
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=hop))[:7].sum(0)
    env = np.maximum(0, np.diff(np.log1p(S), prepend=0))
    env = np.convolve(env, np.ones(5) / 5, "same")
    per, fr = np.median(np.diff(beats)), sr / hop
    k = np.arange(len(env))
    shifts = np.arange(-per / 2, per / 2, 0.004)
    sc = [np.interp((beats + s) * fr, k, env, 0, 0).sum() for s in shifts]
    s = shifts[int(np.argmax(sc))] + 0.006
    if max(sc) < 1.15 * np.interp(beats * fr, k, env, 0, 0).sum():
        s = 0.0
    out = beats + s
    while out[0] - per > -0.03:
        out = np.concatenate([[out[0] - per], out])
    out = np.maximum(out, 0)
    acc = [np.interp(out[i::4] * fr, k, env, 0, 0).mean() for i in range(4)]
    d = int(np.argmax(acc)) if max(acc) > 1.1 * np.mean(acc) else 0
    r = lambda a: [round(float(v), 3) for v in a]
    return {"beats": r(out), "downbeats": r(out[d::4]), "grid_shift": round(float(s), 3)}


def analyze_music(src):
    import beats as B, librosa
    from scipy.ndimage import gaussian_filter1d
    b = B.track(src)
    y = A.decode(src, sr=22050, ch=1)[:, 0]
    b.update(on_kick(b, y))
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
    f = librosa.fft_frequencies(sr=22050, n_fft=2048)
    low, full = S[f < 160].mean(0), S.mean(0)
    e = low / (low.max() + 1e-9) * 0.65 + full / (full.max() + 1e-9) * 0.35
    fr = 22050 / 512
    n = int(3 * fr)
    if len(e) > 2 * n + 2:
        cs = np.concatenate([[0], np.cumsum(e)])
        i = np.arange(n, len(e) - n)
        jump = (cs[i + n] - cs[i]) / n - (cs[i] - cs[i - n]) / n
        order, drops = np.argsort(-gaussian_filter1d(jump, 3)), []
        for k in order:
            t = (k + n) / fr
            if jump[k] < 0.12 or len(drops) >= 3:
                break
            if all(abs(t - d["t"]) > 8 for d in drops):
                near = min(b["beats"], key=lambda x: abs(x - t)) if b["beats"] else t
                drops.append({"t": round(float(near), 3), "strength": round(float(jump[k]), 3)})
    else:
        drops = []
    return {**b, "src": os.path.abspath(src), "drops": drops}
