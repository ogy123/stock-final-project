"""전체 날짜 읽기: 원본 HTML에서 필요한 값만 뽑아 작은 표로 저장하고, 읽은 범위·결함 후보를 집계한다.

실행:   python3 extract_all.py
(테스트로 일부만:  python3 extract_all.py 50   -> 50일마다 하루씩만)

만들어지는 것
  stock_daily.csv   날짜·종목별 값 (큰 파일. GitHub에는 올리지 않는다)
  failed_files.csv  읽지 못한 파일 목록
  read_report.txt   종목 수, 행 수, 기간, 못 읽은 부분, 결함 후보 요약 (GitHub에 올려도 됨)
원본 HTML은 읽기만 하고 복사하지 않는다.
"""
import csv
import os
import re
import sys
import time
from collections import Counter, defaultdict

ROOT = os.getenv("STOCK_ARCHIVE_DIR", "/mnt/data/stock")
STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 1

RE_DL = re.compile(r'<dl class="blind">(.*?)</dl>', re.S)
RE_TAG = re.compile(r"<[^>]+>")
RE_CLOSE = re.compile(r"현재가\s*([\d,]+)")
RE_PREV = re.compile(r"전일가\s*([\d,]+)")
RE_VOL = re.compile(r"거래량\s*([\d,]+)")
RE_PCODE = re.compile(r"종목코드\s*([0-9A-Z]{6})")
RE_NAME = re.compile(r"종목명\s*(.+?)\s*종목코드")
RE_ETF = re.compile(r"^(KODEX|TIGER|ACE|SOL|RISE|KBSTAR|HANARO|ARIRANG|PLUS|KOSEF|TIMEFOLIO|WON|BNK|HK|파워|마이티|KIWOOM|1Q|UNICORN|TRUSTON|ITF|KoAct|히어로즈|FOCUS|TREX|KCGI|DAISHIN)|ETF|ETN")
RE_PREF = re.compile(r"우[A-C]?(\(전환\))?$")


def guess_kind(name):
    """이름으로 종류를 추정한다(확정 아님)."""
    if not name:
        return "이름없음"
    if RE_ETF.search(name):
        return "ETF/ETN(추정)"
    if "스팩" in name:
        return "스팩(추정)"
    if RE_PREF.search(name):
        return "우선주(추정)"
    return "보통주(추정)"

RE_MARKET = re.compile(r"종목코드\s*[0-9A-Z]{6}\s*(코스피|코스닥|코넥스)")
RE_SECTOR = re.compile(r'type=upjong&(?:amp;)?no=(\d+)">([^<]+)</a>')
RE_NUM = re.compile(r"([\d,]+)")
RE_FCODE = re.compile(r"([0-9A-Z]{6})\.html$")


def num(x):
    return float(x.replace(",", ""))


def read_one(path):
    """dict를 돌려준다. 핵심값(종가·전일가)이 없으면 None."""
    with open(path, encoding="utf-8", errors="replace") as f:
        s = f.read()
    m = RE_DL.search(s)
    if not m:
        return None
    t = RE_TAG.sub(" ", m.group(1))
    c, p = RE_CLOSE.search(t), RE_PREV.search(t)
    if not c or not p:
        return None
    close, prev = num(c.group(1)), num(p.group(1))
    if close <= 0 or prev <= 0:
        return None
    r = {"close": close, "prev_close": prev}
    v = RE_VOL.search(t)
    r["volume"] = num(v.group(1)) if v else ""
    nm = RE_NAME.search(t)
    r["name"] = nm.group(1).strip() if nm else ""
    pc = RE_PCODE.search(t)
    r["page_code"] = pc.group(1) if pc else ""
    mk = RE_MARKET.search(t)
    r["market"] = mk.group(1) if mk else ""
    sec = RE_SECTOR.search(s)
    r["sector_no"] = sec.group(1) if sec else ""
    r["sector"] = sec.group(2).strip() if sec else ""
    i = s.find('summary="시가총액 정보"')
    cap = shares = ""
    if i >= 0:
        tt = RE_TAG.sub(" ", s[i:i + 6000])
        mc_jo = re.search(r"시가총액\s*([\d,]+)\s*조\s*([\d,]+)\s*억원", tt)
        mc_eok = re.search(r"시가총액\s*([\d,]+)\s*억원", tt)
        ms = re.search(r"상장주식수\s*([\d,]+)", tt)
        if mc_jo:
            cap = num(mc_jo.group(1)) * 10000 + num(mc_jo.group(2))
        elif mc_eok:
            cap = num(mc_eok.group(1))
        else:
            cap = ""
        shares = num(ms.group(1)) if ms else ""
    r["mktcap_eok"], r["shares"] = cap, shares
    return r


