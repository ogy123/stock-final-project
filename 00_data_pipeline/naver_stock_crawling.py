from datetime import datetime, timedelta, timezone
import json
import os
import time
import pandas as pd
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from dotenv import load_dotenv

# .env 파일에서 이메일 계정 정보 로드
load_dotenv()
SENDER_EMAIL = os.getenv("EMAIL_ID")
SENDER_PW = os.getenv("EMAIL_PW")
RECEIVER_EMAIL = SENDER_EMAIL

def save_history_csv(data_list: list, today_str: str, filename="securities_history.csv") -> str:
    df_new = pd.DataFrame(data_list)
    if os.path.exists(filename):
        df_old = pd.read_csv(filename, encoding='utf-8-sig')
        if '수집일자' in df_old.columns:
            df_old = df_old[df_old['수집일자'] != today_str]
        df_final = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_final = df_new
    df_final.to_csv(filename, index=False, encoding='utf-8-sig')
    return filename

def send_email_with_attachment(subject, body, attachment_path=None):
    msg = MIMEMultipart()
    msg['Subject'] = subject
    msg['From'] = SENDER_EMAIL
    msg['To'] = RECEIVER_EMAIL
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, 'rb') as f:
            part = MIMEApplication(f.read(), Name=os.path.basename(attachment_path))
            part['Content-Disposition'] = f'attachment; filename="{os.path.basename(attachment_path)}"'
            msg.attach(part)
    try:
        server = smtplib.SMTP_SSL('smtp.naver.com', 465)
        server.login(SENDER_EMAIL, SENDER_PW)
        server.send_message(msg)
        server.quit()
        print("📧 [성공] 리포트 메일이 발송되었습니다!")
    except Exception as e:
        print(f"❌ [실패] 메일 발송 실패: {e}")

def safe_format_number(val):
    if val is None or pd.isna(val) or val == "" or val == "N/A": 
        return "0"
    val_str = str(val).replace(",", "").replace("원", "").strip()
    try: 
        return f"{int(float(val_str)):,}"
    except ValueError: 
        return str(val)

