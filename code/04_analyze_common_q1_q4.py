"""
1차 공통 질문(Q1~Q4) 및 자료 결함(2절) 최종 보고서용 보완 통계 추출 스크립트
======================================================================
실행 위치: stat-server 홈 디렉터리(stock_daily.csv가 있는 폴더)
실행 명령: python3 supplement_1st_stats.py

산출물 (supplement_1st_out/ 폴더 및 supplement_1st_out.zip):
  - data_defects_summary.json      : 2절 자료 개요 및 결함 집계표
  - q1_supplement.json             : Q1 외부결합, 무작위 기준선, 1일 vs 20일 민감도
  - q1_sector_rank_move.csv        : Q1 업종별 순위 이동 크기 M_s
  - q2_monthly_dispersion.csv      : Q2 월별 업종 간 수익률 분산·표준편차·IQR (시총/동일가중)
  - q2_sensitivity.json            : Q2 단순 vs 로그 수익률, 가중 방식 민감도
  - q3_rolling_corr.csv            : Q3 30·60·120일 이동창 평균 상관(피어슨·스피어만) + 시장수익률
  - q3_forbes_rigobon.json         : Q3 하락/보통/상승일 분리 + Forbes·Rigobon(2002) 보정 상관계수
  - q4_sensitivity_grid.csv        : Q4 (k, c) 조합 × 연속급증 제외 × 초과수익률 민감도 표
  - q4_reverse_leadlag.json        : Q4 역방향 점검 (가격 급등락 뒤 거래량 변화)
"""

import json
import os
import shutil
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path(os.getenv("STOCK_DAILY_PATH", "stock_daily.csv"))
OUT = Path(os.getenv("OUT_DIR", "data/processed"))
OUT.mkdir(exist_ok=True)

LIMIT = 0.31
MIN_STOCKS_SECTOR = 3
RNG = np.random.default_rng(42)

print(f"[1/6] Loading {SRC} ...")
if not SRC.exists():
    raise FileNotFoundError(f"'{SRC}' 파일을 찾을 수 없습니다. stock_daily.csv가 있는 폴더에서 실행하세요.")

df_raw = pd.read_csv(
    SRC,
    dtype={"code": str, "sector_no": str},
    encoding="utf-8-sig",
    low_memory=False,
)
for col in ["close", "prev_close", "volume", "mktcap_eok", "shares"]:
    if col in df_raw.columns:
        df_raw[col] = pd.to_numeric(df_raw[col], errors="coerce")

df_raw["code"] = df_raw["code"].astype(str).str.strip().str.zfill(6)
df_raw = df_raw.sort_values(["date", "code"]).reset_index(drop=True)

dates_all = sorted(df_raw["date"].dropna().unique())
first_date, last_date = dates_all[0], dates_all[-1]

# ======================================================================
# 2. 자료 개요 및 결함 집계 (보고서 2절)
# ======================================================================
print("[2/6] Computing data overview & defect statistics ...")
ret_raw = np.where(df_raw["prev_close"] > 0, df_raw["close"] / df_raw["prev_close"] - 1.0, np.nan)
df_raw["ret_raw"] = ret_raw

kind_summary = (
    df_raw.groupby("kind", dropna=False)
    .agg(rows=("code", "size"), n_stocks=("code", "nunique"))
    .reset_index()
    .to_dict(orient="records")
)

# 날짜 공백 (10일 이상)
dt_idx = pd.to_datetime(dates_all)
diffs = pd.Series(dt_idx).diff().dt.days
gaps = []
for i, d_val in enumerate(diffs):
    if pd.notna(d_val) and d_val >= 8:
        gaps.append({"prev_date": dates_all[i - 1], "next_date": dates_all[i], "calendar_gap_days": int(d_val) - 1})

# 보통주 기준 신규상장/상장폐지·소멸 & 주식수 급변(액면분할/증자 추정)
common_all = df_raw[df_raw["kind"] == "보통주(추정)"].copy()
span_by_code = common_all.groupby("code")["date"].agg(["min", "max", "count"])
first_20_cut = dates_all[min(19, len(dates_all) - 1)]
last_20_cut = dates_all[max(0, len(dates_all) - 20)]
n_new_listed = int((span_by_code["min"] > first_20_cut).sum())
n_delisted = int((span_by_code["max"] < last_20_cut).sum())
n_both_ends = int(((span_by_code["min"] <= first_20_cut) & (span_by_code["max"] >= last_20_cut)).sum())

