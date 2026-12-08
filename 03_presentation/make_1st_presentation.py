import glob, html, os

SLIDES = [
    ("시계열 1 · 업종별 수익률 궤적", ["q1*.html", "*q1*.html"]),
    ("시계열 2 · 수익률 분포와 변동성", ["q2*.html", "*q2*.html"]),
    ("시계열 3 · 거래대금과 변동성", ["q3*.html", "*q3*.html"]),
    ("시계열 4 · 업종 간 동조화(상관)", ["q4*.html", "*q4*.html"]),
    ("재무 1 · 영업이익률 vs 주가", ["fin1*.html"]),
    ("재무 2 · 실적발표 반응 속도", ["fin2*.html"]),
    ("재무 3 · 추정치 오차와 수정", ["fin3*.html"]),
    ("재무 4 · 부채비율과 변동성", ["fin4*.html"]),
    ("재무 5 · 저PBR 종목 2년반 성과", ["fin5*.html"]),
]

def find_file(patterns):
    for pat in patterns:
        matches = sorted(glob.glob(pat))
        if matches:
            return matches[-1]  # (1) 등 가장 최신 수정본 우선 선택
    return None

tabs_html, frames_html = [], []

for idx, (title, patterns) in enumerate(SLIDES):
    fpath = find_file(patterns)
    active = "active" if idx == 0 else ""
    tabs_html.append(f'<button class="tab {active}" onclick="go({idx})">{title}</button>')
    
    if fpath and os.path.exists(fpath):
        print(f"[연결 완료] {title}  <--  {fpath}")
        with open(fpath, "r", encoding="utf-8") as f:
            raw = f.read()
        escaped = html.escape(raw, quote=True)
        frames_html.append(f'<iframe id="f{idx}" class="slide {active}" srcdoc="{escaped}"></iframe>')
    else:
        print(f"[파일 없음] {title} (패턴 {patterns} 확인 필요)")
        msg = html.escape(f"<body style='font-family:sans-serif;padding:40px;'><h2>'{title}' 파일을 찾지 못했습니다.</h2></body>", quote=True)
        frames_html.append(f'<iframe id="f{idx}" class="slide {active}" srcdoc="{msg}"></iframe>')

MASTER = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>1차 발표 · 전체 업종 시계열 및 재무 분석 (총 9개 주제)</title>
<style>
  :root {{ color-scheme: light dark; --bg:#0f172a; --bar:#1e293b; --fg:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --border:#334155; }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin:0; padding:0; height:100%; overflow:hidden; background:var(--bg); color:var(--fg);
               font-family:"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif; display:flex; flex-direction:column; }}
  header {{ background:var(--bar); border-bottom:1px solid var(--border); padding:8px 12px; display:flex; align-items:center; gap:8px; flex-wrap:wrap; }}
  .nav-btns {{ display:flex; gap:4px; margin-right:6px; }}
  button {{ cursor:pointer; border:1px solid var(--border); background:#0f172a; color:var(--fg); padding:6px 10px; border-radius:6px; font-size:12px; font-weight:600; }}
  button:hover {{ border-color:var(--accent); }}
  .tabs {{ display:flex; gap:4px; flex-wrap:wrap; flex:1; }}
  .tab {{ background:transparent; color:var(--muted); font-weight:500; }}
  .tab.active {{ background:var(--accent); color:#0f172a; border-color:var(--accent); font-weight:700; }}
  .counter {{ font-size:12px; color:var(--muted); margin-left:auto; white-space:nowrap; }}
  main {{ flex:1; position:relative; width:100%; height:100%; }}
  iframe.slide {{ position:absolute; inset:0; width:100%; height:100%; border:none; display:none; }}
  iframe.slide.active {{ display:block; }}
</style>
</head>
<body>
<header>
  <div class="nav-btns">
    <button onclick="prev()" title="이전 슬라이드 (←)">◀ 이전</button>
    <button onclick="next()" title="다음 슬라이드 (→)">다음 ▶</button>
  </div>
  <div class="tabs">{''.join(tabs_html)}</div>
  <div class="counter" id="cnt">1 / {len(SLIDES)}</div>
</header>
<main>
  {''.join(frames_html)}
</main>
<script>
  let cur = 0;
  const total = {len(SLIDES)};
  function go(n) {{
    if (n < 0 || n >= total) return;
    document.querySelectorAll('.tab').forEach((t, i) => t.classList.toggle('active', i === n));
    document.querySelectorAll('.slide').forEach((f, i) => f.classList.toggle('active', i === n));
    cur = n;
    document.getElementById('cnt').textContent = `${{cur + 1}} / ${{total}}`;
  }}
  function prev() {{ go(cur - 1); }}
  function next() {{ go(cur + 1); }}
  document.addEventListener('keydown', e => {{
    if (e.key === 'ArrowRight' || e.key === 'PageDown') next();
    if (e.key === 'ArrowLeft' || e.key === 'PageUp') prev();
  }});
</script>
</body>
</html>"""

with open("1차발표_전체업종.html", "w", encoding="utf-8") as f:
    f.write(MASTER)
print("\n생성 완료: 1차발표_전체업종.html")