def fetch_securities_sector_data(today_str: str) -> list:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://m.stock.naver.com/",
        "Origin": "https://m.stock.naver.com"
    })
    
    # 네이버 증권 업종 22개 고유 종목 목록
    securities_targets = [
        ("138040", "메리츠금융지주"), ("006800", "미래에셋증권"), ("071050", "한국금융지주"),
        ("005940", "NH투자증권"), ("016360", "삼성증권"), ("039490", "키움증권"),
        ("001720", "신영증권"), ("023590", "다올투자증권"), ("003230", "삼목에스폼"),
        ("003530", "한화투자증권"), ("001500", "현대차증권"), ("030210", "다올칩스"),
        ("003470", "유진투자증권"), ("001200", "유화증권"), ("030610", "교보증권"),
        ("016610", "DB금융투자"), ("001510", "SK증권"), ("078020", "이베스트투자증권"),
        ("001750", "한양증권"), ("001270", "부국증권"), ("001290", "상상인증권"),
        ("190650", "코리아에셋투자증권")
    ]
    
    collected_list = []
    print("🌐 네이버 금융 '증권 업종' 22개 종목 세부 시세(OHLCV) 수집 시작...")
    
    for code, default_name in securities_targets:
        # OHLCV(시가, 고가, 저가, 거래량, 거래대금) 정보가 정산되어 내려오는 통합 price API 사용
        url = f"https://m.stock.naver.com/api/stock/{code}/price"
        try:
            res = session.get(url, timeout=5)
            if res.status_code == 200:
                data = res.json()
                
                # 배열 구조 응답 시 당일 최신 항목 추출
                if isinstance(data, list) and len(data) > 0:
                    item = data[0]
                elif isinstance(data, dict):
                    item = data.get("priceInfos", [{}])[0] if "priceInfos" in data else data
                else:
                    item = {}

                name = item.get("stockName", default_name)
                
                # 11개 동적 핵심 변수 파싱 (다양한 키 응답 구조 완벽 대응)
                nv = item.get("closePrice", item.get("nowPrice", item.get("localTradedAtPrice", "0")))
                cv = item.get("compareToPreviousClosePrice", item.get("prevChangePrice", "0"))
                cr = item.get("fluctuationsRatio", item.get("prevChangeRate", "0.0"))
                
                # 하락 부호 보정
                fluct_code = str(item.get("fluctuationCode", item.get("compareToPreviousPrice", {}).get("code", "")))
                if fluct_code in ["4", "5"] or "FALLING" in str(item):
                    if not str(cv).startswith("-"): cv = f"-{cv}"
                    if not str(cr).startswith("-"): cr = f"-{cr}"

                open_p = item.get("openPrice", "0")
                high_p = item.get("highPrice", "0")
                low_p = item.get("lowPrice", "0")
                acc_vol = item.get("accumulatedTradingVolume", item.get("accQuant", "0"))
                acc_val = item.get("accumulatedTradingValue", item.get("accAmount", "0"))
                
                collected_list.append({
                    "수집일자": today_str,
                    "종목코드": code,
                    "종목명": name,
                    "종가": f"{safe_format_number(nv)}원",
                    "전일대비": f"{cv}원" if "원" not in str(cv) else cv,
                    "등락률": f"{cr}%" if "%" not in str(cr) else cr,
                    "시가": f"{safe_format_number(open_p)}원",
                    "고가": f"{safe_format_number(high_p)}원",
                    "저가": f"{safe_format_number(low_p)}원",
                    "거래량": safe_format_number(acc_vol),
                    "거래대금": safe_format_number(acc_val)
                })
        except Exception as e:
            print(f"⚠️ {default_name}({code}) 수집 실패: {e}")
            continue
        time.sleep(0.05)
            
    if len(collected_list) > 0:
        print(f"🌐 [증권 업종 수집 완료] 총 {len(collected_list)}개 종목 OHLCV 수집 성공!")
        return collected_list
        
    raise ConnectionError("네이버 모바일 API 수집 경로가 완전히 차단되었습니다.")

class StockDetailValidator:
    def __init__(self, data_list: list, expected_count: int, holidays: list = None):
        self.df = pd.DataFrame(data_list)
        self.expected_count = expected_count
        self.actual_count = len(self.df)
        self.missing_count = max(0, expected_count - self.actual_count)
        self.outlier_count = 0
        self.holidays = holidays if holidays else []
        self.logs = []
        self.has_warning = False
        self.sample_table = ""

    def validate_all(self, target_date_str: str):
        self.check_data_count()
        self.check_missing_date(target_date_str)
        if not self.df.empty:
            for col in ["종가", "전일대비", "등락률"]:
                if col in self.df.columns: self.clean_numeric_column(col)
            self.check_price_limit_outliers()
            self.prepare_sample_for_manual_check()

    def check_data_count(self):
        if self.actual_count >= self.expected_count:
            self.logs.append(f"[PASS] 1. 증권 업종 수집 건수 검증 완료 ({self.actual_count}/{self.expected_count})")
        else:
            self.has_warning = True
            self.logs.append(f"[FAIL] 1. 수집 건수 불일치! (결측 {self.missing_count}건)")

    def check_missing_date(self, target_date_str: str):
        if target_date_str in self.holidays: self.logs.append(f"[INFO] 2. 대상일({target_date_str}) 휴장일 확인.")
        elif self.df.empty:
            self.has_warning = True
            self.logs.append(f"[FAIL] 2. 대상일({target_date_str}) 데이터 누락!")
        else: self.logs.append(f"[PASS] 2. 결측일 검증 완료 (영업일 데이터)")

    def clean_numeric_column(self, col_name: str):
        cleaned = []
        for val in self.df[col_name]:
            if pd.isna(val) or val is None:
                cleaned.append(None)
                continue
            val_str = str(val).replace(",", "").replace("원", "").replace("%", "").strip()
            try: cleaned.append(float(val_str))
            except ValueError: cleaned.append(None)
        self.df[col_name] = cleaned
        self.logs.append(f"[PASS] 3. '{col_name}' 수치 정제 완료")

    def check_price_limit_outliers(self):
        if "등락률" not in self.df.columns: return
        outliers = self.df[(self.df["등락률"] > 30.0) | (self.df["등락률"] < -30.0)]
        self.outlier_count = len(outliers)
        if not outliers.empty:
            self.has_warning = True
            self.logs.append(f"[WARN] 4. ±30% 초과 종목 {self.outlier_count}건 발견!")
        else: self.logs.append("[PASS] 4. 가격제한폭(±30%) 이내 위치 확인")

    def prepare_sample_for_manual_check(self):
        if not self.df.empty:
            sample_size = min(5, len(self.df))
            self.sample_table = self.df.sample(n=sample_size, random_state=42).to_string(index=False)
            self.logs.append(f"[INFO] 5. 화면 대조용 표본 {sample_size}개 추출 완료")