dates = sorted(d for d in os.listdir(ROOT) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d))
picked = dates[::STEP]
print(f"날짜 폴더 {len(dates)}개 ({dates[0]} ~ {dates[-1]}), 이 중 {len(picked)}일을 읽습니다.")

FIELDS = ["date", "code", "name", "kind", "market", "sector_no", "sector", "close", "prev_close",
          "volume", "mktcap_eok", "shares"]
n_ok = n_fail = n_dup = n_codemis = n_extreme = 0
per_date = {}
first_seen, last_seen = {}, {}
sectors_of = defaultdict(set)
sector_name = {}
shares_rng = {}
missing = Counter()
kind_of = {}
rows_by_kind = Counter()
secmiss_by_kind = Counter()
fail_reason = Counter()
fail_by_ym = Counter()
seen_pairs = set()
t0 = time.time()

with open("stock_daily.csv", "w", newline="", encoding="utf-8-sig") as fo, \
        open("failed_files.csv", "w", newline="", encoding="utf-8-sig") as ff:
    w = csv.DictWriter(fo, fieldnames=FIELDS)
    w.writeheader()
    wf = csv.writer(ff)
    wf.writerow(["date", "file", "reason"])
    for k, d in enumerate(picked, 1):
        folder = os.path.join(ROOT, d)
        cnt = 0
        for fn in os.listdir(folder):
            if not fn.endswith(".html"):
                continue
            try:
                r = read_one(os.path.join(folder, fn))
            except Exception as e:  # noqa: BLE001
                r = None
                wf.writerow([d, fn, repr(e)[:80]])
                n_fail += 1
                fail_reason["오류"] += 1
                fail_by_ym[d[:7]] += 1
                continue
            if r is None:
                wf.writerow([d, fn, "핵심값 없음"])
                n_fail += 1
                fail_reason["핵심값 없음(종가·전일가)"] += 1
                fail_by_ym[d[:7]] += 1
                continue
            fc = RE_FCODE.search(fn)
            code = fc.group(1) if fc else r["page_code"]
            if not code:
                wf.writerow([d, fn, "종목코드 없음"])
                n_fail += 1
                fail_reason["종목코드 없음"] += 1
                fail_by_ym[d[:7]] += 1
                continue
            if r["page_code"] and r["page_code"] != code:
                n_codemis += 1
            if (d, code) in seen_pairs:
                n_dup += 1
                continue
            seen_pairs.add((d, code))
            n_ok += 1
            cnt += 1
            kind = guess_kind(r["name"])
            kind_of[code] = kind
            rows_by_kind[kind] += 1
            if r["sector"] == "":
                secmiss_by_kind[kind] += 1
            ret = r["close"] / r["prev_close"] - 1
            if abs(ret) > 0.31:
                n_extreme += 1
            for key in ("market", "sector", "mktcap_eok", "shares", "volume"):
                if r[key] == "":
                    missing[key] += 1
            if code not in first_seen:
                first_seen[code] = d
            last_seen[code] = d
            if r["sector_no"]:
                sectors_of[code].add(r["sector_no"])
                sector_name[r["sector_no"]] = r["sector"]
            if r["shares"] != "":
                lo, hi = shares_rng.get(code, (r["shares"], r["shares"]))
                shares_rng[code] = (min(lo, r["shares"]), max(hi, r["shares"]))
            row = {"date": d, "code": code}
            row.update({k2: r[k2] for k2 in FIELDS[2:] if k2 != "kind"})
            row["kind"] = kind
            w.writerow(row)
        per_date[d] = cnt
        if k % 20 == 0 or k == len(picked):
            el = time.time() - t0
            print(f"  {k}/{len(picked)}일 ({el:.0f}초, 남은 시간 약 {el / k * (len(picked) - k):.0f}초)")

