"""이번 회차 계획을 계산해 JSON으로 출력합니다.
사용법: python3 sns/plan.py [YYYY-MM-DD]   (날짜를 빼면 오늘, 서울 시각)
- 회차 n: 2026-11-06(금)을 02회로, 이후 화·금마다 1씩 증가
- 짝수 회차이고 홈페이지(index.html)에 사진 있는 시공 사례가 있으면 → 시공 사례 게시물
- 그 밖에는 → 공정 팁 게시물 (topics.json 의 2~32번을 순환)"""
import sys, os, re, json, datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = datetime.date(2026, 11, 6)  # 02회


def today_seoul():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date()


def round_no(d):
    n, cur = 2, START
    while cur < d:
        cur += datetime.timedelta(days=1)
        if cur.weekday() in (1, 4):  # 화, 금
            n += 1
    return n


def load_cases():
    src = open(os.path.join(REPO, "index.html"), encoding="utf8").read()
    m = re.search(r"window\.CASES\s*=\s*\[(.*?)\n\];", src, re.S)
    if not m:
        return []
    cases = []
    for blk in re.finditer(r"\{(.*?)\}", m.group(1), re.S):
        b = blk.group(1)
        get = lambda k: (re.search(k + r'\s*:\s*"([^"]*)"', b) or [None, ""])[1]
        imgs = re.findall(r'"([^"]+\.(?:jpe?g|png|webp))"', (re.search(r"imgs\s*:\s*\[(.*?)\]", b, re.S) or [None, ""])[1])
        imgs = [i for i in imgs if os.path.exists(os.path.join(REPO, i))]
        if imgs:
            cases.append({"title": get("title"), "type": get("type"), "desc": get("desc"), "imgs": imgs})
    return cases


if __name__ == "__main__":
    d = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else today_seoul()
    n = round_no(d)
    topics = json.load(open(os.path.join(REPO, "sns", "topics.json"), encoding="utf8"))
    cases = load_cases()
    plan = {"date": d.isoformat(), "no": n, "lap": (n - 2) // 31 + 1}
    if n % 2 == 0 and cases:
        c = cases[(n // 2) % len(cases)]
        plan.update(mode="case", eyebrow="더빌드탑 시공 사례", case=c)
    else:
        t = ((n - 2) % 31) + 2
        plan.update(mode="tip", eyebrow=f"더빌드탑 공정 노트 {n:02d}", topic=topics[t - 1])
    print(json.dumps(plan, ensure_ascii=False, indent=2))
