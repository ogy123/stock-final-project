import os
"""
증권 업종 보통주 20종목 데이터 수집·병합·정제 파이프라인
- 1단계: 개인 GitHub Actions 일별 수집 CSV 통합 및 우선주 제외 (recent_securities_clean.csv)
- 2단계: 교수님 아카이브(/mnt/data/stock) 시세·재무제표 추출 (sec22_archive_daily.csv / fin.csv.gz)
- 3단계: 아카이브 + GitHub 수집분 수직 병합 및 오분류 2종목 제외·종목명 정정 (sec20_clean_daily.csv)
"""


# =========================================================
# 1단계: 개인 GitHub 일별 CSV 통합 · 결측 점검 · 우선주 제외
# =========================================================
import pandas as pd
from pathlib import Path

# 1. 업로드된 CSV 파일 모두 불러와 합치기
exclude_names = {"my_stocks_daily.csv", "merged_stocks.csv", "recent_securities_all.csv", "recent_securities_clean.csv"}
csv_files = sorted([f for f in Path(".").rglob("*.csv") if f.name not in exclude_names])

df_list = []
for f in csv_files:
    tmp = pd.read_csv(f, dtype=str)
    if len(tmp) > 0:
        df_list.append(tmp)

all_recent = pd.concat(df_list, ignore_index=True)

# 2. 빈 행 및 중복 날짜 정리
clean_recent = all_recent.dropna(subset=["종목코드", "수집일자"]).copy()
clean_recent["종목코드"] = clean_recent["종목코드"].str.strip().str.zfill(6)
clean_recent["수집일자"] = pd.to_datetime(clean_recent["수집일자"].str.strip(), errors="coerce")
clean_recent = clean_recent.dropna(subset=["수집일자"]).drop_duplicates(subset=["수집일자", "종목코드"], keep="last")

# 3. 빠진 날짜(평일 기준) 및 날짜별 종목 수 확인
min_date, max_date = clean_recent["수집일자"].min(), clean_recent["수집일자"].max()
all_weekdays = pd.bdate_range(min_date, max_date)  # 월~금 평일 전체
collected_dates = pd.DatetimeIndex(sorted(clean_recent["수집일자"].unique()))
missing_weekdays = all_weekdays.difference(collected_dates)

print(f"=== [1. 빠진 날짜 점검 ({min_date.date()} ~ {max_date.date()})] ===")
print(f"전체 평일(월~금) 수: {len(all_weekdays)}일 / 실제 수집일: {len(collected_dates)}일")
print(f"빠진 평일({len(missing_weekdays)}일): {[str(d.date()) for d in missing_weekdays]}")
print("  ※ 참고: 2026-10-09(금)는 한글날 휴장일입니다. 이를 제외한 날짜가 실제 수집 누락일입니다.")

daily_counts = clean_recent.groupby("수집일자").size()
print(f"\n날짜별 수집 종목 수: 최소 {daily_counts.min()}개 ~ 최대 {daily_counts.max()}개")
if daily_counts.min() != daily_counts.max():
    print("종목 수가 다른 날:", {str(k.date()): v for k, v in daily_counts[daily_counts != daily_counts.max()].items()})

# 4. 우선주 제외 (종목코드 끝자리 '0'인 보통주만 추출)
unique_stocks = clean_recent[["종목코드", "종목명"]].drop_duplicates().sort_values("종목코드")
common_stocks = unique_stocks[unique_stocks["종목코드"].str.endswith("0", na=False)]
pref_stocks = unique_stocks[~unique_stocks["종목코드"].str.endswith("0", na=False)]

print(f"\n=== [2. 증권업종 종목 정리] ===")
print(f"전체 {len(unique_stocks)}개 중 보통주 {len(common_stocks)}개 / 제외된 우선주 {len(pref_stocks)}개")
print("제외된 우선주:", pref_stocks["종목명"].tolist())

