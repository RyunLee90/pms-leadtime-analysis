"""
leadtime_dashboard → leadtime_dashboard.pdf
구성: 표지(KPI) + Lead Time 차트 + Revenue & ADR 차트
"""
import pandas as pd
import os, tempfile
from datetime import datetime
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from fpdf import FPDF

PROCESSED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "processed")
XL        = os.path.join(PROCESSED, "leadtime_summary_all.xlsx")
FONT      = "Malgun Gothic, sans-serif"
BLUE      = ["#A8C4E0", "#6B9FC7", "#3A72A8", "#1B4F7E"]
LINE_DASH = ["dash", "dot", "dashdot", "solid"]
MONTHS    = ["1월","2월","3월","4월","5월","6월","7월","8월","9월","10월","11월","12월"]

# ── 데이터 로드 ─────────────────────────────────────────────────
xl_file   = pd.ExcelFile(XL, engine="openpyxl")
SH        = xl_file.sheet_names

def load(i): return pd.read_excel(XL, sheet_name=SH[i], engine="openpyxl")

monthly   = {2022: load(0), 2023: load(1), 2024: load(2), 2025: load(3)}
avg4      = load(4)
summary   = load(5)
yearly    = load(6)
quarterly = load(7)
yoy_df    = pd.read_excel(XL, sheet_name="YoY변화율", engine="openpyxl")

kpi_lt  = summary.iloc[0, 2]
kpi_rms = int(summary.iloc[0, 3])
kpi_rev = summary.iloc[0, 4] / 1e8
kpi_adr = int(summary.iloc[0, 5])

yr_vals     = yearly["Year"].astype(str).tolist()
yr_lt       = yearly.iloc[:, 1].tolist()
yr_rev      = (yearly.iloc[:, 3] / 1e8).tolist()
yr_adr      = yearly.iloc[:, 4].tolist()
YOY_LABELS  = yoy_df.iloc[:, 0].tolist()
YOY_LT_PCT  = yoy_df.iloc[:, 2].tolist()
YOY_MEMO    = ["단기 예약 증가, 수요 위축", "안정세 유지", "사전 예약 급증"]

# ── 차트 생성 함수 ──────────────────────────────────────────────
def make_fig1():
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=[
            "① 연도별 평균 Lead Time (일)",
            "② 4개년 월평균 Lead Time",
            "③ 월별 Lead Time 추이 (2022~2025)",
            "④ YoY Lead Time 변화율 (%)",
        ],
        vertical_spacing=0.20, horizontal_spacing=0.12,
    )
    fig.add_trace(go.Bar(
        x=yr_vals, y=yr_lt,
        text=[f"{v}일" for v in yr_lt], textposition="outside",
        marker_color=BLUE, showlegend=False,
    ), row=1, col=1)
    fig.add_hline(y=kpi_lt, line_dash="dot", line_color="#888",
                  annotation_text=f"4개년 평균 {kpi_lt}일",
                  annotation_position="top right", row=1, col=1)

    fig.add_trace(go.Bar(
        x=MONTHS, y=avg4.iloc[:, 2],
        text=[f"{v}일" for v in avg4.iloc[:, 2]], textposition="outside",
        marker_color="#3A72A8", showlegend=False,
    ), row=1, col=2)

    for i, yr in enumerate([2022, 2023, 2024, 2025]):
        fig.add_trace(go.Scatter(
            x=MONTHS, y=monthly[yr].iloc[:, 2],
            mode="lines+markers", name=str(yr),
            line=dict(color=BLUE[i], width=2.5, dash=LINE_DASH[i]),
            marker=dict(size=7),
        ), row=2, col=1)

    fig.add_trace(go.Bar(
        x=YOY_LABELS, y=YOY_LT_PCT,
        text=[f"{v}%" for v in YOY_LT_PCT], textposition="outside",
        marker_color=["#3A72A8" if v >= 0 else "#999" for v in YOY_LT_PCT],
        showlegend=False,
    ), row=2, col=2)
    fig.add_hline(y=0, line_dash="dot", line_color="#bbb", row=2, col=2)
    for i, (lbl, memo) in enumerate(zip(YOY_LABELS, YOY_MEMO)):
        offset = 1.5 if YOY_LT_PCT[i] >= 0 else -4.0
        fig.add_annotation(xref="x4", yref="y4", x=lbl, y=YOY_LT_PCT[i]+offset,
                           text=f"<i>{memo}</i>", showarrow=False,
                           font=dict(size=10, color="#555"))
    fig.update_layout(
        title_text="Lead Time 분석 — Page 1",
        title_font_size=15, height=820,
        font=dict(family=FONT, size=12),
        barmode="group",
        plot_bgcolor="#FAFAFA", paper_bgcolor="white",
        legend=dict(orientation="h", y=-0.06, x=0.25),
    )
    return fig

