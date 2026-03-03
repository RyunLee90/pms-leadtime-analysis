# PMS_LEADTIME_analysis 단계별 가이드

PMS 리드타임 분석 프로젝트의 전체 파이프라인을 단계별로 정리한 문서입니다.

---

## 1단계: 데이터 수집 (Scraping)

**파일:** `src/scraper.py`

- **pms.sanhait.com**에 `.env`의 `PMS_COMPANY`, `PMS_ID`, `PMS_PW`로 로그인
- "sales products by lead time & LOS" 검색으로 Lead Time 페이지 이동
- **2022년 1월 ~ 2025년 12월**(48개월) 구간을 월별로 조회 후 엑셀 다운로드
- **결과:** `data/raw/leadtime_YYYYMM.xlsx` (예: `leadtime_202201.xlsx` … `leadtime_202512.xlsx`)

---

## 2단계: 연도별 병합

**파일:** `src/merge.py`

- `data/raw/`의 월별 파일을 **연도별**로 합침
- Lead Time(Day), 1N~7N+ Rms/Revenue/ADR 등 컬럼 정리 후 Grand Total 행 제거
- **결과:** `data/processed/leadtime_2022.xlsx` ~ `leadtime_2025.xlsx` (4개 파일)

---

## 3단계: 데이터 축소 (Slim)

**파일:** `src/slim.py`

- 연도별 병합본에서 **LOS(1박~7박+) 구간을 하나로 묶어** Rms 합, Revenue 합, ADR(Revenue/Rms)만 계산
- 컬럼: Year, Month, Lead Time(Day), Rms, Revenue, ADR
- **결과:** `data/processed/leadtime_YYYY_slim.xlsx` (4개)

---

## 4단계: 월별 요약 시트 추가

**파일:** `src/add_summary_sheet.py`

- 각 `leadtime_YYYY_slim.xlsx`에 **"Monthly Summary"** 시트 추가
- 월별로 **가중평균 Lead Time**, **총 Rms**, **총 Revenue**, **평균 ADR** 계산
- **결과:** 같은 slim 파일에 Sheet2로 "Monthly Summary"가 들어감

---

## 5단계: 전체 요약 통합

**파일:** `src/summary_all.py`

- 4개 연도의 "Monthly Summary"를 **한 엑셀**로 모음
- Sheet1~4: 2022년~2025년 연도별 Monthly Summary
- Sheet5: 4개년 월평균 (2022~2025)
- **결과:** `data/processed/leadtime_summary_all.xlsx`

---

## 6단계: 종합 분석 시트 추가

**파일:** `src/analysis.py`

- `leadtime_summary_all.xlsx`에 **추가 시트** 작성:
  - **Sheet6** 전체평균: 4개년 전체 평균 Lead Time, Rms, Revenue, ADR
  - **Sheet7** 연도별평균
  - **Sheet8** 분기별평균 (Q1~Q4)
  - **Sheet9** YoY 변화율 (Lead Time, ADR, Revenue 등)
  - **Sheet10** 계절별 평균 (봄/여름/가을/겨울)

---

## 7단계: 얼리버드 분석

**파일:** `src/earlybird_analysis.py`

- **예약 Lead Time 구간**(당일, 1일, 2일, … 91일+)별로 **ADR**, **Rms 비중** 계산
- "얼리버드(먼저 예약)일수록 ADR이 높은지" 확인
- **결과:** `leadtime_summary_all.xlsx`에 **얼리버드_ADR**, **얼리버드_Rms비중** 등 시트 추가

---

## 8단계: 추가 분석 (LOS·상관관계)

**파일:** `src/extra_analysis.py`

- **① LOS 분포:** 1박~7박+ 구간별 Rms 비율 (연도별·월별)
- **② Lead Time vs ADR 상관관계:** 월별 Lead Time과 ADR의 상관계수
- **결과:** `leadtime_summary_all.xlsx`에 **LOS연도별분포**, **LT_ADR상관**, **LT_ADR연도별r** 등 시트 추가

---

## 9단계 (선택): 연평균 파일

**파일:** `src/monthly_avg.py`

- 연도별 병합본(`leadtime_YYYY.xlsx`)에서 **Lead Time(Day)별 12개월 평균** 계산
- **결과:** `data/processed/leadtime_YYYY_annual_avg.xlsx` (연도별 1개씩)

---

## 10단계: 대시보드 시각화

**파일:** `src/visualize.py`

- `leadtime_summary_all.xlsx`의 여러 시트를 읽어 **Plotly**로 차트 생성
- KPI 카드, 연도별 Lead Time, 월평균, YoY, Revenue/ADR, LOS 분포, 얼리버드, 상관관계 등
- **결과:** `data/processed/leadtime_dashboard.html` (인터랙티브 대시보드)

---

## 11단계: PDF 리포트

**파일:** `src/export_pdf.py`

- 대시보드용 차트를 재구성해 **FPDF**로 PDF 생성
- 표지(KPI) + Lead Time 차트 + Revenue & ADR 차트
- **결과:** `leadtime_dashboard.pdf` 형태의 리포팅 파일

---

## 전체 파이프라인 요약

```
.env (계정정보)
    ↓
[1] scraper.py           → data/raw/leadtime_YYYYMM.xlsx (48개)
[2] merge.py             → data/processed/leadtime_YYYY.xlsx (4개)
[3] slim.py              → leadtime_YYYY_slim.xlsx
[4] add_summary_sheet.py → slim에 "Monthly Summary" 시트 추가
[5] summary_all.py       → leadtime_summary_all.xlsx (Sheet1~5)
[6] analysis.py          → 같은 파일에 Sheet6~10 (전체/연도/분기/YoY/계절)
[7] earlybird_analysis.py → 얼리버드 시트 추가
[8] extra_analysis.py    → LOS 분포, LT-ADR 상관 시트 추가
[9] monthly_avg.py (선택) → leadtime_YYYY_annual_avg.xlsx
[10] visualize.py        → leadtime_dashboard.html
[11] export_pdf.py       → leadtime_dashboard.pdf
```

**요약:** PMS 로그인 → 월별 Raw 수집 → 연도별 병합·정제 → 요약·분석 시트 작성 → 대시보드(HTML) 및 PDF 리포팅까지 한 흐름으로 구성되어 있습니다.
