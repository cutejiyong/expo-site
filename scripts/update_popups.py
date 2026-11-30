"""매일 GitHub Actions가 돌리는 팝업스토어 수집 스크립트 (표준 라이브러리만 사용).

공식 1차 출처 세 곳에서 진행 중이거나 곧 열릴 팝업을 모아 data/popups.json을 새로 만든다.
- 신세계백화점: 지점별 쇼핑정보(/shopping/list.do?storeCd=…)에서 '팝업 스토어'·'OPEN STAGE' 분류만.
- 더현대 서울: 메인의 최신 WEEKLY POP-UP 글(/issue-diary/…).
- 롯데백화점: 지점별 쇼핑정보의 '[Pop-Up]' 하이라이트(/shopnow/cntsList…) 구역만.
세 경로 모두 robots.txt가 허용한다. 롯데 /shpgnews/, 더현대 /api/ 처럼 막힌 경로는 쓰지 않는다.
이름·기간·위치 같은 사실 정보만 가져오고, 소개 문구와 이미지는 가져오지 않는다.

data/popups_manual.json 의 항목(사람이 공식 출처를 확인해 넣은 팝업)은 그대로 합친다.
한 곳이 실패하면 그 출처의 지난 데이터를 남겨 두고 다음 날 다시 시도한다.
"""
import datetime as dt
import html
import json
import pathlib
import re
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = "Mozilla/5.0 (compatible; expo-site-updater; +https://cutejiyong.github.io/expo-site/)"
KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
log = []

# 팝업이 아닌 행사를 거른다 (문화센터 강좌, 학기 모집, 중고·리퍼 행사 등)
EXCLUDE = re.compile(r"문화센터|강좌|학기|수강|중고|리퍼|리세일|아카데미|사은|상품권|카드 혜택|할인 행사")


def get(url):
    time.sleep(1.0)  # 사이트에 부담 주지 않게 천천히
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<br\s*/?>", " ", re.sub(r"<(?!br)[^>]+>", " ", s)))).strip()


def md_date(m, d, y=None):
    """연도가 없으면 오늘 기준 앞뒤 6개월 안에 들도록 연도를 정한다."""
    if y is not None:
        return dt.date(2000 + y if y < 100 else y, m, d)
    best = None
    for yy in (TODAY.year - 1, TODAY.year, TODAY.year + 1):
        c = dt.date(yy, m, d)
        if best is None or abs((c - TODAY).days) < abs((best - TODAY).days):
            best = c
    return best


def parse_range(s):
    """'26.11.20(금) - 26.12.03(목)' / '11.27(금) ~ 12.10(목)' / '11.26(Thu) ~ 12.02(Wed)'"""
    parts = re.findall(r"(?:(\d{2,4})\.)?(\d{1,2})\.(\d{1,2})", s)
    if len(parts) < 2:
        return None
    (y1, m1, d1), (y2, m2, d2) = parts[0], parts[-1]
    a = md_date(int(m1), int(d1), int(y1) if y1 else None)
    b = md_date(int(m2), int(d2), int(y2) if y2 else None)
    if b < a:  # 12.20 ~ 1.3 처럼 해를 넘김
        b = b.replace(year=b.year + 1)
    return a, b


def item(name, a, b, venue, region, area, operator, source):
    return {"name": name, "start": a.isoformat(), "end": b.isoformat(), "venue": venue,
            "region": region, "area": area, "operator": operator, "source": source}


# ---------- 신세계백화점 ----------
SSG_STORES = {  # 점포코드: (지점 이름, 지역)
    "SC00001": ("본점", "서울"), "SC00002": ("강남점", "서울"), "SC00003": ("타임스퀘어점", "서울"),
    "SC00008": ("센텀시티", "부산"), "SC00013": ("대구신세계", "대구"), "SC00060": ("대전신세계 Art & Science", "대전"),
    "SC00006": ("광주신세계", "광주"), "SC00011": ("김해점", "경남"), "SC00005": ("마산점", "경남"),
    "SC00010": ("의정부점", "경기"), "SC00012": ("스타필드 하남점", "경기"), "SC00007": ("사우스시티", "경기"),
    "SC00009": ("천안아산점", "충남"),
}


