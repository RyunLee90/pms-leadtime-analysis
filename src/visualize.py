"""
leadtime_summary_all.xlsx → leadtime_dashboard.html
모노크롬 + 상단 KPI 카드
"""
import pandas as pd
import numpy as np
import os
from datetime import datetime
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PROCESSED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
XL        = os.path.join(PROCESSED, "leadtime_summary_all.xlsx")
FONT      = "Malgun Gothic, sans-serif"

BLUE      = ["#A8C4E0", "#6B9FC7", "#3A72A8", "#1B4F7E"]
LINE_DASH = ["dash", "dot", "dashdot", "solid"]   # 연도별 선 스타일
MONTHS = ["1월","2월","3월","4월","5월","6월","7월","8월","9월","10월","11월","12월"]

# ── 데이터 로드 (인덱스 기반으로 시트명 안전하게 사용) ──────────
xl_file  = pd.ExcelFile(XL, engine="openpyxl")
SH       = xl_file.sheet_names   # 0~3: 연도별, 4: 4개년월평균, 5: 전체평균, 6: 연도별평균, 7: 분기별평균, 8: YoY, 9: 계절별평균

def load(i): return pd.read_excel(XL, sheet_name=SH[i], engine="openpyxl")
def load_sh(name): return pd.read_excel(XL, sheet_name=name, engine="openpyxl")

monthly   = {2022: load(0), 2023: load(1), 2024: load(2), 2025: load(3)}
avg4      = load(4)   # 4개년 월평균
summary   = load(5)   # 전체평균
yearly    = load(6)   # 연도별평균
quarterly = load(7)   # 분기별평균
yoy_df    = load_sh("YoY변화율")
los_yr    = load_sh("LOS연도별분포")
scatter   = load_sh("LT_ADR상관")
corr_r    = load_sh("LT_ADR연도별r")
eb_adr    = load_sh("얼리버드_ADR")
eb_rms    = load_sh("얼리버드_Rms비중")

LOS_LABELS = ["1박","2박","3박","4박","5박","6박","7박+"]
LOS_BLUES  = ["#1B4F7E","#2A6099","#3A72A8","#5189BC","#6B9FC7","#8BBAD8","#A8C4E0"]

# ── 컬럼 위치 기반 접근 ──────────────────────────────────────────
# summary:  [구분, 분석월수, 평균LT, 평균Rms, 평균Revenue, 평균ADR]
# yearly:   [Year, 평균LT, 평균Rms, 평균Revenue, 평균ADR]
# quarterly:[Year, 분기, 평균LT, 평균Rms, 평균Revenue, 평균ADR]
# monthly:  [Year, Month, Avg Lead Time(Day), Total Rms, Total Revenue, Avg ADR]
# avg4:     [구분, Month, Avg Lead Time(Day), Total Rms, Total Revenue, Avg ADR]
# yoy:      [구분, LT변화day, LT변화%, ADR변화%, Revenue변화%, Rms변화%]

kpi_lt  = summary.iloc[0, 2]
kpi_rms = int(summary.iloc[0, 3])
kpi_rev = summary.iloc[0, 4] / 1e8
kpi_adr = int(summary.iloc[0, 5])

yr_vals  = yearly["Year"].astype(str).tolist()
yr_lt    = yearly.iloc[:, 1].tolist()
yr_rev   = (yearly.iloc[:, 3] / 1e8).tolist()
yr_adr   = yearly.iloc[:, 4].tolist()

YOY_LABELS = yoy_df.iloc[:, 0].tolist()
YOY_LT_PCT = yoy_df.iloc[:, 2].tolist()
YOY_MEMO   = ["단기 예약 증가, 수요 위축", "안정세 유지", "사전 예약 급증"]

# ════════════════════════════════════════════
# PAGE 1 — Lead Time
# ════════════════════════════════════════════
fig1 = make_subplots(
    rows=2, cols=2,
    subplot_titles=[
        "① 연도별 평균 Lead Time (일)",
        "② 4개년 월평균 Lead Time",
        "③ 월별 Lead Time 추이 (2022~2025)",
        "④ YoY Lead Time 변화율 (%)",
    ],
    vertical_spacing=0.20, horizontal_spacing=0.12,
)

