"""
07_generate_figures.py
======================
data/processed/ 안의 정제 CSV·JSON 파일만 읽어 보고서(report/report.md)의
모든 그림(figures/fig01 ~ fig10)을 GitHub 규격으로 재생성한다.

규격 준수:
  - 가로 1,600px (width=8인치, dpi=200), 흰 배경(facecolor="white")
  - 축 이름·눈금 12pt 이상, 한글 글꼴 자동 탐색 + unicode_minus=False
  - 다중 패널은 세로 배치(nrows=2, ncols=1), 이중 y축 미사용
  - 모든 그림에 문장형 제목, 축 단위, 기준선, 출처·기간·표본 수 각주 포함

실행:
  python code/07_generate_figures.py
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def setup_korean_font():
    """OS별 한글 글꼴 자동 탐색 및 12pt 이상 기본 스타일 설정."""
    cands = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    ]
    loaded_name = None
    for p in cands:
        if Path(p).exists():
            fm.fontManager.addfont(p)
            loaded_name = fm.FontProperties(fname=p).get_name()
            break
    if not loaded_name:
        installed = {f.name for f in fm.fontManager.ttflist}
        for name in ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR"]:
            if name in installed:
                loaded_name = name
                break
    if loaded_name:
        plt.rcParams["font.family"] = loaded_name

    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 200
    plt.rcParams["savefig.dpi"] = 200
    plt.rcParams["savefig.facecolor"] = "white"
    plt.rcParams["figure.facecolor"] = "white"
    plt.rcParams["axes.facecolor"] = "white"
    plt.rcParams["font.size"] = 12
    plt.rcParams["axes.titlesize"] = 13
    plt.rcParams["axes.labelsize"] = 12
    plt.rcParams["xtick.labelsize"] = 12
    plt.rcParams["ytick.labelsize"] = 12
    plt.rcParams["legend.fontsize"] = 11
    plt.rcParams["axes.edgecolor"] = "#94a3b8"
    plt.rcParams["axes.linewidth"] = 0.9


def add_source(fig, text: str):
    fig.text(0.01, 0.008, text, fontsize=10.5, color="#475569", ha="left", va="bottom")


def save_fig(fig, fname: str, top_pad=0.95, bottom_pad=0.06):
    fig.tight_layout(rect=[0.0, bottom_pad, 1.0, top_pad])
    out = FIG_DIR / fname
    fig.savefig(out, dpi=200, facecolor="white", transparent=False)
    plt.close(fig)
    print(f"  [OK] {out.name}")


def main():
    setup_korean_font()
    print(f"Generating 10 GitHub-ready figures from {DATA_DIR} ...")

    # Load processed data
    q1_top = json.loads((DATA_DIR / "q1_top_stocks.json").read_text(encoding="utf-8"))
    q1_supp = json.loads((DATA_DIR / "q1_supplement.json").read_text(encoding="utf-8"))
    q2_semi = json.loads((DATA_DIR / "q2_semiannual_spread.json").read_text(encoding="utf-8"))
    q2_mon = pd.read_csv(DATA_DIR / "q2_monthly_dispersion.csv", encoding="utf-8-sig")
    q3_roll = pd.read_csv(DATA_DIR / "q3_rolling_corr.csv", encoding="utf-8-sig")
    q3_fr = json.loads((DATA_DIR / "q3_forbes_rigobon.json").read_text(encoding="utf-8"))
    q4_grid = pd.read_csv(DATA_DIR / "q4_sensitivity_grid.csv", encoding="utf-8-sig")
    D2 = json.loads((DATA_DIR / "sec20_presentation_data.json").read_text(encoding="utf-8"))
    stocks20 = D2["stocks"]

    # ==================================================================
    # Fig 01: Q1 시가총액 순위 변화 + 무작위 기준선 비교 (세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.2))
    start30 = [d for d in q1_top if d["rf"] is not None and d["rf"] <= 30]
    ann_off = {
        "삼성전자": (8, -14), "SK하이닉스": (8, 8), "LG화학": (8, 2),
        "에코프로비엠": (8, 2), "카카오": (8, 2), "포스코퓨처엠": (8, 2),
        "메리츠금융지주": (-92, -10), "HLB": (-42, -4),
    }
    for d in start30:
        y = min(d["rl"] if d["rl"] is not None else 112, 112)
        stay = d["rl"] is not None and d["rl"] <= 30
        col = "#1d4ed8" if stay else "#dc2626"
        ax1.scatter(d["rf"], y, color=col, s=68, alpha=0.9, edgecolors="white", lw=0.8, zorder=3)
        if d["n"] in ann_off:
            ax1.annotate(d["n"], (d["rf"], y), xytext=ann_off[d["n"]], textcoords="offset points", fontsize=10.5)
    ax1.scatter([], [], color="#1d4ed8", s=68, label="상위 30위 유지 (19종목)")
    ax1.scatter([], [], color="#dc2626", s=68, label="상위 30위 이탈 (11종목)")
    ax1.plot([1, 30], [1, 30], "--", color="#64748b", lw=1.2, label="순위 변동 없음")
    ax1.axhline(30.5, color="#dc2626", ls=":", lw=1.5, label="상위 30위 경계")
    ax1.invert_yaxis()
    ax1.set_xlim(0, 32)
    ax1.set_ylim(116, -6)
    ax1.set_xlabel("초기 시가총액 순위 (2024.03~04, 20일 평균)")
    ax1.set_ylabel("말기 시가총액 순위 (2026.08~09)")
    ax1.set_title("초기 상위 30위 중 19개 유지·11개 이탈(2차전지·플랫폼 중심)", fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="lower left", frameon=True)

    # Panel 2: 실제 유지 개수 vs GBM 무작위 기준선 (상위 10, 20, 30, 50, 100)
    ns = ["10", "20", "30", "50", "100"]
    x = np.arange(len(ns))
    w = 0.34
    actual_pct = [q1_supp["window_20d"]["by_topn"][n]["stay_pct"] for n in ns]
    gbm_pct = [q1_supp["random_baselines"]["gbm_independent_sim_mean"][n] / int(n) * 100 for n in ns]
    b1 = ax2.bar(x - w/2, actual_pct, w, color="#1d4ed8", alpha=0.9, label="실제 관측 유지율 (%)")
    b2 = ax2.bar(x + w/2, gbm_pct, w, color="#94a3b8", alpha=0.85, label="독립 GBM 무작위 기준선 (500회 평균)")
    for b in b1:
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=10.5, fontweight="bold", color="#1e3a8a")
    for b in b2:
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=10.5, color="#475569")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"상위 {n}위" for n in ns])
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("상위권 유지율 (%)")
    ax2.set_title("상위권 유지율은 독립 GBM 무작위 기준선과 유사하거나 소폭 상회", fontweight="bold")
    ax2.grid(True, axis="y", ls="--", alpha=0.35)
    ax2.legend(loc="upper left", frameon=True)
    add_source(fig, "출처: 수업 아카이브(네이버 금융) | 기간: 2024.03.27~2026.09.02 (591일) | 표본: 보통주 2,475(시작)·2,603(끝)종목")
    save_fig(fig, "fig01_q1_marketcap_turnover.png")

    # ==================================================================
    # Fig 02: Q2 업종 간 수익률 격차 (월별 추이 + 반기별 시총/동일 비교, 세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.0))
    mon_valid = q2_mon[q2_mon["n_days"] >= 10].copy().reset_index(drop=True)
    xm = np.arange(len(mon_valid))
    ax1.plot(xm, mon_valid["vw_std_pct"], "o-", color="#1d4ed8", lw=2.3, markersize=5.5, label="시가총액 가중 표준편차 (%p)")
    ax1.plot(xm, mon_valid["ew_std_pct"], "s--", color="#d97706", lw=1.9, markersize=5, label="동일 가중 표준편차 (%p)")
    avg_vw = mon_valid["vw_std_pct"].mean()
    ax1.axhline(avg_vw, color="#64748b", ls=":", lw=1.3, label=f"전체 기간 시총가중 월평균 ({avg_vw:.1f}%p)")
    # 최고 월 강조
    pk_i = int(mon_valid["vw_std_pct"].idxmax())
    ax1.annotate(f"최고 {mon_valid.loc[pk_i, 'ym']}\n({mon_valid.loc[pk_i, 'vw_std_pct']:.1f}%p)",
                 (pk_i, mon_valid.loc[pk_i, "vw_std_pct"]),
                 xytext=(-78, -28), textcoords="offset points", fontsize=10.5, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.2), color="#1e3a8a")
    step_idx = list(range(0, len(mon_valid), 4))
    ax1.set_xticks(step_idx)
    ax1.set_xticklabels([mon_valid.loc[i, "ym"] for i in step_idx])
    ax1.set_ylim(0, 24.5)
    ax1.set_ylabel("월별 업종 간 표준편차 (%p)")
    ax1.set_title("월별 업종 수익률 격차는 2025년 말~2026년 5월(20.8%p)에 정점 기록", fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="upper left", frameon=True)

    # Panel 2: 반기별 표준편차 & IQR
    sp_vw = q2_semi["vw"]["spread"]
    sp_ew = q2_semi["ew"]["spread"]
    hs = [s["h"] for s in sp_vw]
    xh = np.arange(len(hs))
    w = 0.28
    ax2.bar(xh - w, [s["std"] for s in sp_vw], w, color="#1d4ed8", alpha=0.88, label="시총가중 표준편차 (%p)")
    ax2.bar(xh, [s["iqr"] for s in sp_vw], w, color="#60a5fa", alpha=0.9, label="시총가중 IQR (%p)")
    ax2.bar(xh + w, [s["std"] for s in sp_ew], w, color="#f59e0b", alpha=0.88, label="동일가중 표준편차 (%p)")
    for i, s in enumerate(sp_vw):
        ax2.text(i - w, s["std"] + 1.2, f"{s['std']:.1f}", ha="center", fontsize=10.5, fontweight="bold", color="#1e3a8a")
    ax2.set_xticks(xh)
    ax2.set_xticklabels(hs)
    ax2.set_ylim(0, 60)
    ax2.set_ylabel("반기 수익률 격차 (%p)")
    ax2.set_title("반기별 격차는 2026-H1(51.6%p)까지 확대 후 2026-H2(16.3%p) 축소", fontweight="bold")
    ax2.grid(True, axis="y", ls="--", alpha=0.35)
    ax2.legend(loc="upper left", frameon=True)
    add_source(fig, "출처: 수업 아카이브(네이버 금융) | 기간: 2024.03.27~2026.09.02 (10거래일 이상 월 28개월) | 표본: 71개 업종")
    save_fig(fig, "fig02_q2_sector_dispersion.png")

    # ==================================================================
    # Fig 03: Q3 60일 이동창 상관 + 시장 수익률 막대 + Forbes-Rigobon 보정 (세로 3패널)
    # ==================================================================
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(8, 10.8), gridspec_kw={"height_ratios": [1.35, 0.85, 1.3]})
    q3_roll["dt"] = pd.to_datetime(q3_roll["date"])
    ax1.plot(q3_roll["dt"], q3_roll["pearson_60d"], color="#1d4ed8", lw=2.2, label="60일 이동창 피어슨 상관")
    ax1.plot(q3_roll["dt"], q3_roll["spearman_60d"], color="#d97706", lw=1.8, ls="--", label="60일 이동창 스피어만 상관")
    ax1.axhline(q3_fr["full_period_pearson"], color="#64748b", ls=":", lw=1.3, label=f"전체 기간 평균 ({q3_fr['full_period_pearson']:.3f})")
    ax1.set_ylim(0.15, 0.82)
    ax1.set_ylabel("평균 상관계수")
    ax1.set_title("60일 이동창 상관은 2024년 8~10월 급등(단일 폭락 영향) 후 2026년 재상승", fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="lower right", frameon=True)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax1.tick_params(axis="x", labelsize=11)

    # Panel 2: 일별 시장 수익률 막대 (이동창 계단 현상 원인 대조용)
    mkt_pos = q3_roll["mkt_vw_ret_pct"].clip(lower=0)
    mkt_neg = q3_roll["mkt_vw_ret_pct"].clip(upper=0)
    ax2.bar(q3_roll["dt"], mkt_pos, width=1.8, color="#2563eb", alpha=0.75)
    ax2.bar(q3_roll["dt"], mkt_neg, width=1.8, color="#dc2626", alpha=0.85)
    ax2.axhline(0, color="#475569", lw=0.8)
    ax2.axhline(-3.88, color="#dc2626", ls="--", lw=1.0, label="하위 5% 급락 기준 (-3.88%)")
    ax2.set_ylim(-14, 10)
    ax2.set_ylabel("시장 일간 수익률 (%)")
    ax2.set_title("일별 시장 수익률(시총가중): 2024-08-05(-9.2%), 2026-03-04(-12.3%) 급락 확인", fontweight="bold")
    ax2.grid(True, axis="y", ls="--", alpha=0.35)
    ax2.legend(loc="lower left", frameon=True)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax2.tick_params(axis="x", labelsize=11)

    # Panel 3: Forbes·Rigobon(2002) 보정 전후 비교 (5% 극단 & 10% 비교)
    p5 = q3_fr["by_pctl"]["5"]["all_pearson"]
    p10 = q3_fr["by_pctl"]["10"]["all_pearson"]
    cats = ["하위 5% 급락\n(≤-3.88%)", "상위 5% 급등\n(≥+3.20%)", "하위 10% 하락\n(≤-1.90%)", "상위 10% 상승\n(≥+2.19%)"]
    raw_v = [p5["down_raw"], p5["up_raw"], p10["down_raw"], p10["up_raw"]]
    fr_v = [p5["down_fr"], p5["up_fr"], p10["down_fr"], p10["up_fr"]]
    xc = np.arange(len(cats))
    w = 0.34
    b1 = ax3.bar(xc - w/2, raw_v, w, color="#ef4444", alpha=0.85, label="보정 전 피어슨 상관 (ρ)")
    b2 = ax3.bar(xc + w/2, fr_v, w, color="#0284c7", alpha=0.92, label="Forbes·Rigobon 보정 상관 (ρ*)")
    ax3.axhline(p5["norm"], color="#334155", ls="--", lw=1.4, label=f"보통 날 기준선 (5% 기준 {p5['norm']:.3f})")
    for b in b1:
        ax3.text(b.get_x() + b.get_width()/2, b.get_height() + 0.015, f"{b.get_height():.3f}", ha="center", fontsize=10.5, fontweight="bold", color="#991b1b")
    for b in b2:
        ax3.text(b.get_x() + b.get_width()/2, b.get_height() + 0.015, f"{b.get_height():.3f}", ha="center", fontsize=10.5, fontweight="bold", color="#075985")
    ax3.set_xticks(xc)
    ax3.set_xticklabels(cats, fontsize=11.5)
    ax3.set_ylim(0, 0.96)
    ax3.set_ylabel("평균 상관계수")
    ax3.set_title("보정 후에는 극단 급락(하위 5%, ρ*=0.535)만 보통 날(0.448)을 상회", fontweight="bold")
    ax3.grid(True, axis="y", ls="--", alpha=0.35)
    ax3.legend(loc="upper right", frameon=True, fontsize=10)
    add_source(fig, "출처: 수업 아카이브(네이버 금융) | 기간: 2024.03.27~2026.09.02 (591일) | 표본: 71개 업종 일별 동일가중 수익률")
    save_fig(fig, "fig03_q3_rolling_corr_and_fr.png", bottom_pad=0.045)

    # ==================================================================
    # Fig 04: Q4 거래량 급증 뒤 단순 수익률 vs 시장 초과수익률 (전체 vs 증권, 세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.0))
    row_all = q4_grid[(q4_grid["scope"] == "ALL") & (q4_grid["k_window"] == 20) & (q4_grid["c_mult"] == 2.0) & (q4_grid["dedup"] == "all_surge_days")].iloc[0]
    row_all_cd = q4_grid[(q4_grid["scope"] == "ALL") & (q4_grid["k_window"] == 20) & (q4_grid["c_mult"] == 2.0) & (q4_grid["dedup"] == "first_day_only_5d_cool")].iloc[0]
    row_sec = q4_grid[(q4_grid["scope"] == "증권") & (q4_grid["k_window"] == 20) & (q4_grid["c_mult"] == 2.0) & (q4_grid["dedup"] == "all_surge_days")].iloc[0]

    xh = np.arange(3)
    w = 0.25
    b1 = ax1.bar(xh - w, [row_all["surge_ret_5d"], row_all["surge_ret_10d"], row_all["surge_ret_20d"]], w, color="#2563eb", alpha=0.88, label="급증 뒤 단순 수익률 (%)")
    b2 = ax1.bar(xh, [row_all["norm_ret_5d"], row_all["norm_ret_10d"], row_all["norm_ret_20d"]], w, color="#94a3b8", alpha=0.85, label="평소일 단순 수익률 (기준선)")
    b3 = ax1.bar(xh + w, [row_all["surge_ex_5d"], row_all["surge_ex_10d"], row_all["surge_ex_20d"]], w, color="#dc2626", alpha=0.9, label="급증 뒤 시장 초과수익률 (%)")
    ax1.axhline(0, color="#334155", lw=1.1)
    for bars, col in [(b1, "#1e3a8a"), (b2, "#475569"), (b3, "#991b1b")]:
        for b in bars:
            v = b.get_height()
            ax1.text(b.get_x() + b.get_width()/2, v + (0.14 if v >= 0 else -0.36), f"{v:+.2f}%", ha="center", fontsize=10.5, fontweight="bold", color=col)
    ax1.set_xticks(xh)
    ax1.set_xticklabels(["5거래일 뒤", "10거래일 뒤", "20거래일 뒤"])
    ax1.set_ylim(-4.6, 2.4)
    ax1.set_ylabel("평균 누적수익률 (%)")
    ax1.set_title("전체 시장 거래량 2배 급증은 명목 상승(+1.46%)이나 시장 대비 -3.61% 부진", fontweight="bold")
    ax1.grid(True, axis="y", ls="--", alpha=0.35)
    ax1.legend(loc="lower left", frameon=True)

    # Panel 2: 전체(연속제외 포함) vs 증권 업종 시장 초과수익률 비교
    ex_all = [row_all["surge_ex_5d"], row_all["surge_ex_10d"], row_all["surge_ex_20d"]]
    ex_cd = [row_all_cd["surge_ex_5d"], row_all_cd["surge_ex_10d"], row_all_cd["surge_ex_20d"]]
    ex_sec = [row_sec["surge_ex_5d"], row_sec["surge_ex_10d"], row_sec["surge_ex_20d"]]
    ax2.plot(xh, ex_all, "o-", color="#dc2626", lw=2.3, markersize=7, label="전체 시장 모든 급증일 (122,458건)")
    ax2.plot(xh, ex_cd, "s--", color="#f97316", lw=2.0, markersize=6.5, label="전체 시장 5일 쿨다운 첫날만 (54,297건)")
    ax2.plot(xh, ex_sec, "D-", color="#16a34a", lw=2.5, markersize=7, label="증권 업종 거래량 급증일 (1,334건)")
    ax2.axhline(0, color="#334155", lw=1.2, ls=":")
    for i in range(3):
        ax2.text(i, ex_sec[i] + 0.25, f"{ex_sec[i]:+.2f}%", ha="center", fontsize=10.5, fontweight="bold", color="#15803d")
        ax2.text(i, ex_all[i] - 0.52, f"{ex_all[i]:+.2f}%", ha="center", fontsize=10.5, fontweight="bold", color="#b91c1c")
    ax2.set_xticks(xh)
    ax2.set_xticklabels(["5거래일 뒤", "10거래일 뒤", "20거래일 뒤"])
    ax2.set_ylim(-4.8, 3.2)
    ax2.set_ylabel("시장 대비 누적 초과수익률 (%)")
    ax2.set_title("전체 시장과 달리 증권 업종은 거래량 급증 뒤 20일 +2.12% 초과상승", fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.35)
    ax2.legend(loc="lower left", frameon=True)
    add_source(fig, "출처: 수업 아카이브(네이버 금융) | 기준: k=20일 평균 대비 c=2.0배 초과, 시장수익률=시총가중 보통주 전체")
    save_fig(fig, "fig04_q4_volume_leadlag.png")

    # ==================================================================
    # Fig 05: 4절 도입 — 1차 전체 시장 안 증권 업종의 상대적 위치 (세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.2))
    ew_cum = q2_semi["ew"]["cum"]
    picks = (ew_cum[:8] + ew_cum[-4:])[::-1]
    names = [p["s"] for p in picks]
    vals = [p["r"] for p in picks]
    cols = ["#f59e0b" if n == "증권" else ("#2563eb" if v >= 0 else "#dc2626") for n, v in zip(names, vals)]
    ax1.barh(names, vals, color=cols, alpha=0.9, height=0.65)
    ax1.axvline(0, color="#475569", lw=1.0)
    med_ew = float(np.median([p["r"] for p in ew_cum]))
    ax1.axvline(med_ew, color="#64748b", ls="--", lw=1.3, label=f"71개 업종 중앙값 ({med_ew:+.1f}%)")
    for i, (n, v) in enumerate(zip(names, vals)):
        ax1.text(v + (6 if v >= 0 else -6), i, f"{v:+.1f}%", va="center", ha="left" if v >= 0 else "right",
                 fontsize=10.5, fontweight="bold" if n == "증권" else "normal")
    ax1.set_xlim(-90, 295)
    ax1.set_xlabel("2.5년 누적수익률 (동일가중, %)")
    ax1.set_title("증권 업종은 71개 업종 중 동일가중 누적수익률 2위(+170.0%) 기록", fontweight="bold")
    ax1.grid(True, axis="x", ls="--", alpha=0.35)
    ax1.legend(loc="lower right", frameon=True)

    # Panel 2: 순수 증권 20종목 2.5년 주가 지수 추이 (대형 6사 vs 중소형 14사)
    tr_df = pd.DataFrame(D2["sector_trend"]).dropna(subset=["all"])
    tr_df["dt"] = pd.to_datetime(tr_df["d"])
    ax2.plot(tr_df["dt"], tr_df["big6"], color="#d97706", lw=2.4, label="대형 6사 동일가중 지수 (말기 230.3)")
    ax2.plot(tr_df["dt"], tr_df["all"], color="#1d4ed8", lw=2.2, label="순수 증권 20종목 전체 (말기 200.2)")
    ax2.plot(tr_df["dt"], tr_df["small14"], color="#64748b", lw=1.8, ls="--", label="중소형 14사 지수 (말기 187.3)")
    ax2.axhline(100, color="#475569", ls=":", lw=1.2, label="시작일 기준선 (2024.04.15 = 100)")
    ax2.set_ylabel("누적 주가지수 (시작일=100)")
    ax2.set_title("증권 20종목 주가는 2026년 초 급등 후 조정, 대형 6사가 중소형 14사 상회", fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.35)
    ax2.legend(loc="upper left", frameon=True)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    add_source(fig, "출처: 수업 아카이브 + 개인 GitHub 수집분 | 2차 기간: 2024.04.15~2026.12.02 (621거래일, 순수 증권 20종목)")
    save_fig(fig, "fig05_sec_position_in_market.png")

    # ==================================================================
    # Fig 06: F1 증권 20종목 영업이익률 vs 누적수익률 (산점도 + 4그룹, 세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.2))
    ann_f1 = {
        "상상인증권": (8, 0), "SK증권": (8, 4), "미래에셋증권": (8, 4),
        "한국금융지주": (8, 4), "삼성증권": (-46, 10), "키움증권": (-48, 12),
        "메리츠금융지주": (-52, -18), "유진투자증권": (8, -4),
    }
    for s in stocks20:
        col = "#dc2626" if s["is_outlier"] else ("#d97706" if s["is_big6"] else "#1d4ed8")
        sz = 95 if (s["is_big6"] or s["is_outlier"]) else 68
        ax1.scatter(s["opm_mean"], s["cum_ret"], color=col, s=sz, alpha=0.9, edgecolors="white", lw=0.8, zorder=3)
        if s["name"] in ann_f1:
            ax1.annotate(s["name"], (s["opm_mean"], s["cum_ret"]), xytext=ann_f1[s["name"]], textcoords="offset points", fontsize=10.5)
    ax1.scatter([], [], color="#d97706", s=85, label="대형 6사")
    ax1.scatter([], [], color="#1d4ed8", s=68, label="일반 중소형 12사")
    ax1.scatter([], [], color="#dc2626", s=85, label="적자 동전주 특이 2사 (상상인·SK)")
    st18 = [s for s in stocks20 if not s["is_outlier"]]
    x18 = np.array([s["opm_mean"] for s in st18])
    y18 = np.array([s["cum_ret"] for s in st18])
    sl, ic = np.polyfit(x18, y18, 1)
    xs = np.linspace(x18.min(), x18.max(), 50)
    ax1.plot(xs, sl * xs + ic, "--", color="#16a34a", lw=2.2, label="일반 18사 회귀선 (r=+0.391)")
    ax1.axhline(0, color="#64748b", lw=1.0)
    ax1.set_xlim(-1.2, 11.8)
    ax1.set_ylim(-55, 515)
    ax1.set_xlabel("기간 평균 영업이익률 (%)")
    ax1.set_ylabel("2.5년 누적수익률 (%)")
    ax1.set_title("동전주 2개 제외 시 영업이익률과 수익률은 뚜렷한 양의 관계(r=+0.391)", fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="upper right", frameon=True, fontsize=10.5)

    gs = D2["q1"]["groups"]
    gl = [g["label"].replace(" + ", "\n+") + f"\n({g['cnt']}개)" for g in gs]
    gv = [g["mean_ret"] or 0 for g in gs]
    gc = ["#cbd5e1" if g["cnt"] == 0 else ("#16a34a" if "상승" in g["label"] else "#2563eb") for g in gs]
    bars = ax2.bar(gl, gv, color=gc, width=0.52, alpha=0.9)
    med_all = float(np.median([s["cum_ret"] for s in stocks20]))
    ax2.axhline(med_all, color="#64748b", ls="--", lw=1.3, label=f"20종목 중앙값 기준선 (+{med_all:.1f}%)")
    for b, g in zip(bars, gs):
        txt = f"+{g['mean_ret']:.1f}%" if g["cnt"] else "해당 없음"
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 3.5, txt, ha="center", fontsize=11, fontweight="bold")
    ax2.set_ylim(0, 142)
    ax2.set_ylabel("그룹 평균 누적수익률 (%)")
    ax2.set_title("초기 이익률은 낮았으나 개선된 그룹(한투·메리츠)이 평균 +112.2%로 최고", fontweight="bold")
    ax2.grid(True, axis="y", ls="--", alpha=0.35)
    ax2.legend(loc="upper left", frameon=True)
    add_source(fig, "출처: 수업 아카이브 + 개인 GitHub 수집분 | 기간: 2024.04.15~2026.12.02 | 표본: 순수 증권 20종목(민감도 18종목)")
    save_fig(fig, "fig06_f1_operating_margin.png")

    # ==================================================================
    # Fig 07: F2 KRX 실제 공시일(118건) 반응 vs 표 변경일 상회·하회 CAR (세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.2))
    krx = D2["q2"]["krx_real"]
    k_days = [f"t{d:+d}" if d != 0 else "t=0" for d in krx["days"]]
    xk = np.arange(len(k_days))
    ax1.plot(xk, krx["car_b"], "o-", color="#0284c7", lw=2.5, markersize=7, label="기준 B: 장후(15:30) 익일 보정 (t=0 +0.354%)")
    ax1.plot(xk, krx["car_a"], "s--", color="#d97706", lw=2.0, markersize=6, label="기준 A: 공시 당일 기준 (t=0 +0.089%)")
    ax1.axhline(0, color="#475569", lw=1.0)
    ax1.axvline(2, color="#64748b", ls=":", lw=1.4, label="최초 공시 반영일 (t=0)")
    ax1.annotate("+0.354%", (2, krx["car_b"][2]), xytext=(8, 6), textcoords="offset points", fontsize=11, fontweight="bold", color="#0369a1")
    ax1.set_xticks(xk)
    ax1.set_xticklabels(k_days)
    ax1.set_ylim(-0.15, 0.48)
    ax1.set_ylabel("평균 누적 초과수익률 CAR (%)")
    ax1.set_title("KRX 실제 공시일(118건) 장후 보정 시 t=0에 즉각 반응 후 둔화", fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="lower left", frameon=True, fontsize=10.5)

    days21 = D2["q2"]["days"]
    ax2.plot(days21, D2["q2"]["car_beat"], "o-", color="#16a34a", lw=2.3, markersize=5, label="영업이익 상회 (41건, +10일 +0.06%)")
    ax2.plot(days21, D2["q2"]["car_miss"], "s-", color="#dc2626", lw=2.4, markersize=5, label="영업이익 하회 (15건, +10일 -3.69%)")
    ax2.plot(days21, D2["q2"]["car_all"], "--", color="#64748b", lw=1.6, label="표 변경일 전체 평균 (181건)")
    ax2.axhline(0, color="#475569", lw=1.0)
    ax2.axvline(0, color="#64748b", ls=":", lw=1.4)
    ax2.annotate("-3.69%", (10, -3.69), xytext=(-46, 10), textcoords="offset points", fontsize=11, fontweight="bold", color="#b91c1c")
    ax2.set_xlabel("실적 표 반영일 대비 경과 거래일 (τ)")
    ax2.set_ylabel("누적 초과수익률 CAR (%)")
    ax2.set_title("컨센서스 하회(15건)는 +10거래일까지 -3.69% 하락 드리프트 지속", fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.35)
    ax2.legend(loc="lower left", frameon=True, fontsize=10.5)
    add_source(fig, "출처: KRX KIND 분기보고서(118건) + 수업 아카이브 실적표(181건) | 기준 시장: 증권 20종목 동일가중 수익률")
    save_fig(fig, "fig07_f2_earnings_reaction.png")

    # ==================================================================
    # Fig 08: F3 대형 6사 추정 오차율(MAPE) + 6개월 수정 경로 (세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.0))
    bs = D2["q3"]["by_stock"][::-1]
    names = [b["name"] for b in bs]
    mapes = [b["mape"] for b in bs]
    cols = ["#f59e0b" if b["bias"] >= 0 else "#2563eb" for b in bs]
    bars = ax1.barh(names, mapes, color=cols, alpha=0.9, height=0.58)
    ax1.axvline(D2["q3"]["mape_all"], color="#334155", ls="--", lw=1.4, label=f"대형 6사 평균 MAPE ({D2['q3']['mape_all']:.1f}%)")
    ax1.axvline(34.5, color="#dc2626", ls=":", lw=1.4, label="전체 시장 1차 평균 MAPE (34.5%)")
    for b, item in zip(bars, bs):
        ax1.text(b.get_width() + 0.7, b.get_y() + b.get_height()/2, f"{item['mape']:.1f}% (상회 {item['beat_pct']:.0f}%)",
                 va="center", fontsize=10.5, fontweight="bold")
    ax1.set_xlim(0, 56)
    ax1.set_xlabel("분기 영업이익 평균 절대 오차율 MAPE (%)")
    ax1.set_title("미래에셋증권 오차(39.0%)가 최대, 대형 6사 평균(22.5%)은 전체 시장보다 낮음", fontweight="bold")
    ax1.grid(True, axis="x", ls="--", alpha=0.35)
    ax1.legend(loc="lower right", frameon=True, fontsize=10.5)

    tl = D2["q3"]["traj_labels"]
    tv_s = D2["q3"]["traj_vals"]
    tv_m = D2["q3"]["traj_market"]
    xt = np.arange(len(tl))
    ax2.plot(xt, tv_m, "s--", color="#2563eb", lw=2.2, markersize=6, label="전체 시장 평균 (초기 117.4% → 낙관 편향)")
    ax2.plot(xt, tv_s, "o-", color="#d97706", lw=2.6, markersize=7, label="증권 대형 6사 (초기 94.8% → 보수 편향)")
    ax2.axhline(100, color="#475569", ls=":", lw=1.3, label="확정실적 기준선 (100%)")
    for i in range(len(tl) - 1):
        ax2.text(i, tv_m[i] + 1.5, f"{tv_m[i]:.1f}%", ha="center", fontsize=10, color="#1e40af")
        ax2.text(i, tv_s[i] - 2.6, f"{tv_s[i]:.1f}%", ha="center", fontsize=10, color="#b45309", fontweight="bold")
    ax2.set_xticks(xt)
    ax2.set_xticklabels(tl, fontsize=11)
    ax2.set_ylim(87, 128)
    ax2.set_ylabel("확정실적(=100%) 대비 추정치 (%)")
    ax2.set_title("전체 시장의 하향 수정과 반대로 증권사는 발표 직전까지 보수적 추정 유지", fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.35)
    ax2.legend(loc="upper right", frameon=True, fontsize=10.5)
    add_source(fig, "출처: 수업 아카이브 실적표 | 표본: 분기 컨센서스 보유 대형 6사 × 9분기(54건, 중소형 14사는 추정치 미제공)")
    save_fig(fig, "fig08_f3_forecast_error.png")

    # ==================================================================
    # Fig 09: F4 부채비율 vs 연율화 변동성 + 평상시/급락일 비교 (세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 9.0))
    ann_f4 = {
        "상상인증권": (8, 0), "SK증권": (-52, 6), "미래에셋증권": (-74, 8),
        "한국금융지주": (-74, -15), "메리츠금융지주": (-94, -8), "부국증권": (8, 4),
    }
    for s in stocks20:
        col = "#dc2626" if s["is_outlier"] else ("#d97706" if s["is_big6"] else "#1d4ed8")
        sz = 95 if (s["is_big6"] or s["is_outlier"]) else 68
        ax1.scatter(s["debt_mean"], s["ann_vol"], color=col, s=sz, alpha=0.9, edgecolors="white", lw=0.8, zorder=3)
        if s["name"] in ann_f4:
            ax1.annotate(s["name"], (s["debt_mean"], s["ann_vol"]), xytext=ann_f4[s["name"]], textcoords="offset points", fontsize=10.5)
    ax1.axvline(D2["q4"]["med_debt"], color="#64748b", ls="--", lw=1.3, label=f"부채비율 중앙값 ({D2['q4']['med_debt']:.1f}%)")
    ax1.scatter([], [], color="#d97706", s=85, label="대형 6사")
    ax1.scatter([], [], color="#1d4ed8", s=68, label="일반 중소형 12사")
    ax1.scatter([], [], color="#dc2626", s=85, label="적자 동전주 2사")
    ax1.set_xlim(60, 1130)
    ax1.set_ylim(20, 232)
    ax1.set_xlabel("기간 평균 부채비율 (%)")
    ax1.set_ylabel("연율화 주가 변동성 (%)")
    ax1.set_title("증권사 부채비율과 주가 변동성은 뚜렷한 선형 관계 없음 (r=-0.097)", fontweight="bold")
    ax1.grid(True, ls="--", alpha=0.35)
    ax1.legend(loc="upper right", frameon=True, fontsize=10.5)

    rb18 = D2["q4"]["regime_bars_18"]
    rb20 = D2["q4"]["regime_bars_all"]
    cats = ["평상시\n저부채", "평상시\n고부채", "급락일\n저부채", "급락일\n고부채"]
    x4 = np.arange(4)
    w = 0.34
    b1 = ax2.bar(x4 - w/2, [r["val"] for r in rb18], w, color="#0284c7", alpha=0.92, label="일반 18사 (동전주 2개 제외)")
    b2 = ax2.bar(x4 + w/2, [r["val"] for r in rb20], w, color="#94a3b8", alpha=0.85, label="전체 20사 (동전주 포함)")
    for b in b1:
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.08, f"{b.get_height():.2f}%", ha="center", fontsize=10.5, fontweight="bold", color="#075985")
    for b in b2:
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.08, f"{b.get_height():.2f}%", ha="center", fontsize=10.5, color="#475569")
    ax2.set_xticks(x4)
    ax2.set_xticklabels(cats)
    ax2.set_ylim(0, 4.4)
    ax2.set_ylabel("일간 주가 변동성 (%)")
    ax2.set_title("업종 급락일(하위 10%, 62일)에도 고부채(2.66%)가 저부채(2.95%)보다 안정적", fontweight="bold")
    ax2.grid(True, axis="y", ls="--", alpha=0.35)
    ax2.legend(loc="upper right", frameon=True)
    add_source(fig, "출처: 수업 아카이브 + 개인 GitHub 수집분 | 기간: 2024.04.15~2026.12.02 (621일, 급락일 ≤-2.25%) | 표본: 20종목")
    save_fig(fig, "fig09_f4_debt_volatility.png")

    # ==================================================================
    # Fig 10: F5 저PBR 19종목 PBR 변화 덤벨 차트 + 그룹 수익률 (세로 2패널)
    # ==================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 10.6), gridspec_kw={"height_ratios": [1.85, 1.0]})
    st_pbr = sorted(stocks20, key=lambda s: s["end_pbr_est"])
    yp = np.arange(len(st_pbr))
    for i, s in enumerate(st_pbr):
        col = "#0284c7" if s["end_pbr_est"] >= s["start_pbr"] else "#dc2626"
        ax1.plot([s["start_pbr"], s["end_pbr_est"]], [i, i], color=col, lw=2.5, zorder=2)
        ax1.scatter(s["start_pbr"], i, color="#64748b", s=46, zorder=3, label="시작 PBR (2024.04)" if i == 0 else "")
        ax1.scatter(s["end_pbr_est"], i, color="#16a34a" if s["end_pbr_est"] >= 1.0 else "#0284c7", s=62, zorder=4, label="추정 말기 PBR (2026.12)" if i == 0 else "")
        ax1.text(max(s["start_pbr"], s["end_pbr_est"]) + 0.04, i, f"{s['end_pbr_est']:.2f}배", va="center", fontsize=10, color="#334155")
    ax1.axvline(1.0, color="#dc2626", ls="--", lw=1.6, label="저PBR 해소 기준선 (PBR = 1.0)")
    ax1.set_yticks(yp)
    ax1.set_yticklabels([s["name"] for s in st_pbr], fontsize=10.5)
    ax1.set_xlim(0, 2.25)
    ax1.set_xlabel("주가순자산비율 PBR (배)")
    ax1.set_title("초기 저PBR 19종목 중 PBR 1배 해소 종목은 0개(미래에셋 0.99배 최대)", fontweight="bold")
    ax1.grid(True, axis="x", ls="--", alpha=0.35)
    ax1.legend(loc="lower right", frameon=True, fontsize=10.5)

    q5 = D2["q5"]
    gl5 = ["저PBR 전체\n(19개 중앙)", "저PBR+ROE(+)\n(17개 중앙)", "저PBR+ROE(-)\n(2개 동전주)", "고PBR(≥1)\n(메리츠 1개)"]
    gv5 = [q5["low_pbr_med_ret"], q5["groups"][0]["med"], q5["groups"][1]["val"], q5["high_pbr_mean_ret"]]
    gc5 = ["#2563eb", "#16a34a", "#dc2626", "#f59e0b"]
    bars = ax2.bar(gl5, gv5, color=gc5, width=0.52, alpha=0.9)
    ax2.axhline(q5["high_pbr_mean_ret"], color="#f59e0b", ls="--", lw=1.3, label=f"고PBR 대조군 기준선 (+{q5['high_pbr_mean_ret']:.1f}%)")
    for b in bars:
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 9, f"+{b.get_height():.1f}%", ha="center", fontsize=11, fontweight="bold")
    ax2.set_ylim(0, 405)
    ax2.set_ylabel("2.5년 누적수익률 (%)")
    ax2.set_title("저PBR 19종목 중앙 수익률(+85.5%)은 고PBR 메리츠(+76.2%)를 소폭 상회", fontweight="bold")
    ax2.grid(True, axis="y", ls="--", alpha=0.35)
    ax2.legend(loc="upper left", frameon=True)
    add_source(fig, "출처: 수업 아카이브 + 개인 GitHub 수집분 | 기간: 2024.04.15~2026.12.02 | 표본: 순수 증권 20종목 (초기 저PBR 19종목)")
    save_fig(fig, "fig10_f5_low_pbr_tracking.png", bottom_pad=0.045)

    print("All 10 figures generated successfully!")


if __name__ == "__main__":
    main()
