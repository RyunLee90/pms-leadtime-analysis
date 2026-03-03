"""
연도별 병합 파일 → 월별 Lead Time 평균값 파일 생성
data/processed/leadtime_YYYY.xlsx → data/processed/leadtime_YYYY_monthly_avg.xlsx
"""
import pandas as pd
import os

PROCESSED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
YEARS = [2022, 2023, 2024, 2025]

NUM_COLS = [
    "1N_Rms","1N_Revenue","1N_ADR","1N_%",
    "2N_Rms","2N_Revenue","2N_ADR","2N_%",
    "3N_Rms","3N_Revenue","3N_ADR","3N_%",
    "4N_Rms","4N_Revenue","4N_ADR","4N_%",
    "5N_Rms","5N_Revenue","5N_ADR","5N_%",
    "6N_Rms","6N_Revenue","6N_ADR","6N_%",
    "7N+_Rms","7N+_Revenue","7N+_ADR","7N+_%",
]


def _to_numeric(df: pd.DataFrame) -> pd.DataFrame:
    for c in NUM_COLS:
        if c in df.columns:
            df[c] = df[c].astype(str).str.replace(",", "").str.strip()
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def make_monthly_avg():
    for year in YEARS:
        src = os.path.join(PROCESSED_DIR, f"leadtime_{year}.xlsx")
        if not os.path.exists(src):
            print(f"[{year}] 파일 없음 - 스킵")
            continue

        df = pd.read_excel(src, engine="openpyxl")
        df = _to_numeric(df)

        # Lead Time(Day) 기준으로 12개월 평균
        avg = (
            df.groupby("Lead Time(Day)", sort=False)[NUM_COLS]
            .mean()
            .round(1)
            .reset_index()
        )
        avg.insert(0, "Year", year)

        out = os.path.join(PROCESSED_DIR, f"leadtime_{year}_annual_avg.xlsx")
        avg.to_excel(out, index=False, engine="openpyxl")
        print(f"[{year}] 연평균(12개월) 저장 → {out}  ({len(avg)}행)")


if __name__ == "__main__":
    make_monthly_avg()
    print("\n완료!")
