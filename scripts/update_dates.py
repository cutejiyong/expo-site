"""매주 월요일 GitHub Actions가 돌리는 날짜 갱신 스크립트 (표준 라이브러리만 사용).

- 코엑스·킨텍스·세텍 행사 목록에서 data/events.json 행사의 날짜를 확인해 바뀌었으면 고친다.
  2차 출처 기준 '예정' 행사가 전시장 목록에 나오면 '확정'으로 바꾸고 source를 전시장 주소로 바꾼다.
- 전시장 목록에는 있는데 우리 데이터에 없는 행사는 data/candidates.json에 모아 둔다.
  (정기/비정기 판단, 홈페이지·입장권 확인이 필요해서 월 1회 Claude 점검 때 사람이 보듯 정리한다)
- data/popups.json 팝업은 팝가 상세 페이지의 시작·종료일을 다시 확인한다.
- 세 사이트와 팝가 모두 robots.txt에서 이 경로 수집을 허용한다. 벡스코는 막혀 있어 건드리지 않는다.
- 사이트 하나가 실패해도 데이터를 지우지 않고 그 사이트만 건너뛴다.
"""
import datetime as dt
import html
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = "Mozilla/5.0 (compatible; expo-site-updater; +https://cutejiyong.github.io/expo-site/)"
KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
UNTIL = TODAY + dt.timedelta(days=400)
MAX_SHIFT = 60  # 이 날수보다 많이 다르면 같은 행사의 다른 회차로 본다
log = []


def get(url):
    time.sleep(1.0)  # 사이트에 부담 주지 않게 천천히
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def d(s):
    return dt.date(*map(int, re.split(r"[.\-]", s.strip())))


# ---------- 전시장 목록 ----------
def coex():
    out, seen = [], set()
    for page in range(1, 30):
        q = urllib.parse.urlencode({"var_page": page, "search_start_date": TODAY.strftime("%Y.%m.%d"),
                                    "search_end_date": UNTIL.strftime("%Y.%m.%d"), "list_type": "LIST"})
        s = get("https://www.coex.co.kr/event/full-schedules/?" + q)
        items = re.findall(r"<li class='BlogPost-item'>(.*?)</li>", s, re.S)
        if not items:
            break
        new = 0
        for it in items:
            href = re.search(r"href='([^']+)'", it)
            name = re.search(r"BlogEventItemCont-tit'>(.*?)</h4>", it, re.S)
            date = re.search(r"BlogEventItemCont-date'>\s*([\d.]+)\s*-\s*([\d.]+)", it)
            cate = re.search(r"BlogEventItemCont-cate[^']*'>(.*?)</p>", it, re.S)
            hall = re.search(r"BlogEventItemCont-hall'>(.*?)</div>", it, re.S)
            if not (name and date):
                continue
            url = href.group(1).split("?")[0] if href else "https://www.coex.co.kr/event/full-schedules/"
            key = (text(name.group(1)), date.group(1))
            if key in seen:
                continue
            seen.add(key)
            new += 1
            out.append({"venue": "코엑스", "name": key[0], "start": d(date.group(1)), "end": d(date.group(2)),
                        "hall": text(hall.group(1)) if hall else "", "kind": text(cate.group(1)) if cate else "",
                        "url": url})
        if not new:
            break
    return out


def kintex():
    out = []
    for page in range(1, 20):
        q = urllib.parse.urlencode({"pageIndex": page, "pageUnit": 9, "searchStartDt": TODAY.isoformat(),
                                    "searchEndDt": UNTIL.isoformat()})
        s = get("https://www.kintex.com/web/ko/event/list.do?" + q)
        cells = s.split('class="grid-frame-cell')[1:]
        got = 0
        for c in cells:
            name = re.search(r'class="item-subject">(.*?)</div>', c, re.S)
            date = re.search(r'class="item-date">\s*([\d.]+)\s*~\s*([\d.]+)', c)
            seq = re.search(r"fnView\('[^']*',\s*(\d+)\)", c)
            hall = re.search(r'class="item-client">(.*?)</div>', c, re.S)
            kind = re.search(r'class="event-label-ko">(.*?)</span>', c, re.S)
            if not (name and date):
                continue
            got += 1
            out.append({"venue": "킨텍스", "name": text(name.group(1)), "start": d(date.group(1)),
                        "end": d(date.group(2)), "hall": text(hall.group(1)) if hall else "",
                        "kind": text(kind.group(1)) if kind else "",
                        "url": "https://www.kintex.com/web/ko/event/view.do?seq=" + seq.group(1) if seq
                        else "https://www.kintex.com/web/ko/event/list.do"})
        if got < 9:
            break
    return out


def setec():
    out = []
    for page in range(1, 10):
        s = get("https://www.setec.or.kr/front/schedule/list.do?pageIndex=%d" % page)
        lis = re.findall(r"fn_view\('(\d+)'\).*?<strong>(.*?)</strong>.*?기간\s*:\s*([\d\-]+)\s*~\s*([\d\-]+)"
                         r"(?:.*?장소\s*:\s*([^<]*))?", s, re.S)
        if not lis:
            break
        for idx, name, a, b, hall in lis:
            out.append({"venue": "세텍", "name": text(name), "start": d(a), "end": d(b), "hall": text(hall or ""),
                        "kind": "", "url": "https://www.setec.or.kr/front/schedule/view.do?sIdx=" + idx})
        if d(lis[-1][3]) < TODAY:
            break
    return out


