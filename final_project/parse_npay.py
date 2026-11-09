"""Npay 증권 종목 메인 페이지(item/main.naver) HTML 한 장을 한 행(dict)으로 읽는다.

사용:
    python parse_npay.py 001270.html            # 한 파일 확인
    from parse_npay import parse_file, parse_folder
"""
import re
import sys
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup


def _num(text):
    """'55,000' / '-8.33%' / '5,703' -> float. 변환 불가면 None."""
    if text is None:
        return None
    t = re.sub(r"[^\d.\-+]", "", str(text))
    if t in ("", "-", "+", "."):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def _blind(em):
    """숫자가 이미지 스프라이트로 그려져 있어, 접근성용 blind 텍스트를 읽는다."""
    if em is None:
        return None
    b = em.select_one("span.blind")
    return _num(b.get_text()) if b else _num(em.get_text())


def parse_html(html, source=""):
    soup = BeautifulSoup(html, "lxml")
    row = {"source": source}

    # 1) 종목명·코드·시장·기준일
    title = soup.title.get_text(strip=True) if soup.title else ""
    row["name"] = title.split(":")[0].strip() or None
    m = re.search(r"code=(\d{6})", html)
    row["code"] = m.group(1) if m else None
    desc = soup.select_one("div.description")
    d = re.search(r"(\d{4})\.(\d{2})\.(\d{2})", desc.get_text(" ", strip=True)) if desc else None
    row["date"] = f"{d.group(1)}-{d.group(2)}-{d.group(3)}" if d else None
    dl = soup.select_one("dl.blind")
    dltxt = dl.get_text(" ", strip=True) if dl else ""
    mk = re.search(r"종목코드\s*\d{6}\s*(코스피|코스닥|코넥스)", dltxt)
    row["market"] = mk.group(1) if mk else None
    row["asof"] = re.sub(r"\s+", " ", dltxt.split("종목명")[0]).strip() or None

    # 2) 현재가(종가)·전일가·등락률
    nt = soup.select_one("p.no_today")
    row["close"] = _blind(nt.select_one("em")) if nt else None
    mc = re.search(r"전일대비\s*(상승|하락|보합)\s*([\d,]+)", dltxt)
    mp = re.search(r"([\d.]+)\s*퍼센트", dltxt)
    if mc and mp:
        sign = {"상승": 1, "하락": -1, "보합": 0}[mc.group(1)]
        row["chg"] = sign * _num(mc.group(2))
        row["chg_pct"] = sign * _num(mp.group(1))
    mprev = re.search(r"전일가\s*([\d,]+)", dltxt)
    row["prev_close"] = _num(mprev.group(1)) if mprev else None

    # 3) 시고저·거래량·거래대금(백만원) — 첫 번째 '주요 시세' 표(KRX)
    t = soup.find("table", summary=re.compile("주요 시세"))
    if t:
        for td in t.find_all("td"):
            label = td.select_one("span.sptxt")
            em = td.select_one("em")
            if not label or em is None:
                continue
            key = {"전일": "prev_close2", "시가": "open", "고가": "high",
                   "저가": "low", "거래량": "volume", "거래대금": "value_mn"}.get(
                label.get_text(strip=True).replace("(", ""))
            if key:
                row[key] = _blind(em)
            for lim, k in (("상한가", "upper_limit"), ("하한가", "lower_limit")):
                if lim in td.get_text():
                    ems = td.select("em")
                    row[k] = _blind(ems[-1])
    row.setdefault("value_mn", None)
    mv = re.search(r"거래대금\s*([\d,]+)\s*백만", dltxt)
    if mv:
        row["value_mn"] = _num(mv.group(1))

    # 4) 시가총액·순위·상장주식수
    t = soup.find("table", summary="시가총액 정보")
    if t:
        txt = t.get_text(" ", strip=True)
        m1 = re.search(r"시가총액\s*([\d,]+)\s*억원", txt)
        m2 = re.search(r"시가총액순위\s*(코스피|코스닥|코넥스)\s*([\d,]+)\s*위", txt)
        m3 = re.search(r"상장주식수\s*([\d,]+)", txt)
        row["mktcap_eok"] = _num(m1.group(1)) if m1 else None
        row["mktcap_rank"] = _num(m2.group(2)) if m2 else None
        row["shares"] = _num(m3.group(1)) if m3 else None

    # 5) 업종(이름·번호) — 재분류 추적용
    a = soup.select_one('a[href*="sise_group_detail.naver?type=upjong"]')
    if a:
        row["sector"] = a.get_text(strip=True)
        ms = re.search(r"no=(\d+)", a["href"])
        row["sector_no"] = int(ms.group(1)) if ms else None
    ts = soup.find("table", summary=re.compile("동일업종 PER"))
    if ts:
        mg = re.search(r"동일업종 등락률\s*([\-+]?[\d.]+)%", ts.get_text(" ", strip=True))
        row["sector_chg_pct"] = _num(mg.group(1)) if mg else None

    # 6) 외국인·기관 순매매 (최근 6거래일, 길게 이어 붙이기용)
    t = soup.find("table", summary=re.compile("외국인 기관 정보"))
    flows = []
    if t:
        for tr in t.find_all("tr"):
            c = [x.get_text(" ", strip=True) for x in tr.find_all(["th", "td"])]
            if len(c) == 5 and re.match(r"\d{2}/\d{2}", c[0]):
                flows.append({"md": c[0], "close": _num(c[1]),
                              "foreign_net": _num(c[3]), "inst_net": _num(c[4])})
    row["flows"] = flows
    return row


def parse_file(path):
    path = Path(path)
    html = path.read_text(encoding="utf-8", errors="replace")
    return parse_html(html, source=str(path))


def parse_folder(folder, pattern="**/*.html"):
    """폴더 전체를 읽고 (성공 표, 실패 목록)을 돌려준다. 읽지 못한 파일을 숨기지 않는다."""
    rows, failed = [], []
    for p in sorted(Path(folder).glob(pattern)):
        try:
            r = parse_file(p)
            if r.get("code") is None or r.get("close") is None:
                failed.append((str(p), "필수 필드 없음"))
            else:
                rows.append(r)
        except Exception as e:  # noqa: BLE001
            failed.append((str(p), repr(e)))
    df = pd.DataFrame([{k: v for k, v in r.items() if k != "flows"} for r in rows])
    return df, failed


if __name__ == "__main__":
    r = parse_file(sys.argv[1])
    flows = r.pop("flows")
    for k, v in r.items():
        print(f"{k:14s} {v}")
    print("flows:", flows)
