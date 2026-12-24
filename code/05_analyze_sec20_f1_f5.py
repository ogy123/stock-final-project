"""05_analyze_sec20_f1_f5.py — 순수 증권 보통주 20종목 재무 질문 F1~F5 통합 분석 및 JSON 생성"""
import json
import math
import numpy as np
import pandas as pd

# =========================================================
# 0. 순수 증권업종 보통주 20개 확정 및 데이터 로드
#    (비증권 오분류 003230 삼양식품, 023590 다우기술 제외 및 종목명 정정)
# =========================================================
PURE_SEC_20 = {
    "001200": "유진투자증권", "001270": "부국증권", "001290": "상상인증권", "001500": "현대차증권",
    "001510": "SK증권", "001720": "신영증권", "001750": "한양증권", "003470": "유안타증권",
    "003530": "한화투자증권", "005940": "NH투자증권", "006800": "미래에셋증권", "016360": "삼성증권",
    "016610": "DB증권", "030210": "다올투자증권", "030610": "교보증권", "039490": "키움증권",
    "071050": "한국금융지주", "078020": "LS증권", "138040": "메리츠금융지주", "190650": "코리아에셋투자증권",
}
BIG6 = {"006800", "071050", "039490", "016360", "005940", "138040"}
OUTLIER2 = {"001290", "001510"}  # 동전주·급등 특이종목 (민감도 검증용)

daily = pd.read_csv("sec22_merged_daily.csv", dtype={"code": str})
daily = daily[daily["code"].isin(PURE_SEC_20.keys())].copy()
daily["name"] = daily["code"].map(PURE_SEC_20)
daily["date"] = pd.to_datetime(daily["date"])
daily = daily.sort_values(["code", "date"]).reset_index(drop=True)
daily["ret"] = daily.groupby("code")["close"].pct_change(fill_method=None)

fin = pd.read_csv("sec22_archive_fin.csv.gz", dtype={"code": str})
fin = fin[fin["code"].isin(PURE_SEC_20.keys())].copy()
fin["name"] = fin["code"].map(PURE_SEC_20)
fin["date"] = pd.to_datetime(fin["date"])
fin["val"] = pd.to_numeric(fin["값"], errors="coerce")

# 정제된 20개 일별 파일도 함께 저장
daily.to_csv("sec20_clean_daily.csv", index=False, encoding="utf-8-sig")

# 업종 일별 동일가중 수익률 및 지수(2024-04-15=100)
daily["norm_price"] = daily.groupby("code")["close"].transform(lambda s: s / s.iloc[0] * 100)
sec_daily_ret = daily.groupby("date")["ret"].mean()
daily["sec_ret"] = daily["date"].map(sec_daily_ret)
daily["abn_ret"] = daily["ret"] - daily["sec_ret"]  # 업종 평균 대비 초과수익률

# 메타 정보 (병합 설명용)
arch_d = daily[daily["source"] == "archive"]
rec_d = daily[daily["source"] == "recent_csv"]
meta = {
    "n_stocks": int(daily["code"].nunique()),
    "total_rows": int(len(daily)),
    "start_date": str(daily["date"].min().date()),
    "end_date": str(daily["date"].max().date()),
    "archive_start": str(arch_d["date"].min().date()),
    "archive_end": str(arch_d["date"].max().date()),
    "archive_rows": int(len(arch_d)),
    "archive_days": int(arch_d["date"].nunique()),
    "recent_start": str(rec_d["date"].min().date()),
    "recent_end": str(rec_d["date"].max().date()),
    "recent_rows": int(len(rec_d)),
    "recent_days": int(rec_d["date"].nunique()),
    "fin_rows": int(len(fin)),
}

# 업종 시계열 추이 (그래프용, 주간 단위 샘플링 대신 전체 거래일 또는 간격 축소)
trend_df = pd.DataFrame({
    "all": daily.groupby("date")["norm_price"].mean(),
    "big6": daily[daily["code"].isin(BIG6)].groupby("date")["norm_price"].mean(),
    "small14": daily[~daily["code"].isin(BIG6)].groupby("date")["norm_price"].mean(),
}).reset_index()
trend_df["date_str"] = trend_df["date"].dt.strftime("%Y-%m-%d")
sector_trend = [
    {"d": r["date_str"], "all": round(r["all"], 2), "big6": round(r["big6"], 2), "small14": round(r["small14"], 2)}
    for _, r in trend_df.iloc[::2].iterrows()  # 2거래일 간격으로 경량화
]
if sector_trend[-1]["d"] != trend_df.iloc[-1]["date_str"]:
    r = trend_df.iloc[-1]
    sector_trend.append({"d": r["date_str"], "all": round(r["all"], 2), "big6": round(r["big6"], 2), "small14": round(r["small14"], 2)})

