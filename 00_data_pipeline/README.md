# 00. 데이터 수집·병합·정제 파이프라인

## 파이썬 스크립트 구성
- `naver_stock_crawling.py`: 네이버 금융 모바일 API 기반 증권업종 일별 OHLCV 자동 수집·검증 크롤러 (`raw_github_daily/` 생성 원본, `.env` 환경변수로 메일 리포트 발송)
- `extract_all_v2.py`: 1차 발표용 교수님 아카이브(`/mnt/data/stock`) 전체 시장 추출
- `extract_my_stocks.py`: 2차 핵심 비교 종목(한국금융지주·키움증권) 시세·재무 추출
- `copy_securities.py` / `find_defects.py` / `sector_landscape.py`: 증권주 아카이브 점검 및 결함 확인
- `merge_and_clean_sec20.py`: 아카이브(583일) + 개인 GitHub 일별 CSV(38일) 수직 병합, 우선주 12개·비증권 2개 제외, 순수 증권 보통주 20종목 확정
- `analyze_q1_to_q5.py`: 순수 증권 20종목 대상 재무 질문 1~5 통합 계산 및 `sec20_presentation_data.json` 생성

## 정제 데이터 (`data/`)
- `sec20_clean_daily.csv`: 순수 증권 보통주 20종목 통합 일별 시세 (`2024-04-15 ~ 2026-12-02`, 621거래일, 12,407행)
- `recent_securities_clean.csv`: 개인 GitHub Actions 수집분 정제 CSV (`2026-10-07 ~ 2026-12-02`, 38거래일)
- `sec20_summary_q145.csv`: 재무 질문 1·4·5 종목별 요약 통계표
- `sec20_presentation_data.json`: 2차 인터랙티브 발표자료 통합 JSON (KRX 118건 검증 결과 포함)

## 원본 일별 수집 CSV (`raw_github_daily/`)
- 중복 파일을 정리한 개인 GitHub Actions 일별 수집 CSV 38개 (`naver_stock_YYYYMMDD.csv`)

---
- [프로젝트 대문(README)으로 돌아가기](../README.md)
