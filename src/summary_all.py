"""
4개 연도 Monthly Summary를 하나의 엑셀로 통합
Sheet1~4: 각 연도별 Monthly Summary
Sheet5: 4개년 월별 평균 (2022~2025)
→ data/processed/leadtime_summary_all.xlsx
"""
import pandas as pd
import os

PROCESSED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
YEARS = [2022, 2023, 2024, 2025]
OUT   = os.path.join(PROCESSED_DIR, "leadtime_summary_all.xlsx")


def load_summary(year: int) -> pd.DataFrame:
    path = os.path.join(PROCESSED_DIR, f"leadtime_{year}_slim.xlsx")
    return pd.read_excel(path, sheet_name="Monthly Summary", engine="openpyxl")


def main():
    frames = []
    with pd.ExcelWriter(OUT, engine="openpyxl") as writer:

        # Sheet 1~4: 연도별 Monthly Summary
        for i, year in enumerate(YEARS, start=1):
            df = load_summary(year)
            df.to_excel(writer, sheet_name=f"{year}년", index=False)
            frames.append(df)
            print(f"Sheet{i} ({year}년) 추가 완료")

        # Sheet 5: 4개년 월별 평균
        all_df = pd.concat(frames, ignore_index=True)
        avg = (
            all_df.groupby("Month")[["Avg Lead Time(Day)", "Total Rms", "Total Revenue", "Avg ADR"]]
            .mean()
            .round(1)
            .reset_index()
        )
        avg.insert(0, "구분", "4개년 평균 (2022~2025)")
        avg.to_excel(writer, sheet_name="4개년 월평균", index=False)
        print("Sheet5 (4개년 월평균) 추가 완료")
        print()
        print(avg.to_string(index=False))

    print(f"\n저장 완료 → {OUT}")


if __name__ == "__main__":
    main()