# =========================================================
# 1. 질문 1·4·5 공통 종목별 요약 테이블 생성
# =========================================================
# 확정 연간 재무지표 (기간 초 vs 기간 말 vs 평균)
ann_act = fin[
    fin["기간구분"].str.startswith("최근 연간 실적_") &
    ~fin["기간구분"].str.contains(r"\(E\)", na=False) &
    fin["val"].notna()
].copy()
ann_act["yr"] = ann_act["기간구분"].str.extract(r"(\d{4}\.\d{2})")
ann_latest_per_yr = (
    ann_act.sort_values("date")
    .drop_duplicates(subset=["code", "항목", "yr"], keep="last")
    .sort_values(["code", "항목", "yr"])
)

def get_fin_stats(item_name):
    sub = ann_latest_per_yr[ann_latest_per_yr["항목"] == item_name]
    out = {}
    for c, g in sub.groupby("code"):
        vals = g["val"].dropna()
        if len(vals) > 0:
            out[c] = {
                "first": float(vals.iloc[0]),
                "last": float(vals.iloc[-1]),
                "chg": float(vals.iloc[-1] - vals.iloc[0]),
                "mean": float(vals.mean()),
            }
    return out

opm_map = get_fin_stats("영업이익률")
debt_map = get_fin_stats("부채비율")
roe_map = get_fin_stats("ROE(지배주주)")

# 시장(업종) 급락일 기준: 업종 일간 수익률 하위 10%
crash_th = float(sec_daily_ret.dropna().quantile(0.10))
crash_dates = set(sec_daily_ret[sec_daily_ret <= crash_th].index)
daily["is_crash"] = daily["date"].isin(crash_dates)

stock_rows = []
for code, grp in daily.groupby("code"):
    grp = grp.dropna(subset=["close"]).sort_values("date")
    first_r, last_r = grp.iloc[0], grp.iloc[-1]
    cum_ret = (last_r["close"] / first_r["close"] - 1) * 100
    ann_vol = grp["ret"].std() * np.sqrt(252) * 100
    vol_norm = grp[~grp["is_crash"]]["ret"].std() * 100
    vol_crash = grp[grp["is_crash"]]["ret"].std() * 100
    ret_crash = grp[grp["is_crash"]]["ret"].mean() * 100

    valid_pbr = grp.dropna(subset=["pbr"])
    start_pbr = float(valid_pbr["pbr"].iloc[0]) if len(valid_pbr) > 0 else None
    end_pbr_arch = float(valid_pbr["pbr"].iloc[-1]) if len(valid_pbr) > 0 else None
    # 최근 구간(10~12월)은 PBR 미수집이므로 아카이브 마지막 PBR × 주가변화율로 12월 추정 PBR도 병행 산출
    if end_pbr_arch is not None and valid_pbr["close"].iloc[-1] > 0:
        end_pbr_est = round(end_pbr_arch * (last_r["close"] / valid_pbr["close"].iloc[-1]), 2)
    else:
        end_pbr_est = None

    opm = opm_map.get(code, {})
    debt = debt_map.get(code, {})
    roe = roe_map.get(code, {})

    stock_rows.append({
        "code": code,
        "name": last_r["name"],
        "is_big6": code in BIG6,
        "is_outlier": code in OUTLIER2,
        "start_price": float(first_r["close"]),
        "end_price": float(last_r["close"]),
        "cum_ret": round(float(cum_ret), 2),
        "ann_vol": round(float(ann_vol), 2),
        "vol_norm": round(float(vol_norm), 2),
        "vol_crash": round(float(vol_crash), 2),
        "ret_crash": round(float(ret_crash), 2),
        "opm_first": round(opm.get("first", np.nan), 2) if "first" in opm else None,
        "opm_last": round(opm.get("last", np.nan), 2) if "last" in opm else None,
        "opm_chg": round(opm.get("chg", np.nan), 2) if "chg" in opm else None,
        "opm_mean": round(opm.get("mean", np.nan), 2) if "mean" in opm else None,
        "debt_mean": round(debt.get("mean", np.nan), 2) if "mean" in debt else None,
        "debt_last": round(debt.get("last", np.nan), 2) if "last" in debt else None,
        "roe_first": round(roe.get("first", np.nan), 2) if "first" in roe else None,
        "roe_last": round(roe.get("last", np.nan), 2) if "last" in roe else None,
        "roe_mean": round(roe.get("mean", np.nan), 2) if "mean" in roe else None,
        "start_pbr": round(start_pbr, 2) if start_pbr is not None else None,
        "end_pbr_arch": round(end_pbr_arch, 2) if end_pbr_arch is not None else None,
        "end_pbr_est": end_pbr_est,
    })

