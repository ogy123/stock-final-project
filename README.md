# 국내 주식시장 구조(71개 업종)와 증권 업종(20종목) 재무·주가 심층 분석

전북대학교 금융통계 기말 프로젝트 최종 제출 저장소 (오가영 · 202320876)

- **GitHub 저장소:** [https://github.com/ogy123/stock-final-project](https://github.com/ogy123/stock-final-project)
- **웹 대문 (GitHub Pages):** [https://ogy123.github.io/stock-final-project/](https://ogy123.github.io/stock-final-project/)
- **최종 통합 보고서:** [`report/report.md`](report/report.md)
- **1차 발표자료 (공통 1–4, 인터랙티브 HTML):** [웹에서 바로 보기](https://ogy123.github.io/stock-final-project/docs/presentation_1st.html) · [`docs/presentation_1st.html`](docs/presentation_1st.html)
- **2차 발표자료 (증권 20종목 F1–F5, 인터랙티브 HTML):** [웹에서 바로 보기](https://ogy123.github.io/stock-final-project/docs/presentation_2nd.html) · [`docs/presentation_2nd.html`](docs/presentation_2nd.html)
- **중간시험 보고서 (5절 대조 근거):** [`docs/midterm.md`](docs/midterm.md)
- **AI 사용 기록:** [`docs/ai_log.md`](docs/ai_log.md)

---

## 아홉 질문 한 문장 결론

1. **공통 1 (시가총액 순위):** 초기 상위 30위 중 19개(63.3%)가 유지되고 11개(36.7%)가 이탈해 독립 GBM 무작위 기준선(18.83개)과 교체율은 비슷했으나, 2차전지·플랫폼 이탈과 전력기기(3)·조선(3)·반도체·방산 진입의 구조적 세대교체가 일어났다.
2. **공통 2 (업종 수익률 격차):** 71개 업종의 시가총액 가중 반기 수익률 표준편차는 2024-H1 `16.56%p`에서 2026-H1 `51.57%p`(월별 최고 2026-05 `20.75%p`)까지 벌어졌다가 2026-H2 `16.25%p`로 축소되었으며, 매 반기 상위 2~5개 업종이 분산의 절반 이상을 만들었다.
3. **공통 3 (업종 동조화):** 60일 이동창 평균 상관은 `0.220`~`0.725` 사이를 오갔고, Forbes·Rigobon(2002) 보정 후 10% 하락일($`\rho^{\ast}=0.335`$)은 보통 날(`0.385`)보다 낮아졌으나 **하위 5% 극단 급락일($`\le -3.88\%`$)에서는 보정 후에도 $`\rho^{\ast}=0.535`$로 보통 날(`0.448`)보다 높았다.**
4. **공통 4 (거래량과 가격):** 전체 시장 거래량 2배 급증(122,458건) 뒤 20일 단순 수익률은 `+1.46%`이나 시장 초과수익률은 `-3.61%`(5일 쿨다운 `-2.91%`)로 부진했고, 반대로 증권 업종(1,334건)은 20일 시장 초과수익률 `+2.12%`로 추세가 이어졌다.
5. **재무 1 (영업이익률):** 순수 증권 20종목 전체 상관은 동전주 2개(상상인·SK증권) 때문에 `-0.299`였으나, 이 2종목을 제외한 일반 18개사에서는 `+0.391`(스피어만 `+0.490`)로 수익성이 높거나 개선된 종목(평균 `+112.2%`)이 주가도 강했다.
6. **재무 2 (실적 발표 반응):** KRX KIND 최초 공시 118건에 15:30 장후 익일 보정을 적용하면 직후(0~+2일) `|수익률|` 중앙값이 평소의 `1.64~1.79배`로 뛰고 `t=0` CAR(`+0.354%`)이 당일에 즉각 반영된 뒤 둔화되었으나, 표 변경일 기준 컨센서스 하회(15건)는 `+10일`까지 `-3.69%` 하락 드리프트가 이어졌다.
7. **재무 3 (추정치 오차):** 분기 컨센서스 보유 대형 6사(54건)의 평균 MAPE는 `22.49%`(최대 미래에셋 `39.03%`)로 전체 시장(`34.5%`)보다 낮았고, 확정실적 상회 비율이 `74.1%`로 시장의 낙관 편향과 정반대인 보수적 편향을 보였다(중소형 14사는 추정치 미제공).
8. **재무 4 (부채비율과 변동성):** 증권 20종목의 부채비율 중앙값(`797.6%`)과 변동성의 상관은 `-0.097`(일반 18사 `+0.185`)로 약했고, 업종 급락일(62일) 변동성도 고부채(`2.66%`)가 저부채(`2.95%`)보다 낮아 고객예탁금 중심의 회계적 부채는 주가 변동성을 키우지 않았다.
9. **재무 5 (저PBR 2.5년 추적):** 시작 저PBR 19종목(95.0%)의 중앙 누적수익률은 `+85.5%`로 고PBR 메리츠(`+76.2%`)를 앞섰으나, 이익 유보로 BPS도 함께 늘어나며 2026년 말까지 PBR 1.0배를 해소한 종목은 `0개(0.0%)`(미래에셋 `0.99배` 최대)에 그쳤다.

---

## 저장소 구조

```text
├── README.md                 # 프로젝트 요약, 실행 방법, 그림·코드·CSV 대응표
├── index.html                # GitHub Pages 대문 (보고서·발표자료·저장소 연결)
├── report/
│   └── report.md             # 최종 통합 보고서 (1 요약 ~ 8 참고문헌 + 부록)
├── code/                     # 실행 순서대로 번호 부여 (개인 절대경로 없음)
│   ├── 01_extract_archive.py
│   ├── 02_crawl_recent_sec.py
│   ├── 03_merge_clean_sec20.py
│   ├── 04_analyze_common_q1_q4.py
│   ├── 05_analyze_sec20_f1_f5.py
│   ├── 06_krx_kind_f2_verify.py
│   └── 07_generate_figures.py
├── data/
│   └── processed/            # 정제 CSV·JSON (원자료 HTML·대용량 파일은 .gitignore 제외)
├── figures/                  # 보고서 그림 10장 (가로 1,600px, 200dpi, 흰 배경, 12pt+)
├── docs/
│   ├── ai_log.md             # AI 사용 기록
│   ├── midterm.md            # 중간시험 증권업종 보고서
│   ├── presentation_1st.html # 1차 발표자료 (공통 1–4 인터랙티브 슬라이드)
│   └── presentation_2nd.html # 2차 발표자료 (증권 20종목 F1–F5 인터랙티브 슬라이드)
├── requirements.txt          # 필수 파이썬 패키지
└── .gitignore                # 원자료·대용량 CSV·환경변수(.env) 제외
```

---

## 실행 방법 (재현 안내)

### 1) 보고서 그림 10장 즉시 재현 (저장소만 내려받아 바로 실행)
원자료 HTML 없이도 `data/processed/` 안의 정제 데이터만으로 보고서의 모든 그림(`figures/fig01 ~ fig10`)을 동일하게 다시 생성할 수 있습니다.

```bash
git clone https://github.com/ogy123/stock-final-project.git
cd stock-final-project
pip install -r requirements.txt
python code/07_generate_figures.py
```

### 2) 원자료 아카이브부터 전체 파이프라인 재실행 (서버 환경)
원자료 HTML 아카이브(`/mnt/data/stock`)에 접근 가능한 환경에서는 환경변수로 경로를 지정한 뒤 순서대로 실행합니다.

```bash
export STOCK_ARCHIVE_DIR=/mnt/data/stock

python code/01_extract_archive.py          # 원자료 HTML -> stock_daily.csv 생성 (비공개)
python code/03_merge_clean_sec20.py        # 증권 20종목 병합·정제 -> sec20_clean_daily.csv
python code/04_analyze_common_q1_q4.py     # 공통 1~4 보완 통계 -> data/processed/
python code/05_analyze_sec20_f1_f5.py      # 증권 20종목 F1~F5 -> sec20_presentation_data.json
python code/06_krx_kind_f2_verify.py       # KRX KIND 118건 장후 보정 검증
python code/07_generate_figures.py         # figures/fig01~fig10 PNG 생성
```

*(참고: `code/02_crawl_recent_sec.py`는 2026.10~12 일별 시세 수집에 사용한 크롤러이며 `.env`에 `EMAIL_ID`, `EMAIL_PW`를 설정해 실행합니다.)*

---

## 그림 · 코드 · CSV 대응표

| 그림 번호 | 파일명 (`figures/`) | 생성 코드 | 사용 정제 데이터 (`data/processed/`) |
|:---|:---|:---|:---|
| 그림 1 | `fig01_q1_marketcap_turnover.png` | `04_analyze_common_q1_q4.py` → `07_generate_figures.py` | `q1_top_stocks.json`, `q1_supplement.json` |
| 그림 2 | `fig02_q2_sector_dispersion.png` | `04_analyze_common_q1_q4.py` → `07_generate_figures.py` | `q2_monthly_dispersion.csv`, `q2_semiannual_spread.json` |
| 그림 3 | `fig03_q3_rolling_corr_and_fr.png` | `04_analyze_common_q1_q4.py` → `07_generate_figures.py` | `q3_rolling_corr.csv`, `q3_forbes_rigobon.json` |
| 그림 4 | `fig04_q4_volume_leadlag.png` | `04_analyze_common_q1_q4.py` → `07_generate_figures.py` | `q4_sensitivity_grid.csv` |
| 그림 5 | `fig05_sec_position_in_market.png` | `05_analyze_sec20_f1_f5.py` → `07_generate_figures.py` | `q2_semiannual_spread.json`, `sec20_presentation_data.json` |
| 그림 6 | `fig06_f1_operating_margin.png` | `05_analyze_sec20_f1_f5.py` → `07_generate_figures.py` | `sec20_presentation_data.json`, `sec20_summary_q145.csv` |
| 그림 7 | `fig07_f2_earnings_reaction.png` | `06_krx_kind_f2_verify.py` → `07_generate_figures.py` | `sec20_presentation_data.json`, `sec20_krx_earnings_dates.csv` |
| 그림 8 | `fig08_f3_forecast_error.png` | `05_analyze_sec20_f1_f5.py` → `07_generate_figures.py` | `sec20_presentation_data.json` |
| 그림 9 | `fig09_f4_debt_volatility.png` | `05_analyze_sec20_f1_f5.py` → `07_generate_figures.py` | `sec20_presentation_data.json`, `sec20_summary_q145.csv` |
| 그림 10 | `fig10_f5_low_pbr_tracking.png` | `05_analyze_sec20_f1_f5.py` → `07_generate_figures.py` | `sec20_presentation_data.json`, `sec20_summary_q145.csv` |