# 깨끗한 최근 데이터 저장
clean_recent_common = clean_recent[clean_recent["종목코드"].isin(common_stocks["종목코드"])].copy()
clean_recent_common.to_csv("recent_securities_clean.csv", index=False, encoding="utf-8-sig")
print(f"\n[저장 완료] recent_securities_clean.csv ({len(clean_recent_common):,}행)")
print("\n[증권업종 보통주 딕셔너리]")
print(dict(zip(common_stocks["종목코드"], common_stocks["종목명"])))

# =========================================================
# 2단계: 기준일(2026-12-02) 보통주 종목 마스터 통일
# =========================================================
import pandas as pd

# 1. 방금 저장한 파일 불러오기
df = pd.read_csv("recent_securities_clean.csv", dtype={"종목코드": str})

# 2. 가장 최근 날짜(2026-12-02)에 수집된 정확한 증권업종 보통주 22개 기준표 만들기
latest_date = df["수집일자"].max()
master_22 = (
    df[df["수집일자"] == latest_date][["종목코드", "종목명"]]
    .drop_duplicates()
    .sort_values("종목코드")
)

print(f"기준일({latest_date}) 확정 증권업종 보통주 수: {len(master_22)}개")
stock_dict = dict(zip(master_22["종목코드"], master_22["종목명"]))
for code, name in stock_dict.items():
    print(f"  {code}: {name}")

# 3. 전체 기간 데이터를 이 22개 종목만 남기고, 임시 종목명도 정식 종목명으로 통일
df_22 = df[df["종목코드"].isin(master_22["종목코드"])].copy()
df_22["종목명"] = df_22["종목코드"].map(stock_dict)

# 날짜별 종목 수 재확인
daily_check = df_22.groupby("수집일자").size()
print(f"\n정리 후 전체 행 수: {len(df_22):,}행 (수집일 {len(daily_check)}일)")
print(f"날짜별 종목 수: 최소 {daily_check.min()}개 ~ 최대 {daily_check.max()}개")

# 4. 최종 깨끗한 파일로 덮어쓰기 저장
df_22.to_csv("recent_securities_clean.csv", index=False, encoding="utf-8-sig")
print("[저장 완료] recent_securities_clean.csv")

# =========================================================
# 3단계: 교수님 아카이브(/mnt/data/stock) 시세 및 재무제표 추출
# =========================================================
import pandas as pd
import re
from pathlib import Path
from lxml import html

# 1. 본인 CSV에 어떤 열(컬럼)이 들어있는지 최종 확인
recent = pd.read_csv("recent_securities_clean.csv", dtype={"종목코드": str})
print("본인 CSV 열 목록:", recent.columns.tolist())

# 22개 보통주 딕셔너리 생성
targets = dict(zip(recent["종목코드"], recent["종목명"]))
print(f"추출 대상 증권업종 보통주: {len(targets)}개")

# 2. 교수님 아카이브(/mnt/data/stock)에서 22개 종목 전체 데이터 한 번에 추출
ROOT = Path(os.getenv("STOCK_ARCHIVE_DIR", "/mnt/data/stock"))

def clean(s): return " ".join((s or "").split())
def to_num(s):
    m = re.search(r"-?[\d,]+(?:\.\d+)?", s or "")
    return float(m.group().replace(",", "")) if m else None

price_rows, fin_dfs = [], []
day_dirs = sorted(d for d in ROOT.iterdir() if d.is_dir())