df_s = pd.DataFrame(stock_rows).sort_values("cum_ret", ascending=False).reset_index(drop=True)
df_s18 = df_s[~df_s["is_outlier"]].copy()

# [질문 1] 4그룹 (초기 이익률 높음/낮음 × 이익률 상승/하락)
med_opm_first = float(df_s["opm_first"].median())
q1_groups = []
for hi_lbl, hi_cond in [("원래 높음", df_s["opm_first"] > med_opm_first), ("원래 낮음", df_s["opm_first"] <= med_opm_first)]:
    for up_lbl, up_cond in [("이익률 상승", df_s["opm_chg"] > 0), ("이익률 하락", df_s["opm_chg"] <= 0)]:
        sub = df_s[hi_cond & up_cond]
        q1_groups.append({
            "label": f"{hi_lbl} + {up_lbl}",
            "cnt": int(len(sub)),
            "mean_ret": round(float(sub["cum_ret"].mean()), 2) if len(sub) > 0 else None,
            "med_ret": round(float(sub["cum_ret"].median()), 2) if len(sub) > 0 else None,
            "names": sub["name"].tolist(),
        })

q1_stats = {
    "med_opm_mean": round(float(df_s["opm_mean"].median()), 2),
    "med_opm_first": round(med_opm_first, 2),
    "corr_all_pearson": round(float(df_s["opm_mean"].corr(df_s["cum_ret"])), 3),
    "corr_all_spearman": round(float(df_s["opm_mean"].corr(df_s["cum_ret"], method="spearman")), 3),
    "corr_18_pearson": round(float(df_s18["opm_mean"].corr(df_s18["cum_ret"])), 3),
    "corr_18_spearman": round(float(df_s18["opm_mean"].corr(df_s18["cum_ret"], method="spearman")), 3),
    "corr_chg_all": round(float(df_s["opm_chg"].corr(df_s["cum_ret"])), 3),
    "corr_chg_18": round(float(df_s18["opm_chg"].corr(df_s18["cum_ret"])), 3),
    "groups": q1_groups,
}

# [질문 4] 부채비율 vs 변동성 (평상시 vs 급락일)
med_debt = float(df_s["debt_mean"].median())
lo_debt = df_s[df_s["debt_mean"] <= med_debt]
hi_debt = df_s[df_s["debt_mean"] > med_debt]
lo_debt18 = df_s18[df_s18["debt_mean"] <= med_debt]
hi_debt18 = df_s18[df_s18["debt_mean"] > med_debt]

q4_stats = {
    "crash_threshold_pct": round(crash_th * 100, 2),
    "n_crash_days": int(len(crash_dates)),
    "n_norm_days": int(daily["date"].nunique() - len(crash_dates)),
    "med_debt": round(med_debt, 1),
    "corr_all_pearson": round(float(df_s["debt_mean"].corr(df_s["ann_vol"])), 3),
    "corr_all_spearman": round(float(df_s["debt_mean"].corr(df_s["ann_vol"], method="spearman")), 3),
    "corr_18_pearson": round(float(df_s18["debt_mean"].corr(df_s18["ann_vol"])), 3),
    "corr_18_spearman": round(float(df_s18["debt_mean"].corr(df_s18["ann_vol"], method="spearman")), 3),
    "regime_bars_all": [
        {"lbl": "평상시 (저부채)", "val": round(float(lo_debt["vol_norm"].mean()), 2), "cnt": int(len(lo_debt))},
        {"lbl": "평상시 (고부채)", "val": round(float(hi_debt["vol_norm"].mean()), 2), "cnt": int(len(hi_debt))},
        {"lbl": "급락일 (저부채)", "val": round(float(lo_debt["vol_crash"].mean()), 2), "cnt": int(len(lo_debt))},
        {"lbl": "급락일 (고부채)", "val": round(float(hi_debt["vol_crash"].mean()), 2), "cnt": int(len(hi_debt))},
    ],
    "regime_bars_18": [
        {"lbl": "평상시 (저부채)", "val": round(float(lo_debt18["vol_norm"].mean()), 2), "cnt": int(len(lo_debt18))},
        {"lbl": "평상시 (고부채)", "val": round(float(hi_debt18["vol_norm"].mean()), 2), "cnt": int(len(hi_debt18))},
        {"lbl": "급락일 (저부채)", "val": round(float(lo_debt18["vol_crash"].mean()), 2), "cnt": int(len(lo_debt18))},
        {"lbl": "급락일 (고부채)", "val": round(float(hi_debt18["vol_crash"].mean()), 2), "cnt": int(len(hi_debt18))},
    ],
}

