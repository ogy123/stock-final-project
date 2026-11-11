"""1차 발표용: 모든 업종의 시장 민감도(베타)를 구해 지형을 그리고, 그 안에서 증권의 위치를 보인다.

stock_daily.csv만 읽으므로 원본 HTML은 다시 읽지 않는다(몇 초~1분).
실행:  python3 sector_landscape.py

시장 수익률: 코스피 + 보통주(추정) + 업종·시가총액 있는 전체 종목의 시가총액 가중 수익률
업종 수익률: 그 업종(보통주 추정)에 속한 종목들의 단순 평균 (하루 3종목 이상 있는 업종만)

만들어지는 것: sector_landscape.png, sector_betas.csv(업종별 숫자)
"""
import csv
import sys
from collections import defaultdict

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

SRC = sys.argv[1] if len(sys.argv) > 1 else "stock_daily.csv"
LIMIT = 0.31
MY_SECTOR = "증권"
MIN_STOCKS_PER_DAY = 3   # 업종 수익률을 쓸 최소 종목 수
MIN_DAYS = 60            # 그 업종의 베타를 믿을 최소 날짜 수

KO = False
for name in ["NanumGothic", "Malgun Gothic", "AppleGothic", "Noto Sans CJK KR", "NanumBarunGothic"]:
    if any(name == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        KO = True
        break
plt.rcParams["axes.unicode_minus"] = False


def L(ko, en):
    return ko if KO else en


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ---------- 표 읽기 ----------
mk = defaultdict(list)                      # 날짜 -> [(수익률, 시총)]   시장 전체
sec_ret = defaultdict(lambda: defaultdict(list))  # 업종 -> 날짜 -> [수익률]
n_rows = 0
with open(SRC, encoding="utf-8-sig", newline="") as fh:
    for r in csv.DictReader(fh):
        n_rows += 1
        if r["kind"] != "보통주(추정)":
            continue
        c, p = f(r["close"]), f(r["prev_close"])
        if not c or not p:
            continue
        ret = c / p - 1.0
        if abs(ret) > LIMIT:
            continue
        if r["market"] == "코스피" and r["sector"] != "":
            cap = f(r["mktcap_eok"])
            if cap and cap > 0:
                mk[r["date"]].append((ret, cap))
        if r["sector"] != "":
            sec_ret[r["sector"]][r["date"]].append(ret)

dates_all = sorted(mk)
market = {}
for d in dates_all:
    r_ = np.array([a for a, _ in mk[d]])
    w_ = np.array([b for _, b in mk[d]])
    market[d] = float(np.average(r_, weights=w_)) * 100


def ols(x, y):
    n = len(x)
    xm, ym = x.mean(), y.mean()
    sxx = ((x - xm) ** 2).sum()
    if sxx == 0:
        return None
    b = ((x - xm) * (y - ym)).sum() / sxx
    a = ym - b * xm
    res = y - (a + b * x)
    se = np.sqrt(max((res ** 2).sum(), 0) / max(n - 2, 1) / sxx)
    return b, se, n


rows = []
for sector, bydate in sec_ret.items():
    xs, ys = [], []
    for d, vals in bydate.items():
        if len(vals) >= MIN_STOCKS_PER_DAY and d in market:
            xs.append(market[d])
            ys.append(float(np.mean(vals)) * 100)
    if len(xs) >= MIN_DAYS:
        out = ols(np.array(xs), np.array(ys))
        if out:
            b, se, n = out
            rows.append((sector, b, se, n))

rows.sort(key=lambda r: r[1])
with open("sector_betas.csv", "w", newline="", encoding="utf-8-sig") as fo:
    w = csv.writer(fo)
    w.writerow(["sector", "beta", "se", "n_days"])
    w.writerows(rows)

print(f"시장에 쓰인 날짜: {len(dates_all)}일 / 베타를 구한 업종: {len(rows)}개 (업종별 숫자: sector_betas.csv)")
my = [r for r in rows if r[0] == MY_SECTOR]
if my:
    b, se, n = my[0][1], my[0][2], my[0][3]
    print(f"'{MY_SECTOR}' 업종: 베타 {b:.2f} (±{1.96*se:.2f}, {n}일), 전체 {len(rows)}개 업종 중 순위 {rows.index(my[0])+1}위 (낮은 베타부터)")
else:
    print(f"'{MY_SECTOR}' 업종의 베타를 구하지 못했습니다. (날짜가 {MIN_DAYS}일 미만일 수 있음)")

# ---------- 그림 ----------
names = [r[0] for r in rows]
betas = [r[1] for r in rows]
errs = [1.96 * r[2] for r in rows]
colors = ["#e45756" if n == MY_SECTOR else "#9fb8d8" for n in names]

fig, ax = plt.subplots(figsize=(max(14, len(rows) * 0.22), 6.5))
ax.bar(range(len(rows)), betas, yerr=errs, capsize=2, color=colors, width=0.8)
ax.axhline(1, color="gray", ls="--", lw=1, label=L("시장과 같음 (베타 1)", "same as market (beta 1)"))
ax.set_xticks(range(len(rows)))
ax.set_xticklabels(names, rotation=90, fontsize=7)
ax.set_ylabel(L("시장 민감도 (베타)", "sensitivity to market (beta)"))
ax.set_title(L(f"업종별 시장 민감도 ({len(rows)}개 업종, 빨강=증권)",
               f"market sensitivity by sector ({len(rows)} sectors, red=securities)"))
ax.legend()
fig.tight_layout()
fig.savefig("sector_landscape.png", dpi=150)
print("저장: sector_landscape.png / sector_betas.csv")

