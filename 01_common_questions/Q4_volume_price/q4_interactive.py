"""질문4 인터랙티브 그림: 거래량은 가격을 앞서는가, 뒤따르는가.

읽는 자료: stock_daily.csv
실행: python3 q4_interactive.py
생성: q4_interactive.html
"""
import json
import numpy as np
import pandas as pd

SRC = "stock_daily.csv"
OUT = "q4_interactive.html"
LIMIT = 0.31

df = pd.read_csv(SRC, dtype={"code": str}, encoding="utf-8-sig",
                 usecols=["date", "code", "kind", "sector", "close", "prev_close", "volume"])
df = df[(df["kind"] == "보통주(추정)") & df["sector"].notna() & (df["sector"] != "")].copy()
for col in ["close", "prev_close", "volume"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df = df.dropna(subset=["close", "prev_close", "volume"]).sort_values(["code", "date"])
df["ret"] = df["close"] / df["prev_close"] - 1.0
df = df[df["ret"].abs() <= LIMIT].copy()

g = df.groupby("code")
df["vol_ma20"] = g["volume"].transform(lambda s: s.shift(1).rolling(20, min_periods=15).mean())
df["vol_ratio"] = df["volume"] / df["vol_ma20"]

for h in [5, 10, 20]:
    df[f"fwd_{h}"] = (g["close"].shift(-h) / df["close"] - 1.0) * 100

valid = df.dropna(subset=["vol_ratio", "fwd_5", "fwd_10", "fwd_20"]).copy()
# 극단 미래수익률(액면분할 등 잔여 이상치) 필터
for h in [5, 10, 20]:
    valid = valid[valid[f"fwd_{h}"].between(-80, 200)]

sectors = sorted(list(valid["sector"].value_counts()[lambda s: s >= 200].index))

def calc_stats(sub_df):
    res = {}
    for mult in [1.5, 2.0, 3.0]:
        key = str(mult)
        surge = sub_df[sub_df["vol_ratio"] >= mult]
        norm = sub_df[sub_df["vol_ratio"] < mult]
        res[key] = {
            "n": int(len(surge)),
            "s5": round(float(surge["fwd_5"].mean()), 2) if len(surge) else 0,
            "n5": round(float(norm["fwd_5"].mean()), 2) if len(norm) else 0,
            "s10": round(float(surge["fwd_10"].mean()), 2) if len(surge) else 0,
            "n10": round(float(norm["fwd_10"].mean()), 2) if len(norm) else 0,
            "s20": round(float(surge["fwd_20"].mean()), 2) if len(surge) else 0,
            "n20": round(float(norm["fwd_20"].mean()), 2) if len(norm) else 0,
        }
    return res

payload = {
    "ALL": calc_stats(valid),
    "by_sec": {s: calc_stats(valid[valid["sector"] == s]) for s in sectors},
    "sectors": sectors
}

HTML = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>질문4 · 거래량 급증과 이후 수익률</title>
<style>
  :root { color-scheme: light dark; --bg:#ffffff; --fg:#1f2328; --muted:#656d76; --grid:#d8dee4; --card:#f6f8fa;
          --surge:#e45756; --norm:#4c78a8; }
  @media (prefers-color-scheme: dark) { :root { --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1; --grid:#30363d; --card:#161b22;
          --surge:#ff7b72; --norm:#6ea8fe; } }
  * { box-sizing: border-box; }
  body { margin:0; padding:16px; background:var(--bg); color:var(--fg);
         font-family: "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif; line-height:1.5; }
  h1 { font-size:20px; margin:0 0 4px; }
  .sub { color:var(--muted); font-size:13px; margin:0 0 12px; }
  .controls { display:flex; flex-wrap:wrap; gap:12px 20px; align-items:center; margin:0 0 10px; }
  label { font-size:14px; } select { font-size:14px; padding:4px 8px; background:var(--card); color:var(--fg); border:1px solid var(--grid); border-radius:6px; }
  .summary { font-size:15px; margin:6px 0 12px; padding:10px 12px; background:var(--card); border-left:4px solid var(--surge); border-radius:6px; }
  .row { display:flex; flex-wrap:wrap; gap:16px; }
  .panel { background:var(--card); border:1px solid var(--grid); border-radius:10px; padding:12px; flex:1 1 420px; }
  .panel h2 { font-size:15px; margin:0 0 8px; }
  svg { width:100%; height:auto; display:block; }
  table { border-collapse:collapse; width:100%; font-size:13px; margin-top:8px; }
  th, td { text-align:left; padding:5px 8px; border-bottom:1px solid var(--grid); }
  th { color:var(--muted); } td.num { text-align:right; }
</style>
</head>
<body>
<h1>질문 4 · 거래량은 가격을 앞서는가, 뒤따르는가</h1>
<p class="sub">직전 20거래일 평균 거래량 대비 급증 발생 후 5·10·20거래일 누적수익률 비교 (보통주 추정)</p>

<div class="controls">
  <label>거래량 급증 정의 (직전 20일 평균 대비)
    <select id="mult">
      <option value="1.5">1.5배 이상</option>
      <option value="2.0" selected>2.0배 이상 (기본)</option>
      <option value="3.0">3.0배 이상 (강한 급증)</option>
    </select>
  </label>
  <label>대상 범위 (2차 발표용)
    <select id="sector"><option value="ALL">(전체 시장)</option><option value="증권">증권 업종만</option></select>
  </label>
</div>

<div class="summary" id="summary"></div>

<div class="row">
  <div class="panel">
    <h2>1. 거래량 급증 뒤 5·10·20일 평균 수익률 (급증 뒤 vs 평소)</h2>
    <svg id="chart" viewBox="0 0 520 270"></svg>
  </div>
  <div class="panel">
    <h2>2. 민감도 점검: 급증 정의(배수)를 바꿨을 때 결과가 바뀌는가</h2>
    <table id="sens"></table>
  </div>
</div>

<script>
const DATA = __DATA__;
const $ = id => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
function el(name, attrs, parent) {
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}

function render() {
  const m = $("mult").value;
  const sec = $("sector").value;
  const pack = sec === "ALL" ? DATA.ALL : DATA.by_sec[sec];
  const cur = pack[m];
  const targetName = sec === "ALL" ? "전체 시장" : `[${sec}] 업종`;

  $("summary").innerHTML = `${targetName} 기준 거래량 <b>${m}배 이상</b> 급증 사건 <b>${cur.n.toLocaleString()}건</b> 발생 · 급증 뒤 5일 평균 수익률 <b>+${cur.s5.toFixed(2)}%</b> (평소 +${cur.n5.toFixed(2)}% 대비 <b>+${(cur.s5 - cur.n5).toFixed(2)}%p</b> 높음)`;

  // 그룹 막대그래프 (5일, 10일, 20일)
  const svg = $("chart"); svg.innerHTML = "";
  const W = 520, H = 260, L = 48, R = 20, T = 30, B = 40;
  const horizons = [
    { label: "5일 뒤", s: cur.s5, n: cur.n5 },
    { label: "10일 뒤", s: cur.s10, n: cur.n10 },
    { label: "20일 뒤", s: cur.s20, n: cur.n20 }
  ];
  const maxV = Math.max(...horizons.flatMap(h => [h.s, h.n]), 1) * 1.25;
  const minV = Math.min(...horizons.flatMap(h => [h.s, h.n]), 0);
  const span = maxV - minV;
  const sy = v => H - B - ((v - minV) / span) * (H - T - B);
  const y0 = sy(0);

  el("line", { x1: L, x2: W - R, y1: y0, y2: y0, stroke: "var(--grid)", "stroke-width": 1.2 }, svg);
  horizons.forEach((h, i) => {
    const cx = L + (i + 0.5) / 3 * (W - L - R);
    const bw = 34;
    // 급증 뒤
    const hs = Math.abs(sy(h.s) - y0);
    el("rect", { x: cx - bw - 3, y: Math.min(y0, sy(h.s)), width: bw, height: Math.max(2, hs), fill: "var(--surge)", rx: 4 }, svg);
    const ts = el("text", { x: cx - bw/2 - 3, y: sy(h.s) - 6, "text-anchor": "middle", fill: "var(--fg)", "font-size": 11, "font-weight": "bold" }, svg);
    ts.textContent = (h.s >= 0 ? "+" : "") + h.s.toFixed(2) + "%";

    // 평소
    const hn = Math.abs(sy(h.n) - y0);
    el("rect", { x: cx + 3, y: Math.min(y0, sy(h.n)), width: bw, height: Math.max(2, hn), fill: "var(--norm)", rx: 4 }, svg);
    const tn = el("text", { x: cx + bw/2 + 3, y: sy(h.n) - 6, "text-anchor": "middle", fill: "var(--muted)", "font-size": 11 }, svg);
    tn.textContent = (h.n >= 0 ? "+" : "") + h.n.toFixed(2) + "%";

    const tl = el("text", { x: cx, y: H - B + 18, "text-anchor": "middle", fill: "var(--fg)", "font-size": 12 }, svg);
    tl.textContent = h.label;
  });

  // 범례
  el("rect", { x: W - 180, y: 8, width: 10, height: 10, fill: "var(--surge)", rx: 2 }, svg);
  const l1 = el("text", { x: W - 166, y: 17, fill: "var(--fg)", "font-size": 11 }, svg); l1.textContent = "거래량 급증 뒤";
  el("rect", { x: W - 90, y: 8, width: 10, height: 10, fill: "var(--norm)", rx: 2 }, svg);
  const l2 = el("text", { x: W - 76, y: 17, fill: "var(--fg)", "font-size": 11 }, svg); l2.textContent = "평소 비교군";

  // 민감도 표
  $("sens").innerHTML = `<tr><th>급증 기준</th><th class="num">사건 수</th><th class="num">5일 수익률</th><th class="num">10일 수익률</th><th class="num">20일 수익률</th></tr>` +
    ["1.5", "2.0", "3.0"].map(k => {
      const r = pack[k];
      return `<tr style="${k === m ? 'background:rgba(228,87,86,0.15);font-weight:bold;' : ''}">` +
        `<td>${k}배 이상</td><td class="num">${r.n.toLocaleString()}건</td>` +
        `<td class="num">+${r.s5.toFixed(2)}% (평소 +${r.n5.toFixed(2)}%)</td>` +
        `<td class="num">+${r.s10.toFixed(2)}%</td><td class="num">+${r.s20.toFixed(2)}%</td></tr>`;
    }).join("");
}

DATA.sectors.forEach(s => {
  if (s === "증권") return;
  const o = document.createElement("option"); o.value = s; o.textContent = s; $("sector").appendChild(o);
});
$("mult").addEventListener("change", render);
$("sector").addEventListener("change", render);
render();
</script>
</body>
</html>
"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(HTML.replace("__DATA__", json.dumps(payload, ensure_ascii=False, separators=(",", ":"))))
print(f"저장 완료: {OUT}")
