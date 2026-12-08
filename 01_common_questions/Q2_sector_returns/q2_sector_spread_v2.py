"""질문2: 업종 간 수익률의 차이는 2년 반 동안 벌어졌는가, 좁혀졌는가. 몇 개 업종이 그 차이를 만들었는가.

stock_daily.csv만 읽는다.
실행:  python3 q2_sector_spread.py

방법: 업종별 일별 평균 수익률(보통주 추정)을 모아 반기별 누적수익률을 구하고,
     반기마다 업종 간 누적수익률의 퍼짐(표준편차, 최고-최저 차이)을 비교한다.

만들어지는 것: q2_sector_spread.png, q2_sector_spread_report.txt, q2_sector_cumret.csv
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

SRC = "stock_daily.csv"
LIMIT = 0.31
MY_SECTOR = "증권"

KO = False
for name in ["NanumGothic", "Malgun Gothic", "AppleGothic", "Noto Sans CJK KR", "NanumBarunGothic"]:
    if any(name == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        KO = True
        break
plt.rcParams["axes.unicode_minus"] = False


def L(ko, en):
    return ko if KO else en


df = pd.read_csv(SRC, dtype={"code": str}, encoding="utf-8-sig")
df = df[(df["kind"] == "보통주(추정)") & (df["sector"].notna()) & (df["sector"] != "")].copy()
df["close"] = pd.to_numeric(df["close"], errors="coerce")
df["prev_close"] = pd.to_numeric(df["prev_close"], errors="coerce")
df = df.dropna(subset=["close", "prev_close"])
df["ret"] = df["close"] / df["prev_close"] - 1.0
df = df[df["ret"].abs() <= LIMIT]
df["half"] = df["date"].str.slice(0, 4) + "-" + np.where(df["date"].str.slice(5, 7).astype(int) <= 6, "H1", "H2")

# 업종당 하루 최소 3종목 있는 날만
cnt = df.groupby(["half", "sector", "date"]).size().reset_index(name="n")
valid_days = cnt[cnt["n"] >= 3][["half", "sector", "date"]]
df2 = df.merge(valid_days, on=["half", "sector", "date"])
sector_daily = df2.groupby(["half", "sector", "date"])["ret"].mean().reset_index()

# 업종이 그 반기에 충분히 등장했는지(최소 30일)
day_counts = sector_daily.groupby(["half", "sector"])["date"].nunique().reset_index(name="ndays")
keep = day_counts[day_counts["ndays"] >= 30][["half", "sector"]]
sector_daily = sector_daily.merge(keep, on=["half", "sector"])

cumret = (sector_daily.assign(logret=np.log1p(sector_daily["ret"]))
          .groupby(["half", "sector"])["logret"].sum().reset_index())
cumret["cumret_pct"] = (np.exp(cumret["logret"]) - 1) * 100
cumret = cumret.drop(columns="logret")
cumret.to_csv("q2_sector_cumret.csv", index=False, encoding="utf-8-sig")

halves = sorted(cumret["half"].unique())
spread = cumret.groupby("half")["cumret_pct"].agg(std="std", minmax=lambda s: s.max() - s.min(), n="count")
spread = spread.reindex(halves)

# 각 반기 최고/최저 업종
R = []
R.append("===== 질문2: 업종 간 수익률 차이 =====")
R.append(f"반기 수: {len(halves)}개 ({halves[0]} ~ {halves[-1]}) / 반기별 비교 가능한 업종 수: {spread['n'].to_dict()}")
R.append("")
R.append("--- 반기별 업종 간 퍼짐 (표준편차, 최고-최저 차이) ---")
for h in halves:
    R.append(f"  {h}: 표준편차 {spread.loc[h,'std']:.1f}%p, 최고-최저 {spread.loc[h,'minmax']:.1f}%p")
trend = "벌어짐" if spread['std'].iloc[-1] > spread['std'].iloc[0] else "좁혀짐"
R.append(f"  전체 추세: 첫 반기 대비 마지막 반기 표준편차가 {trend}")
R.append("")
R.append("--- 반기별 최고·최저 수익률 업종 ---")
for h in halves:
    sub = cumret[cumret["half"] == h].sort_values("cumret_pct")
    if len(sub):
        lo, hi = sub.iloc[0], sub.iloc[-1]
        R.append(f"  {h}: 최저 {lo['sector']}({lo['cumret_pct']:.1f}%) / 최고 {hi['sector']}({hi['cumret_pct']:.1f}%)")
R.append("")
R.append("--- 몇 개 업종이 그 차이를 만들었는가 (반기별 '퍼짐'의 50%를 설명하는 업종 수) ---")
R.append("방법: 업종별로 (수익률-평균)^2 을 구해, 그 값이 큰 업종부터 몇 개를 더해야 전체의 50%가 되는지 센다.")
top_driver_names = []
for h in halves:
    sub = cumret[cumret["half"] == h].copy()
    if len(sub) < 3:
        continue
    m = sub["cumret_pct"].mean()
    sub["sq"] = (sub["cumret_pct"] - m) ** 2
    sub = sub.sort_values("sq", ascending=False)
    total = sub["sq"].sum()
    cum = sub["sq"].cumsum()
    k = int((cum < total * 0.5).sum()) + 1  # 50%를 넘는 지점까지 업종 수
    k = min(k, len(sub))
    top = sub.head(k)
    top_driver_names.extend(top["sector"].tolist())
    R.append(f"  {h}: {len(sub)}개 업종 중 {k}개가 전체 퍼짐의 50% 이상을 만듦 — {', '.join(top['sector'].tolist())}")
from collections import Counter as _Counter
driver_count = _Counter(top_driver_names)
R.append("")
R.append("--- 반기 전체에서 '차이를 만든 업종'으로 가장 자주 꼽힌 업종 (상위 5개) ---")
for s, c in driver_count.most_common(5):
    R.append(f"  {s}: {c}개 반기에서 주요 기여")
mysec = cumret[cumret["sector"] == MY_SECTOR].set_index("half")["cumret_pct"]
if len(mysec):
    R.append("")
    R.append(f"--- '{MY_SECTOR}' 업종의 반기별 누적수익률 ---")
    for h in halves:
        if h in mysec.index:
            rank = cumret[cumret["half"] == h]["cumret_pct"].rank(ascending=False)
            r = int(rank[cumret[cumret["half"] == h]["sector"] == MY_SECTOR].iloc[0])
            n_h = (cumret["half"] == h).sum()
            R.append(f"  {h}: {mysec[h]:.1f}%  ({n_h}개 업종 중 {r}위)")
rep = "\n".join(R)
print(rep)
open("q2_sector_spread_report.txt", "w", encoding="utf-8").write(rep + "\n")

# 그림
fig, ax = plt.subplots(1, 2, figsize=(13, 5.5))
a = ax[0]
a.plot(halves, spread["std"].values, "o-", label=L("표준편차", "std dev"))
a2 = a.twinx()
a2.plot(halves, spread["minmax"].values, "s--", color="orange", label=L("최고-최저", "max-min"))
a.set_xticks(range(len(halves)))
a.set_xticklabels(halves, rotation=30)
a.set_ylabel(L("업종 간 퍼짐: 표준편차(%p)", "spread: std dev (pp)"))
a2.set_ylabel(L("최고-최저 (%p)", "max-min (pp)"), color="orange")
a.set_title(L("업종 간 수익률 격차는 벌어졌는가", "did the sector return spread widen?"))
lines1, labels1 = a.get_legend_handles_labels()
lines2, labels2 = a2.get_legend_handles_labels()
a.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

b = ax[1]
for s in sorted(cumret["sector"].unique()):
    sub = cumret[cumret["sector"] == s].set_index("half")["cumret_pct"].reindex(halves)
    if s == MY_SECTOR:
        b.plot(halves, sub.values, "-", color="red", lw=2.5, label=MY_SECTOR, zorder=5)
    else:
        b.plot(halves, sub.values, "-", color="lightgray", lw=0.8, alpha=0.7)
b.set_xticks(range(len(halves)))
b.set_xticklabels(halves, rotation=30)
b.set_ylabel(L("반기 누적수익률 (%)", "half-year cumulative return (%)"))
b.set_title(L("업종별 반기 수익률 (빨강=증권)", "sector half-year returns (red=securities)"))
b.legend()
fig.tight_layout()
fig.savefig("q2_sector_spread.png", dpi=150)
print("\n저장: q2_sector_spread.png / q2_sector_spread_report.txt / q2_sector_cumret.csv")