# ① 연도별 Lead Time 세로 막대
fig1.add_trace(go.Bar(
    x=yr_vals, y=yr_lt,
    text=[f"{v}일" for v in yr_lt],
    textposition="outside",
    marker_color=BLUE,
    showlegend=False,
), row=1, col=1)
fig1.add_hline(y=kpi_lt, line_dash="dot", line_color="#888",
               annotation_text=f"4개년 평균 {kpi_lt}일",
               annotation_position="top right", row=1, col=1)

# ② 4개년 월평균 Lead Time 세로 막대 (Page 1로 이동)
fig1.add_trace(go.Bar(
    x=MONTHS, y=avg4.iloc[:, 2],
    text=[f"{v}일" for v in avg4.iloc[:, 2]],
    textposition="outside",
    marker_color="#3A72A8",
    showlegend=False,
), row=1, col=2)

# ③ 월별 Lead Time 라인 — 선 스타일로 연도 구분
for i, yr in enumerate([2022, 2023, 2024, 2025]):
    fig1.add_trace(go.Scatter(
        x=MONTHS, y=monthly[yr].iloc[:, 2],
        mode="lines+markers", name=str(yr),
        line=dict(color=BLUE[i], width=2.5, dash=LINE_DASH[i]),
        marker=dict(size=7, symbol="circle"),
    ), row=2, col=1)

# ④ YoY 변화율 세로 막대 + 해석 annotation
fig1.add_trace(go.Bar(
    x=YOY_LABELS, y=YOY_LT_PCT,
    text=[f"{v}%" for v in YOY_LT_PCT],
    textposition="outside",
    marker_color=["#3A72A8" if v >= 0 else "#999" for v in YOY_LT_PCT],
    showlegend=False,
), row=2, col=2)
fig1.add_hline(y=0, line_dash="dot", line_color="#bbb", row=2, col=2)

for i, (lbl, memo) in enumerate(zip(YOY_LABELS, YOY_MEMO)):
    offset = 1.5 if YOY_LT_PCT[i] >= 0 else -4.0
    fig1.add_annotation(
        xref="x4", yref="y4",
        x=lbl, y=YOY_LT_PCT[i] + offset,
        text=f"<i>{memo}</i>",
        showarrow=False,
        font=dict(size=10, color="#555"),
    )

fig1.update_layout(
    title_text="Lead Time 분석 — Page 1",
    title_font_size=15,
    height=820,
    font=dict(family=FONT, size=12),
    barmode="group",
    plot_bgcolor="#FAFAFA",
    paper_bgcolor="#F0F4FA",
    legend=dict(orientation="h", y=-0.06, x=0.25),
)

# ════════════════════════════════════════════
# PAGE 2 — Revenue & ADR
# ════════════════════════════════════════════
fig2 = make_subplots(
    rows=2, cols=2,
    subplot_titles=[
        "⑤ 연도별 평균 ADR",
        "⑥ 연도별 평균 Revenue (억 원)",
        "⑦ 월별 ADR 비교 (2022~2025)",
        "⑧ 분기별 평균 Lead Time",
    ],
    vertical_spacing=0.20, horizontal_spacing=0.12,
)

# ⑤ 연도별 ADR 세로 막대
fig2.add_trace(go.Bar(
    x=yr_vals, y=yr_adr,
    text=[f"{int(v):,}" for v in yr_adr],
    textposition="outside",
    marker_color=BLUE,
    showlegend=False,
), row=1, col=1)
fig2.add_hline(y=kpi_adr, line_dash="dot", line_color="#888",
               annotation_text=f"4개년 평균 {kpi_adr:,}원",
               annotation_position="top right", row=1, col=1)

