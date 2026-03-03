"""
leadtime_YYYY_slim.xlsx 에 월별 요약 시트 추가
Sheet1: 원본 데이터
Sheet2: 월별 평균 (가중평균 Lead Time, Revenue 합계, ADR 가중평균)
"""
import pandas as pd
import os
import re
from openpyxl import load_workbook

PROCESSED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
YEARS = [2022, 2023, 2024, 2025]


def _parse_lead_time(val: str) -> float:
    """'3 day' → 3.0 / '61 Over Days' → 61.0"""
    s = str(val).strip()
    nums = re.findall(r"[\d]+", s)
    return float(nums[0]) if nums else 0.0


def add_summary_sheet(year: int):
    path = os.path.join(PROCESSED_DIR, f"leadtime_{year}_slim.xlsx")
    if not os.path.exists(path):
        print(f"[{year}] 파일 없음 - 스킵")
        return

    df = pd.read_excel(path, engine="openpyxl")
    df["LeadTime_num"] = df["Lead Time(Day)"].apply(_parse_lead_time)
    df["Rms"]     = pd.to_numeric(df["Rms"],     errors="coerce").fillna(0)
    df["Revenue"] = pd.to_numeric(df["Revenue"], errors="coerce").fillna(0)
    df["ADR"]     = pd.to_numeric(df["ADR"],     errors="coerce").fillna(0)

    rows = []
    for month in range(1, 13):
        sub = df[df["Month"] == month]
        total_rms = sub["Rms"].sum()
        total_rev = sub["Revenue"].sum()

        # 가중평균 Lead Time (Rms 기준)
        if total_rms > 0:
            avg_lt  = (sub["LeadTime_num"] * sub["Rms"]).sum() / total_rms
            avg_adr = total_rev / total_rms
        else:
            avg_lt  = 0.0
            avg_adr = 0.0

        rows.append({
            "Year":              year,
            "Month":             month,
            "Avg Lead Time(Day)": round(avg_lt, 1),
            "Total Rms":         int(total_rms),
            "Total Revenue":     int(total_rev),
            "Avg ADR":           round(avg_adr, 0),
        })

    summary_df = pd.DataFrame(rows)

    # 기존 파일에 시트 추가 (Sheet1 원본 유지)
    with pd.ExcelWriter(path, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
        summary_df.to_excel(writer, sheet_name="Monthly Summary", index=False)

    print(f"[{year}] 'Monthly Summary' 시트 추가 완료 → {path}")
    print(summary_df.to_string(index=False))
    print()


if __name__ == "__main__":
    for y in YEARS:
        add_summary_sheet(y)
    print("완료!")
