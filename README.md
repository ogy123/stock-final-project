# 국내 주식시장 구조와 증권 업종 재무·주가 심층 분석

전북대학교 금융통계 · 기말 프로젝트 (오가영 · 202320876)

- **1차 분석 기간 (전체 71개 업종 시계열):** 2024.03.27 ~ 2026.09.02 (591거래일)
- **2차 분석 기간 (순수 증권 보통주 20종목):** 2024.04.15 ~ 2026.12.02 (621거래일) + KRX KIND 분기보고서 최초 공시일(118건)

## 최종 결과물

- [GitHub Pages 프로젝트 대문 (웹에서 바로 보기)](https://ogy123.github.io/stock-final-project/)
- [1차 인터랙티브 발표자료 (웹 보기)](https://ogy123.github.io/stock-final-project/03_presentation/presentation_1st.html) · [1차 통합 보고서 (.md)](final_report_1st.md) · [PDF 인쇄용](https://ogy123.github.io/stock-final-project/03_presentation/report_1st.html)
- [2차 인터랙티브 발표자료 (웹 보기)](https://ogy123.github.io/stock-final-project/03_presentation/presentation_2nd.html) · [2차 통합 보고서 (.md)](final_report_2nd.md) · [PDF 인쇄용](https://ogy123.github.io/stock-final-project/03_presentation/report_2nd.html)
- [중간시험 보고서 (증권 업종 · 2차 대조 기준)](midterm.md)
- [데이터 수집·병합·정제 파이프라인](00_data_pipeline/README.md)

## 질문별 상세 보고서 및 분석 자료

### 1차 발표 · 전체 시장 시계열 분석 (Q1 ~ Q4)

| 질문 | 상세 보고서 | 코드·그래프·자료 |
|---|---|---|
| Q1. 시가총액 순위 변화 | [보고서](01_common_questions/Q1_market_cap/README.md) | [자료 폴더](01_common_questions/Q1_market_cap/) |
| Q2. 업종 간 수익률 격차 | [보고서](01_common_questions/Q2_sector_returns/README.md) | [자료 폴더](01_common_questions/Q2_sector_returns/) |
| Q3. 업종 간 동행성 | [보고서](01_common_questions/Q3_sector_correlation/README.md) | [자료 폴더](01_common_questions/Q3_sector_correlation/) |
| Q4. 거래량과 가격의 관계 | [보고서](01_common_questions/Q4_volume_price/README.md) | [자료 폴더](01_common_questions/Q4_volume_price/) |

### 2차 발표 · 증권 업종(20종목) 재무 심층 분석 (F1 ~ F5)

| 질문 | 상세 보고서 | 코드·그래프·자료 |
|---|---|---|
| F1. 영업이익률과 주가 수익률 | [보고서](02_financial_questions/F1_operating_margin/README.md) | [자료 폴더](02_financial_questions/F1_operating_margin/) |
| F2. 실적 발표 전후 주가 반응 (KRX 실제 공시일 118건) | [보고서](02_financial_questions/F2_earnings_announcement/README.md) | [자료 폴더](02_financial_questions/F2_earnings_announcement/) |
| F3. 종목별 추정치 오차와 수정 경로 | [보고서](02_financial_questions/F3_forecast_error/README.md) | [자료 폴더](02_financial_questions/F3_forecast_error/) |
| F4. 부채비율과 주가 변동성 | [보고서](02_financial_questions/F4_debt_ratio/README.md) | [자료 폴더](02_financial_questions/F4_debt_ratio/) |
| F5. 저 PBR 종목의 2년 반 뒤 변화 | [보고서](02_financial_questions/F5_low_pbr/README.md) | [자료 폴더](02_financial_questions/F5_low_pbr/) |

## 재현 실행 방법

```bash
pip install -r requirements.txt

# 1) 아카이브 + GitHub 수집분 병합 및 순수 증권 20종목 정제
cd 00_data_pipeline
python merge_and_clean_sec20.py
python analyze_q1_to_q5.py

# 2) KRX KIND 실제 분기보고서 공시일(118건 · 장후 15:30 보정) 재무질문 2 재검증
cd ../02_financial_questions/F2_earnings_announcement
python fix_and_solve_q2.py
```
