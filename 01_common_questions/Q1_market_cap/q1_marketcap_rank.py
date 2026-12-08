"""질문1: 시가총액 순위는 2년 반 동안 얼마나 바뀌었는가.
2년 반 전 상위 종목 중 지금도 상위인 것은 무엇이고, 새로 들어온 종목은 어느 업종인가.

stock_daily.csv만 읽는다(원본 HTML은 다시 읽지 않음).
실행:  python3 q1_marketcap_rank.py
옵션:  python3 q1_marketcap_rank.py 50     -> 상위 50종목 기준(기본은 50)

만들어지는 것: q1_marketcap.png, q1_marketcap_report.txt, q1_top_table.csv(처음·끝 순위표)
"""
import sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

SRC = "stock_daily.csv"
TOPN = int(sys.argv[1]) if len(sys.argv) > 1 else 50
WINDOW_DAYS = 20  # 처음/끝 평균을 낼 거래일 수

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
df = df[df["kind"] == "보통주(추정)"].copy()
df["mktcap_eok"] = pd.to_numeric(df["mktcap_eok"], errors="coerce")
df = df.dropna(subset=["mktcap_eok"])
df = df.sort_values("date")

dates = sorted(df["date"].unique())
first_days = dates[:WINDOW_DAYS]
last_days = dates[-WINDOW_DAYS:]

cap_first = df[df["date"].isin(first_days)].groupby("code")["mktcap_eok"].mean()
cap_last = df[df["date"].isin(last_days)].groupby("code")["mktcap_eok"].mean()
name_of = df.groupby("code")["name"].agg(lambda s: s.dropna().iloc[-1] if s.notna().any() else "")
sector_of = df.sort_values("date").groupby("code")["sector"].agg(lambda s: s.iloc[-1] if len(s) else "")

rank_first = cap_first.sort_values(ascending=False)
rank_last = cap_last.sort_values(ascending=False)
top_first = set(rank_first.head(TOPN).index)
top_last = set(rank_last.head(TOPN).index)

stayed = top_first & top_last
dropped = top_first - top_last
entered = top_last - top_first

sector_counts = sector_of.loc[list(entered)].value_counts()

# --- 업종별 순위 이동의 크기 (전체 종목 기준 순위 변화) ---
rank_first_full = rank_first.reset_index(drop=False)
rank_first_full["rank_first"] = range(1, len(rank_first_full) + 1)
rank_last_full = rank_last.reset_index(drop=False)
rank_last_full["rank_last"] = range(1, len(rank_last_full) + 1)
rf = rank_first_full.set_index("code")["rank_first"]
rl = rank_last_full.set_index("code")["rank_last"]
common = rf.index.intersection(rl.index)
rank_change = (rf.loc[common] - rl.loc[common]).abs()  # 양수=순위 변화 폭
rank_move_df = pd.DataFrame({"code": common, "abs_change": rank_change.values})
rank_move_df["sector"] = rank_move_df["code"].map(sector_of)
sector_rank_move = (rank_move_df.groupby("sector")["abs_change"]
                     .agg(n="size", mean_move="mean")
                     .query("n >= 5")
                     .sort_values("mean_move", ascending=False))

# 보고서
R = []
R.append("===== 질문1: 시가총액 순위 변화 =====")
R.append(f"비교 구간: 처음 {first_days[0]}~{first_days[-1]} ({len(first_days)}일 평균)  vs  끝 {last_days[0]}~{last_days[-1]} ({len(last_days)}일 평균)")
R.append(f"상위 {TOPN} 기준")
R.append(f"그대로 상위에 남은 종목: {len(stayed)}개 / 상위에서 빠진 종목: {len(dropped)}개 / 새로 상위에 들어온 종목: {len(entered)}개")
R.append("")
R.append("--- 처음에도 끝에도 상위인 종목 (시가총액 큰 순, 최대 10개) ---")
for c in sorted(stayed, key=lambda c: -rank_last[c])[:10][::-1]:
    R.append(f"  {name_of.get(c,c)}({c}) [{sector_of.get(c,'')}]  처음 {rank_first.index.get_loc(c)+1}위 -> 끝 {rank_last.index.get_loc(c)+1}위")