# [질문 5] 저PBR(<1.0) 종목의 2년 반 뒤 성과 (ROE 양수/음수 & 해소 여부)
low_pbr = df_s[df_s["start_pbr"] < 1.0]
high_pbr = df_s[df_s["start_pbr"] >= 1.0]
low_roe_pos = low_pbr[low_pbr["roe_mean"] > 0]
low_roe_neg = low_pbr[low_pbr["roe_mean"] <= 0]
esc_arch = low_pbr[low_pbr["end_pbr_arch"] >= 1.0]
stay_arch = low_pbr[low_pbr["end_pbr_arch"] < 1.0]
esc_est = low_pbr[low_pbr["end_pbr_est"] >= 1.0]
stay_est = low_pbr[low_pbr["end_pbr_est"] < 1.0]

q5_stats = {
    "total_cnt": int(len(df_s)),
    "low_pbr_cnt": int(len(low_pbr)),
    "low_pbr_pct": round(len(low_pbr) / len(df_s) * 100, 1),
    "low_pbr_mean_ret": round(float(low_pbr["cum_ret"].mean()), 2),
    "low_pbr_med_ret": round(float(low_pbr["cum_ret"].median()), 2),
    "high_pbr_cnt": int(len(high_pbr)),
    "high_pbr_mean_ret": round(float(high_pbr["cum_ret"].mean()), 2) if len(high_pbr) > 0 else None,
    "esc_arch_cnt": int(len(esc_arch)),
    "esc_arch_pct": round(len(esc_arch) / len(low_pbr) * 100, 1),
    "esc_arch_names": esc_arch["name"].tolist(),
    "esc_est_cnt": int(len(esc_est)),
    "esc_est_pct": round(len(esc_est) / len(low_pbr) * 100, 1),
    "esc_est_names": esc_est["name"].tolist(),
    "groups": [
        {"lbl": "저PBR + ROE 양수(+)", "val": round(float(low_roe_pos["cum_ret"].mean()), 2), "med": round(float(low_roe_pos["cum_ret"].median()), 2), "cnt": int(len(low_roe_pos))},
        {"lbl": "저PBR + ROE 음수(-)", "val": round(float(low_roe_neg["cum_ret"].mean()), 2), "med": round(float(low_roe_neg["cum_ret"].median()), 2), "cnt": int(len(low_roe_neg))},
        {"lbl": "저PBR 해소 (26.09 PBR≥1)", "val": round(float(esc_arch["cum_ret"].mean()), 2) if len(esc_arch) else 0.0, "med": round(float(esc_arch["cum_ret"].median()), 2) if len(esc_arch) else 0.0, "cnt": int(len(esc_arch))},
        {"lbl": "저PBR 유지 (26.09 PBR<1)", "val": round(float(stay_arch["cum_ret"].mean()), 2) if len(stay_arch) else 0.0, "med": round(float(stay_arch["cum_ret"].median()), 2) if len(stay_arch) else 0.0, "cnt": int(len(stay_arch))},
    ],
}

# =========================================================
# 2. [질문 2] 실적 발표(표 변경일) 전후 10일 누적수익률 (영업이익 상회 vs 하회)
# =========================================================
min_arch_date = fin["date"].min()
op_q_act = fin[
    (fin["항목"] == "영업이익") &
    fin["기간구분"].str.startswith("최근 분기 실적_") &
    ~fin["기간구분"].str.contains(r"\(E\)", na=False) &
    fin["val"].notna()
].copy()
op_q_act["p_base"] = op_q_act["기간구분"].str.replace("최근 분기 실적_", "", regex=False)

