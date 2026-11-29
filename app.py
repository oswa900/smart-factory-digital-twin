"""
Command Center SCADA — Smart Factory Digital Twin.
Ejecutar con: python -m streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.alert_engine import generate_work_orders
from src.what_if import evaluate_what_if

st.set_page_config(
    page_title="Smart Factory Digital Twin",
    layout="wide",
    initial_sidebar_state="expanded",
)


def apply_theme(dark_mode: bool) -> dict:
    if dark_mode:
        bg, surface, border, text, muted, template = (
            "#0B0F14", "#121820", "#1F2937", "#E5E7EB", "#9CA3AF", "plotly_dark"
        )
    else:
        bg, surface, border, text, muted, template = (
            "#F4F6F8", "#FFFFFF", "#E5E7EB", "#111827", "#6B7280", "plotly_white"
        )

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
        #MainMenu, footer {{visibility: hidden;}}
        header {{background: transparent !important;}}
        .stApp {{
            background-color: {bg};
            color: {text};
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        .kpi-card {{
            background-color: {surface};
            border: 1px solid {border};
            border-top: 3px solid #007BC0;
            border-radius: 8px;
            padding: 16px 18px;
        }}
        .kpi-card.alert {{ border-top-color: #E20015; }}
        .kpi-label {{
            color: {muted};
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 6px;
        }}
        .kpi-value {{
            color: {text};
            font-family: 'JetBrains Mono', monospace;
            font-size: 1.8rem;
            font-weight: 700;
            line-height: 1.1;
        }}
        .kpi-sub {{
            color: {muted};
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.78rem;
            margin-top: 6px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    return {"template": template, "muted": muted}


def render_kpi(label: str, value: str, sub: str = "", alert: bool = False) -> None:
    cls = "kpi-card alert" if alert else "kpi-card"
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --- Sidebar ---
st.sidebar.markdown("**APARIENCIA**")
dark_mode = st.sidebar.toggle("Modo Oscuro", value=True)
theme = apply_theme(dark_mode)

st.sidebar.divider()
st.sidebar.markdown("**SIMULADOR WHAT-IF (DIGITALIZACIÓN)**")
shift_hours = st.sidebar.slider("Duración del Turno (hrs)", 4, 12, 8)
cnc_smed = st.sidebar.slider("Reducción Changeover CNC (%)", 0, 60, 35, 5)
qa_boost = st.sidebar.slider("Automatización EOL Vision QA (%)", 0, 50, 25, 5)

res = evaluate_what_if(
    hours=shift_hours,
    cnc_changeover_reduction_pct=cnc_smed,
    qa_automation_boost_pct=qa_boost,
)
orders_df = generate_work_orders(res["baseline_df"])

# --- Header ---
st.markdown("## SMART FACTORY DIGITAL TWIN")
st.caption("Simulación de Línea Automotriz · Análisis de Cuellos de Botella, WIP, ROI y Órdenes de Trabajo")

# --- KPIs ---
c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi("Throughput Baseline", f"{res['base_throughput']:,} u", f"Turno de {shift_hours} hrs")
with c2:
    render_kpi("Throughput Digitalizado", f"{res['improved_throughput']:,} u", f"{res['delta_units_shift']:+,} u/turno")
with c3:
    render_kpi("Ahorro Scrap / Turno", f"${res['scrap_savings_shift_usd']:,.2f}", "USD por turno")
with c4:
    render_kpi("ROI Anual Estimado", f"${res['total_annual_roi_usd']:,.0f}", "750 turnos/año")

st.markdown("<br>", unsafe_allow_html=True)

tab1, tab2 = st.tabs(["Line Topology & Bottlenecks", "Automated Work Orders (SQLite)"])

with tab1:
    g1, g2 = st.columns(2)
    with g1:
        wip_agg = res["baseline_df"].groupby("station_name", as_index=False)["wip_queue"].max()
        fig_wip = px.bar(
            wip_agg,
            x="station_name",
            y="wip_queue",
            template=theme["template"],
            title="Pico de Cola WIP por Estación (Baseline)",
            labels={"station_name": "Estación", "wip_queue": "Unidades en Cola"},
            color_discrete_sequence=["#E20015"],
        )
        fig_wip.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_wip, use_container_width=True)

    with g2:
        base_u = res["baseline_df"].groupby("station_name", as_index=False)["utilization_pct"].mean()
        base_u["Escenario"] = "Baseline"
        imp_u = res["improved_df"].groupby("station_name", as_index=False)["utilization_pct"].mean()
        imp_u["Escenario"] = "Digitalizado"
        comp_u = pd.concat([base_u, imp_u], ignore_index=True)

        fig_util = px.bar(
            comp_u,
            x="station_name",
            y="utilization_pct",
            color="Escenario",
            barmode="group",
            template=theme["template"],
            title="Utilización por Estación: Baseline vs Digitalizado (%)",
            labels={"station_name": "Estación", "utilization_pct": "Utilización (%)"},
            color_discrete_sequence=["#64748B", "#007BC0"],
        )
        fig_util.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_util, use_container_width=True)

with tab2:
    if orders_df.empty:
        st.info("No se detectaron cuellos de botella ni alertas críticas en la simulación.")
    else:
        st.dataframe(orders_df, use_container_width=True)
        st.download_button(
            "Exportar Órdenes de Trabajo (CSV)",
            data=orders_df.to_csv(index=False).encode("utf-8"),
            file_name="work_orders.csv",
            mime="text/csv",
        )