for i, d in enumerate(day_dirs, 1):
    for code, name in targets.items():
        f = d / f"{code}.html"
        if not f.exists():
            continue
        try:
            doc = html.parse(str(f)).getroot()
            blind = {}
            for dd in doc.xpath("//dl[@class='blind']/dd"):
                parts = clean(dd.text_content()).split(" ", 1)
                if len(parts) == 2:
                    blind[parts[0]] = parts[1]
            price_rows.append({
                "date": d.name, "code": code, "name": name,
                "close": to_num(blind.get("현재가")),
                "open": to_num(blind.get("시가")),
                "high": to_num(blind.get("고가")),
                "low": to_num(blind.get("저가")),
                "volume": to_num(blind.get("거래량")),
                "mktcap_100mn": to_num(clean(doc.xpath("string(//*[@id='_market_sum'])"))),
                "per": to_num(clean(doc.xpath("string(//*[@id='_per'])"))),
                "pbr": to_num(clean(doc.xpath("string(//*[@id='_pbr'])"))),
            })
            tables = pd.read_html(str(f), match="주요재무정보")
            if tables:
                fin = tables[0]
                if isinstance(fin.columns, pd.MultiIndex):
                    fin.columns = [f"{c[0]}_{c[1]}" if c[0] != c[1] else str(c[0]) for c in fin.columns]
                fin = fin.rename(columns={fin.columns[0]: "항목"})
                melted = fin.melt(id_vars=["항목"], var_name="기간구분", value_name="값")
                melted["date"], melted["code"], melted["name"] = d.name, code, name
                fin_dfs.append(melted)
        except Exception:
            pass
    if i % 100 == 0 or i == len(day_dirs):
        print(f"진행 중... {i}/{len(day_dirs)}일 완료")

pd.DataFrame(price_rows).to_csv("sec22_archive_daily.csv", index=False, encoding="utf-8-sig")
pd.concat(fin_dfs, ignore_index=True).to_csv("sec22_archive_fin.csv.gz", index=False, encoding="utf-8-sig")
print("\n[완료!] sec22_archive_daily.csv 및 sec22_archive_fin.csv.gz 저장 끝!")

# =========================================================
# 4단계: 아카이브 + 개인 GitHub 수집분 수직 병합
# =========================================================
import pandas as pd
import re
from pathlib import Path

# 1. 아카이브 22개 증권주 파일 생성 확인
arch_price = pd.read_csv("sec22_archive_daily.csv", dtype={"code": str})
arch_fin = pd.read_csv("sec22_archive_fin.csv.gz", dtype={"code": str})
arch_price["date"] = pd.to_datetime(arch_price["date"])
arch_price["source"] = "archive"

print(f"[아카이브 주가] {len(arch_price):,}행 ({arch_price['date'].min().date()} ~ {arch_price['date'].max().date()})")
print(f"[아카이브 재무] {len(arch_fin):,}행 (종목 수: {arch_fin['code'].nunique()}개)")

# 2. 본인 최근 수집 CSV 정리 (수집일자가 있는 순수 최근 크롤링 행만 필터링)
recent_raw = pd.read_csv("recent_securities_clean.csv", dtype={"종목코드": str})
recent = recent_raw[recent_raw["수집일자"].notna()].copy()

def to_num(s):
    if pd.isna(s):
        return None
    m = re.search(r"-?[\d.]+", str(s).replace(",", ""))
    return float(m.group()) if m else None

def parse_mktcap_100mn(val):
    """'3조 7,000억' 또는 '37,000' 형태를 모두 억원 단위 숫자로 통일"""
    if pd.isna(val):
        return None
    s = str(val).replace(",", "").strip()
    if "조" in s:
        parts = s.split("조")
        jo = float(re.search(r"[\d.]+", parts[0]).group()) * 10000 if re.search(r"[\d.]+", parts[0]) else 0.0
        eok = float(re.search(r"[\d.]+", parts[1]).group()) if len(parts) > 1 and re.search(r"[\d.]+", parts[1]) else 0.0
        return jo + eok
    return to_num(s)

# 열 이름 및 단위 통일
recent["date"] = pd.to_datetime(recent["수집일자"])
recent["code"] = recent["종목코드"].str.strip().str.zfill(6)
recent["name"] = recent["종목명"].str.strip()
recent["close"] = recent["종가"].combine_first(recent["현재가"]).apply(to_num)
recent["open"] = recent["시가"].apply(to_num)
recent["high"] = recent["고가"].apply(to_num)
recent["low"] = recent["저가"].apply(to_num)
recent["volume"] = recent["거래량"].apply(to_num)
recent["mktcap_100mn"] = recent["시가총액"].apply(parse_mktcap_100mn)
recent["per"] = recent["PER"].apply(to_num)
recent["pbr"] = recent["PBR"].apply(to_num)
recent["source"] = "recent_csv"