def make_fig2():
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=[
            "⑤ 연도별 평균 ADR",
            "⑥ 연도별 평균 Revenue (억 원)",
            "⑦ 월별 ADR 비교 (2022~2025)",
            "⑧ 분기별 평균 Lead Time",
        ],
        vertical_spacing=0.20, horizontal_spacing=0.12,
    )
    fig.add_trace(go.Bar(
        x=yr_vals, y=yr_adr,
        text=[f"{int(v):,}" for v in yr_adr], textposition="outside",
        marker_color=BLUE, showlegend=False,
    ), row=1, col=1)
    fig.add_hline(y=kpi_adr, line_dash="dot", line_color="#888",
                  annotation_text=f"4개년 평균 {kpi_adr:,}원",
                  annotation_position="top right", row=1, col=1)

    fig.add_trace(go.Bar(
        x=yr_vals, y=yr_rev,
        text=[f"{v:.1f}억" for v in yr_rev], textposition="outside",
        marker_color=BLUE, showlegend=False,
    ), row=1, col=2)
    fig.add_hline(y=kpi_rev, line_dash="dot", line_color="#888",
                  annotation_text=f"4개년 평균 {kpi_rev:.1f}억",
                  annotation_position="top right", row=1, col=2)

    for i, yr in enumerate([2022, 2023, 2024, 2025]):
        fig.add_trace(go.Scatter(
            x=MONTHS, y=monthly[yr].iloc[:, 5],
            mode="lines+markers", name=str(yr),
            line=dict(color=BLUE[i], width=2.5, dash=LINE_DASH[i]),
            marker=dict(size=7), legendgroup=str(yr),
        ), row=2, col=1)

    for i, yr in enumerate([2022, 2023, 2024, 2025]):
        sub = quarterly[quarterly["Year"] == yr]
        fig.add_trace(go.Bar(
            x=sub.iloc[:, 1], y=sub.iloc[:, 2],
            name=str(yr), marker_color=BLUE[i],
            legendgroup=str(yr), showlegend=False,
        ), row=2, col=2)

    fig.update_layout(
        title_text="Revenue & ADR 분석 — Page 2",
        title_font_size=15, height=820,
        font=dict(family=FONT, size=12),
        plot_bgcolor="#FAFAFA", paper_bgcolor="white",
        legend=dict(orientation="h", y=-0.06, x=0.25),
    )
    return fig

# ── 차트 PNG 저장 ───────────────────────────────────────────────
print("차트 렌더링 중...")
tmp = tempfile.mkdtemp()
p1  = os.path.join(tmp, "page1.png")
p2  = os.path.join(tmp, "page2.png")

make_fig1().write_image(p1, format="png", width=1400, height=900, scale=2)
make_fig2().write_image(p2, format="png", width=1400, height=900, scale=2)
print("차트 저장 완료")

# ── PDF 생성 ────────────────────────────────────────────────────
class PDF(FPDF):
    def header(self):
        pass
    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Lead Time BI Dashboard  |  {datetime.now().strftime('%Y-%m-%d')}  |  Page {self.page_no()}", align="C")

pdf = PDF(orientation="L", unit="mm", format="A4")   # 가로(Landscape)
pdf.set_auto_page_break(auto=True, margin=15)

W = pdf.w   # 297mm
H = pdf.h   # 210mm

# ── 표지 ────────────────────────────────────────────────────────
pdf.add_page()
pdf.set_fill_color(238, 242, 248)
pdf.rect(0, 0, W, H, "F")

pdf.set_font("Helvetica", "B", 22)
pdf.set_text_color(27, 58, 92)
pdf.set_xy(0, 35)
pdf.cell(W, 12, "Lead Time BI Dashboard", align="C")

pdf.set_font("Helvetica", "", 11)
pdf.set_text_color(120, 120, 120)
pdf.set_xy(0, 50)
pdf.cell(W, 8, f"Analysis Period: 2022 ~ 2025   |   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", align="C")

# KPI 카드 4개 (가로 배치)
kpi_data = [
    ("Avg Lead Time",   f"{kpi_lt} days"),
    ("Avg ADR",         f"{kpi_adr:,} KRW"),
    ("Monthly Revenue", f"{kpi_rev:.1f} Bil"),
    ("Monthly Rms",     f"{kpi_rms:,} Rms"),
]
card_w, card_h = 56, 38
gap      = (W - card_w * 4) / 5
card_y   = 70

for idx, (label, value) in enumerate(kpi_data):
    cx = gap + idx * (card_w + gap)
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(58, 114, 168)
    pdf.set_line_width(0.8)
    pdf.rect(cx, card_y, card_w, card_h, "FD")

    # 상단 강조선
    pdf.set_fill_color(58, 114, 168)
    pdf.rect(cx, card_y, card_w, 2, "F")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(130, 130, 130)
    pdf.set_xy(cx, card_y + 6)
    pdf.cell(card_w, 6, label, align="C")

    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(27, 58, 92)
    pdf.set_xy(cx, card_y + 15)
    pdf.cell(card_w, 10, value, align="C")

# ── Page 1 차트 ──────────────────────────────────────────────────
pdf.add_page()
pdf.set_font("Helvetica", "B", 13)
pdf.set_text_color(27, 58, 92)
pdf.set_xy(10, 6)
pdf.cell(0, 8, "Page 1  |  Lead Time Analysis")
margin = 10
img_w  = W - margin * 2
img_h  = img_w * (900 / 1400)
pdf.image(p1, x=margin, y=16, w=img_w, h=img_h)

# ── Page 2 차트 ──────────────────────────────────────────────────
pdf.add_page()
pdf.set_font("Helvetica", "B", 13)
pdf.set_text_color(27, 58, 92)
pdf.set_xy(10, 6)
pdf.cell(0, 8, "Page 2  |  Revenue & ADR Analysis")
pdf.image(p2, x=margin, y=16, w=img_w, h=img_h)

# ── 저장 ────────────────────────────────────────────────────────
out = os.path.join(PROCESSED, "leadtime_dashboard.pdf")
pdf.output(out)
print(f"PDF 저장 완료 → {out}")