op_q_est = fin[
    (fin["항목"] == "영업이익") &
    fin["기간구분"].str.startswith("최근 분기 실적_") &
    fin["기간구분"].str.contains(r"\(E\)", na=False) &
    fin["val"].notna()
].copy()
op_q_est["p_base"] = op_q_est["기간구분"].str.replace("최근 분기 실적_", "", regex=False).str.replace("(E)", "", regex=False)

# 각 종목·분기별 확정 영업이익이 처음 등장한 날(=실적 표 변경일)
first_act = op_q_act.sort_values("date").groupby(["code", "name", "p_base"], as_index=False).first()
events = first_act[first_act["date"] > min_arch_date].copy()

# 종목별 날짜 리스트 미리 인덱싱
code_daily_map = {c: g.sort_values("date").reset_index(drop=True) for c, g in daily.groupby("code")}

days_axis = list(range(-10, 11))
car_all_list, car_beat_list, car_miss_list = [], [], []
abs_ret_event_days, abs_ret_normal_days = [], []
q2_event_records = []

# 이벤트 직후(0~+2일) 플래그용
ev_window_set = set()

for _, ev in events.iterrows():
    c, nm, pb, edate, act_val = ev["code"], ev["name"], ev["p_base"], ev["date"], float(ev["val"])
    # 직전 추정치(E) 찾기
    est_sub = op_q_est[(op_q_est["code"] == c) & (op_q_est["p_base"] == pb) & (op_q_est["date"] < edate)].sort_values("date")
    est_val = float(est_sub["val"].iloc[-1]) if len(est_sub) > 0 else None

    g = code_daily_map.get(c)
    if g is None:
        continue
    idxs = g.index[g["date"] >= edate].tolist()
    if not idxs:
        continue
    t0 = idxs[0]
    for k in range(3):
        if t0 + k < len(g):
            ev_window_set.add((c, g.loc[t0 + k, "date"]))

    if t0 - 10 < 0 or t0 + 10 >= len(g):
        continue
    win = g.iloc[t0 - 10 : t0 + 11]
    if win["abn_ret"].isna().any():
        continue
    # t=-1 기준 0으로 맞춘 누적 초과수익률(CAR, %)
    cum_abn = (win["abn_ret"].cumsum() * 100).values
    cum_abn = cum_abn - cum_abn[9]  # index 9 == t=-1

    car_all_list.append(cum_abn)
    direction = "no_est"
    err_pct = None
    if est_val is not None and est_val != 0:
        err_pct = (act_val - est_val) / abs(est_val) * 100
        if act_val > est_val:
            direction = "beat"
            car_beat_list.append(cum_abn)
        elif act_val < est_val:
            direction = "miss"
            car_miss_list.append(cum_abn)
        else:
            direction = "inline"

    q2_event_records.append({
        "code": c, "name": nm, "period": pb, "event_date": str(edate.date()),
        "actual_op": round(act_val, 1),
        "est_op": round(est_val, 1) if est_val is not None else None,
        "err_pct": round(err_pct, 2) if err_pct is not None else None,
        "dir": direction,
        "car_0": round(float(cum_abn[10]), 2),
        "car_3": round(float(cum_abn[13]), 2),
        "car_10": round(float(cum_abn[20]), 2),
    })

daily["is_ev_win"] = [(c, d) in ev_window_set for c, d in zip(daily["code"], daily["date"])]
daily["abs_ret_pct"] = daily["ret"].abs() * 100
ev_abs_mean = round(float(daily[daily["is_ev_win"]]["abs_ret_pct"].mean()), 3)
norm_abs_mean = round(float(daily[~daily["is_ev_win"]]["abs_ret_pct"].mean()), 3)
ev_abs_med = round(float(daily[daily["is_ev_win"]]["abs_ret_pct"].median()), 3)
norm_abs_med = round(float(daily[~daily["is_ev_win"]]["abs_ret_pct"].median()), 3)

