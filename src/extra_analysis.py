"""
추가 분석 ① LOS 분포 + ② Lead Time vs ADR 상관관계
→ leadtime_summary_all.xlsx 에 시트 추가
"""
import pandas as pd
import numpy as np
import os
from openpyxl import load_workbook

PROCESSED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
SUMMARY_PATH = os.path.join(PROCESSED, "leadtime_summary_all.xlsx")

LOS_COLS = ["1N_Rms","2N_Rms","3N_Rms","4N_Rms","5N_Rms","6N_Rms","7N+_Rms"]
LOS_LABELS = ["1박","2박","3박","4박","5박","6박","7박+"]

# ════════════════════════════════════════════
# ① LOS 분포 — 연도별 월별
# ════════════════════════════════════════════
print("① LOS 분포 분석 중...")

los_rows = []
for yr in [2022, 2023, 2024, 2025]:
    raw = pd.read_excel(
        os.path.join(PROCESSED, f"leadtime_{yr}.xlsx"),
        engine="openpyxl"
    )
    for mo in range(1, 13):
        sub = raw[raw["Month"] == mo]
        if sub.empty:
            continue
        rms_by_los = {col: sub[col].sum() for col in LOS_COLS}
        total_rms  = sum(rms_by_los.values())
        row = {"Year": yr, "Month": mo, "Total_Rms": total_rms}
        for col, lbl in zip(LOS_COLS, LOS_LABELS):
            cnt = rms_by_los[col]
            row[f"{lbl}_Rms"] = int(cnt)
            row[f"{lbl}_%"]   = round(cnt / total_rms * 100, 1) if total_rms else 0
        los_rows.append(row)

los_monthly = pd.DataFrame(los_rows)

# 연도별 합산 (LOS 분포)
los_yearly_rows = []
for yr in [2022, 2023, 2024, 2025]:
    sub = los_monthly[los_monthly["Year"] == yr]
    total_rms = sub["Total_Rms"].sum()
    row = {"Year": yr, "Total_Rms": int(total_rms)}
    for lbl in LOS_LABELS:
        cnt = sub[f"{lbl}_Rms"].sum()
        row[f"{lbl}_Rms"] = int(cnt)
        row[f"{lbl}_%"]   = round(cnt / total_rms * 100, 1) if total_rms else 0
    los_yearly_rows.append(row)

los_yearly = pd.DataFrame(los_yearly_rows)

print(los_yearly[["Year"] + [f"{l}_%" for l in LOS_LABELS]].to_string(index=False))

# ════════════════════════════════════════════
# ② Lead Time vs ADR 상관관계
# ════════════════════════════════════════════
print("\n② Lead Time vs ADR 상관관계 분석 중...")

xl_file  = pd.ExcelFile(SUMMARY_PATH, engine="openpyxl")
SH       = xl_file.sheet_names  # 0~3: 연도별, 6: 연도별평균

corr_rows = []
for i, yr in enumerate([2022, 2023, 2024, 2025]):
    df = pd.read_excel(SUMMARY_PATH, sheet_name=SH[i], engine="openpyxl")
    # 컬럼: Year, Month, Avg Lead Time(Day), Total Rms, Total Revenue, Avg ADR
    for _, r in df.iterrows():
        corr_rows.append({
            "Year":     int(r.iloc[0]),
            "Month":    int(r.iloc[1]),
            "Lead_Time": r.iloc[2],
            "ADR":       r.iloc[5],
            "Revenue":   r.iloc[4],
            "Rms":       r.iloc[3],
        })

corr_df = pd.DataFrame(corr_rows)

# 전체 상관계수
r_all = corr_df["Lead_Time"].corr(corr_df["ADR"])
print(f"  전체 Lead Time & ADR 상관계수: {r_all:.3f}")

# 연도별 상관계수
corr_yearly = []
for yr in [2022, 2023, 2024, 2025]:
    sub = corr_df[corr_df["Year"] == yr]
    r   = sub["Lead_Time"].corr(sub["ADR"])
    corr_yearly.append({"Year": yr, "상관계수(r)": round(r, 3),
                         "해석": "양의 상관" if r > 0.3 else ("음의 상관" if r < -0.3 else "약한/무상관")})

corr_yearly_df = pd.DataFrame(corr_yearly)
print(corr_yearly_df.to_string(index=False))

# 전체 scatter용 데이터 (월별 48개 포인트)
scatter_df = corr_df[["Year","Month","Lead_Time","ADR"]].copy()
scatter_df["전체_r"] = round(r_all, 3)

# ════════════════════════════════════════════
# leadtime_summary_all.xlsx 에 시트 추가
# ════════════════════════════════════════════
print("\n시트 추가 중...")

# 기존 시트명 확인
existing = pd.ExcelFile(SUMMARY_PATH, engine="openpyxl").sheet_names
NEW_SHEETS = {"LOS연도별분포": los_yearly,
              "LOS월별분포":   los_monthly,
              "LT_ADR상관":   scatter_df,
              "LT_ADR연도별r": corr_yearly_df}

wb = load_workbook(SUMMARY_PATH)

for sh_name, df in NEW_SHEETS.items():
    if sh_name in wb.sheetnames:
        del wb[sh_name]
    ws = wb.create_sheet(sh_name)
    # 헤더
    for ci, col in enumerate(df.columns, 1):
        ws.cell(row=1, column=ci, value=col)
    # 데이터
    for ri, row in enumerate(df.itertuples(index=False), 2):
        for ci, val in enumerate(row, 1):
            ws.cell(row=ri, column=ci, value=val)

wb.save(SUMMARY_PATH)
print(f"완료 → {SUMMARY_PATH}")
print(f"추가된 시트: {list(NEW_SHEETS.keys())}")
