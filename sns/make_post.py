"""더빌드탑 SNS 게시물 생성기
사용법: python3 sns/make_post.py post.json out
결과: out/card_1.png ~ card_N.png (1080x1350), out/short.mp4 (1080x1920)
photo 카드의 img 는 저장소 맨 위 기준 파일 이름(예: case-bath-1.jpg) 또는 절대 경로."""
import json, sys, os, subprocess, asyncio, html, base64, shutil
from playwright.async_api import async_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAND = {"site": "thebuildtop.github.io", "phone": "010-5467-9349"}
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100%;height:100%}
body{background:#1F1E1C;color:#F6F2EB;font-family:'Noto Sans CJK KR',sans-serif;word-break:keep-all}
.c{position:relative;width:100%;height:100%;padding:96px 88px;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden}
.c.v{padding:180px 88px 200px}
.bg{position:absolute;inset:0;background:linear-gradient(115deg,transparent 40%,rgba(255,255,255,.05) 41%,transparent 43%),linear-gradient(62deg,transparent 55%,rgba(255,255,255,.04) 56%,transparent 58%),linear-gradient(160deg,#2a2826,#151413)}
.brass{position:absolute;left:88px;right:88px;height:6px;background:linear-gradient(100deg,#6b5230,#c3a063 45%,#8a6a3a)}
.top{position:relative;display:flex;justify-content:space-between;font-size:30px;letter-spacing:.12em;color:#C9A468;font-weight:700}
.mid{position:relative;display:flex;flex-direction:column;gap:44px}
h1{font-family:'Noto Serif CJK KR','Noto Sans CJK KR',serif;font-weight:700;font-size:92px;line-height:1.25}
h2{font-family:'Noto Serif CJK KR','Noto Sans CJK KR',serif;font-weight:700;font-size:70px;line-height:1.3}
p.b{font-size:40px;line-height:1.6;color:#D6CFC3}
ol{list-style:none;display:flex;flex-direction:column;gap:26px}
li{display:grid;grid-template-columns:84px 1fr;gap:20px;align-items:baseline;font-size:42px;line-height:1.45;padding-bottom:22px;border-bottom:1px solid #3A3631}
li b{font-family:'Noto Serif CJK KR',serif;color:#C9A468;font-size:48px}
.foot{position:relative;display:flex;justify-content:space-between;align-items:end;font-size:30px;color:#B9B2A6}
.foot .logo{font-family:'Noto Serif CJK KR',serif;font-size:40px;color:#F6F2EB;font-weight:700}
.cta{font-size:46px;line-height:1.55;color:#F6F2EB}
.pill{display:inline-block;padding:18px 34px;border:2px solid #C9A468;color:#C9A468;font-size:40px;font-weight:700;border-radius:4px}
"""


def img_src(path):
    if not os.path.isabs(path):
        path = os.path.join(REPO, path)
    ext = os.path.splitext(path)[1].lower()
    mime = {".png": "image/png", ".webp": "image/webp"}.get(ext, "image/jpeg")
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def card_html(card, i, n, eyebrow, vertical):
    k = card.get("kind", "text"); e = html.escape
    v = " v" if vertical else ""
    if k == "photo":
        src = img_src(card["img"])
        return (f'<style>{CSS}</style><div class="c{v}">'
                f'<div class="bg" style="background:linear-gradient(180deg,rgba(15,14,13,.55),rgba(15,14,13,.15) 40%,rgba(15,14,13,.85)),url({src}) center/cover"></div>'
                f'<div class="top"><span>{e(eyebrow)}</span><span>{i} / {n}</span></div>'
                f'<div class="mid" style="margin-top:auto;margin-bottom:64px"><h2>{e(card["title"])}</h2><p class="b">{e(card.get("body",""))}</p></div>'
                f'<div class="foot"><span class="logo">더빌드탑</span><span>실내외 인테리어</span></div></div>')
    if k == "cover":
        mid = f'<h1>{card["title"]}</h1><p class="b">{e(card.get("body",""))}</p>'
    elif k == "steps":
        lis = "".join(f'<li><b>{j+1}</b><span>{e(t)}</span></li>' for j, t in enumerate(card["items"]))
        mid = f'<h2>{e(card["title"])}</h2><ol>{lis}</ol>'
    elif k == "cta":
        mid = (f'<h2>{e(card["title"])}</h2><p class="cta">{e(card.get("body",""))}</p>'
               f'<div style="display:flex;flex-direction:column;gap:20px"><span class="pill">{BRAND["site"]}</span>'
               f'<span class="pill">상담 {BRAND["phone"]}</span></div>')
    else:
        mid = f'<h2>{e(card["title"])}</h2><p class="b">{e(card.get("body",""))}</p>'
    brass = "top:0" if i == 1 else "bottom:0"
    return (f'<style>{CSS}</style><div class="c{v}"><div class="bg"></div>'
            f'<div class="brass" style="{brass}"></div>'
            f'<div class="top"><span>{e(eyebrow)}</span><span>{i} / {n}</span></div>'
            f'<div class="mid">{mid}</div>'
            f'<div class="foot"><span class="logo">더빌드탑</span><span>실내외 인테리어</span></div></div>')


async def render(post, out):
    cards = post["cards"]; n = len(cards)
    chrome = shutil.which("google-chrome") or ("/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None)
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch())
        for vertical, (w, h), pre in [(False, (1080, 1350), "card"), (True, (1080, 1920), "v")]:
            pg = await b.new_page(viewport={"width": w, "height": h})
            for i, c in enumerate(cards, 1):
                await pg.set_content(card_html(c, i, n, post["eyebrow"], vertical))
                await pg.wait_for_timeout(400)
                await pg.screenshot(path=os.path.join(out, f"{pre}_{i}.png"))
            await pg.close()
        await b.close()


def make_video(out, n, sec=3.6, fade=0.5):
    inputs = []
    for i in range(1, n + 1):
        inputs += ["-i", os.path.join(out, f"v_{i}.png")]
    parts = [f"[{i}:v]scale=1080:1920,zoompan=z='min(zoom+0.0006,1.04)':d={int(sec*30)}:s=1080x1920:fps=30,format=yuv420p,setsar=1[s{i}]" for i in range(n)]
    last = "[s0]"; offset = sec - fade
    for i in range(1, n):
        parts.append(f"{last}[s{i}]xfade=transition=fade:duration={fade}:offset={offset:.2f}[x{i}]")
        last = f"[x{i}]"; offset += sec - fade
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(parts), "-map", last,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    os.path.join(out, "short.mp4")], check=True)
    for i in range(1, n + 1):
        os.remove(os.path.join(out, f"v_{i}.png"))


if __name__ == "__main__":
    post = json.load(open(sys.argv[1], encoding="utf8")); out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    asyncio.run(render(post, out)); make_video(out, len(post["cards"])); print("done", out)