shares_chg_stocks = 0
if "shares" in common_all.columns:
    sh_grp = common_all.dropna(subset=["shares"]).groupby("code")["shares"].agg(["min", "max"])
    sh_grp = sh_grp[sh_grp["min"] > 0]
    shares_chg_stocks = int(((sh_grp["max"] / sh_grp["min"]) >= 1.5).sum())

defects = {
    "source_file": str(SRC),
    "period_start": first_date,
    "period_end": last_date,
    "n_dates": len(dates_all),
    "total_rows": int(len(df_raw)),
    "total_unique_stocks": int(df_raw["code"].nunique()),
    "common_rows": int(len(common_all)),
    "common_unique_stocks": int(common_all["code"].nunique()),
    "kind_breakdown": kind_summary,
    "missing_counts": {
        "close_na": int(df_raw["close"].isna().sum()),
        "prev_close_na": int(df_raw["prev_close"].isna().sum()),
        "volume_na": int(df_raw["volume"].isna().sum()),
        "volume_zero_all": int((df_raw["volume"] == 0).sum()),
        "volume_zero_common": int((common_all["volume"] == 0).sum()),
        "mktcap_na_common": int(common_all["mktcap_eok"].isna().sum()),
        "sector_missing_common": int((common_all["sector"].isna() | (common_all["sector"] == "")).sum()),
        "extreme_ret_gt_31pct_all": int((df_raw["ret_raw"].abs() > LIMIT).sum()),
        "extreme_ret_gt_31pct_common": int((common_all["ret_raw"].abs() > LIMIT).sum()),
    },
    "listing_turnover_common": {
        "present_both_ends": n_both_ends,
        "new_listed_after_start20": n_new_listed,
        "delisted_before_end20": n_delisted,
        "shares_jump_gt_50pct_stocks": shares_chg_stocks,
    },
    "calendar_gaps_ge_8days": gaps,
}

# 기존 read_report.txt / failed_files.csv 요약도 있으면 복사·집계
for extra_file in ["read_report.txt", "daily_counts.csv"]:
    if Path(extra_file).exists():
        shutil.copy(extra_file, OUT / extra_file)
if Path("failed_files.csv").exists():
    try:
        ff = pd.read_csv("failed_files.csv", encoding="utf-8-sig")
        defects["failed_files_total"] = int(len(ff))
        if "reason" in ff.columns:
            defects["failed_reasons"] = ff["reason"].value_counts().head(10).to_dict()
    except Exception:
        pass

with open(OUT / "data_defects_summary.json", "w", encoding="utf-8") as f:
    json.dump(defects, f, ensure_ascii=False, indent=2)

# ======================================================================
# 3. 공통 1 보완: 외부결합, 무작위 기준선, 업종별 순위 이동 M_s, 1일 vs 20일 민감도
# ======================================================================
print("[3/6] Computing Q1 supplement (random baseline, sector rank move, 1d vs 20d) ...")
q1_df = common_all.dropna(subset=["mktcap_eok"]).copy()
q1_df = q1_df[q1_df["mktcap_eok"] > 0]
q1_dates = sorted(q1_df["date"].unique())