# 3. 아카이브 + 최근 데이터 이어 붙이기
cols = ["date", "code", "name", "close", "open", "high", "low", "volume", "mktcap_100mn", "per", "pbr", "source"]
merged = pd.concat([arch_price[cols], recent[cols]], ignore_index=True)
merged = merged.sort_values(["code", "date", "source"]).drop_duplicates(subset=["code", "date"], keep="first")

# 종목별로 일별 수익률(ret) 계산
merged["ret"] = merged.groupby("code")["close"].pct_change()

merged.to_csv("sec22_merged_daily.csv", index=False, encoding="utf-8-sig")
print(f"\n[통합 완료!] sec22_merged_daily.csv (총 {len(merged):,}행)")
print(f"전체 분석 기간: {merged['date'].min().date()} ~ {merged['date'].max().date()}")
print(f"포함 종목 수: {merged['code'].nunique()}개")
print(merged.tail(5))

# =========================================================
# 5단계: 비증권 2종목 제외 · 순수 증권 보통주 20종목 확정 및 요약표 생성
# =========================================================
import pandas as pd
import numpy as np

# 1. 순수 증권업종 보통주 20개 확정 (비증권 2종목 제외 및 종목명 정정)
PURE_SEC_20 = {
    "001200": "유진투자증권", "001270": "부국증권", "001290": "상상인증권", "001500": "현대차증권",
    "001510": "SK증권", "001720": "신영증권", "001750": "한양증권", "003470": "유안타증권",
    "003530": "한화투자증권", "005940": "NH투자증권", "006800": "미래에셋증권", "016360": "삼성증권",
    "016610": "DB증권", "030210": "다올투자증권", "030610": "교보증권", "039490": "키움증권",
    "071050": "한국금융지주", "078020": "LS증권", "138040": "메리츠금융지주", "190650": "코리아에셋투자증권",
}

# 2. 기존 병합 파일에서 20개 종목만 필터링 후 저장
daily = pd.read_csv("sec22_merged_daily.csv", dtype={"code": str})
daily = daily[daily["code"].isin(PURE_SEC_20.keys())].copy()
daily["name"] = daily["code"].map(PURE_SEC_20)
daily["date"] = pd.to_datetime(daily["date"])
daily = daily.sort_values(["code", "date"]).reset_index(drop=True)
daily["ret"] = daily.groupby("code")["close"].pct_change(fill_method=None)
daily["abs_ret"] = daily["ret"].abs() * 100
daily.to_csv("sec20_clean_daily.csv", index=False, encoding="utf-8-sig")

fin = pd.read_csv("sec22_archive_fin.csv.gz", dtype={"code": str})
fin = fin[fin["code"].isin(PURE_SEC_20.keys())].copy()
fin["name"] = fin["code"].map(PURE_SEC_20)
fin["date"] = pd.to_datetime(fin["date"])
fin["값_num"] = pd.to_numeric(fin["값"], errors="coerce")

# 3. 종목별 요약표 생성 및 저장 (질문 1, 4, 5용)
price_summary = []
for code, grp in daily.groupby("code"):
    grp = grp.dropna(subset=["close"]).sort_values("date")
    first_row, last_row = grp.iloc[0], grp.iloc[-1]
    valid_pbr = grp["pbr"].dropna()
    price_summary.append({
        "code": code,
        "name": last_row["name"],
        "시작주가": first_row["close"],
        "최종주가": last_row["close"],
        "누적수익률(%)": (last_row["close"] / first_row["close"] - 1) * 100,
        "연율화변동성(%)": grp["ret"].std() * np.sqrt(252) * 100,
        "시작PBR": valid_pbr.iloc[0] if len(valid_pbr) > 0 else np.nan,
    })