# ---------- 이름 맞추기 ----------
def norm(n):
    n = n.lower()
    n = re.sub(r"(19|20)\d\d", " ", n)
    n = re.sub(r"제?\s*\d+\s*(회|th|st|nd|rd)", " ", n)
    n = re.sub(r"\b(v|n)\.?\s*\d+\b", " ", n)
    n = re.sub(r"[^0-9a-z가-힣]+", " ", n)
    return n.split()


def similar(a, b):
    ta, tb = norm(a), norm(b)
    ja, jb = "".join(ta), "".join(tb)
    if not ja or not jb:
        return 0
    if ja == jb or (min(len(ja), len(jb)) >= 4 and (ja in jb or jb in ja)):
        return 1
    sa, sb = set(ta), set(tb)
    return len(sa & sb) / len(sa | sb)


def venue_of(ev):
    for v in ("코엑스", "킨텍스", "세텍"):
        if ev["venue"].startswith(v):
            return v
    return None


def update_events(found):
    path = DATA / "events.json"
    events = json.loads(path.read_text(encoding="utf-8"))
    used = set()
    ok_venues = {f["venue"] for f in found}
    changed = 0
    for ev in events:
        v = venue_of(ev)
        if v not in ok_venues:
            continue
        s0 = d(ev["start"])
        best = None
        for i, f in enumerate(found):
            if f["venue"] != v or similar(ev["name"], f["name"]) < 0.6:
                continue
            gap = abs((f["start"] - s0).days)
            if gap <= MAX_SHIFT and (best is None or gap < best[0]):
                best = (gap, i)
        if best is None:
            continue
        f = found[best[1]]
        used.add(best[1])
        ns, ne = f["start"].isoformat(), f["end"].isoformat()
        if (ns, ne) != (ev["start"], ev["end"]):
            log.append(f"날짜 변경: {ev['name']} {ev['start']}~{ev['end']} → {ns}~{ne} ({v} 목록)")
            ev["start"], ev["end"] = ns, ne
            changed += 1
        if ev.get("status") == "예정":
            ev["status"] = "확정"
            ev["source"] = f["url"]
            log.append(f"확정으로 변경: {ev['name']} ({v} 목록에 올라옴)")
            changed += 1
    if changed:
        write(path, json.dumps(events, ensure_ascii=False, indent=1) + "\n")

    # 새로 보이는 행사 후보
    cpath = DATA / "candidates.json"
    cands = json.loads(cpath.read_text(encoding="utf-8")) if cpath.exists() else []
    known = {(c["venue"], c["name"], c["start"]) for c in cands}
    added = 0
    for i, f in enumerate(found):
        if i in used or f["end"] < TODAY or f["kind"] not in EXHIBIT:
            continue
        if any(venue_of(ev) == f["venue"] and similar(ev["name"], f["name"]) >= 0.6
               and abs((d(ev["start"]) - f["start"]).days) <= MAX_SHIFT for ev in events):
            continue
        k = (f["venue"], f["name"], f["start"].isoformat())
        if k in known:
            continue
        known.add(k)
        cands.append({"name": f["name"], "start": k[2], "end": f["end"].isoformat(), "venue": f["venue"],
                      "hall": f["hall"], "kind": f["kind"], "source": f["url"], "found": TODAY.isoformat()})
        added += 1
    before = len(cands)
    cands = [c for c in cands if d(c["end"]) >= TODAY]
    if added or len(cands) != before or not cpath.exists():
        cands.sort(key=lambda c: (c["start"], c["venue"], c["name"]))
        write(cpath, dumps(cands))
    if added:
        log.append(f"새 행사 후보 {added}개 → data/candidates.json (월 1회 점검 때 정리)")
    return changed


# ---------- 팝업 ----------
def update_popups():
    path = DATA / "popups.json"
    pops = json.loads(path.read_text(encoding="utf-8"))
    changed = 0
    for p in pops:
        if d(p["end"]) < TODAY or "popga.co.kr" not in p.get("source", ""):
            continue
        try:
            s = get(p["source"])
        except Exception as e:  # noqa: BLE001
            log.append(f"팝업 확인 실패(그대로 둠): {p['name']} - {e}")
            continue
        a = re.search(r'"startDate"\s*:\s*"(\d{4}-\d\d-\d\d)', s)
        b = re.search(r'"endDate"\s*:\s*"(\d{4}-\d\d-\d\d)', s)
        if not (a and b):
            continue
        if (a.group(1), b.group(1)) != (p["start"], p["end"]):
            log.append(f"팝업 날짜 변경: {p['name']} {p['start']}~{p['end']} → {a.group(1)}~{b.group(1)}")
            p["start"], p["end"] = a.group(1), b.group(1)
            changed += 1
    if changed:
        write(path, dumps(pops))
    return changed


def write(path, s):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


EXHIBIT = {"Exhibition", "전시회", ""}  # 코엑스 Exhibition, 킨텍스 전시회, 세텍은 구분 없음


def dumps(rows):
    # 기존 파일처럼 한 줄에 한 행사
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"


def main():
    found = []
    for fn in (coex, kintex, setec):
        try:
            got = fn()
            found += got
            print(f"{fn.__name__}: {len(got)}개 읽음")
        except Exception as e:  # noqa: BLE001
            log.append(f"{fn.__name__} 목록 읽기 실패(이번 주는 건너뜀): {e}")
    changed = update_events(found) + update_popups()
    print("\n".join(log) or "바뀐 것 없음")
    summary = ROOT / ".update-summary.txt"
    write(summary, "\n".join(log) + "\n")
    return 0 if changed is not None else 1


if __name__ == "__main__":
    sys.exit(main())