def shinsegae():
    out = []
    for code, (store, region) in SSG_STORES.items():
        url = f"https://www.shinsegae.com/shopping/list.do?storeCd={code}"
        s = get(url)
        i = s.find("var g_shoppingInfo")
        if i < 0:
            log.append(f"신세계 {store}: 쇼핑정보 데이터를 찾지 못함")
            continue
        info, _ = json.JSONDecoder().raw_decode(s, s.index("{", i))
        for x in info.get("page", []):
            badge = x.get("badge1", "")
            if not re.search(r"팝업|POP|OPEN STAGE", badge, re.I):
                continue
            name = text(x.get("title1", ""))
            rng = parse_range(x.get("expDt", ""))
            if not name or not rng or EXCLUDE.search(name):
                continue
            floor = " ".join(t for t in (x.get("viewNm", "").strip(), x.get("floorNm", "").strip()) if t)
            out.append(item(name, *rng, floor, region, store if "신세계" in store else f"신세계 {store}", "신세계백화점", url))
    return out


# ---------- 더현대 서울 ----------
def thehyundai():
    base = "https://thehyundaiseoul.ehyundai.com"
    home = get(base + "/")
    m = re.search(r'href="(/issue-diary/[0-9a-f-]{36})"[^>]*>(?:(?!</a>).)*?alt="WEEKLY POP-UP"', home, re.S)
    if not m:
        log.append("더현대 서울: 메인에서 WEEKLY POP-UP 글을 찾지 못함")
        return []
    url = base + m.group(1)
    s = get(url).replace('\\"', '"')
    out = []
    found = []
    for m in re.finditer(r'"title":"((?:[^"\\]|\\.)*)","period_text"', s):
        tail = s[m.end():m.end() + 800]
        a = re.search(r'"period_start":"(\d{4}-\d\d-\d\d)"', tail)
        b = re.search(r'"period_end":"(\d{4}-\d\d-\d\d)"', tail)
        pl = re.search(r'"place":"((?:[^"\\]|\\.)*)"', tail)
        if a and b:
            found.append((m.group(1), a.group(1), b.group(1), pl.group(1) if pl else ""))
    seen = set()
    for t, a, b, place in found:
        name = re.sub(r"\s+", " ", t.replace("\\\\n", " ").replace("\\n", " ")).strip()
        if name in seen or EXCLUDE.search(name):
            continue
        seen.add(name)
        out.append(item(name, dt.date.fromisoformat(a), dt.date.fromisoformat(b),
                        place.replace("\\\\n", " ").strip(), "서울", "더현대 서울", "현대백화점", url))
    return out


# ---------- 롯데백화점 ----------
LOTTE_REGION = {"서울지역": "서울", "경기·인천지역": "경기", "부산·경남지역": "부산", "대구·경북지역": "대구",
                "광주·전라지역": "광주", "대전·충청지역": "대전"}


def lotte_branches(page):
    """지점 선택 목록에서 백화점 지점 코드·이름·지역을 읽는다."""
    out, region = [], ""
    for m in re.finditer(r'branch-category">([^<]+)<|data-cstrCd="(\d{4})"[^>]*data-cstrGrpCd="C00110"[^>]*>\s*'
                         r'<button type="button">([^<]+)</button>', page):
        if m.group(1):
            region = m.group(1).strip()
        elif m.group(2):
            out.append((m.group(2), m.group(3).strip(), region))
    seen, uniq = set(), []
    for c in out:
        if c[0] not in seen:
            seen.add(c[0])
            uniq.append(c)
    return uniq


