# PMS Lead Time Analysis

PMS(pms.sanhait.com) 리드타임·LOS 데이터를 수집·가공·분석하고 대시보드·PDF 리포트를 만드는 파이프라인입니다.

## 요구 사항

- Python 3.x
- Chrome (Selenium 사용)

## 설치

```bash
cd pms_leadtime_analysis
pip install -r requirements.txt
```

## 설정

프로젝트 루트에 `.env` 파일을 만들고 PMS 로그인 정보를 넣습니다.

```env
PMS_COMPANY=회사코드
PMS_ID=아이디
PMS_PW=비밀번호
```

**주의:** `.env`는 Git에 올리지 마세요. (이미 .gitignore에 포함됨)

## 실행 순서

자세한 단계는 [PMS_LEADTIME_분석_단계별_가이드.md](PMS_LEADTIME_분석_단계별_가이드.md)를 참고하세요.

| 순서 | 스크립트 | 설명 |
|------|----------|------|
| 1 | `python src/scraper.py` | PMS에서 월별 엑셀 다운로드 |
| 2 | `python src/merge.py` | 연도별 병합 |
| 3 | `python src/slim.py` | 데이터 축소 (Rms, Revenue, ADR) |
| 4 | `python src/add_summary_sheet.py` | 월별 요약 시트 추가 |
| 5 | `python src/summary_all.py` | 4개년 요약 통합 |
| 6 | `python src/analysis.py` | 전체/연도/분기/YoY/계절 시트 추가 |
| 7 | `python src/earlybird_analysis.py` | 얼리버드 분석 |
| 8 | `python src/extra_analysis.py` | LOS 분포·LT-ADR 상관 |
| 9 | `python src/visualize.py` | HTML 대시보드 생성 |
| 10 | `python src/export_pdf.py` | PDF 리포트 생성 |

## 출력

- `data/raw/` — 월별 원본 엑셀 (수집 결과)
- `data/processed/` — 병합·요약 엑셀, `leadtime_summary_all.xlsx`, `leadtime_dashboard.html`, PDF

## 라이선스

Private / 내부 사용 목적입니다.