# ⑥ 연도별 Revenue 세로 막대
fig2.add_trace(go.Bar(
    x=yr_vals, y=yr_rev,
    text=[f"{v:.1f}억" for v in yr_rev],
    textposition="outside",
    marker_color=BLUE,
    showlegend=False,
), row=1, col=2)
fig2.add_hline(y=kpi_rev, line_dash="dot", line_color="#888",
               annotation_text=f"4개년 평균 {kpi_rev:.1f}억",
               annotation_position="top right", row=1, col=2)

# ⑦ 월별 ADR 라인 (4개년) — 선 스타일 구분
for i, yr in enumerate([2022, 2023, 2024, 2025]):
    fig2.add_trace(go.Scatter(
        x=MONTHS, y=monthly[yr].iloc[:, 5],
        mode="lines+markers", name=str(yr),
        line=dict(color=BLUE[i], width=2.5, dash=LINE_DASH[i]),
        marker=dict(size=7),
        legendgroup=str(yr),
    ), row=2, col=1)

# ⑧ 분기별 Lead Time 세로 막대 그룹 (Page 2로 이동)
for i, yr in enumerate([2022, 2023, 2024, 2025]):
    sub = quarterly[quarterly["Year"] == yr]
    fig2.add_trace(go.Bar(
        x=sub.iloc[:, 1], y=sub.iloc[:, 2],
        name=str(yr), marker_color=BLUE[i],
        legendgroup=str(yr), showlegend=False,
    ), row=2, col=2)

fig2.update_layout(
    title_text="Revenue & ADR 분석 — Page 2",
    title_font_size=15,
    height=820,
    font=dict(family=FONT, size=12),
    plot_bgcolor="#FAFAFA",
    paper_bgcolor="#F0F4FA",
    legend=dict(orientation="h", y=-0.06, x=0.25),
)

# ════════════════════════════════════════════
# PAGE 3 — LOS 분포 & Lead Time vs ADR 상관
# ════════════════════════════════════════════
fig3 = make_subplots(
    rows=1, cols=2,
    subplot_titles=[
        "⑨ 연도별 LOS(체류기간) 분포",
        "⑩ Lead Time vs ADR 상관관계 (월별 48개 포인트)",
    ],
    horizontal_spacing=0.12,
)

# ⑨ LOS 누적 세로 막대 (연도별)
yr_labels = los_yr["Year"].astype(str).tolist()
for j, lbl in enumerate(LOS_LABELS):
    pct_vals = los_yr[f"{lbl}_%"].tolist()
    fig3.add_trace(go.Bar(
        x=yr_labels,
        y=pct_vals,
        name=lbl,
        marker_color=LOS_BLUES[j],
        text=[f"{v}%" for v in pct_vals],
        textposition="inside",
        textfont=dict(color="white", size=10),
    ), row=1, col=1)

fig3.update_layout(barmode="stack")

# ⑩ Lead Time vs ADR 산점도 (연도별 색상)
for i, yr in enumerate([2022, 2023, 2024, 2025]):
    sub = scatter[scatter["Year"] == yr]
    r_val = corr_r[corr_r["Year"] == yr].iloc[0, 1]
    fig3.add_trace(go.Scatter(
        x=sub["Lead_Time"],
        y=sub["ADR"],
        mode="markers",
        name=f"{yr} (r={r_val})",
        marker=dict(color=BLUE[i], size=9, opacity=0.8,
                    line=dict(color="white", width=1)),
    ), row=1, col=2)

# 전체 추세선
r_all   = round(scatter["Lead_Time"].corr(scatter["ADR"]), 3)
x_range = [scatter["Lead_Time"].min(), scatter["Lead_Time"].max()]
m, b    = np.polyfit(scatter["Lead_Time"], scatter["ADR"], 1)
fig3.add_trace(go.Scatter(
    x=x_range,
    y=[m * x + b for x in x_range],
    mode="lines",
    name=f"전체 추세선 (r={r_all})",
    line=dict(color="#1B4F7E", dash="dash", width=1.5),
), row=1, col=2)

