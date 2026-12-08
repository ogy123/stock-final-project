"""질문3 인터랙티브 그림: 업종들은 같이 움직이는가, 따로 움직이는가.

읽는 자료: stock_daily.csv
실행: python3 q3_interactive.py
생성: q3_interactive.html
"""
import json
import numpy as np
import pandas as pd

SRC = "stock_daily.csv"
OUT = "q3_interactive.html"
LIMIT = 0.31
MIN_STOCKS = 3

df = pd.read_csv(SRC, dtype={"code": str}, encoding="utf-8-sig",
                 usecols=["date", "code", "kind", "market", "sector", "close", "prev_close", "mktcap_eok"])
df = df[(df["kind"] == "보통주(추정)") & df["sector"].notna() & (df["sector"] != "")].copy()
for col in ["close", "prev_close", "mktcap_eok"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df = df.dropna(subset=["close", "prev_close"]).sort_values(["code", "date"])
df["ret"] = df["close"] / df["prev_close"] - 1.0
df = df[df["ret"].abs() <= LIMIT].copy()

mkdf = df[(df["market"] == "코스피") & df["mktcap_eok"].notna() & (df["mktcap_eok"] > 0)]
market = mkdf.groupby("date").apply(lambda g: np.average(g["ret"], weights=g["mktcap_eok"])).rename("mkt")

cnt = df.groupby(["sector", "date"]).size().reset_index(name="n")
valid = cnt[cnt["n"] >= MIN_STOCKS][["sector", "date"]]
df2 = df.merge(valid, on=["sector", "date"])
sec_daily = df2.groupby(["sector", "date"])["ret"].mean().unstack("sector") * 100
keep_sec = sorted(list(sec_daily.columns[sec_daily.notna().mean() >= 0.7]))
sec_daily = sec_daily[keep_sec]
joined = sec_daily.join(market * 100, how="inner")

halves = sorted(list(set(d[:4] + ("-H1" if int(d[5:7]) <= 6 else "-H2") for d in joined.index)))

def avg_corr_matrix(sub_df):
    c = sub_df.corr().values
    n = c.shape[0]
    mask = ~np.eye(n, dtype=bool)
    all_avg = float(np.nanmean(c[mask]))
    by_sec = {}
    for idx, s in enumerate(sub_df.columns):
        row = np.delete(c[idx], idx)
        by_sec[s] = round(float(np.nanmean(row)), 3)
    return round(all_avg, 3), by_sec

# 급락일 기준별(5%, 10%, 20%) 사전 계산
by_pctl = {}
for p in [5, 10, 20]:
    th = float(np.percentile(joined["mkt"], p))
    shock = joined[joined["mkt"] <= th][keep_sec]
    norm = joined[joined["mkt"] > th][keep_sec]
    c_all, s_all = avg_corr_matrix(joined[keep_sec])
    c_norm, s_norm = avg_corr_matrix(norm)
    c_shock, s_shock = avg_corr_matrix(shock)
    by_pctl[str(p)] = {
        "th": round(th, 2), "n_shock": int(len(shock)), "n_norm": int(len(norm)),
        "all": {"total": c_all, "norm": c_norm, "shock": c_shock},
        "sec_norm": s_norm, "sec_shock": s_shock
    }

# 반기별 상관 추이 (전체 평균 및 업종별)
half_trend = []
for h in halves:
    idx_d = [d for d in joined.index if (d[:4] + ("-H1" if int(d[5:7]) <= 6 else "-H2")) == h]
    c_h, s_h = avg_corr_matrix(joined.loc[idx_d, keep_sec])
    half_trend.append({"h": h, "total": c_h, "by_sec": s_h})

payload = {
    "pctl": by_pctl,
    "trend": half_trend,
    "sectors": keep_sec,
    "meta": f"{joined.index[0]} ~ {joined.index[-1]} ({len(joined)}거래일, {len(keep_sec)}개 업종)"
}

HTML = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>질문3 · 업종 동조화</title>
<style>
  :root { color-scheme: light dark; --bg:#ffffff; --fg:#1f2328; --muted:#656d76; --grid:#d8dee4; --card:#f6f8fa;
          --norm:#4c78a8; --shock:#e45756; --all:#54a24b; }
  @media (prefers-color-scheme: dark) { :root { --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1; --grid:#30363d; --card:#161b22;
          --norm:#6ea8fe; --shock:#ff7b72; --all:#7ee787; } }
  * { box-sizing: border-box; }
  body { margin:0; padding:16px; background:var(--bg); color:var(--fg);
         font-family: "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif; line-height:1.5; }
  h1 { font-size:20px; margin:0 0 4px; }
  .sub { color:var(--muted); font-size:13px; margin:0 0 12px; }
  .controls { display:flex; flex-wrap:wrap; gap:12px 20px; align-items:center; margin:0 0 10px; }
  label { font-size:14px; }
  select { font-size:14px; padding:4px 8px; background:var(--card); color:var(--fg); border:1px solid var(--grid); border-radius:6px; }
  .summary { font-size:15px; margin:6px 0 12px; padding:10px 12px; background:var(--card); border-left:4px solid var(--shock); border-radius:6px; }
  .row { display:flex; flex-wrap:wrap; gap:16px; }
  .panel { background:var(--card); border:1px solid var(--grid); border-radius:10px; padding:12px; flex:1 1 420px; }
  .panel h2 { font-size:15px; margin:0 0 8px; }
  svg { width:100%; height:auto; display:block; }
  table { border-collapse:collapse; width:100%; font-size:13px; margin-top:8px; }
  th, td { text-align:left; padding:5px 8px; border-bottom:1px solid var(--grid); }
  th.num, td.num { text-align:right; font-variant-numeric:tabular-nums; }
</style>
</head>
<body>
<h1>질문 3. 업종들은 같이 움직이는가, 따로 움직이는가</h1>
<p class="sub" id="meta"></p>

<div class="controls">
  <label>시장 급락일 기준:
    <select id="pctl">
      <option value="5">하위 5% 급락일</option>
      <option value="10" selected>하위 10% 급락일</option>
      <option value="20">하위 20% 급락일</option>
    </select>
  </label>
  <label>업종 선택:
    <select id="sector">
      <option value="">전체 업종 평균</option>
    </select>
  </label>
</div>

<div class="summary" id="summary"></div>

<div class="row">
  <div class="panel">
    <h2>평소일 vs 시장 급락일 평균 상관계수</h2>
    <svg id="bar" viewBox="0 0 460 250"></svg>
  </div>
  <div class="panel">
    <h2>반기별 업종 간 평균 상관계수 추이</h2>
    <svg id="line" viewBox="0 0 460 250"></svg>
  </div>
</div>

<div class="panel" style="margin-top:16px;">
  <h2>급락일 상관계수 증가폭 상위 10개 업종</h2>
  <table id="toptable"></table>
</div>

<script>
const DATA = __DATA__;
const \$ = id => document.getElementById(id);
function el(tag, attrs, parent) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}

\$("meta").textContent = DATA.meta;
DATA.sectors.forEach(s => {
  const opt = document.createElement("option");
  opt.value = s;
  opt.textContent = s;
  if (s === "증권") opt.textContent = "증권 (관심 업종)";
  \$("sector").appendChild(opt);
});

function fmtSigned(v, digits = 3) {
  const fixed = v.toFixed(digits);
  return (Number(fixed) > 0 ? "+" : "") + fixed;
}

function render() {
  const p = \$("pctl").value;
  const sec = \$("sector").value;
  const info = DATA.pctl[p];

  const normV = sec ? info.sec_norm[sec] : info.all.norm;
  const shockV = sec ? info.sec_shock[sec] : info.all.shock;
  const diff = shockV - normV;
  const labelTarget = sec ? `[${sec}] 업종과 다른 업종 간` : "전체 업종 간";
  const trendNote = diff >= 0 ? "상승 (위기 시 동
