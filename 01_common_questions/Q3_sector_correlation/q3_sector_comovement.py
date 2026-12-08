"""질문3: 업종들은 같이 움직이는가, 따로 움직이는가. 시장이 크게 흔들린 날에만 같이 움직이는가.

stock_daily.csv만 읽는다.
실행:  python3 q3_sector_comovement.py

방법: 업종별 일별 평균 수익률로 업종 간 상관관계를 구한다.
     "시장이 크게 흔들린 날"은 전체 시장 수익률(시가총액 가중, 보통주)의 변동폭 하위 10%인 날로 정의한다.
     평소 vs 급락일의 업종 간 평균 상관관계를 비교한다.

만들어지는 것: q3_comovement.png, q3_comovement_report.txt
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

SRC = "stock_daily.csv"
LIMIT = 0.31
SHOCK_PCTL = 10  # 시장 수익률 하위 몇 %를 '크게 흔들린 날'로 볼지
MIN_STOCKS = 3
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
df["mktcap_eok"] = pd.to_numeric(df["mktcap_eok"], errors="coerce")
df = df.dropna(subset=["close", "prev_close"])
df["ret"] = df["close"] / df["prev_close"] - 1.0
df = df[df["ret"].abs() <= LIMIT]

# 시장 수익률(시가총액 가중, 업종·시총 있는 코스피 종목)
mkdf = df[(df["market"] == "코스피") & df["mktcap_eok"].notna() & (df["mktcap_eok"] > 0)]
market = mkdf.groupby("date").apply(lambda g: np.average(g["ret"], weights=g["mktcap_eok"])).rename("market_ret") * 100

# 업종별 일별 평균 수익률 (하루 3종목 이상)
cnt = df.groupby(["sector", "date"]).size().reset_index(name="n")
valid = cnt[cnt["n"] >= MIN_STOCKS][["sector", "date"]]
df2 = df.merge(valid, on=["sector", "date"])
sector_daily = df2.groupby(["sector", "date"])["ret"].mean().unstack("sector") * 100

# 업종이 전체 기간의 70% 이상 존재해야 포함
keep_sectors = sector_daily.columns[sector_daily.notna().mean() >= 0.7]
sector_daily = sector_daily[keep_sectors]

joined = sector_daily.join(market, how="inner")
shock_th = np.percentile(joined["market_ret"], SHOCK_PCTL)
shock_days = joined[joined["market_ret"] <= shock_th].index
normal_days = joined.index.difference(shock_days)

sec_cols = [c for c in joined.columns if c != "market_ret"]


def avg_corr(sub):
    c = sub[sec_cols].corr()
    vals = c.values[np.triu_indices_from(c.values, k=1)]
    return np.nanmean(vals), c


corr_all, cmat_all = avg_corr(joined)
corr_normal, _ = avg_corr(joined.loc[normal_days])
corr_shock, cmat_shock = avg_corr(joined.loc[shock_days])

# 증권 업종이 다른 업종과 갖는 평균 상관관계(평소 vs 급락일)
if MY_SECTOR in sec_cols:
    my_normal = joined.loc[normal_days, sec_cols].corr()[MY_SECTOR].drop(MY_SECTOR).mean()
    my_shock = joined.loc[shock_days, sec_cols].corr()[MY_SECTOR].drop(MY_SECTOR).mean()
else:
    my_normal = my_shock = None

# --- 상관의 시간 변화 (반기별 업종 간 평균 상관계수) ---
half_labels = pd.Series(joined.index).apply(
    lambda d: f"{d[:4]}-{'H1' if int(d[5:7]) <= 6 else 'H2'}").values
joined2 = joined.copy()
joined2["half"] = half_labels
half_corr = {}
for h in sorted(set(half_labels)):
    sub = joined2[joined2["half"] == h][sec_cols]
    c = sub.corr()
    vals = c.values[np.triu_indices_from(c.values, k=1)]
    half_corr[h] = np.nanmean(vals)

R = []
R.append("===== 질문3: 업종 동조화 =====")
R.append(f"분석에 쓴 업종 수: {len(sec_cols)}개 / 전체 날짜: {len(joined)}일")
R.append(f"'시장이 크게 흔들린 날' 기준: 시장 수익률 하위 {SHOCK_PCTL}% (수익률 {shock_th:.2f}% 이하), {len(shock_days)}일")
R.append("")
R.append(f"업종 간 평균 상관계수 (전체): {corr_all:.3f}")
R.append(f"업종 간 평균 상관계수 (평소일, {len(normal_days)}일): {corr_normal:.3f}")
R.append(f"업종 간 평균 상관계수 (급락일, {len(shock_days)}일): {corr_shock:.3f}")
diff = corr_shock - corr_normal
R.append(f"-> 급락일에 상관관계가 평소보다 {'높다 (충격 때만 같이 움직이는 경향)' if diff > 0.03 else ('낮다' if diff < -0.03 else '비슷하다')} (차이 {diff:+.3f})")
if my_normal is not None:
    R.append("")
    R.append(f"'{MY_SECTOR}' 업종과 다른 업종의 평균 상관계수: 평소 {my_normal:.3f} / 급락일 {my_shock:.3f}")
R.append("")
R.append("--- 상관의 시간 변화 (반기별 업종 간 평균 상관계수) ---")
for h, v in half_corr.items():
    R.append(f"  {h}: {v:.3f}")
halves_sorted = sorted(half_corr)
trend = "높아짐" if half_corr[halves_sorted[-1]] > half_corr[halves_sorted[0]] else "낮아짐"
R.append(f"  -> 첫 반기 대비 마지막 반기 상관계수가 {trend}")
rep = "\n".join(R)
print(rep)
open("q3_comovement_report.txt", "w", encoding="utf-8").write(rep + "\n")

# 그림
fig, ax = plt.subplots(1, 3, figsize=(18, 5.8))
a = ax[0]
a.bar([L("전체", "all"), L("평소일", "normal"), L("급락일", "shock")], [corr_all, corr_normal, corr_shock],
      color=["#9fb8d8", "#4c78a8", "#e45756"])
a.set_ylabel(L("업종 간 평균 상관계수", "avg cross-sector correlation"))
a.set_title(L("업종들은 같이 움직이는가", "do sectors move together?"))
for i, v in enumerate([corr_all, corr_normal, corr_shock]):
    a.text(i, v, f"{v:.2f}", ha="center", va="bottom")

b = ax[1]
order = cmat_shock.mean().sort_values(ascending=False).index[:25]  # 많아서 상위 25개만
im = b.imshow(cmat_shock.loc[order, order], vmin=-1, vmax=1, cmap="RdBu_r")
b.set_xticks(range(len(order))); b.set_xticklabels(order, rotation=90, fontsize=6)
b.set_yticks(range(len(order))); b.set_yticklabels(order, fontsize=6)
b.set_title(L("급락일 업종간 상관관계 (상위 25개 업종)", "cross-sector correlation on shock days (top 25)"))
fig.colorbar(im, ax=b, fraction=0.046)

c = ax[2]
hs = sorted(half_corr)
c.plot(hs, [half_corr[h] for h in hs], "o-", color="#54a24b")
c.set_xticks(range(len(hs)))
c.set_xticklabels(hs, rotation=30)
c.set_ylabel(L("업종 간 평균 상관계수", "avg cross-sector correlation"))
c.set_title(L("상관의 시간 변화 (반기별)", "correlation over time (half-year)"))

fig.suptitle(L(f"업종 동조화 ({len(sec_cols)}개 업종, 급락일={len(shock_days)}일)", "sector co-movement"), fontsize=11)
fig.tight_layout()
fig.savefig("q3_comovement.png", dpi=150)
print("\n저장: q3_comovement.png / q3_comovement_report.txt")
