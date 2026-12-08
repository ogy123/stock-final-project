"""질문2 인터랙티브 그림: 업종 간 수익률의 차이는 2년 반 동안 벌어졌는가, 좁혀졌는가.

읽는 자료: stock_daily.csv
실행: python3 q2_interactive.py
생성: q2_interactive.html
"""
import json
import numpy as np
import pandas as pd

SRC = "stock_daily.csv"
OUT = "q2_interactive.html"
LIMIT = 0.31
MIN_STOCKS = 3

df = pd.read_csv(SRC, dtype={"code": str}, encoding="utf-8-sig",
                 usecols=["date", "code", "kind", "sector", "close", "prev_close", "mktcap_eok"])
df = df[(df["kind"] == "보통주(추정)") & df["sector"].notna() & (df["sector"] != "")].copy()
for col in ["close", "prev_close", "mktcap_eok"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df = df.dropna(subset=["close", "prev_close"]).sort_values(["code", "date"])
df["ret"] = df["close"] / df["prev_close"] - 1.0
df = df[df["ret"].abs() <= LIMIT].copy()
df["w"] = df.groupby("code")["mktcap_eok"].shift(1)
df["half"] = df["date"].str[:4] + "-H" + np.where(df["date"].str[5:7].astype(int) <= 6, "1", "2")

# 일별 업종 수익률 (동일가중 & 시총가중)
cnt = df.groupby(["sector", "date"]).size().reset_index(name="n")
valid = cnt[cnt["n"] >= MIN_STOCKS][["sector", "date"]]
df = df.merge(valid, on=["sector", "date"])

ew_daily = df.groupby(["date", "sector"])["ret"].mean().unstack("sector")
keep_sec = ew_daily.columns[ew_daily.notna().mean() >= 0.7]
ew_daily = ew_daily[keep_sec].fillna(0)

df_w = df[df["sector"].isin(keep_sec) & df["w"].notna() & (df["w"] > 0)].copy()
df_w["rw"] = df_w["ret"] * df_w["w"]
g_w = df_w.groupby(["date", "sector"])[["rw", "w"]].sum()
vw_daily = (g_w["rw"] / g_w["w"]).unstack("sector").reindex(index=ew_daily.index, columns=keep_sec).fillna(0)

dates = list(ew_daily.index)
halves = sorted(list(set(d[:4] + ("-H1" if int(d[5:7]) <= 6 else "-H2") for d in dates)))

# 반기별 업종 수익률 및 전체 누적수익률 계산
def build_mode(daily_df):
    cum_all = ((1 + daily_df).prod() - 1) * 100
    half_spread = []
    half_top = {}
    for h in halves:
        m = [d for d in dates if (d[:4] + ("-H1" if int(d[5:7]) <= 6 else "-H2")) == h]
        sub = ((1 + daily_df.loc[m]).prod() - 1) * 100
        std_val = float(sub.std())
        iqr_val = float(sub.quantile(0.75) - sub.quantile(0.25))
        # 퍼짐의 50%를 설명하는 상위 기여 업종 수 계산
        mean_v = sub.mean()
        contrib = ((sub - mean_v) ** 2).sort_values(ascending=False)
        cum_share = contrib.cumsum() / contrib.sum()
        n_50 = int((cum_share < 0.5).sum()) + 1
        top_names = [f"{s}({sub[s]:+.1f}%)" for s in contrib.head(3).index]
        half_spread.append({
            "h": h, "std": round(std_val, 2), "iqr": round(iqr_val, 2),
            "n50": n_50, "top3": ", ".join(top_names)
        })
        half_top[h] = [{"s": s, "r": round(float(sub[s]), 2)} for s in sub.sort_values(ascending=False).index]
    cum_list = [{"s": s, "r": round(float(cum_all[s]), 2)} for s in cum_all.sort_values(ascending=False).index]
    return {"spread": half_spread, "cum": cum_list, "by_half": half_top}

payload = {
    "vw": build_mode(vw_daily),
    "ew": build_mode(ew_daily),
    "sectors": sorted(list(keep_sec)),
    "period": f"{dates[0]} ~ {dates[-1]} ({len(dates)}일, {len(keep_sec)}개 업종)"
}

HTML = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>질문2 · 업종 간 수익률 격차</title>
<style>
  :root { color-scheme: light dark; --bg:#ffffff; --fg:#1f2328; --muted:#656d76; --grid:#d8dee4; --card:#f6f8fa;
          --accent:#3b6fb6; --hi:#f59e0b; --pos:#2e8b57; --neg:#d9483b; }
  @media (prefers-color-scheme: dark) { :root { --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1; --grid:#30363d; --card:#161b22;
          --accent:#6ea8fe; --hi:#f0b429; --pos:#56d364; --neg:#ff7b72; } }
  * { box-sizing: border-box; }
  body { margin:0; padding:16px; background:var(--bg); color:var(--fg);
         font-family: "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif; line-height:1.5; }
  h1 { font-size:20px; margin:0 0 4px; }
  .sub { color:var(--muted); font-size:13px; margin:0 0 12px; }
  .controls { display:flex; flex-wrap:wrap; gap:12px 20px; align-items:center; margin:0 0 10px; }
  label { font-size:14px; } select { font-size:14px; padding:4px 8px; background:var(--card); color:var(--fg); border:1px solid var(--grid); border-radius:6px; }
  .summary { font-size:15px; margin:6px 0 12px; padding:10px 12px; background:var(--card); border-left:4px solid var(--accent); border-radius:6px; }
  .row { display:flex; flex-wrap:wrap; gap:16px; align-items:stretch; }
  .panel { background:var(--card); border:1px solid var(--grid); border-radius:10px; padding:12px; flex:1 1 420px; }
  .panel h2 { font-size:15px; margin:0 0 8px; }
  svg { width:100%; height:auto; display:block; }
  table { border-collapse:collapse; width:100%; font-size:13px; margin-top:8px; }
  th, td { text-align:left; padding:4px 6px; border-bottom:1px solid var(--grid); }
  th { color:var(--muted); } td.num { text-align:right; }
  .bar-wrap { max-height:360px; overflow-y:auto; }
  .bar-row { display:flex; align-items:center; gap:8px; margin:3px 0; font-size:12.5px; }
  .bar-row.hi { background:rgba(245,158,11,0.18); font-weight:700; border-radius:4px; padding:1px 4px; }
  .bar-name { width:140px; flex:none; text-align:right; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .bar-fill { height:14px; border-radius:3px; min-width:3px; }
  #tip { position:fixed; pointer-events:none; z-index:10; display:none; padding:8px 10px; font-size:13px;
         background:#111827; color:#f9fafb; border-radius:8px; box-shadow:0 4px 14px rgba(0,0,0,.35); }
</style>
</head>
<body>
<h1>질문 2 · 업종 간 수익률의 차이는 2년 반 동안 벌어졌는가, 좁혀졌는가</h1>
<p class="sub" id="sub"></p>

<div class="controls">
  <label>업종 수익률 정의
    <select id="weight">
      <option value="vw" selected>시가총액 가중 (코스피 지수 방식)</option>
      <option value="ew">동일 가중 (보통 종목 평균)</option>
    </select>
  </label>
  <label>격차(분산) 척도
    <select id="metric">
      <option value="std" selected>표준편차 (%p)</option>
      <option value="iqr">사분위범위 IQR (%p)</option>
    </select>
  </label>
  <label>업종 강조 (2차 발표용)
    <select id="sector"><option value="">(전체)</option><option value="증권">증권</option></select>
  </label>
</div>

<div class="summary" id="summary"></div>

<div class="row">
  <div class="panel">
    <h2>1. 반기별 업종 간 수익률 퍼짐 추이 및 차이 주도 업종</h2>
    <svg id="chart" viewBox="0 0 560 280"></svg>
    <table id="spreadtable"></table>
  </div>
  <div class="panel">
    <h2 id="cumtitle">2. 전체 2년 반 업종별 누적수익률 순위</h2>
    <div class="bar-wrap" id="cumbars"></div>
  </div>
</div>
<div id="tip"></div>

<script>
const DATA = __DATA__;
const $ = id => document.getElementById(id);
const tip = $("tip");
const NS = "http://www.w3.org/2000/svg";
function el(name, attrs, parent) {
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}

function render() {
  const wMode = $("weight").value;
  const mMode = $("metric").value;
  const hiSec = $("sector").value;
  const cur = DATA[wMode];
  const sp = cur.spread;

  const firstVal = sp[0][mMode], lastVal = sp[sp.length - 1][mMode];
  const maxItem = sp.reduce((a, b) => b[mMode] > a[mMode] ? b : a, sp[0]);
  let secText = "";
  if (hiSec) {
    const idx = cur.cum.findIndex(d => d.s === hiSec);
    if (idx >= 0) secText = ` · <b>[${hiSec}]</b> 전체 누적수익률 <b>${cur.cum[idx].r > 0 ? "+" : ""}${cur.cum[idx].r}%</b> (${cur.cum.length}개 업종 중 ${idx + 1}위)`;
  }
  $("summary").innerHTML = `업종 간 격차(${mMode === "std" ? "표준편차" : "IQR"})는 2024-H1 <b>${firstVal}%p</b>에서 시작해 <b>${maxItem.h}(${maxItem[mMode]}%p)</b>에 가장 크게 벌어졌다가 2026-H2 <b>${lastVal}%p</b>로 좁혀짐${secText}`;

  // SVG 선+막대 그래프
  const svg = $("chart"); svg.innerHTML = "";
  const W = 560, H = 260, L = 48, R = 20, T = 24, B = 36;
  const maxV = Math.max(...sp.map(d => d[mMode])) * 1.25;
  const sx = i => L + (i + 0.5) / sp.length * (W - L - R);
  const sy = v => H - B - (v / maxV) * (H - T - B);

  el("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, stroke: "var(--grid)" }, svg);
  const pts = [];
  sp.forEach((d, i) => {
    const x = sx(i), y = sy(d[mMode]);
    pts.push(`${x},${y}`);
    const bw = 34;
    el("rect", { x: x - bw/2, y: y, width: bw, height: H - B - y, fill: "var(--accent)", opacity: 0.25, rx: 4 }, svg);
    const tx = el("text", { x: x, y: H - B + 18, "text-anchor": "middle", fill: "var(--muted)", "font-size": 11 }, svg);
    tx.textContent = d.h;
    const tv = el("text", { x: x, y: y - 7, "text-anchor": "middle", fill: "var(--fg)", "font-size": 11, "font-weight": "bold" }, svg);
    tv.textContent = d[mMode].toFixed(1);
  });
  el("polyline", { fill: "none", stroke: "var(--accent)", "stroke-width": 2.5, points: pts.join(" ") }, svg);
  sp.forEach((d, i) => {
    el("circle", { cx: sx(i), cy: sy(d[mMode]), r: 4.5, fill: "var(--accent)" }, svg);
  });

  // 반기별 표
  $("spreadtable").innerHTML = `<tr><th>반기</th><th class="num">격차(%p)</th><th class="num">50% 설명 업종 수</th><th>차이 주도 상위 3개 업종</th></tr>` +
    sp.map(d => `<tr><td>${d.h}</td><td class="num">${d[mMode].toFixed(1)}</td><td class="num">${d.n50}개</td><td>${d.top3}</td></tr>`).join("");

  // 오른쪽 누적수익률 막대
  const box = $("cumbars"); box.innerHTML = "";
  const maxAbs = Math.max(...cur.cum.map(d => Math.abs(d.r)), 1);
  cur.cum.forEach((d, i) => {
    const row = document.createElement("div");
    row.className = "bar-row" + (hiSec && d.s === hiSec ? " hi" : "");
    const w = Math.max(4, Math.abs(d.r) / maxAbs * 180);
    const col = d.s === hiSec ? "var(--hi)" : (d.r >= 0 ? "var(--pos)" : "var(--neg)");
    row.innerHTML = `<span class="bar-name" title="${d.s}">${i + 1}. ${d.s}</span>` +
      `<span class="bar-fill" style="width:${w}px;background:${col}"></span>` +
      `<span>${d.r > 0 ? "+" : ""}${d.r.toFixed(1)}%</span>`;
    box.appendChild(row);
  });
}

$("sub").textContent = `분석 대상: ${DATA.period} · 보통주(추정) 기준, 종목 3개 이상 업종`;
DATA.sectors.forEach(s => {
  if (s === "증권") return;
  const o = document.createElement("option"); o.value = s; o.textContent = s; $("sector").appendChild(o);
});
$("weight").addEventListener("change", render);
$("metric").addEventListener("change", render);
$("sector").addEventListener("change", render);
render();
</script>
</body>
</html>
"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(HTML.replace("__DATA__", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))))
print(f"저장 완료: {OUT}")
