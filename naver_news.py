#!/usr/bin/env python3
# 네이버 뉴스/블로그/카페 수집기 (NAVER API HUB)
# 실행:  python3 naver_news.py            (기본 주제 전체)
#        python3 naver_news.py comp mat   (특정 주제만)

import html, json, os, re, sys, time, datetime as dt

try:
    import requests
except ImportError:
    sys.exit("requests 가 필요합니다.  pip3 install requests")

CRED = os.path.expanduser("~/.naver_creds.json")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "naver_news.json")
BASE = "https://naverapihub.apigw.ntruss.com"

# 네이버 뉴스 검색은 긴 자연어 질의에 약합니다. 짧은 질의 여러 개로 나눕니다.
TOPICS = {
    "comp": {"label": "경쟁사", "src": "news",
             "q": ["맥스컷", "헬스헬퍼", "비에날씬", "푸드올로지", "콜레올로지",
                   "뉴오리진 다이어트", "바이탈뷰티", "닥터블릿", "푸응 다이어트"]},
    "new":  {"label": "신제품 출시", "src": "news",
             "q": ["건강기능식품 출시", "건기식 신제품", "이너뷰티 출시",
                   "유산균 출시", "다이어트 건기식 출시"]},
    "ind":  {"label": "이너뷰티·다이어트 업계", "src": "news",
             "q": ["건강기능식품 시장", "이너뷰티 시장", "다이어트 보조제",
                   "건기식 편의점", "건기식 ODM"]},
    "mat":  {"label": "개별인정형 원료", "src": "news",
             "q": ["개별인정형 원료", "기능성 원료 인정", "식약처 건강기능식품 인정"]},
    "reg":  {"label": "규제·행정", "src": "news",
             "q": ["식약처 건강기능식품 점검", "건강기능식품 표시광고", "기능성 표시 식품"]},
    "chan": {"label": "채널·플랫폼", "src": "news",
             "q": ["건강기능식품 편의점", "올리브영 건강기능식품", "건기식 팝업스토어",
                   "무신사 뷰티 건강"]},
    "trend":{"label": "마케팅·소비자 트렌드", "src": "news",
             "q": ["Z세대 소비 트렌드", "건강기능식품 소비자 조사", "이너뷰티 마케팅",
                   "건기식 인플루언서 마케팅"]},
}
# 경쟁사 질의는 대시보드에서 바꿉니다.
# 워크플로가 요청 내용을 request.txt 에 그대로 적어 둡니다. 해석은 여기서 합니다.
# 설정을 더 늘리고 싶으면 이 함수만 고치면 됩니다. 워크플로는 건드릴 필요가 없습니다.
def ask(key, default=None):
    """request.txt 에서 '키: 값' 한 줄을 읽습니다."""
    path = os.path.join(HERE, "request.txt")
    if not os.path.exists(path):
        return default
    for line in open(path, encoding="utf-8", errors="replace"):
        head, sep, tail = line.partition(":")
        if sep and head.strip() == key:
            v = tail.strip()
            if v:
                return v
    return default


def ask_list(key, limit=20):
    v = ask(key) or os.environ.get(key.upper().replace(" ", "_"), "")
    out, seen = [], set()
    for x in v.split(","):
        x = re.sub(r"[^가-힣A-Za-z0-9 ._-]", "", x).strip()
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    return out[:limit]


_qs = ask_list("뉴스키워드")
if _qs:
    TOPICS["comp"]["q"] = _qs
    print("경쟁사 질의를 요청값으로 교체: " + ", ".join(_qs))
else:
    print("경쟁사 질의: 스크립트 기본값")

DAYS = 21          # 이 일수 안의 기사만 채택
PER_QUERY = 20     # 질의당 가져올 건수

TAG = re.compile(r"<[^>]+>")


