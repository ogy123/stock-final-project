"""질문4: 거래량은 가격을 앞서는가, 뒤따르는가. 거래량이 급증한 뒤 며칠간 가격은 어떻게 됐는가.

stock_daily.csv만 읽는다.
실행:  python3 q4_volume_leadlag.py

방법: 종목별로 직전 20거래일 평균 거래량의 2배를 넘는 날을 '거래량 급증일'(기본 정의)로 본다.
     급증일 이후 5·10·20일 누적수익률 평균을 평소일(무작위 표본)과 비교한다.
     급증 정의(배수)를 1.5배/2배/3배로 바꿔가며 결과가 얼마나 민감한지도 같이 본다.

만들어지는 것: q4_volume_leadlag.png, q4_volume_leadlag_report.txt
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

SRC = "stock_daily.csv"
LIMIT = 0.31
LAG_SET = [5, 10, 20]
MULT_SET = [1.5, 2.0, 3.0]
BASE_MULT = 2.0
MIN_HIST = 20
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
df = df[df["kind"] == "보통주(추정)"].copy()
for c in ["close", "prev_close", "volume"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.dropna(subset=["close", "prev_close", "volume"])
df["ret"] = df["close"] / df["prev_close"] - 1.0
df = df[df["ret"].abs() <= LIMIT]
df = df.sort_values(["code", "date"])

MAX_LAG = max(LAG_SET)
groups = {}
for code, g in df.groupby("code", sort=False):
    g = g.reset_index(drop=True)
    if len(g) < MIN_HIST + MAX_LAG + 5:
        continue
    vol = g["volume"].values
    avg20 = pd.Series(vol).rolling(MIN_HIST).mean().shift(1).values
    groups[code] = (g, vol, avg20, g["ret"].values, g["sector"].iloc[-1])


def forward_returns(ret, i):
    out = {}
    for lag in LAG_SET:
        j = i + lag
        if j < len(ret):
            out[lag] = (np.prod(1 + ret[i + 1:j + 1]) - 1) * 100
        else:
            out[lag] = np.nan
    return out


def find_events(mult):
    rows = []
    for code, (g, vol, avg20, ret, sector) in groups.items():
        n = len(g)
        for i in range(MIN_HIST, n - MAX_LAG):
            if avg20[i] and avg20[i] > 0 and vol[i] >= mult * avg20[i]:
                fr = forward_returns(ret, i)
                rows.append([code, sector, g["date"].iloc[i]] + [fr[l] for l in LAG_SET])
    return pd.DataFrame(rows, columns=["code", "sector", "date"] + [f"fwd{l}" for l in LAG_SET])


# 비교용 표본(같은 종목에서 무작위 평소일 5개씩)
rng = np.random.default_rng(0)
rows_normal = []
for code, (g, vol, avg20, ret, sector) in groups.items():
    n = len(g)
    size = min(5, max(0, n - MIN_HIST - MAX_LAG))
    if size == 0:
        continue
    idx = rng.choice(range(MIN_HIST, n - MAX_LAG), size=size, replace=False)
    for i in idx:
        fr = forward_returns(ret, i)
        rows_normal.append([code, sector, g["date"].iloc[i]] + [fr[l] for l in LAG_SET])
normal = pd.DataFrame(rows_normal, columns=["code", "sector", "date"] + [f"fwd{l}" for l in LAG_SET])

spike = find_events(BASE_MULT)

R = []
R.append("===== 질문4: 거래량-가격 선후관계 =====")
R.append(f"거래량 급증 기준(기본): 직전 {MIN_HIST}일 평균의 {BASE_MULT}배 이상")
R.append(f"거래량 급증 사건 수: {len(spike):,}건 (종목 {spike['code'].nunique() if len(spike) else 0}개)")
R.append("")
R.append("--- 급증 뒤 5·10·20일 누적수익률: 급증 뒤 vs 평소(비교군) ---")
for lag in LAG_SET:
    sv, nv = spike[f"fwd{lag}"].mean(), normal[f"fwd{lag}"].mean()
    R.append(f"  {lag}일: 급증 뒤 {sv:.2f}% / 평소 {nv:.2f}%  (차이 {sv-nv:+.2f}%p)")
R.append("")
if MY_SECTOR in spike["sector"].values:
    msec = spike[spike["sector"] == MY_SECTOR]
    R.append(f"'{MY_SECTOR}' 업종의 급증 사건 수: {len(msec)}건, 급증 뒤 5일 평균 {msec['fwd5'].mean():.2f}%")
    R.append("")

R.append("--- 급증 정의(배수)를 바꿨을 때 결과가 바뀌는가 (5일 기준) ---")
sens_rows = []
for mult in MULT_SET:
    ev = find_events(mult)
    sv = ev["fwd5"].mean() if len(ev) else float("nan")
    sens_rows.append((mult, len(ev), sv))
    diff = sv - normal["fwd5"].mean() if len(ev) else float("nan")
    R.append(f"  {mult}배: 사건 {len(ev):,}건, 급증 뒤 5일 평균 {sv:.2f}% (평소 대비 {diff:+.2f}%p)")
vals = [r[2] for r in sens_rows if r[2] == r[2]]
stable = (max(vals) - min(vals)) < 0.5 if len(vals) >= 2 else None
if stable is not None:
    R.append(f"  -> 배수를 바꿔도 결과가 {'비교적 안정적' if stable else '꽤 민감하게 달라짐'} (최대-최소 차이 {max(vals)-min(vals):.2f}%p)")

rep = "\n".join(R)
print(rep)
open("q4_volume_leadlag_report.txt", "w", encoding="utf-8").write(rep + "\n")

# 그림
fig, ax = plt.subplots(1, 3, figsize=(18, 5.5))
a = ax[0]
a.hist(spike["fwd5"].clip(-20, 20), bins=40, alpha=.7, label=L("거래량 급증 뒤", "after spike"), color="#e45756")
a.hist(normal["fwd5"].clip(-20, 20), bins=40, alpha=.5, label=L("평소(비교군)", "normal"), color="#4c78a8")
a.axvline(0, color="gray", lw=.8)
a.set_xlabel(L("급증 뒤 5일 누적수익률 (%)", "5-day forward return (%)"))
a.set_title(L("거래량 급증 뒤 가격 분포", "price after a volume spike"))
a.legend()

b = ax[1]
sv_list = [spike[f"fwd{l}"].mean() for l in LAG_SET]
nv_list = [normal[f"fwd{l}"].mean() for l in LAG_SET]
x = np.arange(len(LAG_SET))
w = 0.35
b.bar(x - w / 2, sv_list, w, label=L("급증 뒤", "after spike"), color="#e45756")
b.bar(x + w / 2, nv_list, w, label=L("평소", "normal"), color="#4c78a8")
b.set_xticks(x); b.set_xticklabels([f"{l}일" for l in LAG_SET])
b.axhline(0, color="gray", lw=.8)
b.set_ylabel(L("평균 누적수익률 (%)", "avg return (%)"))
b.set_title(L("기간별 비교 (5·10·20일)", "by horizon (5/10/20 days)"))
b.legend()

c = ax[2]
mults = [r[0] for r in sens_rows]
svs = [r[2] for r in sens_rows]
c.plot(mults, svs, "o-", color="#54a24b")
c.axhline(normal["fwd5"].mean(), color="gray", ls="--", lw=1, label=L("평소 기준선", "normal baseline"))
c.set_xlabel(L("급증 기준 (평균의 몇 배)", "spike threshold (x avg)"))
c.set_ylabel(L("급증 뒤 5일 평균 수익률 (%)", "5-day avg return after spike (%)"))
c.set_title(L("급증 정의를 바꾸면 결과가 바뀌는가", "sensitivity to spike definition"))
c.legend()

fig.suptitle(L("거래량이 가격을 앞서는가", "does volume lead price?"), fontsize=11)
fig.tight_layout()
fig.savefig("q4_volume_leadlag.png", dpi=150)
print("\n저장: q4_volume_leadlag.png / q4_volume_leadlag_report.txt")