q2_stats = {
    "days": days_axis,
    "n_total_events": int(len(car_all_list)),
    "n_beat": int(len(car_beat_list)),
    "n_miss": int(len(car_miss_list)),
    "car_all": [round(float(x), 2) for x in np.mean(car_all_list, axis=0)] if car_all_list else [0.0]*21,
    "car_beat": [round(float(x), 2) for x in np.mean(car_beat_list, axis=0)] if car_beat_list else [0.0]*21,
    "car_miss": [round(float(x), 2) for x in np.mean(car_miss_list, axis=0)] if car_miss_list else [0.0]*21,
    "abs_ret_compare": {
        "norm_mean": norm_abs_mean, "norm_med": norm_abs_med,
        "ev_mean": ev_abs_mean, "ev_med": ev_abs_med,
    },
    "sample_events": sorted([r for r in q2_event_records if r["dir"] in ("beat", "miss")], key=lambda x: x["event_date"], reverse=True)[:25],
}

# =========================================================
# 3. [질문 3] 추정치 오차 분포 & 발표 전 6개월간 수정 추이 (분기 영업이익 + 연간 영업이익)
# =========================================================
# 3-A. 분기 영업이익 추정 오차 및 수정 경로
q3_q_events = [r for r in q2_event_records if r["est_op"] is not None and r["err_pct"] is not None and abs(r["err_pct"]) <= 200]
df_q3_q = pd.DataFrame(q3_q_events)

# 종목별 분기 추정 오차 요약
q3_by_stock = []
if len(df_q3_q) > 0:
    for (c, nm), g in df_q3_q.groupby(["code", "name"]):
        q3_by_stock.append({
            "code": c, "name": nm,
            "n": int(len(g)),
            "mape": round(float(g["err_pct"].abs().mean()), 2),
            "bias": round(float(g["err_pct"].mean()), 2),
            "beat_pct": round(float((g["err_pct"] > 0).mean() * 100), 1),
            "miss_pct": round(float((g["err_pct"] < 0).mean() * 100), 1),
        })
    q3_by_stock.sort(key=lambda x: x["mape"], reverse=True)

# 3-B. 연간 영업이익(2024.12, 2025.12) 추정 오차 및 발표 전 6개월 수정 경로
op_a_act = fin[(fin["항목"] == "영업이익") & fin["기간구분"].str.startswith("최근 연간 실적_") & ~fin["기간구분"].str.contains(r"\(E\)", na=False) & fin["val"].notna()].copy()
op_a_est = fin[(fin["항목"] == "영업이익") & fin["기간구분"].str.startswith("최근 연간 실적_") & fin["기간구분"].str.contains(r"\(E\)", na=False) & fin["val"].notna()].copy()

q3_annual_rows = []
traj_buckets = {m: [] for m in [6, 5, 4, 3, 2, 1]}  # 6개월 전 ~ 1개월 전

# 분기 이벤트 기준 6개월 수정 추이 우선 수집, 부족하면 연간 이벤트로 보완
for _, ev in events.iterrows():
    c, pb, edate, act_val = ev["code"], ev["p_base"], ev["date"], float(ev["val"])
    if act_val <= 0:
        continue
    est_sub = op_q_est[(op_q_est["code"] == c) & (op_q_est["p_base"] == pb) & (op_q_est["date"] < edate)].sort_values("date")
    if len(est_sub) == 0:
        continue
    for m in [6, 5, 4, 3, 2, 1]:
        target_d = edate - pd.Timedelta(days=m * 30)
        near = est_sub[est_sub["date"] <= target_d]
        if len(near) > 0:
            ratio = float(near["val"].iloc[-1]) / act_val * 100
            if 20 <= ratio <= 250:
                traj_buckets[m].append(ratio)

for yr in ["2024.12", "2025.12"]:
    est_col, act_col = f"최근 연간 실적_{yr}(E)", f"최근 연간 실적_{yr}"
    for c in PURE_SEC_20:
        e_sub = op_a_est[(op_a_est["code"] == c) & (op_a_est["기간구분"] == est_col)].sort_values("date")
        a_sub = op_a_act[(op_a_act["code"] == c) & (op_a_act["기간구분"] == act_col)].sort_values("date")
        if len(e_sub) > 0 and len(a_sub) > 0:
            e_val = float(e_sub["val"].iloc[-1])
            a_val = float(a_sub["val"].iloc[-1])
            edate = a_sub["date"].iloc[0]
            if e_val != 0:
                q3_annual_rows.append({
                    "code": c, "name": PURE_SEC_20[c], "yr": yr,
                    "est": round(e_val, 1), "actual": round(a_val, 1),
                    "err_pct": round((a_val - e_val) / abs(e_val) * 100, 2),
                })
            # 분기 수정 데이터가 적은 먼 시점(4~6개월 전)을 위해 연간 경로도 함께 수집
            if a_val > 0:
                for m in [6, 5, 4, 3, 2, 1]:
                    target_d = edate - pd.Timedelta(days=m * 30)
                    near = e_sub[e_sub["date"] <= target_d]
                    if len(near) > 0:
                        ratio = float(near["val"].iloc[-1]) / a_val * 100
                        if 20 <= ratio <= 250:
                            traj_buckets[m].append(ratio)

