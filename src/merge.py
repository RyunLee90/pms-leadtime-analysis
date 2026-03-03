"""
연도별 leadtime 월별 파일 병합
data/raw/leadtime_YYYYMM.xlsx → data/processed/leadtime_YYYY.xlsx (4개)
원본 파일은 그대로 유지
"""
import pandas as pd
import os
import glob

RAW_DIR       = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
PROCESSED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
os.makedirs(PROCESSED_DIR, exist_ok=True)

YEARS = [2022, 2023, 2024, 2025]


def _read_one(path: str, ym: str) -> pd.DataFrame:
    """엑셀 1개 읽기: 헤더 4행 스킵, 데이터만 추출 후 연월 컬럼 추가."""
    df = pd.read_excel(path, engine="openpyxl", header=None, skiprows=4)
    df.columns = [
        "Lead Time(Day)",
        "1N_Rms","1N_Revenue","1N_ADR","1N_%",
        "2N_Rms","2N_Revenue","2N_ADR","2N_%",
        "3N_Rms","3N_Revenue","3N_ADR","3N_%",
        "4N_Rms","4N_Revenue","4N_ADR","4N_%",
        "5N_Rms","5N_Revenue","5N_ADR","5N_%",
        "6N_Rms","6N_Revenue","6N_ADR","6N_%",
        "7N+_Rms","7N+_Revenue","7N+_ADR","7N+_%",
    ]
    # Grand Total 행 제거
    df = df[~df["Lead Time(Day)"].astype(str).str.lower().str.contains("grand|total|nan", na=True)]
    df.insert(0, "YearMonth", ym)
    df.insert(1, "Year",      int(ym[:4]))
    df.insert(2, "Month",     int(ym[4:]))
    return df.reset_index(drop=True)


def merge_by_year():
    for year in YEARS:
        frames = []
        months_found = []

        for month in range(1, 13):
            ym   = f"{year}{month:02d}"
            path = os.path.join(RAW_DIR, f"leadtime_{ym}.xlsx")
            if not os.path.exists(path):
                print(f"  [{ym}] 파일 없음 - 스킵")
                continue
            try:
                df = _read_one(path, ym)
                frames.append(df)
                months_found.append(ym)
            except Exception as e:
                print(f"  [{ym}] 읽기 오류: {e}")

        if not frames:
            print(f"[{year}] 데이터 없음")
            continue

        merged = pd.concat(frames, ignore_index=True)
        out_path = os.path.join(PROCESSED_DIR, f"leadtime_{year}.xlsx")
        merged.to_excel(out_path, index=False, engine="openpyxl")
        print(f"[{year}] {len(months_found)}개월 병합 → {out_path}  ({len(merged)}행)")


if __name__ == "__main__":
    merge_by_year()
    print("\n완료!")