def creds():
    if os.environ.get("NCP_KEY_ID") and os.environ.get("NCP_KEY"):
        # GitHub Actions 등 CI 환경: 시크릿을 환경변수로 받는다
        c = {"ncp_key_id": os.environ["NCP_KEY_ID"], "ncp_key": os.environ["NCP_KEY"]}
        for k in ("searchad_api_key", "searchad_secret", "customer_id"):
            if os.environ.get(k.upper()):
                c[k] = os.environ[k.upper()]
        return c
    if not os.path.exists(CRED):
        sys.exit("자격증명이 없습니다. " + CRED + " 또는 환경변수 NCP_KEY_ID / NCP_KEY 를 설정하세요.")
    c = json.load(open(CRED, encoding="utf-8"))
    for k in ("ncp_key_id", "ncp_key"):
        if not c.get(k):
            sys.exit("자격증명에 " + k + " 가 비어 있습니다.")
    return c


def clean(t):
    return html.unescape(TAG.sub("", t or "")).strip()


def get(c, path, params, tries=3):
    h = {"X-NCP-APIGW-API-KEY-ID": c["ncp_key_id"],
         "X-NCP-APIGW-API-KEY": c["ncp_key"]}
    last = None
    for i in range(tries):
        try:
            r = requests.get(BASE + path, headers=h, params=params, timeout=25)
        except Exception as ex:
            last = {"error": "network", "detail": str(ex)[:200]}
        else:
            if r.status_code == 200:
                return r.json()
            last = {"error": r.status_code, "detail": r.text[:250]}
            if r.status_code in (400, 404):
                break
        time.sleep(1.5 * (i + 1))
    return last


def parse_date(s):
    # 뉴스: 'Mon, 01 Dec 2026 09:00:00 +0900'
    for fmt in ("%a, %d %b %Y %H:%M:%S %z",):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except Exception:
            pass
    return None


def source_of(link, orig):
    if orig and "news.naver.com" not in orig:
        m = re.match(r"https?://(?:www\.)?([^/]+)", orig)
        if m:
            return m.group(1)
    return "네이버뉴스" if "naver.com" in (link or "") else ""


def main():
    want = [a for a in sys.argv[1:] if a in TOPICS] or list(TOPICS.keys())
    c = creds()
    today = dt.date.today()
    floor = today - dt.timedelta(days=DAYS)

    out = {"collected_at": today.isoformat(), "window_days": DAYS,
           "source": "NAVER API HUB 뉴스 검색", "topics": {}, "errors": []}
    seen = {}

    for tid in want:
        t = TOPICS[tid]
        print("\n[%s] %s" % (tid, t["label"]), file=sys.stderr)
        rows = []
        for q in t["q"]:
            r = get(c, "/search/v1/news",
                    {"query": q, "display": PER_QUERY, "sort": "date"})
            if isinstance(r, dict) and "error" in r:
                print("   %-18s 실패 %s" % (q, r), file=sys.stderr)
                out["errors"].append({"topic": tid, "query": q, "error": r})
                continue
            items = r.get("items", [])
            kept = 0
            for it in items:
                d = parse_date(it.get("pubDate", ""))
                if not d or d < floor:
                    continue
                link = it.get("link") or ""
                key = re.sub(r"\W+", "", clean(it.get("title", "")))[:40]
                if key in seen:
                    continue
                seen[key] = 1
                rows.append({"title": clean(it.get("title")),
                             "body": clean(it.get("description")),
                             "date": d.isoformat(), "link": link,
                             "src": source_of(link, it.get("originallink")),
                             "query": q})
                kept += 1
            print("   %-18s %2d건 중 %2d건 채택" % (q, len(items), kept), file=sys.stderr)
            time.sleep(0.25)
        rows.sort(key=lambda x: x["date"], reverse=True)
        out["topics"][tid] = {"label": t["label"], "queries": t["q"], "items": rows}
        print("   소계 %d건" % len(rows), file=sys.stderr)

    total = sum(len(v["items"]) for v in out["topics"].values())
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n최근 %d일 %d건 저장: %s" % (DAYS, total, OUT))
    if out["errors"]:
        print("실패한 질의 %d건이 있습니다." % len(out["errors"]))


if __name__ == "__main__":
    main()
