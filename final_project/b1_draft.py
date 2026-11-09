"""B1 초안 그림: 시장이 움직일 때 증권주는 시장보다 더 크게 움직이는가?

서버에서 그냥 이렇게 실행하면 됩니다:
    python3 b1_draft.py
(더 빨리 보고 싶으면 python3 b1_draft.py 20  -> 20일마다 하루씩만 읽음)

만들어지는 것: b1_draft.png (그림), b1_draft_days.csv (날짜별 숫자)
"""
import csv
import os
import re
import sys
import time

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = "/mnt/data/stock"
STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 10  # N일마다 하루씩 읽는다(표본)
SECTOR = "증권"

# ---------- 한글 글꼴 (없으면 영어 제목으로) ----------
KO = False
for name in ["NanumGothic", "Malgun Gothic", "AppleGothic", "Noto Sans CJK KR", "NanumBarunGothic"]:
    if any(name == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        KO = True
        break
plt.rcParams["axes.unicode_minus"] = False


def L(ko, en):
    return ko if KO else en


# ---------- 파일 하나 빠르게 읽기 ----------
RE_DL = re.compile(r'<dl class="blind">(.*?)</dl>', re.S)
RE_TAG = re.compile(r"<[^>]+>")
RE_CLOSE = re.compile(r"현재가\s*([\d,]+)")
RE_PREV = re.compile(r"전일가\s*([\d,]+)")
RE_MARKET = re.compile(r"종목코드\s*\d{6}\s*(코스피|코스닥|코넥스)")
RE_CAP = re.compile(r'summary="시가총액 정보".*?시가총액\s*</?[^>]*>?\s*(?:<[^>]+>\s*)*([\d,]+)\s*(?:<[^>]+>\s*)*억원', re.S)
RE_CAP2 = re.compile(r"([\d,]+)\s*억원")
RE_SECTOR = re.compile(r'type=upjong&(?:amp;)?no=\d+">([^<]+)</a>')


def num(x):
    return float(x.replace(",", ""))


def read_one(path):
    """(수익률, 시총(억), 시장, 업종)을 돌려준다. 못 읽으면 None."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            s = f.read()
        m = RE_DL.search(s)
        if not m:
            return None
        t = RE_TAG.sub(" ", m.group(1))
        close = num(RE_CLOSE.search(t).group(1))
        prev = num(RE_PREV.search(t).group(1))
        if prev <= 0 or close <= 0:
            return None
        mk = RE_MARKET.search(t)
        market = mk.group(1) if mk else ""
        i = s.find('summary="시가총액 정보"')
        cap = None
        if i >= 0:
            c = RE_CAP2.search(RE_TAG.sub(" ", s[i:i + 1500]))
            if c:
                cap = num(c.group(1))
        sec = RE_SECTOR.search(s)
        sector = sec.group(1).strip() if sec else ""
        return (close / prev - 1.0) * 100.0, cap, market, sector
    except Exception:
        return None


# ---------- 날짜 폴더 고르기 ----------
dates = sorted(d for d in os.listdir(ROOT) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d))
picked = dates[::STEP]
print(f"전체 날짜 폴더 {len(dates)}개 ({dates[0]} ~ {dates[-1]}), 이 중 {len(picked)}일을 읽습니다.")

rows = []
total_files = failed_files = 0
t0 = time.time()
for k, d in enumerate(picked, 1):
    folder = os.path.join(ROOT, d)
    mk_r, mk_w, sec_r = [], [], []
    for fn in os.listdir(folder):
        if not fn.endswith(".html"):
            continue
        total_files += 1
        r = read_one(os.path.join(folder, fn))
        if r is None:
            failed_files += 1
            continue
        ret, cap, market, sector = r
        if abs(ret) > 31:  # 가격제한폭(30%) 밖 값은 오류로 보고 제외
            continue
        if sector == SECTOR:
            sec_r.append(ret)
        elif market == "코스피" and cap:
            mk_r.append(ret)
            mk_w.append(cap)
    if len(sec_r) >= 3 and len(mk_r) >= 100:
        rows.append((d, np.average(mk_r, weights=mk_w), float(np.mean(sec_r)), len(sec_r), len(mk_r)))
    if k % 5 == 0 or k == len(picked):
        print(f"  {k}/{len(picked)} 일 처리 ({time.time() - t0:.0f}초)")

print(f"\n읽은 파일 {total_files}개 중 읽지 못한 파일 {failed_files}개")
if len(rows) < 10:
    print("!! 쓸 수 있는 날이 너무 적습니다. 이 화면을 그대로 저에게 보내 주세요.")
    sys.exit(1)

with open("b1_draft_days.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["date", "market_ret_pct", "securities_ret_pct", "n_securities", "n_market"])
    w.writerows(rows)

dt = [r[0] for r in rows]
x = np.array([r[1] for r in rows])  # 시장 수익률
y = np.array([r[2] for r in rows])  # 증권 업종 평균 수익률
half = len(x) // 2


def beta(a, b):
    return np.polyfit(a, b, 1)[0]


b_all, b1, b2 = beta(x, y), beta(x[:half], y[:half]), beta(x[half:], y[half:])
up, dn = x > 0, x < 0
b_up, b_dn = beta(x[up], y[up]), beta(x[dn], y[dn])

print("\n===== 결과 (표본 %d일) =====" % len(x))
print(f"전체 민감도(베타)      : {b_all:.2f}   (시장이 1% 움직이면 증권주는 약 {b_all:.2f}% 움직임)")
print(f"앞 절반 / 뒤 절반      : {b1:.2f} / {b2:.2f}")
print(f"시장 상승일 / 하락일   : {b_up:.2f} / {b_dn:.2f}")

# ---------- 그림 ----------
fig, ax = plt.subplots(1, 2, figsize=(13, 5.5))
a = ax[0]
a.scatter(x[:half], y[:half], s=22, alpha=.7, label=L(f"앞 절반 (베타 {b1:.2f})", f"first half (beta {b1:.2f})"))
a.scatter(x[half:], y[half:], s=22, alpha=.7, label=L(f"뒤 절반 (베타 {b2:.2f})", f"second half (beta {b2:.2f})"))
xs = np.linspace(x.min(), x.max(), 50)
a.plot(xs, b_all * xs + np.polyfit(x, y, 1)[1], "k-", lw=1.5, label=L(f"전체 (베타 {b_all:.2f})", f"all (beta {b_all:.2f})"))
a.plot(xs, xs, "--", color="gray", lw=1, label=L("증권=시장 (기울기 1)", "securities = market (slope 1)"))
a.axhline(0, color="lightgray", lw=.8); a.axvline(0, color="lightgray", lw=.8)
a.set_xlabel(L("시장 일별 수익률 (%)", "market daily return (%)"))
a.set_ylabel(L("증권 업종 일별 수익률 (%)", "securities daily return (%)"))
a.set_title(L("시장이 움직일 때 증권주는 얼마나 움직이는가", "How much do securities stocks move with the market?"))
a.legend()

b = ax[1]
vals = [b_dn, b_up]
b.bar([L("시장 하락일", "market down days"), L("시장 상승일", "market up days")], vals, color=["#4c78a8", "#e45756"])
b.axhline(1, color="gray", ls="--", lw=1)
for i, v in enumerate(vals):
    b.text(i, v, f"{v:.2f}", ha="center", va="bottom")
b.set_ylabel(L("민감도 (베타)", "sensitivity (beta)"))
b.set_title(L("오를 때와 내릴 때 민감도는 같은가", "Same sensitivity in up and down markets?"))

fig.suptitle(
    L(f"초안: 표본 {len(x)}일 ({dt[0]} ~ {dt[-1]}), 읽지 못한 파일 {failed_files}/{total_files}",
      f"DRAFT: {len(x)} sampled days ({dt[0]} ~ {dt[-1]}), unreadable files {failed_files}/{total_files}"),
    fontsize=10)
fig.tight_layout()
fig.savefig("b1_draft.png", dpi=150)
print("\n그림 저장: b1_draft.png / 날짜별 숫자: b1_draft_days.csv")
