"""06_krx_kind_f2_verify.py — KRX KIND 분기보고서 최초 공시일(118건, 15:30 장후 보정) F2 재검증"""
import glob
import numpy as np
import pandas as pd


def load_kind_xls(path: str) -> pd.DataFrame:
    for enc in ("cp949", "euc-kr", "utf-8"):
        try:
            tables = pd.read_html(path, encoding=enc)
            if tables:
                return tables[0]
        except Exception:
            pass
    return pd.read_excel(path)


# 1. 기존 주가 데이터(sec20_clean_daily.csv)에서 실제 분석 대상 20종목 코드 자동 추출
import os
_cands = [
    "data/processed/sec20_clean_daily.csv",
    "sec20_clean_daily.csv",
]
_price_path = next((p for p in _cands if os.path.exists(p)), _cands[0])
price = pd.read_csv(_price_path, dtype={"code": str})
price["code"] = price["code"].str.strip().str.zfill(6)
price = price.sort_values(["code", "date"]).reset_index(drop=True)

# 주가 파일 기준 종목코드 -> 종목명 매핑 (하드코딩 오류 원천 차단)
name_col_p = "name" if "name" in price.columns else None
if name_col_p:
    sec20_map = (
        price.drop_duplicates("code")
        .set_index("code")[name_col_p]
        .to_dict()
    )
else:
    sec20_map = {c: c for c in price["code"].unique()}

print(f"주가 파일 기준 대상 종목 수: {len(sec20_map)}개")

# 2. KRX KIND 원본 파일 모두 읽기 (상세검색*.xls 또는 kind*.xls)
files = sorted(set(glob.glob("상세검색*.xls*") + glob.glob("kind*.xls*")))
if not files:
    raise SystemExit("현재 폴더에 '상세검색*.xls' 또는 'kind*.xls' 파일이 없습니다.")

dfs = []
for f in files:
    df = load_kind_xls(f)
    df["원본파일"] = f
    dfs.append(df)

raw = pd.concat(dfs, ignore_index=True)

# 3. 종목코드 6자리 통일 및 주가 파일의 20종목만 정확히 필터링
raw["code"] = (
    raw["종목코드"]
    .astype(str)
    .str.strip()
    .str.replace(r"\.0$", "", regex=True)
    .str.zfill(6)
)
sec_df = raw[raw["code"].isin(sec20_map.keys())].copy()
sec_df["분석종목명"] = sec_df["code"].map(sec20_map)

# 4. 오류 수정: '[정정]' 수정본만 제외하고, 원본 공시('[정]' 포함)는 유지
is_amended = sec_df["공시제목"].astype(str).str.contains(r"\[정정\]", regex=True, na=False)
orig_df = sec_df[~is_amended].copy()

# 5. 날짜 및 장 마감(15:30) 이후 여부 추출
orig_df["event_date"] = orig_df["시간"].astype(str).str.slice(0, 10)
orig_df["event_time"] = orig_df["시간"].astype(str).str.extract(r"(\d{2}:\d{2})")[0]
orig_df["is_after_close"] = orig_df["event_time"] >= "15:30"

# 중복 제거 및 정렬
orig_df = (
    orig_df.drop_duplicates(subset=["code", "event_date", "공시제목"])
    .sort_values(["code", "event_date"])
    .reset_index(drop=True)
)

# 정제된 최종 공시일 파일 저장
orig_df.to_csv("sec20_krx_earnings_dates.csv", index=False, encoding="utf-8-sig")

print(f"\n[정제 완료] 원본 매칭 {len(sec_df)}건 -> [정정] {is_amended.sum()}건 제외 -> 최초 공시 {len(orig_df)}건")
print(f"포함 종목 수: {orig_df['code'].nunique()} / {len(sec20_map)}개")
print(f"장 마감(15:30) 이후 공시: {orig_df['is_after_close'].sum()}건 ({orig_df['is_after_close'].mean()*100:.1f}%)")
print("\n[종목별 코드·KRX회사명·건수 확인]")
print(orig_df.groupby(["code", "회사명", "분석종목명"]).size().to_string())

# 6. 재무질문 2번 계산 (종목별 일간수익률 및 업종 동일가중 초과수익률)
price["ret"] = price.groupby("code")["close"].pct_change() * 100
mkt = price.groupby("date")["ret"].mean().rename("mkt_ret")
price = price.merge(mkt, on="date", how="left")
price["ex_ret"] = price["ret"] - price["mkt_ret"]


def run_event_study(price_df: pd.DataFrame, ev_df: pd.DataFrame, shift_after_close: bool):
    car_records = []
    ev_0_2_set = set()

    for code, grp in price_df.groupby("code"):
        grp = grp.reset_index(drop=True)
        dates = grp["date"].tolist()
        sub_ev = ev_df[ev_df["code"] == code]

        for _, ev in sub_ev.iterrows():
            # 장후 공시 보정 옵션: 15:30 이후 공시는 다음 거래일을 t=0으로 설정
            if shift_after_close and ev["is_after_close"]:
                cands = [i for i, d in enumerate(dates) if d > ev["event_date"]]
            else:
                cands = [i for i, d in enumerate(dates) if d >= ev["event_date"]]

            if not cands:
                continue
            t0 = cands[0]
            if t0 < 10 or t0 + 10 >= len(grp):
                continue

            for k in (0, 1, 2):
                ev_0_2_set.add((code, dates[t0 + k]))

            window = grp.iloc[t0 - 10 : t0 + 11]["ex_ret"].fillna(0).values
            cum = np.cumsum(window)
            cum = cum - cum[9]  # t=-1 = 0% 기준

            rec = {"code": code, "name": ev["분석종목명"], "event_date": ev["event_date"]}
            for offset, val in zip(range(-10, 11), cum):
                rec[f"t{offset:+d}"] = val
            car_records.append(rec)

    car_df = pd.DataFrame(car_records)
    is_ev = [(c, d) in ev_0_2_set for c, d in zip(price_df["code"], price_df["date"])]
    abs_ev = price_df.loc[is_ev, "ret"].abs().dropna()
    abs_norm = price_df.loc[[not x for x in is_ev], "ret"].abs().dropna()
    return car_df, abs_ev, abs_norm


cols = ["t-5", "t-1", "t+0", "t+1", "t+2", "t+3", "t+5", "t+10"]

for label, shift_flag in [
    ("기준 A: 공시 당일(t=0) 기준", False),
    ("기준 B: 장 마감(15:30) 이후 공시는 익일(t+1)을 t=0으로 보정", True),
]:
    car_df, abs_ev, abs_norm = run_event_study(price, orig_df, shift_flag)
    print(f"\n================ [{label}] ================")
    print(f"분석 이벤트 수: {len(car_df)}건")
    print(f"공시 직후(t=0~+2) |일간수익률| : 평균 {abs_ev.mean():.3f}% / 중앙값 {abs_ev.median():.3f}%")
    print(f"평소 거래일       |일간수익률| : 평균 {abs_norm.mean():.3f}% / 중앙값 {abs_norm.median():.3f}%")
    print("평균 CAR (%) [t=-1 = 0.00% 기준]:")
    print(car_df[cols].mean().round(3).to_string())
