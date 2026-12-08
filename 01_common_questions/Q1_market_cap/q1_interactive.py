"""질문1 인터랙티브 그림: 점에 마우스를 올리면 어떤 종목인지 보인다.

stock_daily.csv만 읽는다(원본 HTML은 다시 읽지 않음).
실행:  python3 q1_interactive.py
만들어지는 것: q1_interactive.html  (브라우저로 열면 됨. 설치 필요 없음, 인터넷 연결도 필요 없음)

그림에서 할 수 있는 것
- 점에 마우스를 올리면 종목명·업종·처음/끝 순위·시가총액이 뜬다
- '상위 몇 개' 선택(10/20/30/50/100)에 따라 유지·이탈·신규 종목이 바뀐다
- 업종을 고르면 그 업종의 점·막대만 진하게 강조된다
- 아래 표에 '밀려난 종목'과 '새로 들어온 종목'의 이름이 전부 나온다

정의(교수님 정의 메모와 동일): 보통주(추정)만, 시작 20거래일 평균 시가총액 순위 vs 끝 20거래일 평균 시가총액 순위
"""
import json
import sys

import pandas as pd

SRC = "stock_daily.csv"
OUT = "q1_interactive.html"
WINDOW = 20
KEEP_TOP = 150  # 처음 또는 끝 순위가 이 안에 드는 종목만 화면용 자료에 넣는다

df = pd.read_csv(SRC, dtype={"code": str}, encoding="utf-8-sig",
                 usecols=["date", "code", "name", "kind", "sector", "mktcap_eok"])
df = df[df["kind"] == "보통주(추정)"].copy()
df["mktcap_eok"] = pd.to_numeric(df["mktcap_eok"], errors="coerce")
df = df.dropna(subset=["mktcap_eok"]).sort_values("date")

dates = sorted(df["date"].unique())
first_days, last_days = dates[:WINDOW], dates[-WINDOW:]

cap_first = df[df["date"].isin(first_days)].groupby("code")["mktcap_eok"].mean()
cap_last = df[df["date"].isin(last_days)].groupby("code")["mktcap_eok"].mean()
rank_first = cap_first.rank(ascending=False, method="first").astype(int)
rank_last = cap_last.rank(ascending=False, method="first").astype(int)

name_of = df.groupby("code")["name"].agg(lambda s: s.dropna().iloc[-1] if s.notna().any() else "")
sector_of = df.groupby("code")["sector"].agg(
    lambda s: s[s.notna() & (s != "")].iloc[-1] if (s.notna() & (s != "")).any() else "")

codes = set(rank_first[rank_first <= KEEP_TOP].index) | set(rank_last[rank_last <= KEEP_TOP].index)
records = []
for c in sorted(codes):
    records.append({
        "c": c,
        "n": name_of.get(c, c) or c,
        "s": sector_of.get(c, "") or "(업종 없음)",
        "rf": int(rank_first[c]) if c in rank_first.index else None,
        "rl": int(rank_last[c]) if c in rank_last.index else None,
        "cf": round(float(cap_first[c])) if c in cap_first.index else None,
        "cl": round(float(cap_last[c])) if c in cap_last.index else None,
    })

meta = {
    "first": f"{first_days[0]} ~ {first_days[-1]}",
    "last": f"{last_days[0]} ~ {last_days[-1]}",
    "first_short": first_days[0][:7],
    "last_short": last_days[-1][:7],
    "n_first": int(len(rank_first)),
    "n_last": int(len(rank_last)),
}

