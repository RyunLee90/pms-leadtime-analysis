"""
leadtime_summary_all.xlsx 에 분석 시트 추가
Sheet6: 4개년 전체 평균 Lead Time (월 무관)
Sheet7: 연도별 평균 Lead Time
Sheet8: 분기별 평균 Lead Time
Sheet9: YoY 변화율 (Lead Time, ADR, Revenue)
Sheet10: 계절별 평균
"""
import pandas as pd
import os

PROCESSED_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
YEARS = [2022, 2023, 2024, 2025]
OUT   = os.path.join(PROCESSED_DIR, "leadtime_summary_all.xlsx")

QUARTER_MAP = {1:"Q1",2:"Q1",3:"Q1", 4:"Q2",5:"Q2",6:"Q2",
               7:"Q3",8:"Q3",9:"Q3", 10:"Q4",11:"Q4",12:"Q4"}
SEASON_MAP  = {12:"겨울",1:"겨울",2:"겨울",
               3:"봄",4:"봄",5:"봄",
               6:"여름",7:"여름",8:"여름",
               9:"가을",10:"가을",11:"가을"}


def load_all_summaries() -> pd.DataFrame:
    frames = []
    for year in YEARS:
        path = os.path.join(PROCESSED_DIR, f"leadtime_{year}_slim.xlsx")
        df = pd.read_excel(path, sheet_name="Monthly Summary", engine="openpyxl")
        frames.append(df)
    all_df = pd.concat(frames, ignore_index=True)
    all_df["Quarter"] = all_df["Month"].map(QUARTER_MAP)
    all_df["Season"]  = all_df["Month"].map(SEASON_MAP)
    return all_df


def main():
    all_df = load_all_summaries()

    from openpyxl import load_workbook
    # 기존 파일 시트 이름 확인
    wb = load_workbook(OUT)
    existing = wb.sheetnames
    wb.close()

    with pd.ExcelWriter(OUT, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:

        # ── Sheet6: 4개년 전체 평균 Lead Time ──────────────
        overall = pd.DataFrame([{
            "구분":                   "4개년 전체 평균 (2022~2025)",
            "분석 월 수":              len(all_df),
            "평균 Lead Time(Day)":    round(all_df["Avg Lead Time(Day)"].mean(), 1),
            "평균 Rms":               round(all_df["Total Rms"].mean(), 0),
            "평균 Revenue":           round(all_df["Total Revenue"].mean(), 0),
            "평균 ADR":               round(all_df["Avg ADR"].mean(), 1),
        }])
        overall.to_excel(writer, sheet_name="전체평균", index=False)
        print("Sheet6 (전체평균) 완료")

        # ── Sheet7: 연도별 평균 Lead Time ─────────────────
        yearly = (
            all_df.groupby("Year")[["Avg Lead Time(Day)", "Total Rms", "Total Revenue", "Avg ADR"]]
            .mean().round(1).reset_index()
        )
        yearly.columns = ["Year", "평균 Lead Time(Day)", "평균 Rms", "평균 Revenue", "평균 ADR"]
        yearly.to_excel(writer, sheet_name="연도별평균", index=False)
        print("Sheet7 (연도별평균) 완료")
        print(yearly.to_string(index=False))

        # ── Sheet8: 분기별 평균 Lead Time ─────────────────
        quarterly = (
            all_df.groupby(["Year", "Quarter"])[["Avg Lead Time(Day)", "Total Rms", "Total Revenue", "Avg ADR"]]
            .mean().round(1).reset_index()
        )
        quarterly.columns = ["Year", "분기", "평균 Lead Time(Day)", "평균 Rms", "평균 Revenue", "평균 ADR"]
        quarterly.to_excel(writer, sheet_name="분기별평균", index=False)
        print("\nSheet8 (분기별평균) 완료")
        print(quarterly.to_string(index=False))

        # ── Sheet9: YoY 변화율 ─────────────────────────────
        yoy_base = yearly.set_index("Year")
        yoy_rows = []
        for i in range(1, len(YEARS)):
            prev, curr = YEARS[i-1], YEARS[i]
            def chg(col):
                p, c = yoy_base.loc[prev, col], yoy_base.loc[curr, col]
                return round((c - p) / p * 100, 1) if p != 0 else None
            yoy_rows.append({
                "구간":                    f"{prev}→{curr}",
                "Lead Time 변화(day)":     round(yoy_base.loc[curr,"평균 Lead Time(Day)"] - yoy_base.loc[prev,"평균 Lead Time(Day)"], 1),
                "Lead Time 변화율(%)":     chg("평균 Lead Time(Day)"),
                "ADR 변화율(%)":           chg("평균 ADR"),
                "Revenue 변화율(%)":       chg("평균 Revenue"),
                "Rms 변화율(%)":           chg("평균 Rms"),
            })
        yoy_df = pd.DataFrame(yoy_rows)
        yoy_df.to_excel(writer, sheet_name="YoY변화율", index=False)
        print("\nSheet9 (YoY변화율) 완료")
        print(yoy_df.to_string(index=False))

        # ── Sheet10: 계절별 평균 ───────────────────────────
        season_order = ["봄","여름","가을","겨울"]
        seasonal = (
            all_df.groupby(["Year", "Season"])[["Avg Lead Time(Day)", "Total Rms", "Total Revenue", "Avg ADR"]]
            .mean().round(1).reset_index()
        )
        seasonal["Season"] = pd.Categorical(seasonal["Season"], categories=season_order, ordered=True)
        seasonal = seasonal.sort_values(["Year","Season"]).reset_index(drop=True)
        seasonal.columns = ["Year", "계절", "평균 Lead Time(Day)", "평균 Rms", "평균 Revenue", "평균 ADR"]
        seasonal.to_excel(writer, sheet_name="계절별평균", index=False)
        print("\nSheet10 (계절별평균) 완료")
        print(seasonal.to_string(index=False))

    print(f"\n전체 저장 완료 → {OUT}")


if __name__ == "__main__":
    main()