# ---------- 집계 ----------
with open("daily_counts.csv", "w", newline="", encoding="utf-8-sig") as fc:
    wc = csv.writer(fc)
    wc.writerow(["date", "rows"])
    for d in picked:
        wc.writerow([d, per_date.get(d, 0)])
vals = sorted(per_date.values())
codes = list(first_seen)
last_day = picked[-1]
vals = sorted(per_date.values())


def cand(sub):
    gone = [c for c in sub if last_seen[c] < last_day]
    newc = [c for c in sub if first_seen[c] > picked[0]]
    changed = [c for c in sub if len(sectors_of[c]) > 1]
    split = [c for c in sub if c in shares_rng and shares_rng[c][0] > 0 and shares_rng[c][1] / shares_rng[c][0] >= 2]
    return gone, newc, changed, split


common = [c for c in codes if kind_of.get(c) == "보통주(추정)"]
sec_codes = [c for c in codes if any(sector_name.get(n) == "증권" for n in sectors_of[c])]

L = []
L.append("===== 전체 읽기 보고 =====")
L.append(f"기간: {picked[0]} ~ {picked[-1]}  (읽은 날짜 {len(picked)}일 / 전체 날짜 폴더 {len(dates)}개, {STEP}일마다 1일)")
L.append(f"읽은 파일: 성공 {n_ok:,}행, 읽지 못함 {n_fail:,}개 (failed_files.csv)")
L.append(f"종목 수(고유 코드): {len(codes):,}")
if vals:
    L.append(f"날짜별 종목 수: 최소 {vals[0]:,} / 중앙 {vals[len(vals) // 2]:,} / 최대 {vals[-1]:,}  (날짜별 전체: daily_counts.csv)")
L.append(f"같은 날 같은 종목이 중복된 파일(제외): {n_dup:,}  / 파일명 코드와 페이지 코드가 다른 파일: {n_codemis:,}")
L.append("")
L.append("--- 읽지 못한 파일 이유 ---")
for k2, v2 in fail_reason.most_common():
    L.append(f"  {k2}: {v2:,}")
L.append("  월별(많은 순 5개): " + ", ".join(f"{k2} {v2:,}" for k2, v2 in fail_by_ym.most_common(5)))
L.append("")
L.append("--- 종류 추정(이름 기준, 확정 아님) ---")
for k2, v2 in rows_by_kind.most_common():
    ncode = sum(1 for c in codes if kind_of.get(c) == k2)
    L.append(f"  {k2}: 종목 {ncode:,}개 / 행 {v2:,} / 업종이 빈 행 {secmiss_by_kind[k2]:,}")
L.append("")
L.append("--- 값이 비어 있는 행 수 ---")
for key in ("market", "sector", "mktcap_eok", "shares", "volume"):
    L.append(f"  {key}: {missing[key]:,}")
L.append("")
L.append("--- 결함 후보 (확인 필요, 확정 아님) : 전체 / 보통주(추정)만 ---")
L.append(f"업종 수: {len(sector_name)}개 / '증권' 업종 종목 수(한 번이라도 증권): {len(sec_codes)}개")
ga, na, ca, sa = cand(codes)
gb, nb, cb, sb = cand(common)
L.append(f"업종이 바뀐 종목: {len(ca)} / {len(cb)}  예: {cb[:8]}")
L.append(f"마지막 날에 없는 종목(상장폐지·누락 후보): {len(ga)} / {len(gb)}  예: {gb[:8]}")
L.append(f"첫날 이후에 처음 나온 종목(신규상장·누락 후보): {len(na)} / {len(nb)}  예: {nb[:8]}")
L.append(f"상장주식수가 2배 이상 변한 종목(액면분할·증자 후보): {len(sa)} / {len(sb)}  예: {sb[:8]}")
L.append(f"하루 수익률이 ±31%를 넘는 행(액면분할·오류 후보): {n_extreme:,}")
rep = "\n".join(L)
print("\n" + rep)
with open("read_report.txt", "w", encoding="utf-8") as f:
    f.write(rep + "\n")
print("\n저장: stock_daily.csv(GitHub에 올리지 말 것) / failed_files.csv / daily_counts.csv / read_report.txt")