def compute_q1_snapshot(win_days: int):
    f_days = q1_dates[:win_days]
    l_days = q1_dates[-win_days:]
    cf = q1_df[q1_df["date"].isin(f_days)].groupby("code")["mktcap_eok"].mean().rename("cap_start")
    cl = q1_df[q1_df["date"].isin(l_days)].groupby("code")["mktcap_eok"].mean().rename("cap_end")
    meta_c = (
        q1_df.sort_values("date")
        .groupby("code")
        .agg(name=("name", "last"), sector=("sector", "last"))
    )
    m = pd.concat([cf, cl], axis=1).join(meta_c, how="left")
    m["rank_start"] = m["cap_start"].rank(ascending=False, method="min")
    m["rank_end"] = m["cap_end"].rank(ascending=False, method="min")
    res = {"window_days": win_days, "n_start": int(cf.notna().sum()), "n_end": int(cl.notna().sum()), "n_union": int(len(m)), "n_both": int((m["cap_start"].notna() & m["cap_end"].notna()).sum())}
    by_topn = {}
    for N in [10, 20, 30, 50, 100]:
        s_top = set(m[m["rank_start"] <= N].index)
        e_top = set(m[m["rank_end"] <= N].index)
        stay = len(s_top & e_top)
        drop_still_listed = len([c for c in (s_top - e_top) if pd.notna(m.loc[c, "cap_end"])])
        drop_delisted = len([c for c in (s_top - e_top) if pd.isna(m.loc[c, "cap_end"])])
        enter_existing = len([c for c in (e_top - s_top) if pd.notna(m.loc[c, "cap_start"])])
        enter_new_ipo = len([c for c in (e_top - s_top) if pd.isna(m.loc[c, "cap_start"])])
        by_topn[str(N)] = {
            "stay": stay,
            "stay_pct": round(stay / N * 100, 1),
            "drop_total": N - stay,
            "drop_still_listed": drop_still_listed,
            "drop_delisted": drop_delisted,
            "enter_total": len(e_top - s_top),
            "enter_existing": enter_existing,
            "enter_new_ipo": enter_new_ipo,
        }
    res["by_topn"] = by_topn
    return res, m

q1_20, m20 = compute_q1_snapshot(20)
q1_1, _ = compute_q1_snapshot(1)

# 무작위 기준선 1: 완전 무작위 순열 기준 (기대 유지 개수 = N^2 / M)
# 무작위 기준선 2: 기하브라운운동(GBM) — 시장 공통 변동성(일간 σ)으로 종목이 독립적으로 움직였을 때 상위 30 유지 개수 시뮬레이션
both_df = common_all[common_all["code"].isin(m20.dropna(subset=["cap_start", "cap_end"]).index)].copy()
valid_r = both_df[both_df["ret_raw"].abs() <= LIMIT]
med_sigma_25yr = float(valid_r.groupby("code")["ret_raw"].std().median() * np.sqrt(len(q1_dates)))
cap_start_arr = m20["cap_start"].dropna().values
n_sim = 500
sim_stays = {N: [] for N in [10, 20, 30, 50, 100]}
start_ranks_idx = np.argsort(-cap_start_arr)
for _ in range(n_sim):
    shocks = np.exp(RNG.normal(0.0, med_sigma_25yr, size=len(cap_start_arr)))
    sim_end = cap_start_arr * shocks
    end_ranks_idx = np.argsort(-sim_end)
    for N in sim_stays:
        sim_stays[N].append(len(set(start_ranks_idx[:N]) & set(end_ranks_idx[:N])))

random_baselines = {
    "n_stocks_start": int(len(cap_start_arr)),
    "median_2_5yr_log_vol": round(med_sigma_25yr, 4),
    "pure_permutation_expected": {str(N): round(N * N / len(cap_start_arr), 2) for N in [10, 20, 30, 50, 100]},
    "gbm_independent_sim_mean": {str(N): round(float(np.mean(sim_stays[N])), 2) for N in [10, 20, 30, 50, 100]},
    "gbm_independent_sim_std": {str(N): round(float(np.std(sim_stays[N])), 2) for N in [10, 20, 30, 50, 100]},
}

# 업종별 순위 이동 크기 M_s = mean(|rank_start - rank_end|)
m20_both = m20.dropna(subset=["rank_start", "rank_end", "sector"]).copy()
m20_both = m20_both[m20_both["sector"] != ""]
m20_both["abs_move"] = (m20_both["rank_start"] - m20_both["rank_end"]).abs()
m20_both["signed_move"] = m20_both["rank_start"] - m20_both["rank_end"]  # +면 순위 상승
sec_move = (
    m20_both.groupby("sector")
    .agg(
        n_stocks=("abs_move", "size"),
        mean_abs_move=("abs_move", "mean"),
        median_abs_move=("abs_move", "median"),
        mean_signed_move=("signed_move", "mean"),
        median_rank_start=("rank_start", "median"),
        median_rank_end=("rank_end", "median"),
    )
    .reset_index()
)
sec_move = sec_move[sec_move["n_stocks"] >= MIN_STOCKS_SECTOR].sort_values("mean_abs_move", ascending=False)
sec_move.round(2).to_csv(OUT / "q1_sector_rank_move.csv", index=False, encoding="utf-8-sig")