R.append("")
R.append("--- 새로 상위에 들어온 종목의 업종 (많은 순) ---")
for s, n in sector_counts.items():
    R.append(f"  {s or '(업종 없음)'}: {n}개")
R.append("")
R.append("--- 새로 들어온 종목 예시 (최대 10개) ---")
for c in sorted(entered, key=lambda c: -cap_last.get(c, 0))[:10]:
    R.append(f"  {name_of.get(c,c)}({c}) [{sector_of.get(c,'')}]  끝 시가총액 {cap_last.get(c,0):,.0f}억")
R.append("")
R.append("--- 업종별 순위 이동의 크기 (전체 종목 기준, 순위 변화폭 평균, 5종목 이상 업종만, 큰 순 10개) ---")
for s, row in sector_rank_move.head(10).iterrows():
    R.append(f"  {s} ({int(row['n'])}종목): 평균 순위 변화 {row['mean_move']:.0f}계단")
rep = "\n".join(R)
print(rep)
open("q1_marketcap_report.txt", "w", encoding="utf-8").write(rep + "\n")
sector_rank_move.to_csv("q1_sector_rank_move.csv", encoding="utf-8-sig")

# 순위표 저장 (처음 1~TOPN, 끝 1~TOPN)
tbl = pd.DataFrame({
    "순위": range(1, TOPN + 1),
    "처음_종목": [f"{name_of.get(c,c)}({c})" for c in rank_first.head(TOPN).index],
    "처음_시가총액(억)": rank_first.head(TOPN).values,
    "끝_종목": [f"{name_of.get(c,c)}({c})" for c in rank_last.head(TOPN).index],
    "끝_시가총액(억)": rank_last.head(TOPN).values,
})
tbl.to_csv("q1_top_table.csv", index=False, encoding="utf-8-sig")

# 그림: 처음 상위 TOPN 종목 각각의 순위가 끝에 몇 위인지 (산점도), + 업종별 신규진입 막대
fig, ax = plt.subplots(1, 2, figsize=(13, 5.5))
a = ax[0]
xs, ys, cs = [], [], []
for i, c in enumerate(rank_first.head(TOPN).index, 1):
    xs.append(i)
    ys.append(rank_last.index.get_loc(c) + 1 if c in rank_last.index[:len(rank_last)] else np.nan)
ys = [rank_last.index.get_loc(c) + 1 if c in set(rank_last.index) else len(rank_last) + 50 for c in rank_first.head(TOPN).index]
colors = ["#4c78a8" if y <= TOPN else "#e45756" for y in ys]
a.scatter(xs, ys, c=colors, s=25)
a.plot([1, TOPN], [1, TOPN], "--", color="gray", lw=1, label=L("순위 그대로", "unchanged rank"))
a.axhline(TOPN, color="lightgray", lw=1)
a.set_xlabel(L(f"{first_days[0][:7]} 기준 순위", f"rank as of {first_days[0][:7]}"))
a.set_ylabel(L(f"{last_days[-1][:7]} 기준 순위 (붉은색=상위 {TOPN} 밖으로 이탈)", f"rank as of {last_days[-1][:7]} (red=dropped out of top {TOPN})"))
a.set_title(L("시가총액 순위 변화", "market-cap rank, then vs now"))
a.legend()

b = ax[1]
if len(sector_counts):
    sector_counts.head(10).iloc[::-1].plot(kind="barh", ax=b, color="#54a24b")
b.set_xlabel(L("새로 상위에 들어온 종목 수", "newly-entered stock count"))
b.set_title(L(f"새로 상위 {TOPN}에 들어온 종목의 업종", f"sectors of new top-{TOPN} entrants"))

fig.suptitle(L(f"시가총액 상위 {TOPN}: {first_days[0][:7]} vs {last_days[-1][:7]}", f"top {TOPN} market cap"), fontsize=11)
fig.tight_layout()
fig.savefig("q1_marketcap.png", dpi=150)
print("\n저장: q1_marketcap.png / q1_marketcap_report.txt / q1_top_table.csv")
