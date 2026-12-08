import glob
import pandas as pd

# 순수 증권업종 보통주 20종목 (6자리 코드 -> 종목명)
SEC20 = {
    "001290": "상상인증권",
    "006800": "미래에셋증권",
    "001510": "SK증권",
    "071050": "한국금융지주",
    "016360": "삼성증권",
    "016610": "DB증권",
    "005940": "NH투자증권",
    "001720": "신영증권",
    "039490": "키움증권",
    "001750": "한양증권",
    "001270": "부국증권",
    "138040": "메리츠금융지주",
    "030610": "교보증권",
    "003470": "유안타증권",
    "078020": "LS증권",
    "030210": "다올투자증권",
    "190650": "코리아에셋투자증권",
    "003530": "한화투자증권",
    "001500": "현대차증권",
    "001200": "유진투자증권",
}


def load_kind_xls(path: str) -> pd.DataFrame:
    for enc in ("cp949", "euc-kr", "utf-8"):
        try:
            tables = pd.read_html(path, encoding=enc)
            if tables:
                return tables[0]
        except Exception:
            pass
    return pd.read_excel(path)


# 대상 파일 목록 (필요시 glob 패턴을 본인 폴더에 맞게 조정)
files = sorted(glob.glob("상세검색*.xls"))
dfs = []
for f in files:
    df = load_kind_xls(f)
    df["원본파일"] = f
    dfs.append(df)

raw = pd.concat(dfs, ignore_index=True)

# 1) 종목코드를 6자리 문자열로 통일 (예: '1500' -> '001500')
raw["code6"] = (
    raw["종목코드"]
    .astype(str)
    .str.strip()
    .str.replace(r"\.0$", "", regex=True)
    .str.zfill(6)
)

# 2) 증권 20종목만 필터링
sec_df = raw[raw["code6"].isin(SEC20.keys())].copy()
sec_df["분석종목명"] = sec_df["code6"].map(SEC20)

# 3) 정정 공시([정정], [정]) 제외가 필요하면 아래 주석(#)을 해제하세요
# sec_df = sec_df[~sec_df["공시제목"].str.contains(r"정정|\[정\]", regex=True)].copy()

# 4) 날짜/시각 정렬 및 중복 제거
sec_df["event_date"] = sec_df["시간"].astype(str).str.slice(0, 10)
sec_df = (
    sec_df.drop_duplicates(subset=["code6", "시간", "공시제목"])
    .sort_values(["event_date", "code6"])
    .reset_index(drop=True)
)

sec_df.to_csv("sec20_kind_filtered.csv", index=False, encoding="utf-8-sig")

print(f"전체 {len(raw)}행 중 증권 20종목 {len(sec_df)}행 추출 완료 → sec20_kind_filtered.csv")
print("포함된 종목 수:", sec_df["code6"].nunique(), "/ 20")
print(sec_df.groupby(["code6", "분석종목명"]).size().to_string())