q1_supp = {
    "window_20d": q1_20,
    "window_1d": q1_1,
    "random_baselines": random_baselines,
    "top5_sector_move": sec_move.head(5).round(2).to_dict(orient="records"),
    "securities_sector_move": sec_move[sec_move["sector"] == "증권"].round(2).to_dict(orient="records"),
}
with open(OUT / "q1_supplement.json", "w", encoding="utf-8") as f:
    json.dump(q1_supp, f, ensure_ascii=False, indent=2)

# ======================================================================
# 4. 공통 2 & 공통 3 공통 준비: 업종별 일별 수익률(시총가중 & 동일가중)
# ======================================================================
print("[4/6] Computing Q2 monthly dispersion & sensitivity ...")
sec_df = common_all[(common_all["sector"].notna()) & (common_all["sector"] != "")].copy()
sec_df = sec_df.dropna(subset=["close", "prev_close"])
sec_df = sec_df[sec_df["prev_close"] > 0].copy()
sec_df["ret"] = sec_df["close"] / sec_df["prev_close"] - 1.0
sec_df = sec_df[sec_df["ret"].abs() <= LIMIT].copy()
sec_df["log_ret"] = np.log1p(sec_df["ret"])

# 전일 시가총액(w_{i,t-1}) 계산: mktcap_eok / (1 + ret)로 직전 거래일 시총 근사 또는 shift(1)
sec_df = sec_df.sort_values(["code", "date"])
sec_df["prev_mktcap"] = sec_df.groupby("code")["mktcap_eok"].shift(1)
sec_df["prev_mktcap"] = sec_df["prev_mktcap"].fillna(sec_df["mktcap_eok"] / (1.0 + sec_df["ret"]))
sec_df["prev_mktcap"] = sec_df["prev_mktcap"].clip(lower=0)

# 소속 종목 3개 이상인 업종만 선정 (전체 기간 중앙값 종목수 >= 3)
sec_counts = sec_df.groupby(["date", "sector"])["code"].nunique().unstack()
valid_sectors = sorted(sec_counts.columns[sec_counts.median() >= MIN_STOCKS_SECTOR])
sec_df = sec_df[sec_df["sector"].isin(valid_sectors)].copy()

# 동일가중 일별 업종 수익률
ew_daily = sec_df.groupby(["date", "sector"])["ret"].mean().unstack()

# 시가총액 가중 일별 업종 수익률 (전일 시총 가중)
sec_df["w_ret"] = sec_df["prev_mktcap"] * sec_df["ret"]
vw_num = sec_df.groupby(["date", "sector"])["w_ret"].sum().unstack()
vw_den = sec_df.groupby(["date", "sector"])["prev_mktcap"].sum().unstack()
vw_daily = vw_num / vw_den.replace(0, np.nan)

# 전체 시장 일별 수익률 (시총가중 & 동일가중)
mkt_vw = (sec_df.groupby("date")["w_ret"].sum() / sec_df.groupby("date")["prev_mktcap"].sum()).rename("mkt_vw_ret")
mkt_ew = sec_df.groupby("date")["ret"].mean().rename("mkt_ew_ret")

# 월별 업종 누적수익률 및 분산/표준편차/IQR
ym_series = pd.Series(vw_daily.index, index=vw_daily.index).str.slice(0, 7)
monthly_rows = []
for ym, idx in ym_series.groupby(ym_series).groups.items():
    sub_vw = (1.0 + vw_daily.loc[idx]).prod(min_count=1) - 1.0
    sub_ew = (1.0 + ew_daily.loc[idx]).prod(min_count=1) - 1.0
    sub_vw_pct = sub_vw.dropna() * 100.0
    sub_ew_pct = sub_ew.dropna() * 100.0
    monthly_rows.append({
        "ym": ym,
        "n_days": len(idx),
        "vw_std_pct": round(float(sub_vw_pct.std(ddof=0)), 3),
        "vw_var": round(float(sub_vw_pct.var(ddof=0)), 3),
        "vw_iqr_pct": round(float(sub_vw_pct.quantile(0.75) - sub_vw_pct.quantile(0.25)), 3),
        "ew_std_pct": round(float(sub_ew_pct.std(ddof=0)), 3),
        "ew_iqr_pct": round(float(sub_ew_pct.quantile(0.75) - sub_ew_pct.quantile(0.25)), 3),
        "sec_vw_ret_pct": round(float(sub_vw_pct.get("증권", np.nan)), 2),
        "top_sector": str(sub_vw_pct.idxmax()),
        "top_ret_pct": round(float(sub_vw_pct.max()), 2),
        "bot_sector": str(sub_vw_pct.idxmin()),
        "bot_ret_pct": round(float(sub_vw_pct.min()), 2),
    })
