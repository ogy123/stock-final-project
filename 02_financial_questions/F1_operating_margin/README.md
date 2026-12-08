# F1. 증권 업종 안에서 영업이익률이 높은 종목이 주가 수익률도 높았는가

![F1 영업이익률 vs 누적수익률](f1_operating_margin_chart.png)

## 분석 조건
- **대상:** 순수 증권업종 보통주 20종목 (2024.04.15 ~ 2026.12.02, 621거래일)
- **민감도 검증:** 전체 20종목 vs 저이익률 동전주 특이종목 2개(상상인증권 +468.6%, SK증권 +207.0%) 제외 18종목

## 핵심 결과
- **전체 20개:** Pearson `-0.299`, Spearman `+0.102` (동전주 2개 급등으로 선형 상관 왜곡)
- **일반 증권사 18개:** **Pearson `+0.391`, Spearman `+0.490`** (영업이익률이 높을수록 수익률도 뚜렷하게 높음)
- **4그룹 비교:** 기간 중 이익률이 개선된 `'원래 낮음 + 이익률 상승'` 그룹(한국금융지주·메리츠금융지주)이 **평균 `+112.19%`**로 가장 높았음

## 포함 및 관련 파일
- [`f1_operating_margin_chart.png`](f1_operating_margin_chart.png): 영업이익률 산점도 및 4그룹 수익률 그래프
- [`sec20_summary_q145.csv`](sec20_summary_q145.csv): 20개 종목 요약 통계 CSV
- 분석 코드: [`../../00_data_pipeline/analyze_q1_to_q5.py`](../../00_data_pipeline/analyze_q1_to_q5.py)

---
- [2차 통합 보고서](../../final_report_2nd.md) · [2차 발표자료](../../03_presentation/presentation_2nd.html) · [메인 README](../../README.md)