HTML = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>질문1 · 시가총액 순위 변화</title>
<style>
  :root { color-scheme: light dark; --bg:#ffffff; --fg:#1f2328; --muted:#656d76; --grid:#d8dee4; --card:#f6f8fa;
          --stay:#3b6fb6; --drop:#d9483b; --enter:#2e8b57; --none:#8c959f; --hi:#f59e0b; }
  @media (prefers-color-scheme: dark) { :root { --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1; --grid:#30363d; --card:#161b22;
          --stay:#6ea8fe; --drop:#ff7b72; --enter:#56d364; --none:#8b949e; --hi:#f0b429; } }
  * { box-sizing: border-box; }
  body { margin:0; padding:16px; background:var(--bg); color:var(--fg);
         font-family: "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif; line-height:1.5; }
  h1 { font-size:20px; margin:0 0 4px; }
  .sub { color:var(--muted); font-size:13px; margin:0 0 12px; }
  .controls { display:flex; flex-wrap:wrap; gap:12px 20px; align-items:center; margin:0 0 10px; }
  label { font-size:14px; } select { font-size:14px; padding:3px 6px; background:var(--card); color:var(--fg); border:1px solid var(--grid); border-radius:6px; }
  .summary { font-size:15px; margin:6px 0 12px; } .summary b { font-weight:700; }
  .row { display:flex; flex-wrap:wrap; gap:16px; align-items:flex-start; }
  .panel { background:var(--card); border:1px solid var(--grid); border-radius:10px; padding:10px; }
  .left { flex: 1 1 520px; min-width:300px; } .right { flex: 1 1 360px; min-width:280px; }
  .panel h2 { font-size:15px; margin:0 0 6px; }
  svg { width:100%; height:auto; display:block; }
  .axis text { fill:var(--muted); font-size:11px; } .axis line, .axis path { stroke:var(--grid); }
  .legend { display:flex; flex-wrap:wrap; gap:4px 14px; font-size:12px; color:var(--muted); margin-top:6px; }
  .legend i { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:4px; vertical-align:-1px; }
  .bar { display:flex; align-items:center; gap:8px; margin:3px 0; cursor:default; font-size:13px; }
  .bar .name { width:150px; flex:none; text-align:right; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .bar .fill { height:16px; background:var(--enter); border-radius:3px; min-width:4px; }
  .bar .cnt { color:var(--muted); font-size:12px; }
  .bar.dim { opacity:.3; }
  .lists { display:flex; flex-wrap:wrap; gap:16px; margin-top:16px; }
  .lists .panel { flex:1 1 380px; }
  table { border-collapse:collapse; width:100%; font-size:13px; }
  th, td { text-align:left; padding:3px 6px; border-bottom:1px solid var(--grid); } th { color:var(--muted); font-weight:600; }
  td.num { text-align:right; white-space:nowrap; }
  #tip { position:fixed; pointer-events:none; z-index:10; display:none; max-width:280px; padding:8px 10px; font-size:13px;
         background:#111827; color:#f9fafb; border-radius:8px; box-shadow:0 4px 14px rgba(0,0,0,.35); }
  #tip b { font-size:14px; } #tip .m { color:#cbd5e1; }
  .note { color:var(--muted); font-size:12px; margin-top:14px; }
</style>
</head>
<body>
<h1>질문 1 · 시가총액 순위는 2년 반 동안 얼마나 바뀌었는가</h1>
<p class="sub" id="sub"></p>

<div class="controls">
  <label>비교할 상위 종목 수
    <select id="topn">
      <option value="10">상위 10</option><option value="20">상위 20</option>
      <option value="30" selected>상위 30</option><option value="50">상위 50</option><option value="100">상위 100</option>
    </select>
  </label>
  <label>강조할 업종
    <select id="sector"><option value="">(전체)</option></select>
  </label>
</div>
<div class="summary" id="summary"></div>

<div class="row">
  <div class="panel left">
    <h2 id="lefttitle"></h2>
    <svg id="scatter" viewBox="0 0 640 520" role="img" aria-label="시가총액 순위 변화 산점도"></svg>
    <div class="legend">
      <span><i style="background:var(--stay)"></i>상위권 유지</span>
      <span><i style="background:var(--drop)"></i>상위권 밖으로 이탈</span>
      <span><i style="background:var(--none)"></i>끝 구간에 자료 없음(상장폐지 등)</span>
      <span>점선 = 순위 그대로</span>
    </div>
  </div>
  <div class="panel right">
    <h2 id="righttitle"></h2>
    <div id="bars"></div>
  </div>
</div>

<div class="lists">
  <div class="panel"><h2 id="droptitle"></h2><table id="droptable"></table></div>
  <div class="panel"><h2 id="entertitle"></h2><table id="entertable"></table></div>
</div>

<p class="note" id="note"></p>
<div id="tip"></div>

<script>
const DATA = __DATA__;
const META = __META__;

// ---------- 계산: 상위 N 기준으로 유지·이탈·신규를 가른다 ----------
function compute(N) {
  const startTop = DATA.filter(d => d.rf !== null && d.rf <= N);
  const stay = startTop.filter(d => d.rl !== null && d.rl <= N);
  const drop = startTop.filter(d => d.rl === null || d.rl > N);
  const enter = DATA.filter(d => d.rl !== null && d.rl <= N && (d.rf === null || d.rf > N));
  enter.sort((a, b) => a.rl - b.rl);
  drop.sort((a, b) => a.rf - b.rf);
  return { startTop, stay, drop, enter };
}
function fmtCap(v) {
  if (v === null || v === undefined) return "자료 없음";
  if (v >= 10000) return (v / 10000).toLocaleString("ko-KR", { maximumFractionDigits: 1 }) + "조원";
  return v.toLocaleString("ko-KR") + "억원";
}
function rankText(r, tag) { return r === null ? tag : r + "위"; }

// ---------- 화면 ----------
const $ = id => document.getElementById(id);
const tip = $("tip");
const NS = "http://www.w3.org/2000/svg";
function el(name, attrs, parent) {
  const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function showTip(html, ev) {
  tip.innerHTML = html; tip.style.display = "block";
  const pad = 14, w = tip.offsetWidth, h = tip.offsetHeight;
  let x = ev.clientX + pad, y = ev.clientY + pad;
  if (x + w > window.innerWidth - 4) x = ev.clientX - w - pad;
  if (y + h > window.innerHeight - 4) y = ev.clientY - h - pad;
  tip.style.left = Math.max(4, x) + "px"; tip.style.top = Math.max(4, y) + "px";
}
function hideTip() { tip.style.display = "none"; }
function dotTip(d) {
  const mv = (d.rf !== null && d.rl !== null) ? (d.rf - d.rl) : null;
  const mvText = mv === null ? "" : (mv > 0 ? ` (▲${mv}계단)` : mv < 0 ? ` (▼${-mv}계단)` : " (변화 없음)");
  return `<b>${d.n}</b> <span class="m">${d.c}</span><br>` +
    `<span class="m">업종</span> ${d.s}<br>` +
    `<span class="m">${META.first_short}</span> ${rankText(d.rf, "자료 없음")} · ${fmtCap(d.cf)}<br>` +
    `<span class="m">${META.last_short}</span> ${rankText(d.rl, "자료 없음(상장폐지 등)")} · ${fmtCap(d.cl)}${mvText}`;
}

function drawScatter(N, res, hiSector) {
  const svg = $("scatter"); svg.innerHTML = "";
  const W = 640, H = 520, L = 62, R = 18, T = 20, B = 52;
  const ycap = Math.max(60, Math.ceil(N * 2.5 / 10) * 10);
  const ymax = ycap * 1.14;
  const sx = r => L + (r - 0.5) / N * (W - L - R);
  const sy = r => H - B - (r / ymax) * (H - T - B);
  const g = el("g", { class: "axis" }, svg);

  // 격자·눈금
  const xstep = N <= 20 ? 5 : N <= 50 ? 10 : 20;
  for (let v = 0; v <= N; v += xstep) {
    const x = sx(Math.max(v, 0.5));
    el("line", { x1: x, x2: x, y1: T, y2: H - B, "stroke-dasharray": "2 4" }, g);
    const t = el("text", { x: x, y: H - B + 16, "text-anchor": "middle" }, g); t.textContent = v === 0 ? 1 : v;
  }
  const ystep = ycap <= 80 ? 10 : ycap <= 160 ? 20 : 50;
  for (let v = 0; v <= ycap; v += ystep) {
    const y = sy(Math.max(v, 1));
    el("line", { x1: L, x2: W - R, y1: y, y2: y, "stroke-dasharray": "2 4" }, g);
    const t = el("text", { x: L - 8, y: y + 4, "text-anchor": "end" }, g); t.textContent = v === 0 ? 1 : v;
  }
  const noneY = sy(ycap * 1.08);
  const tn = el("text", { x: L - 8, y: noneY + 4, "text-anchor": "end" }, g); tn.textContent = "없음";

  // 기준선: 순위 그대로, 상위 N 경계
  el("line", { x1: sx(0.5), y1: sy(0.5), x2: sx(N + 0.5), y2: sy(N + 0.5), stroke: "var(--muted)", "stroke-width": 1.2, "stroke-dasharray": "5 4" }, svg);
  el("line", { x1: L, x2: W - R, y1: sy(N + 0.5), y2: sy(N + 0.5), stroke: "var(--muted)", "stroke-width": 1, opacity: .6 }, svg);
  const lab = el("text", { x: W - R - 4, y: sy(N + 0.5) - 5, "text-anchor": "end", fill: "var(--muted)", "font-size": 11 }, svg);
  lab.textContent = `상위 ${N}위 경계`;

  // 축 이름
  const xl = el("text", { x: (L + W - R) / 2, y: H - 10, "text-anchor": "middle", fill: "var(--fg)", "font-size": 12 }, svg);
  xl.textContent = `${META.first_short} 기준 순위 (처음)`;
  const yl = el("text", { x: 14, y: (T + H - B) / 2, "text-anchor": "middle", fill: "var(--fg)", "font-size": 12, transform: `rotate(-90 14 ${(T + H - B) / 2})` }, svg);
  yl.textContent = `${META.last_short} 기준 순위 (끝) · 위로 갈수록 순위 하락`;

  // 점
  const sorted = res.startTop.slice().sort((a, b) => (hiSector && a.s === hiSector) - (hiSector && b.s === hiSector));
  sorted.forEach(d => {
    const none = d.rl === null;
    const clipped = !none && d.rl > ycap;
    const yv = none ? ycap * 1.08 : (clipped ? ycap : d.rl);
    const color = none ? "var(--none)" : (d.rl <= N ? "var(--stay)" : "var(--drop)");
    const isHi = hiSector && d.s === hiSector;
    const dim = hiSector && !isHi;
    const c = el("circle", {
      cx: sx(d.rf), cy: sy(yv), r: isHi ? 8 : 5.5, fill: color, opacity: dim ? 0.22 : 0.95,
      stroke: isHi ? "var(--hi)" : "var(--bg)", "stroke-width": isHi ? 3 : 1, style: "cursor:pointer"
    }, svg);
    if (clipped) c.setAttribute("fill-opacity", 0.55);
    c.addEventListener("mousemove", ev => showTip(dotTip(d), ev));
    c.addEventListener("mouseleave", hideTip);
  });
}

function drawBars(N, res, hiSector) {
  const box = $("bars"); box.innerHTML = "";
  const by = {};
  res.enter.forEach(d => { (by[d.s] = by[d.s] || []).push(d); });
  const rows = Object.entries(by).sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], "ko"));
  if (!rows.length) { box.textContent = "새로 들어온 종목이 없습니다."; return; }
  const max = rows[0][1].length;
  rows.forEach(([s, arr]) => {
    const row = document.createElement("div");
    row.className = "bar" + (hiSector && s !== hiSector ? " dim" : "");
    row.innerHTML = `<span class="name" title="${s}">${s}</span><span class="fill" style="width:${Math.max(6, arr.length / max * 150)}px"></span><span class="cnt">${arr.length}개</span>`;
    const html = `<b>${s}</b> · 새로 들어온 ${arr.length}개<br>` + arr.map(d =>
      `${d.n} <span class="m">(${rankText(d.rf, "시작 때 자료 없음")} → ${d.rl}위)</span>`).join("<br>");
    row.addEventListener("mousemove", ev => showTip(html, ev));
    row.addEventListener("mouseleave", hideTip);
    box.appendChild(row);
  });
}

function fillTable(id, header, rows) {
  const t = $(id);
  t.innerHTML = `<tr>${header.map(h => `<th>${h}</th>`).join("")}</tr>` +
    rows.map(r => `<tr>${r.map((v, i) => `<td class="${i >= 2 ? "num" : ""}">${v}</td>`).join("")}</tr>`).join("");
}

function render() {
  const N = +$("topn").value, hi = $("sector").value;
  const res = compute(N);
  $("summary").innerHTML = `처음 상위 ${N} 중 <b>${res.stay.length}개</b>는 지금도 상위 ${N}위 안, ` +
    `<b>${res.drop.length}개</b>는 밀려남 · 새로 들어온 종목 <b>${res.enter.length}개</b>`;
  $("lefttitle").textContent = `처음 상위 ${N} 종목은 지금 몇 위인가 (점 하나 = 종목 하나, 점에 마우스를 올려 보세요)`;
  $("righttitle").textContent = `새로 상위 ${N}에 들어온 종목의 업종 (막대에 마우스를 올려 보세요)`;
  $("droptitle").textContent = `상위 ${N}에서 밀려난 종목 (${res.drop.length}개)`;
  $("entertitle").textContent = `새로 상위 ${N}에 들어온 종목 (${res.enter.length}개)`;
  drawScatter(N, res, hi); drawBars(N, res, hi);
  fillTable("droptable", ["종목", "업종", "처음", "끝"],
    res.drop.map(d => [d.n, d.s, d.rf + "위", d.rl === null ? "자료 없음" : d.rl + "위"]));
  fillTable("entertable", ["종목", "업종", "처음", "끝"],
    res.enter.map(d => [d.n, d.s, d.rf === null ? "자료 없음" : d.rf + "위", d.rl + "위"]));
}

function init() {
  $("sub").textContent = `보통주(추정)만 비교 · 처음 = ${META.first} 20거래일 평균 시가총액 순위, 끝 = ${META.last} 20거래일 평균 시가총액 순위`;
  $("note").textContent = `순위는 시가총액 20거래일 평균으로 매긴 것이며 ETF·ETN·우선주·스팩은 제외했습니다(이름으로 추정한 분류). ` +
    `처음 구간 비교 대상 ${META.n_first.toLocaleString("ko-KR")}종목, 끝 구간 ${META.n_last.toLocaleString("ko-KR")}종목. ` +
    `끝 구간에 자료가 없는 종목은 상장폐지·이름 변경·코드 변경 등일 수 있어 확인이 필요합니다.`;
  const secs = Array.from(new Set(DATA.map(d => d.s))).sort((a, b) => a.localeCompare(b, "ko"));
  secs.forEach(s => { const o = document.createElement("option"); o.value = s; o.textContent = s; $("sector").appendChild(o); });
  $("topn").addEventListener("change", render); $("sector").addEventListener("change", render);
  render();
}
if (typeof document !== "undefined" && document.getElementById("topn")) init();
</script>
</body>
</html>
"""

payload = json.dumps(records, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = HTML.replace("__DATA__", payload).replace("__META__", json.dumps(meta, ensure_ascii=False))
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"종목 {len(records)}개를 담았습니다. (처음 구간 {meta['n_first']:,}종목, 끝 구간 {meta['n_last']:,}종목 비교)")
for n in (30, 50):
    sf = set(rank_first[rank_first <= n].index); sl = set(rank_last[rank_last <= n].index)
    print(f"상위 {n}: 유지 {len(sf & sl)}개 / 이탈 {len(sf - sl)}개 / 신규 {len(sl - sf)}개")
print(f"저장: {OUT} (크기 {len(html) / 1024:.0f}KB)")