df_q2_monthly = pd.DataFrame(monthly_rows)
df_q2_monthly.to_csv(OUT / "q2_monthly_dispersion.csv", index=False, encoding="utf-8-sig")

# Q2 민감도: 단순수익률 vs 로그수익률 반기별 분산 비교 + 증권 업종 순위
vw_cum_simple = ((1.0 + vw_daily).prod(min_count=1) - 1.0) * 100.0
vw_cum_log = np.log1p(vw_daily).sum(min_count=1) * 100.0
ew_cum_simple = ((1.0 + ew_daily).prod(min_count=1) - 1.0) * 100.0
q2_sens = {
    "n_valid_sectors": len(valid_sectors),
    "vw_simple_top5": vw_cum_simple.sort_values(ascending=False).head(5).round(2).to_dict(),
    "vw_simple_bot5": vw_cum_simple.sort_values(ascending=True).head(5).round(2).to_dict(),
    "vw_securities_rank": int(vw_cum_simple.rank(ascending=False).get("증권", -1)),
    "vw_securities_cum_pct": round(float(vw_cum_simple.get("증권", np.nan)), 2),
    "ew_securities_rank": int(ew_cum_simple.rank(ascending=False).get("증권", -1)),
    "ew_securities_cum_pct": round(float(ew_cum_simple.get("증권", np.nan)), 2),
    "daily_cross_sectional_std_mean_vw_pct": round(float((vw_daily.std(axis=1) * 100.0).mean()), 3),
    "daily_cross_sectional_std_mean_ew_pct": round(float((ew_daily.std(axis=1) * 100.0).mean()), 3),
    "full_period_std_simple_vw_pct": round(float(vw_cum_simple.std(ddof=0)), 2),
    "full_period_std_log_vw_pct": round(float(vw_cum_log.std(ddof=0)), 2),
}
with open(OUT / "q2_sensitivity.json", "w", encoding="utf-8") as f:
    json.dump(q2_sens, f, ensure_ascii=False, indent=2)

# ======================================================================
# 5. 공통 3 보완: 30/60/120일 이동창 상관 + 하락/보통/상승일 분리 + Forbes·Rigobon(2002) 보정
# ======================================================================
print("[5/6] Computing Q3 rolling correlations & Forbes-Rigobon (2002) adjustment ...")
ew_clean = ew_daily.dropna(axis=1, thresh=int(len(ew_daily) * 0.9))
K = ew_clean.shape[1]
tri_u = np.triu_indices(K, k=1)

def mean_pairwise_corr(mat_df: pd.DataFrame, method: str = "pearson"):
    cmat = mat_df.corr(method=method).values
    vals = cmat[tri_u]
    vals = vals[~np.isnan(vals)]
    return float(np.mean(vals)) if len(vals) > 0 else np.nan

def mean_sector_corr(mat_df: pd.DataFrame, sector: str = "증권", method: str = "pearson"):
    if sector not in mat_df.columns:
        return np.nan
    cmat = mat_df.corr(method=method)
    s = cmat.loc[sector].drop(labels=[sector]).dropna()
    return float(s.mean()) if len(s) > 0 else np.nan

def forbes_rigobon(rho: float, var_high: float, var_low: float) -> float:
    if np.isnan(rho) or var_low <= 0:
        return np.nan
    delta = (var_high / var_low) - 1.0
    denom = np.sqrt(1.0 + delta * (1.0 - rho * rho))
    return float(rho / denom) if denom > 0 else np.nan