def lotte():
    base = "https://www.lotteshopping.com"
    first = get(base + "/contents/shpgInfo?cstrCd=0002")
    branches = lotte_branches(first)
    if not branches:
        log.append("롯데: 지점 목록을 읽지 못함")
        return []
    out = []
    for code, store, region_raw in branches:
        page = first if code == "0002" else get(f"{base}/contents/shpgInfo?cstrCd={code}")
        m = re.search(r'href="(https://www\.lotteshopping\.com/shopnow/cntsList\?[^"]+)"\s*onclick="[^"]*\[Pop-Up\]', page)
        if not m:
            continue  # 이 지점은 팝업 하이라이트가 없음
        url = html.unescape(m.group(1))
        s = get(url)
        heads = [(m.start(), text(m.group(1))) for m in re.finditer(r"<h[2-4][^>]*>(.*?)</h[2-4]>", s, re.S)]
        idx = next((k for k, (_, t) in enumerate(heads) if "[Pop-Up]" in t), None)
        if idx is None:
            continue
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(s)
        body = s[heads[idx][0]:end]
        region = LOTTE_REGION.get(region_raw, region_raw.replace("지역", "")[:2])
        for li in re.findall(r'<li class="content-item"(.*?)</li>', body, re.S):
            t = re.search(r'class="__title[^"]*"[^>]*>(.*?)</div>', li, re.S)
            info = re.findall(r"<span>(.*?)</span>", re.search(r'class="__info">(.*?)</div>', li, re.S).group(1), re.S) \
                if 'class="__info"' in li else []
            date = re.search(r'class="__date">(.*?)</div>', li, re.S)
            if not (t and date):
                continue
            name = re.sub(r"^\[([^\]]+)\]\s*", r"\1 ", text(t.group(1))).strip()
            rng = parse_range(text(date.group(1)))
            if not rng or EXCLUDE.search(name):
                continue
            where = [text(i) for i in info]
            venue = " ".join(w for w in where[1:] if w) or store
            out.append(item(name, *rng, venue, region, f"롯데 {store}", "롯데백화점", url))
    return out


# ---------- 합치기 ----------
def dumps(rows):
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"


def auto_summary(p):
    """소개글이 아직 없는 팝업용 기본 문장. 수집한 사실(이름·장소·기간)만 쓴다."""
    name = re.sub(r"\s*(Pop-?Up|POP-?UP|팝업 ?스토어|팝업)(\s*Open)?\s*$", "", p["name"], flags=re.I).strip() or p["name"]
    a, b = dt.date.fromisoformat(p["start"]), dt.date.fromisoformat(p["end"])
    days = (b - a).days + 1
    when = "하루만" if days == 1 else f"{b.month}월 {b.day}일까지"
    return f"{name} 팝업이 {p['area']} {p['venue']}에서 {when} 열려요. 자세한 혜택과 운영 시간은 공식 안내에서 확인하세요."


def main():
    path = DATA / "popups.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    manual_path = DATA / "popups_manual.json"
    manual = json.loads(manual_path.read_text(encoding="utf-8")) if manual_path.exists() else []
    notes_path = DATA / "popup_notes.json"
    notes = json.loads(notes_path.read_text(encoding="utf-8")) if notes_path.exists() else {}

    rows = []
    for fn, operator in ((shinsegae, "신세계백화점"), (thehyundai, "현대백화점"), (lotte, "롯데백화점")):
        try:
            got = fn()
            print(f"{fn.__name__}: {len(got)}개")
            rows += got
        except Exception as e:  # noqa: BLE001
            kept = [p for p in old if p.get("operator") == operator]
            log.append(f"{fn.__name__} 실패, 지난 데이터 {len(kept)}개 유지: {e}")
            rows += kept

    rows += manual
    # 지난 팝업은 빼고, 같은 이름·시작일은 하나만
    seen, out = set(), []
    for p in sorted(rows, key=lambda p: (p["start"], p["end"], p["name"])):
        if dt.date.fromisoformat(p["end"]) < TODAY:
            continue
        key = (p["name"], p["start"], p.get("area", ""))
        if key in seen:
            continue
        seen.add(key)
        # 사람이 쓴 소개글(popup_notes.json)이 있으면 그걸, 없으면 사실 정보로 기본 문장을 만든다
        note = notes.get(f"{p['name']}|{p['start']}")
        if note:
            p.update({k: v for k, v in note.items() if k in ("summary", "what", "official")})
            p.pop("summaryAuto", None)
        elif not p.get("summary"):
            p["summary"] = auto_summary(p)
            p["summaryAuto"] = True
        out.append(p)

    new = dumps(out)
    if path.exists() and path.read_text(encoding="utf-8") == new:
        print("바뀐 것 없음")
        return
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    added = {(p["name"], p["start"]) for p in out} - {(p["name"], p["start"]) for p in old}
    summary = [f"팝업 {len(out)}개 (새로 {len(added)}개)"] + log
    (ROOT / ".update-summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