fig3.update_xaxes(title_text="Avg Lead Time (일)", row=1, col=2)
fig3.update_yaxes(title_text="Avg ADR (원)", row=1, col=2)
fig3.update_xaxes(title_text="연도", row=1, col=1)
fig3.update_yaxes(title_text="비중 (%)", row=1, col=1)

fig3.update_layout(
    title_text="LOS 분포 & Lead Time-ADR 상관 — Page 3",
    title_font_size=15,
    height=520,
    font=dict(family=FONT, size=12),
    plot_bgcolor="#FAFAFA",
    paper_bgcolor="#F0F4FA",
    legend=dict(orientation="v", x=1.01, y=0.99),
)

# ════════════════════════════════════════════
# PAGE 4 — 얼리버드 효과 (진짜 분석)
# ════════════════════════════════════════════
LT_LABELS = eb_adr["LT_라벨"].tolist()

fig4 = make_subplots(
    rows=1, cols=2,
    subplot_titles=[
        "⑪ Lead Time 구간별 ADR (연도별 비교)",
        "⑫ 얼리버드 프리미엄 추이 (91일+ vs 당일 ADR 차이)",
    ],
    horizontal_spacing=0.12,
)

# ⑪ Lead Time 구간별 ADR 라인 (4개년)
for i, yr in enumerate([2022, 2023, 2024, 2025]):
    adr_vals = eb_adr[str(yr)].tolist()
    fig4.add_trace(go.Scatter(
        x=LT_LABELS, y=adr_vals,
        mode="lines+markers", name=str(yr),
        line=dict(color=BLUE[i], width=2.5, dash=LINE_DASH[i]),
        marker=dict(size=7),
    ), row=1, col=1)

fig4.update_xaxes(title_text="예약 시점 (입실 기준)", row=1, col=1,
                  tickangle=-30)
fig4.update_yaxes(title_text="ADR (원)", row=1, col=1)

# ⑫ 얼리버드 프리미엄 — 91일+ ADR vs 당일 ADR 차이율
early_rows = eb_adr[eb_adr["LT_라벨"] == "91일+"].iloc[0]
same_rows  = eb_adr[eb_adr["LT_라벨"] == "당일"].iloc[0]
years      = [2022, 2023, 2024, 2025]
premiums   = [round((early_rows[str(yr)] - same_rows[str(yr)]) / same_rows[str(yr)] * 100, 1) for yr in years]

fig4.add_trace(go.Bar(
    x=[str(y) for y in years],
    y=premiums,
    text=[f"+{v}%" if v >= 0 else f"{v}%" for v in premiums],
    textposition="outside",
    marker_color=BLUE,
    showlegend=False,
), row=1, col=2)
fig4.update_xaxes(title_text="연도", row=1, col=2)
fig4.update_yaxes(title_text="프리미엄 (%)", row=1, col=2)

fig4.update_layout(
    title_text="얼리버드 효과 분석 — Page 4",
    title_font_size=15,
    height=520,
    font=dict(family=FONT, size=12),
    plot_bgcolor="#FAFAFA",
    paper_bgcolor="#F0F4FA",
    legend=dict(orientation="h", y=-0.15, x=0.1),
)

# ── HTML 생성 ───────────────────────────────────────────────────
h1 = fig1.to_html(full_html=False, include_plotlyjs="cdn")
h2 = fig2.to_html(full_html=False, include_plotlyjs=False)
h3 = fig3.to_html(full_html=False, include_plotlyjs=False)
h4 = fig4.to_html(full_html=False, include_plotlyjs=False)