# 이동창 30, 60, 120일 (피어슨 + 60일 스피어만)
roll_rows = []
dates_c = ew_clean.index.tolist()
mkt_aligned = mkt_vw.reindex(dates_c) * 100.0  # %
for i, d in enumerate(dates_c):
    row = {"date": d, "mkt_vw_ret_pct": round(float(mkt_aligned.iloc[i]), 3) if pd.notna(mkt_aligned.iloc[i]) else np.nan}
    for w in [30, 60, 120]:
        if i + 1 >= w:
            sub = ew_clean.iloc[i - w + 1 : i + 1]
            row[f"pearson_{w}d"] = round(mean_pairwise_corr(sub, "pearson"), 4)
            if w == 60:
                row["spearman_60d"] = round(mean_pairwise_corr(sub, "spearman"), 4)
                row["sec_pearson_60d"] = round(mean_sector_corr(sub, "증권", "pearson"), 4)
        else:
            row[f"pearson_{w}d"] = np.nan
            if w == 60:
                row["spearman_60d"] = np.nan
                row["sec_pearson_60d"] = np.nan
    roll_rows.append(row)

df_q3_roll = pd.DataFrame(roll_rows)
df_q3_roll.to_csv(OUT / "q3_rolling_corr.csv", index=False, encoding="utf-8-sig")

# 하락일 vs 보통일 vs 상승일 분리 + Forbes·Rigobon(2002) 보정
mkt_series = mkt_vw.reindex(ew_clean.index).dropna()
ew_aligned = ew_clean.loc[mkt_series.index]

fr_results = {"n_sectors_K": int(K), "n_days": int(len(ew_aligned)), "full_period_pearson": round(mean_pairwise_corr(ew_aligned, "pearson"), 4), "full_period_spearman": round(mean_pairwise_corr(ew_aligned, "spearman"), 4), "by_pctl": {}}

for pctl in [5, 10, 20]:
    lo_th = float(np.percentile(mkt_series, pctl))
    hi_th = float(np.percentile(mkt_series, 100 - pctl))
    down_mask = mkt_series <= lo_th
    up_mask = mkt_series >= hi_th
    norm_mask = (~down_mask) & (~up_mask)

    var_norm = float(mkt_series[norm_mask].var(ddof=1))
    var_down = float(mkt_series[down_mask].var(ddof=1))
    var_up = float(mkt_series[up_mask].var(ddof=1))

    rho_norm = mean_pairwise_corr(ew_aligned[norm_mask], "pearson")
    rho_down = mean_pairwise_corr(ew_aligned[down_mask], "pearson")
    rho_up = mean_pairwise_corr(ew_aligned[up_mask], "pearson")

    rho_down_sp = mean_pairwise_corr(ew_aligned[down_mask], "spearman")
    rho_norm_sp = mean_pairwise_corr(ew_aligned[norm_mask], "spearman")
    rho_up_sp = mean_pairwise_corr(ew_aligned[up_mask], "spearman")

    rho_down_fr = forbes_rigobon(rho_down, var_down, var_norm)
    rho_up_fr = forbes_rigobon(rho_up, var_up, var_norm)

    # 증권 업종 vs 타 업종
    sec_norm = mean_sector_corr(ew_aligned[norm_mask], "증권", "pearson")
    sec_down = mean_sector_corr(ew_aligned[down_mask], "증권", "pearson")
    sec_up = mean_sector_corr(ew_aligned[up_mask], "증권", "pearson")
    sec_down_fr = forbes_rigobon(sec_down, var_down, var_norm)
    sec_up_fr = forbes_rigobon(sec_up, var_up, var_norm)

    fr_results["by_pctl"][str(pctl)] = {
        "down_th_pct": round(lo_th * 100.0, 2),
        "up_th_pct": round(hi_th * 100.0, 2),
        "n_down": int(down_mask.sum()),
        "n_norm": int(norm_mask.sum()),
        "n_up": int(up_mask.sum()),
        "delta_down": round((var_down / var_norm) - 1.0, 3),
        "delta_up": round((var_up / var_norm) - 1.0, 3),
        "all_pearson": {"norm": round(rho_norm, 4), "down_raw": round(rho_down, 4), "down_fr": round(rho_down_fr, 4), "up_raw": round(rho_up, 4), "up_fr": round(rho_up_fr, 4)},
        "all_spearman": {"norm": round(rho_norm_sp, 4), "down": round(rho_down_sp, 4), "up": round(rho_up_sp, 4)},
        "securities_pearson": {"norm": round(sec_norm, 4), "down_raw": round(sec_down, 4), "down_fr": round(sec_down_fr, 4), "up_raw": round(sec_up, 4), "up_fr": round(sec_up_fr, 4)},
    }

