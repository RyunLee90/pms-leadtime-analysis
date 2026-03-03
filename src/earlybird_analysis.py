"""
진짜 얼리버드 분석:
같은 달 안에서 Lead Time(예약~입실 일수)이 길수록 ADR이 높은가?
→ leadtime_summary_all.xlsx 에 시트 추가
"""
import pandas as pd
import numpy as np
import os
from openpyxl import load_workbook

PROCESSED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
SUMMARY_PATH = os.path.join(PROCESSED, "leadtime_summary_all.xlsx")

REV_COLS = ["1N_Revenue","2N_Revenue","3N_Revenue","4N_Revenue","5N_Revenue","6N_Revenue","7N+_Revenue"]
RMS_COLS = ["1N_Rms",    "2N_Rms",    "3N_Rms",    "4N_Rms",    "5N_Rms",    "6N_Rms",    "7N+_Rms"]

# Lead Time 카테고리 → 정렬 순서용 숫자 + 표시 라벨
LT_ORDER = {
    "0 day":         (0,  "당일"),
    "1 day":         (1,  "1일"),
    "2 day":         (2,  "2일"),
    "3 day":         (3,  "3일"),
    "4 day":         (4,  "4일"),
    "5 day":         (5,  "5일"),
    "6 day":         (6,  "6일"),
    "7 Over Days":   (7,  "7~14일"),
    "15 Over Days":  (15, "15~30일"),
    "31 Over Days":  (31, "31~60일"),
    "61 Over Days":  (61, "61~90일"),
    "91 Over Days":  (91, "91일+"),
}

rows = []
for yr in [2022, 2023, 2024, 2025]:
    raw = pd.read_excel(os.path.join(PROCESSED, f"leadtime_{yr}.xlsx"), engine="openpyxl")
    # 91일 이상은 묶기
    raw["LT_key"] = raw["Lead Time(Day)"].apply(
        lambda x: x if x in LT_ORDER else "91 Over Days"
    )
    # Revenue 컬럼 쉼표 제거 후 숫자 변환
    for col in REV_COLS:
        raw[col] = raw[col].astype(str).str.replace(",", "").pipe(pd.to_numeric, errors="coerce").fillna(0)
    for col in RMS_COLS:
        raw[col] = pd.to_numeric(raw[col], errors="coerce").fillna(0)

    for lt_key, g in raw.groupby("LT_key"):
        total_rms = float(g[RMS_COLS].values.sum())
        total_rev = float(g[REV_COLS].values.sum())
        adr = round(total_rev / total_rms, 0) if total_rms > 0 else 0
        sort_n, label = LT_ORDER.get(lt_key, (91, "91일+"))
        rows.append({
            "Year":      yr,
            "LT_원본":   lt_key,
            "LT_라벨":   label,
            "정렬순서":  sort_n,
            "Total_Rms": int(total_rms),
            "Total_Rev": int(total_rev),
            "ADR":       int(adr),
        })

df = pd.DataFrame(rows).sort_values(["Year","정렬순서"]).reset_index(drop=True)

# Rms 비중 계산 (연도별)
for yr in [2022, 2023, 2024, 2025]:
    total = df[df["Year"]==yr]["Total_Rms"].sum()
    df.loc[df["Year"]==yr, "Rms_%"] = (df[df["Year"]==yr]["Total_Rms"] / total * 100).round(1)

print("=== 연도별 Lead Time 구간별 ADR ===")
pivot_adr = df.pivot_table(index="LT_라벨", columns="Year", values="ADR", aggfunc="first")
pivot_rms = df.pivot_table(index="LT_라벨", columns="Year", values="Rms_%", aggfunc="first")

# 정렬 순서 유지
label_order = [v[1] for k,v in sorted(LT_ORDER.items(), key=lambda x: x[1][0])]
label_order = list(dict.fromkeys(label_order))  # 중복 제거

pivot_adr = pivot_adr.reindex(label_order)
pivot_rms = pivot_rms.reindex(label_order)

print("\n[ADR 원]")
print(pivot_adr.to_string())
print("\n[Rms 비중 %]")
print(pivot_rms.to_string())

# 상관계수 — Lead Time 정렬순서 vs ADR (연도별)
print("\n=== 연도별 Lead Time↑ → ADR 상관계수 ===")
for yr in [2022, 2023, 2024, 2025]:
    sub = df[df["Year"]==yr]
    r = sub["정렬순서"].corr(sub["ADR"])
    print(f"  {yr}: r = {r:.3f}")

# ── Excel 저장 ──────────────────────────────────────────────────
wb = load_workbook(SUMMARY_PATH)
for sh in ["얼리버드_ADR", "얼리버드_Rms비중"]:
    if sh in wb.sheetnames:
        del wb[sh]

for sh_name, data in [("얼리버드_ADR", pivot_adr.reset_index()),
                       ("얼리버드_Rms비중", pivot_rms.reset_index())]:
    ws = wb.create_sheet(sh_name)
    for ci, col in enumerate(data.columns, 1):
        ws.cell(row=1, column=ci, value=str(col))
    for ri, row in enumerate(data.itertuples(index=False), 2):
        for ci, val in enumerate(row, 1):
            ws.cell(row=ri, column=ci, value=val)

wb.save(SUMMARY_PATH)
print(f"\n저장 완료 → {SUMMARY_PATH}")
