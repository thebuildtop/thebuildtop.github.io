"""더빌드탑 게시물 마무리: 쇼츠 배경음악(자체 작곡 피아노 발라드) + X용 GIF
사용법: python3 sns/finish_post.py out 회차번호
회차마다 조·빠르기·화음이 바뀌어 매번 다른 곡이 됩니다(저작권 걱정 없음).
X는 GIF에 'AI로 편집(Grok)' 버튼을 붙이지 않으므로 X에는 GIF를 올립니다. 외부 서버 업로드 없음."""
import sys, os, subprocess, wave, json
import numpy as np

out, n = sys.argv[1], int(sys.argv[2])
SR = 48000
mp4 = os.path.join(out, "short.mp4")
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4]).decode().strip())
rng = np.random.default_rng(n)
KEY = [0, 2, 5, -3, 3, -2][n % 6]
BPM = [68, 72, 70, 66][n % 4]; BEAT = 60 / BPM; BAR = 4 * BEAT
PROGS = [
    [(48, [60, 64, 67]), (47, [59, 62, 67]), (45, [57, 60, 64]), (41, [57, 60, 65])],
    [(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [55, 59, 62])],
    [(45, [57, 60, 64]), (41, [57, 60, 65]), (48, [60, 64, 67]), (43, [55, 59, 62])],
]
prog = PROGS[n % 3]
N = int(SR * (dur + 3)); L = np.zeros(N); R = np.zeros(N)
hz = lambda m: 440 * 2 ** ((m + KEY - 69) / 12)


def piano(m, t0, d, vel, pan=0.0):
    f = hz(m); s = max(0, int(t0 * SR)); ln = int(min(d + 1.8, 5) * SR)
    if s >= N: return
    t = np.arange(ln) / SR; sig = np.zeros(ln)
    for h, a in enumerate([1, .55, .32, .18, .1, .06], 1):
        sig += a * np.sin(2 * np.pi * f * h * np.sqrt(1 + .0004 * h * h) * t + rng.random() * 6.28) * np.exp(-t * (0.9 + 0.55 * h) * (f / 260) ** .35)
    sig *= np.minimum(1, t / .004) * np.clip((d + 1.6 - t) / 1.6, 0, 1) * vel
    e = min(N, s + ln); sig = sig[:e - s]
    L[s:e] += sig * (1 - pan) * .5; R[s:e] += sig * (1 + pan) * .5


bars = int(np.ceil(dur / BAR)) + 1
for b in range(bars):
    bass, ch = prog[b % 4]; t0 = b * BAR
    piano(bass - 12, t0, BAR * .95, .3); piano(bass, t0 + .01, BAR * .95, .2)
    arp = [ch[0], ch[1], ch[2], ch[0] + 12, ch[2], ch[1], ch[2], ch[0] + 12]
    for i, m in enumerate(arp):
        piano(m, t0 + i * BEAT / 2 + rng.normal(0, .006), BEAT * .9, (.16 if i % 2 == 0 else .11), .25 * (1 if i % 2 else -1))
    if b >= 1:
        tones = [ch[2] + 12, ch[1] + 12, ch[0] + 12, ch[1] + 12]
        r = b % 4
        for st, ln, j in [(0, 1.5, r), (1.5, .5, (r + 1) % 4), (2, 2, (r + 2) % 4)]:
            piano(tones[j], t0 + st * BEAT, ln * BEAT, .3, .1)

ir_len = int(2.2 * SR); tt = np.arange(ir_len) / SR


def verb(x, seed):
    ir = np.random.default_rng(seed).normal(0, 1, ir_len) * np.exp(-tt * 3.0); ir[0] = 0
    F = 1 << (len(x) + ir_len - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, F) * np.fft.rfft(ir, F), F)[:len(x)]
    return y / (np.max(np.abs(y)) + 1e-9)


pk = max(np.abs(L).max(), np.abs(R).max())
L, R = L / pk * .8 + verb(L, 1) * .22, R / pk * .8 + verb(R, 2) * .22
k = int(dur * SR); L, R = L[:k], R[:k]
env = np.ones(k); fi, fo = int(.8 * SR), int(2.5 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo) ** 1.5
L *= env; R *= env; m = max(np.abs(L).max(), np.abs(R).max())
wav = os.path.join(out, "_bgm.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([L / m * .89, R / m * .89], 1) * 32767).astype(np.int16).tobytes())
tmp = os.path.join(out, "_tmp.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-af", "loudnorm=I=-18:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                "-movflags", "+faststart", tmp], check=True)
os.replace(tmp, mp4); os.remove(wav)
src = os.path.join(out, "card_1.png"); gif = os.path.join(out, "X용_card_1.gif")
pal = os.path.join(out, "_pal.png")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", "palettegen=max_colors=256:stats_mode=full", pal], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", pal, "-lavfi", "paletteuse=dither=sierra2_4a", gif], check=True)
os.remove(pal)
print(json.dumps({"music_sec": round(dur, 1), "gif_kb": os.path.getsize(gif) // 1024}))
