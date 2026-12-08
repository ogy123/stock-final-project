import re
from pathlib import Path
import pandas as pd
from lxml import html

# 1. 설정: 서버 아카이브 경로 및 내 종목 2개
ROOT = Path("/mnt/data/stock")
TARGETS = {"071050": "한국금융지주", "039490": "키움증권"}
OUT_DIR = Path("my_stocks_data")
OUT_DIR.mkdir(exist_ok=True)

def clean(s: str) -> str:
    return " ".join((s or "").split())

def to_num(s: str) -> float | None:
    m = re.search(r"-?[\d,]+(?:\.\d+)?", s or "")
    return float(m.group().replace(",", "")) if m else None

def parse_price_and_val(path: Path) -> dict:
    """일별 주가, 거래량, 시가총액, PER, PBR 추출"""
    row = {
        "folder_date": path.parent.name,
        "code": path.stem,
        "name": TARGETS.get(path.stem),
        "error": None
    }
    try:
        doc = html.parse(str(path)).getroot()
        
        # blind 영역 추출
        blind = {}
        for dd in doc.xpath("//dl[@class='blind']/dd"):
            text = clean(dd.text_content())
            if "기준" in text and "장마감" in text:
                row["page_date_raw"] = text
            parts = text.split(" ", 1)
            if len(parts) == 2:
                blind[parts[0]] = parts[1]

        row["close"] = to_num(blind.get("현재가"))
        row["prev_close"] = to_num(blind.get("전일가"))
        row["open"] = to_num(blind.get("시가"))
        row["high"] = to_num(blind.get("고가"))
        row["low"] = to_num(blind.get("저가"))
        row["volume"] = to_num(blind.get("거래량"))
        row["value_mn"] = to_num(blind.get("거래대금"))
        
        # 투자지표 추출
        row["mktcap_100mn"] = to_num(clean(doc.xpath("string(//*[@id='_market_sum'])")))
        row["per"] = to_num(clean(doc.xpath("string(//*[@id='_per'])")))
        row["pbr"] = to_num(clean(doc.xpath("string(//*[@id='_pbr'])")))
        row["sector"] = clean(doc.xpath("string(//div[contains(@class,'trade_compare')]//h4//a)")) or None

        if row["close"] is None:
            row["error"] = "close not found"
    except Exception as e:
        row["error"] = f"{type(e).__name__}: {e}"[:150]
    return row

def parse_financial_table(path: Path) -> pd.DataFrame | None:
    """기업실적분석(주요재무정보) 표 추출"""
    try:
        tables = pd.read_html(str(path), match="주요재무정보")
        if not tables:
            return None
        fin = tables[0]
        
        # 열 이름이 2층(MultiIndex)인 경우 문자열로 합치기 (예: '최근 연간 실적_2023.12')
        if isinstance(fin.columns, pd.MultiIndex):
            fin.columns = [
                f"{c[0]}_{c[1]}" if c[0] != c[1] else str(c[0])
                for c in fin.columns
            ]
        
        # 첫 번째 열 이름 통일 ('항목')
        fin = fin.rename(columns={fin.columns[0]: "항목"})
        
        # 긴 형식(Long format)으로 변환: 저장일 | 종목코드 | 항목 | 기간구분 | 값
        melted = fin.melt(id_vars=["항목"], var_name="기간구분", value_name="값")
        melted["folder_date"] = path.parent.name
        melted["code"] = path.stem
        return melted
    except Exception:
        return None

def main():
    day_dirs = sorted(d for d in ROOT.iterdir() if d.is_dir())
    print(f"전체 날짜 폴더 수: {len(day_dirs)}개")
    
    price_rows = []
    fin_dfs = []
    
    for i, d in enumerate(day_dirs, 1):
        for code in TARGETS:
            f = d / f"{code}.html"
            if f.exists():
                price_rows.append(parse_price_and_val(f))
                fin_df = parse_financial_table(f)
                if fin_df is not None:
                    fin_dfs.append(fin_df)
        if i % 100 == 0 or i == len(day_dirs):
            print(f"진행 중... {i}/{len(day_dirs)} 날짜 완료")

    # 1) 일별 시세·투자지표 저장
    df_price = pd.DataFrame(price_rows)
    price_out = OUT_DIR / "my_stocks_daily.csv"
    df_price.to_csv(price_out, index=False, encoding="utf-8-sig")
    print(f"\n[저장 완료] {price_out} (행 수: {len(df_price):,})")
    print(f"  - 파싱 에러 건수: {df_price['error'].notna().sum()}건")

    # 2) 날짜별 기업실적분석 표 전체 이력 저장
    if fin_dfs:
        df_fin = pd.concat(fin_dfs, ignore_index=True)
        fin_out = OUT_DIR / "my_stocks_financials_history.csv.gz"
        df_fin.to_csv(fin_out, index=False, encoding="utf-8-sig")
        print(f"[저장 완료] {fin_out} (행 수: {len(df_fin):,})")

if __name__ == "__main__":
    main()

