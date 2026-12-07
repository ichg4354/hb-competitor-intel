#!/usr/bin/env python3
# 마케팅·소비자 트렌드 리포트 수집기
#
# 대학내일20대연구소(20slab.org)의 공개 리포트 목록을 읽어 제목, 발행일,
# 공개 여부, 요약, 목차를 모읍니다. robots.txt 에서 /Report 와 /Archives 는
# 허용돼 있습니다(2026-12-07 확인). 뷰어 안의 본문 PDF 는 가져오지 않습니다.
#
# 한국건강기능식품협회는 목록의 VIEW 링크가 전부 '#' 라 개별 주소가 없고
# 자바스크립트로 열립니다. 안정적으로 긁을 수 없어 대상에서 뺐습니다.

import html, json, os, re, sys, time, datetime as dt

try:
    import requests
except ImportError:
    sys.exit("requests 가 필요합니다.  pip install requests")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "trend_sources.json")

BASE = "https://www.20slab.org"
LIST = BASE + "/Report"
UA = "hb-competitor-intel/1.0 (internal market research monitor)"

DAYS = 120          # 이 일수 안에 나온 것만
MAX_DETAIL = 14     # 상세를 열어볼 최대 개수

TAG = re.compile(r"<[^>]+>")
DATE = re.compile(r"(20\d\d)[.\-/](\d{1,2})[.\-/](\d{1,2})")


def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers={"User-Agent": UA,
                                           "Accept-Language": "ko"}, timeout=25)
        except Exception as ex:
            last = "network: %s" % str(ex)[:120]
        else:
            if r.status_code == 200:
                r.encoding = r.encoding or "utf-8"
                return r.text, None
            last = "HTTP %d" % r.status_code
            if r.status_code in (403, 404):
                break
        time.sleep(1.5 * (i + 1))
    return None, last


def text_of(s):
    return html.unescape(TAG.sub(" ", s or "")).replace("\xa0", " ")


def squeeze(s):
    return re.sub(r"\s+", " ", s or "").strip()


def meta(doc, prop):
    m = re.search(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]*content=["\']([^"\']*)'
                  % re.escape(prop), doc, re.I)
    if m:
        return squeeze(html.unescape(m.group(1)))
    m = re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:property|name)=["\']%s["\']'
                  % re.escape(prop), doc, re.I)
    return squeeze(html.unescape(m.group(1))) if m else ""


def access_of(doc):
    plain = text_of(doc)
    if re.search(r"\d{1,3},\d{3}\s*원", plain):
        return "유료"
    if "멤버십 전용" in plain:
        return "멤버십(무료 열람 가능할 수 있음)"
    if "무료" in plain:
        return "무료"
    return "확인 필요"


def toc_of(doc):
    """주요 목차 / 주요 내용 블록을 뽑아봅니다. 없으면 빈 문자열."""
    plain = squeeze(text_of(doc))
    for key in ("주요 목차", "주요 내용", "목차"):
        i = plain.find(key)
        if i >= 0:
            chunk = plain[i + len(key): i + len(key) + 320]
            chunk = re.split(r"(자료 개요|분석 방법|조사 방법|관련 콘텐츠|보고서 열람)", chunk)[0]
            return squeeze(chunk.lstrip(": ").strip())
    return ""


def main():
    today = dt.date.today()
    floor = today - dt.timedelta(days=DAYS)
    out = {"collected_at": today.isoformat(), "window_days": DAYS,
           "source": "대학내일20대연구소 20slab.org",
           "note": "뷰어 안의 리포트 본문은 가져오지 않습니다. 제목·발행일·요약·목차만 모읍니다.",
           "reports": [], "errors": []}

    doc, err = get(LIST)
    if doc is None:
        out["errors"].append({"url": LIST, "error": err})
        json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("목록을 못 읽었습니다: %s" % err, file=sys.stderr)
        return

    ids = []
    for m in re.finditer(r"/Archives/(\d+)", doc):
        if m.group(1) not in ids:
            ids.append(m.group(1))
    print("목록에서 리포트 %d건 발견" % len(ids), file=sys.stderr)
    if not ids:
        out["errors"].append({"url": LIST, "error": "Archives 링크를 못 찾음. 구조가 바뀌었을 수 있습니다"})

    for rid in ids[:MAX_DETAIL]:
        url = BASE + "/Archives/" + rid
        d, e = get(url)
        if d is None:
            out["errors"].append({"url": url, "error": e})
            print("  %s 실패 %s" % (rid, e), file=sys.stderr)
            time.sleep(1.0)
            continue

        title = meta(d, "og:title") or squeeze(text_of(
            (re.search(r"<title[^>]*>(.*?)</title>", d, re.S | re.I) or
             re.match("", "")).group(1) if re.search(r"<title", d, re.I) else ""))
        title = re.sub(r"\s*\|\s*대학내일20대연구소\s*$", "", title or "").strip()
        desc = meta(d, "og:description")
        plain = squeeze(text_of(d))
        dates = DATE.findall(plain)
        pub = ""
        if dates:
            y, mo, da = dates[0]
            try:
                pub = dt.date(int(y), int(mo), int(da)).isoformat()
            except ValueError:
                pub = ""

        rec = {"id": rid, "url": url, "title": title, "date": pub,
               "access": access_of(d), "summary": desc, "toc": toc_of(d)}
        if pub and pub < floor.isoformat():
            print("  %s %s (기간 밖, 건너뜀)" % (pub, title[:30]), file=sys.stderr)
        else:
            out["reports"].append(rec)
            print("  %s [%s] %s" % (pub or "날짜?", rec["access"], title[:40]), file=sys.stderr)
        time.sleep(1.0)      # 예의상 간격

    out["reports"].sort(key=lambda x: x["date"] or "", reverse=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n최근 %d일 %d건 저장: %s" % (DAYS, len(out["reports"]), OUT))
    if out["errors"]:
        print("실패 %d건" % len(out["errors"]))


if __name__ == "__main__":
    main()