df_price = pd.DataFrame(price_summary)

annual_actual = fin[
    fin["기간구분"].str.startswith("최근 연간 실적_") &
    ~fin["기간구분"].str.contains(r"\(E\)", na=False)
].copy()
latest_annual = (
    annual_actual.dropna(subset=["값_num"])
    .sort_values("date")
    .drop_duplicates(subset=["code", "항목", "기간구분"], keep="last")
)
fin_piv = latest_annual.pivot_table(index="code", columns="항목", values="값_num", aggfunc="mean").reset_index()
df_20 = pd.merge(df_price, fin_piv[["code", "영업이익률", "부채비율", "ROE(지배주주)"]], on="code", how="left")
df_20.to_csv("sec20_summary_q145.csv", index=False, encoding="utf-8-sig")

# 4. 질문 2(실적 반영일) & 질문 3(추정치 오차) 순수 20개 기준 재계산
q_actual = fin[
    (fin["항목"] == "당기순이익") &
    fin["기간구분"].str.startswith("최근 분기 실적_") &
    ~fin["기간구분"].str.contains(r"\(E\)", na=False) &
    fin["값_num"].notna()
].copy()
first_appear = q_actual.sort_values("date").groupby(["code", "name", "기간구분"], as_index=False).first()
events = first_appear[first_appear["date"] > fin["date"].min()].copy()

event_flags = set()
for _, row in events.iterrows():
    sub_dates = daily[(daily["code"] == row["code"]) & (daily["date"] >= row["date"])]["date"].head(3)
    for d in sub_dates:
        event_flags.add((row["code"], d))

daily["is_event_window"] = [(c, d) in event_flags for c, d in zip(daily["code"], daily["date"])]
print(f"[완료] sec20_clean_daily.csv 및 sec20_summary_q145.csv 저장 끝!")
print(f"\n=== [질문 2] 순수 20개 신규 분기실적 반영 이벤트 ({len(events)}건) 전후 일간 |수익률|(%) ===")
ev_summary = daily.groupby("is_event_window")["abs_ret"].agg(["count", "mean", "median"])
ev_summary.index = ["평소 거래일 (비발표구간)", "실적 반영 직후 (0~+2거래일)"]
print(ev_summary.round(3))

est_errors = []
for target_yr in ["2024.12", "2025.12"]:
    est_col, act_col = f"최근 연간 실적_{target_yr}(E)", f"최근 연간 실적_{target_yr}"
    last_est = (
        fin[(fin["항목"] == "당기순이익") & (fin["기간구분"] == est_col) & fin["값_num"].notna()]
        .sort_values("date").groupby(["code", "name"], as_index=False).last()[["code", "name", "값_num"]]
        .rename(columns={"값_num": "마지막추정치(억)"})
    )
    first_act = (
        fin[(fin["항목"] == "당기순이익") & (fin["기간구분"] == act_col) & fin["값_num"].notna()]
        .sort_values("date").groupby(["code"], as_index=False).last()[["code", "값_num"]]
        .rename(columns={"값_num": "확정실적(억)"})
    )
    comp = pd.merge(last_est, first_act, on="code", how="inner")
    comp["결산기"] = target_yr
    comp["오차율(%)"] = (comp["확정실적(억)"] - comp["마지막추정치(억)"]) / comp["마지막추정치(억)"].abs() * 100
    est_errors.append(comp)

df_q3 = pd.concat(est_errors, ignore_index=True)
print(f"\n=== [질문 3] 순수 20개 중 컨센서스 보유 종목 ({df_q3['code'].nunique()}개사, 총 {len(df_q3)}건) ===")
print(f"평균 절대오차율(MAPE): {df_q3['오차율(%)'].abs().mean():.2f}% | 서프라이즈(확정>추정) 비율: {(df_q3['오차율(%)'] > 0).mean()*100:.1f}%")
print(df_q3.round(2))