kpi_html = f"""
<div class="kpi-wrap">
  <div class="kpi">
    <div class="kpi-label">4개년 평균 Lead Time</div>
    <div class="kpi-val">{kpi_lt}<span class="kpi-unit"> 일</span></div>
  </div>
  <div class="kpi">
    <div class="kpi-label">4개년 평균 ADR</div>
    <div class="kpi-val">{kpi_adr:,}<span class="kpi-unit"> 원</span></div>
  </div>
  <div class="kpi">
    <div class="kpi-label">4개년 월평균 Revenue</div>
    <div class="kpi-val">{kpi_rev:.1f}<span class="kpi-unit"> 억 원</span></div>
  </div>
  <div class="kpi">
    <div class="kpi-label">4개년 월평균 객실 수</div>
    <div class="kpi-val">{kpi_rms:,}<span class="kpi-unit"> Rms</span></div>
  </div>
</div>
"""

out = os.path.join(PROCESSED, "leadtime_dashboard.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <title>Lead Time 대시보드</title>
  <style>
    body      {{ margin:0; padding:28px 32px; background:#EEF2F8; font-family:'Malgun Gothic',sans-serif; }}
    h1        {{ text-align:center; color:#1B3A5C; font-size:22px; margin-bottom:4px; }}
    .sub      {{ text-align:center; color:#888; font-size:13px; margin-bottom:24px; }}
    .card     {{ background:#fff; border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,.07); padding:24px; margin-bottom:28px; }}
    .kpi-wrap {{ display:flex; gap:16px; margin-bottom:28px; }}
    .kpi      {{ flex:1; background:#fff; border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,.07);
                 padding:20px 24px; text-align:center; border-top:4px solid #3A72A8; }}
    .kpi-label{{ color:#888; font-size:12px; margin-bottom:8px; }}
    .kpi-val  {{ color:#1B3A5C; font-size:28px; font-weight:bold; }}
    .kpi-unit {{ font-size:14px; font-weight:normal; color:#555; }}
    .insight-wrap {{ display:flex; gap:16px; margin-top:16px; }}
    .insight     {{ flex:1; background:#EEF2F8; border-left:4px solid #3A72A8; border-radius:6px; padding:12px 16px; }}
    .insight-num {{ font-weight:bold; color:#1B3A5C; margin-right:8px; }}
    .insight-text{{ color:#444; font-size:13px; line-height:1.6; }}
  </style>
</head>
<body>
  <h1>Lead Time BI 대시보드</h1>
  <p class="sub">분석 기간: 2022~2025 &nbsp;|&nbsp; 생성: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
  {kpi_html}
  <div class="card">{h1}</div>
  <div class="card">{h2}</div>
  <div class="card">
    {h4}
    <div class="insight-wrap">
      <div class="insight">
        <span class="insight-num">⑪</span>
        <span class="insight-text">4개년 모두 일찍 예약할수록 ADR이 높은 패턴은 유지되고 있습니다 (r=0.89~0.97). 단, 전반적인 ADR 수준 자체가 연도별로 변동하므로 절대값보다 기울기(패턴)에 주목하세요.</span>
      </div>
      <div class="insight">
        <span class="insight-num">⑫</span>
        <span class="insight-text">얼리버드 프리미엄(91일+ vs 당일 ADR 차이)이 2022년 +31.5% → 2025년 +10.1%로 급격히 축소 — 일찍 예약해도 늦게 예약해도 가격 차이가 줄어들고 있어 얼리버드 인센티브 전략 재설계가 필요합니다.</span>
      </div>
    </div>
  </div>
  <div class="card">
    {h3}
    <div class="insight-wrap">
      <div class="insight">
        <span class="insight-num">⑨</span>
        <span class="insight-text">2023년 1박 비중이 45.2%로 최고치를 기록하며 단기 충동 예약이 정점이었고, 이후 2024~2025년에 장기 체류 수요가 서서히 회복되는 흐름입니다.</span>
      </div>
      <div class="insight">
        <span class="insight-num">⑩</span>
        <span class="insight-text">월별 평균끼리의 상관(r=0.38)은 계절 효과를 반영한 것으로 얼리버드 효과의 직접 증거가 아닙니다. 실제 얼리버드 분석은 아래 Page 4 ⑪⑫를 참고하세요.</span>
      </div>
    </div>
  </div>
</body>
</html>""")

print(f"완료 → {out}")
