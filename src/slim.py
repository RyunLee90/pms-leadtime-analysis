"""
leadtime_YYYY.xlsx (병합 원본 4개) →
LOS별 컬럼 통합: Rms(합), Revenue(합), ADR(Revenue/Rms 재계산)
→ data/processed/leadtime_YYYY_slim.xlsx
"""
import pandas as pd
import os

PROCESSED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
YEARS = [2022, 2023, 2024, 2025]

LOS_PREFIXES = ["1N", "2N", "3N", "4N", "5N", "6N", "7N+"]


def _to_num(series: pd.Series) -> pd.Series:
    return pd.to_numeric(
        series.astype(str).str.replace(",", "").str.strip(),
        errors="coerce"
    ).fillna(0)


def slim_file(year: int):
    src = os.path.join(PROCESSED_DIR, f"leadtime_{year}.xlsx")
    if not os.path.exists(src):
        print(f"[{year}] 파일 없음 - 스킵")
        return

    df = pd.read_excel(src, engine="openpyxl")

    # 숫자 변환
    for p in LOS_PREFIXES:
        df[f"{p}_Rms"]     = _to_num(df[f"{p}_Rms"])
        df[f"{p}_Revenue"] = _to_num(df[f"{p}_Revenue"])

    # Rms 합산, Revenue 합산
    df["Rms"]     = sum(df[f"{p}_Rms"]     for p in LOS_PREFIXES)
    df["Revenue"] = sum(df[f"{p}_Revenue"] for p in LOS_PREFIXES)

    # ADR = Revenue / Rms (0 나누기 방지)
    rms_f  = df["Rms"].astype(float)
    rev_f  = df["Revenue"].astype(float)
    df["ADR"] = (rev_f / rms_f.where(rms_f != 0)).round(0).fillna(0)

    # 필요 컬럼만 유지
    result = df[["Year", "Month", "Lead Time(Day)", "Rms", "Revenue", "ADR"]].copy()

    out = os.path.join(PROCESSED_DIR, f"leadtime_{year}_slim.xlsx")
    result.to_excel(out, index=False, engine="openpyxl")
    print(f"[{year}] 저장 완료 → {out}  ({len(result)}행)")


if __name__ == "__main__":
    for y in YEARS:
        slim_file(y)
    print("\n완료!")