# 60일 이동창 요약 (최고/최저 날짜)
valid_r60 = df_q3_roll.dropna(subset=["pearson_60d"])
fr_results["rolling_60d_summary"] = {
    "min_val": round(float(valid_r60["pearson_60d"].min()), 4),
    "min_date": str(valid_r60.loc[valid_r60["pearson_60d"].idxmin(), "date"]),
    "max_val": round(float(valid_r60["pearson_60d"].max()), 4),
    "max_date": str(valid_r60.loc[valid_r60["pearson_60d"].idxmax(), "date"]),
    "mean_val": round(float(valid_r60["pearson_60d"].mean()), 4),
}

with open(OUT / "q3_forbes_rigobon.json", "w", encoding="utf-8") as f:
    json.dump(fr_results, f, ensure_ascii=False, indent=2)

# ======================================================================
# 6. 공통 4 보완: (k, c) 민감도 + 연속 급증 제외 + 시장 초과수익률 + 역방향 점검
# ======================================================================
print("[6/6] Computing Q4 sensitivity grid, excess returns & reverse lead-lag ...")
v_df = common_all.dropna(subset=["close", "prev_close", "volume"]).copy()
v_df = v_df[(v_df["prev_close"] > 0) & (v_df["close"] > 0)].copy()
v_df["ret"] = v_df["close"] / v_df["prev_close"] - 1.0
v_df = v_df[v_df["ret"].abs() <= LIMIT].copy()
v_df = v_df.sort_values(["code", "date"]).reset_index(drop=True)

# 시장 일별 수익률 매핑 (초과수익률 계산용)
v_df["mkt_ret"] = v_df["date"].map(mkt_vw)
v_df["ex_ret"] = v_df["ret"] - v_df["mkt_ret"]

# 미래 5, 10, 20거래일 단순 누적수익률 및 시장 초과 누적수익률
g = v_df.groupby("code")
for h in [5, 10, 20]:
    # 단순 누적수익률: (close_{t+h} / close_t) - 1, 단 중간에 극단값 배제를 위해 (1+ret) 누적곱 사용
    # 빠른 벡터화: log1p 누적합
    log_r = np.log1p(v_df["ret"])
    cs = log_r.groupby(v_df["code"]).cumsum()
    v_df[f"fwd_ret_{h}"] = (np.expm1(cs.groupby(v_df["code"]).shift(-h) - cs)) * 100.0

    # 시장 초과 누적수익률: sum_{j=1..h} (r_{i,t+j} - R_{m,t+j})
    cs_ex = v_df["ex_ret"].groupby(v_df["code"]).cumsum()
    v_df[f"fwd_ex_{h}"] = (cs_ex.groupby(v_df["code"]).shift(-h) - cs_ex) * 100.0

# 과거 k일 평균 거래량 (t-k .. t-1)
for k in [10, 20, 60]:
    v_df[f"vol_ma_{k}"] = g["volume"].transform(lambda s: s.shift(1).rolling(k, min_periods=k).mean())

grid_rows = []
for scope_name, sub_scope in [("ALL", v_df), ("증권", v_df[v_df["sector"] == "증권"])]:
    for k in [10, 20, 60]:
        ma_col = f"vol_ma_{k}"
        valid = sub_scope[(sub_scope[ma_col] > 0) & sub_scope["fwd_ret_20"].notna()].copy()
        ratio = valid["volume"] / valid[ma_col]
        for c in [1.5, 2.0, 3.0]:
            is_surge = ratio > c
            # 연속 급증일 제외 (직전 5거래일 내 급증이 없었던 첫날만)
            prev5_surge = is_surge.groupby(valid["code"]).transform(lambda s: s.shift(1).rolling(5, min_periods=1).max()).fillna(0) > 0
            is_first_surge = is_surge & (~prev5_surge)

            for dedup_lbl, mask in [("all_surge_days", is_surge), ("first_day_only_5d_cool", is_first_surge)]:
                s_part = valid[mask]
                n_part = valid[~is_surge]
                grid_rows.append({
                    "scope": scope_name,
                    "k_window": k,
                    "c_mult": c,
                    "dedup": dedup_lbl,
                    "n_events": int(len(s_part)),
                    "surge_ret_5d": round(float(s_part["fwd_ret_5"].mean()), 3),
                    "norm_ret_5d": round(float(n_part["fwd_ret_5"].mean()), 3),
                    "surge_ret_10d": round(float(s_part["fwd_ret_10"].mean()), 3),
                    "norm_ret_10d": round(float(n_part["fwd_ret_10"].mean()), 3),
                    "surge_ret_20d": round(float(s_part["fwd_ret_20"].mean()), 3),
                    "norm_ret_20d": round(float(n_part["fwd_ret_20"].mean()), 3),
                    "surge_ex_5d": round(float(s_part["fwd_ex_5"].mean()), 3),
                    "surge_ex_10d": round(float(s_part["fwd_ex_10"].mean()), 3),
                    "surge_ex_20d": round(float(s_part["fwd_ex_20"].mean()), 3),
                })