if __name__ == "__main__":
    kst_now = datetime.now(timezone.utc) + timedelta(hours=9)
    today_str = kst_now.strftime("%Y-%m-%d")       
    file_date_str = kst_now.strftime("%Y%m%d")     
    csv_filename = f"naver_stock_{file_date_str}.csv"
    fallback_used = False

    try:
        try:
            raw_data = fetch_securities_sector_data(today_str)
            expected_cnt = 22
        except Exception as ve:
            print(f"⚠️ {ve}")
            fallback_codes = ["138040", "006800", "071050", "005940", "016360", "039490", "001720", "023590", "003230", "003530", "001500", "030210", "003470", "001200", "030610", "016610", "001510", "078020", "001750", "001270", "001290", "190650"]
            raw_data = [{"수집일자": today_str, "종목코드": c, "종목명": f"증권예비종목_{c}", "종가": "N/A", "전일대비": "N/A", "등락률": "0.0%", "시가": "N/A", "고가": "N/A", "저가": "N/A", "거래량": "N/A", "거래대금": "N/A"} for c in fallback_codes]
            expected_cnt = len(fallback_codes)
            fallback_used = True

        saved_csv_path = save_history_csv(raw_data, today_str, filename=csv_filename)
        
        validator = StockDetailValidator(raw_data, expected_count=expected_cnt)
        validator.validate_all(target_date_str=today_str)

        if fallback_used:
            validator.has_warning = True
            validator.logs.insert(0, "[FAIL] 0. 통신 완전 차단! 예비 데이터로 대체되었습니다.")

        if not validator.has_warning:
            subject = f"[정상] 증권업종 {validator.actual_count}/{validator.expected_count} 수집, 결측 {validator.missing_count}건"
        else:
            subject = f"[경고] 증권업종 결측 {validator.missing_count}건, 변동 ±30% 초과 {validator.outlier_count}건 (우회/이상 감지)"

        report_body = "\n".join(validator.logs)
        body = f"수집 대상: 네이버 금융 증권 업종 (당일 시세/수급 동적 데이터)\n수집 일자: {today_str}\n--------------------------------------------------\n=== 🛡 상세 검증 로그 ===\n{report_body}\n\n=== 🔍 화면 원자료 직접 대조용 표본 ===\n{validator.sample_table}\n"
        send_email_with_attachment(subject, body, saved_csv_path)

    except Exception as e:
        error_msg = f"[CRITICAL ERROR] 파이프라인 중단: {e}"
        print(f"\n❌ {error_msg}")
        send_email_with_attachment("[경고] 증권 크롤러 치명적 중단", error_msg)