traj_labels = ["6개월 전", "5개월 전", "4개월 전", "3개월 전", "2개월 전", "1개월 전", "확정 발표"]
traj_vals = [round(float(np.mean(traj_buckets[m])), 1) if traj_buckets[m] else None for m in [6, 5, 4, 3, 2, 1]] + [100.0]

q3_stats = {
    "covered_stocks": int(df_q3_q["code"].nunique()) if len(df_q3_q) else 0,
    "uncovered_stocks": int(20 - (df_q3_q["code"].nunique() if len(df_q3_q) else 0)),
    "total_q_events": int(len(df_q3_q)),
    "mape_all": round(float(df_q3_q["err_pct"].abs().mean()), 2) if len(df_q3_q) else None,
    "bias_all": round(float(df_q3_q["err_pct"].mean()), 2) if len(df_q3_q) else None,
    "beat_pct_all": round(float((df_q3_q["err_pct"] > 0).mean() * 100), 1) if len(df_q3_q) else None,
    "miss_pct_all": round(float((df_q3_q["err_pct"] < 0).mean() * 100), 1) if len(df_q3_q) else None,
    "by_stock": q3_by_stock,
    "annual_comp": q3_annual_rows,
    "traj_labels": traj_labels,
    "traj_vals": traj_vals,
}

# =========================================================
# 4. JSON 안전 직렬화(NaN -> null) 및 저장
# =========================================================
def clean_json(obj):
    if isinstance(obj, dict):
        return {k: clean_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean_json(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return None if (math.isnan(obj) or math.isinf(obj)) else float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj

payload = clean_json({
    "meta": meta,
    "sector_trend": sector_trend,
    "stocks": df_s.to_dict(orient="records"),
    "q1": q1_stats,
    "q2": q2_stats,
    "q3": q3_stats,
    "q4": q4_stats,
    "q5": q5_stats,
})

with open("sec20_presentation_data.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)

# 핵심 결과 요약 출력 (검증용)
print("[저장 완료!] sec20_presentation_data.json")
print(f"기간: {meta['start_date']} ~ {meta['end_date']} (총 {meta['total_rows']:,}행, {meta['n_stocks']}종목)")
print(f"Q1 영업이익률 4그룹:", [(g["label"], g["cnt"], g["mean_ret"]) for g in q1_stats["groups"]])
print(f"Q2 실적 반영 이벤트: 전체 {q2_stats['n_total_events']}건 | 영업이익 상회 {q2_stats['n_beat']}건 vs 하회 {q2_stats['n_miss']}건")
print(f"   CAR(t=0, +3, +10) 상회: {q2_stats['car_beat'][10]}, {q2_stats['car_beat'][13]}, {q2_stats['car_beat'][20]} | 하회: {q2_stats['car_miss'][10]}, {q2_stats['car_miss'][13]}, {q2_stats['car_miss'][20]}")
print(f"Q3 추정치 커버리지: {q3_stats['covered_stocks']}개사 (분기 {q3_stats['total_q_events']}건, MAPE {q3_stats['mape_all']}%, 상회 {q3_stats['beat_pct_all']}% / 하회 {q3_stats['miss_pct_all']}%)")
print(f"   수정 추이(6M~확정): {q3_stats['traj_vals']}")
print(f"Q4 급락일 기준: {q4_stats['crash_threshold_pct']}% 이하 ({q4_stats['n_crash_days']}일) | 부채비율-변동성 r={q4_stats['corr_all_pearson']} (18개: {q4_stats['corr_18_pearson']})")
print(f"Q5 저PBR(<1.0): {q5_stats['low_pbr_cnt']}/{q5_stats['total_cnt']}개 ({q5_stats['low_pbr_pct']}%) | 26.09 해소: {q5_stats['esc_arch_cnt']}개({q5_stats['esc_arch_names']}) | 26.12 추정 해소: {q5_stats['esc_est_cnt']}개({q5_stats['esc_est_names']})")