df_q4_grid = pd.DataFrame(grid_rows)
df_q4_grid.to_csv(OUT / "q4_sensitivity_grid.csv", index=False, encoding="utf-8-sig")

# 역방향 점검: 가격 급등(+5% 이상) / 급락(-5% 이하) 직후 1~5일 평균 거래량 배수(직전 20일 대비)
v_rev = v_df[v_df["vol_ma_20"] > 0].copy()
v_rev["vol_ratio_t0"] = v_rev["volume"] / v_rev["vol_ma_20"]
v_rev["vol_ratio_t1"] = v_rev.groupby("code")["volume"].shift(-1) / v_rev["vol_ma_20"]
v_rev["vol_ratio_t1_5"] = (
    v_rev.groupby("code")["volume"].transform(lambda s: s.shift(-1).rolling(5, min_periods=5).mean().shift(-4))
    / v_rev["vol_ma_20"]
)
rev_summary = {}
for lbl, cond in [
    ("price_jump_ge_5pct", v_rev["ret"] >= 0.05),
    ("price_drop_le_m5pct", v_rev["ret"] <= -0.05),
    ("price_normal_within_2pct", v_rev["ret"].abs() <= 0.02),
]:
    sub = v_rev[cond]
    rev_summary[lbl] = {
        "n_obs": int(len(sub)),
        "t0_vol_ratio_med": round(float(sub["vol_ratio_t0"].median()), 3),
        "t1_vol_ratio_med": round(float(sub["vol_ratio_t1"].median()), 3),
        "t1_5_vol_ratio_med": round(float(sub["vol_ratio_t1_5"].median()), 3),
    }
with open(OUT / "q4_reverse_leadlag.json", "w", encoding="utf-8") as f:
    json.dump(rev_summary, f, ensure_ascii=False, indent=2)

# ZIP으로 묶기
zip_out = Path("supplement_1st_out.zip")
with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(OUT.iterdir()):
        zf.write(p, p.name)

print("\n============================================================")
print(f"[완료!] {zip_out} ({zip_out.stat().st_size:,} bytes) 생성됨")
print("주요 확인 수치:")
print(f"  - 자료: {defects['period_start']} ~ {defects['period_end']} ({defects['n_dates']}일, 총 {defects['total_rows']:,}행)")
print(f"  - Q1 상위 30 유지(20일 평균): {q1_20['by_topn']['30']['stay']}개 vs 1일 스냅샷: {q1_1['by_topn']['30']['stay']}개 | GBM 무작위 기준선: {random_baselines['gbm_independent_sim_mean']['30']}개")
p10 = fr_results["by_pctl"]["10"]["all_pearson"]
print(f"  - Q3 하위10% 급락일 상관: 평소 {p10['norm']} -> 급락원값 {p10['down_raw']} -> Forbes·Rigobon 보정 {p10['down_fr']} | 상승일 원값 {p10['up_raw']} -> 보정 {p10['up_fr']}")
base_q4 = df_q4_grid[(df_q4_grid["scope"] == "ALL") & (df_q4_grid["k_window"] == 20) & (df_q4_grid["c_mult"] == 2.0)]
print("  - Q4 (k=20, c=2.0) 전체 시장:")
for _, r in base_q4.iterrows():
    print(f"      [{r['dedup']}] n={r['n_events']:,} | 5d={r['surge_ret_5d']:+.2f}% (초과 {r['surge_ex_5d']:+.2f}%) | 20d={r['surge_ret_20d']:+.2f}% (초과 {r['surge_ex_20d']:+.2f}%)")
print("============================================================")
