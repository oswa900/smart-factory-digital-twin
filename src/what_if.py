"""
Simulador What-If para evaluar el ROI financiero y operativo de iniciativas de digitalización.
Compara el escenario Baseline vs el escenario Digitalizado (reducción de changeover + automatización QA).
"""

import pandas as pd
from src.digital_twin import simulate_line


def evaluate_what_if(
    hours: int = 8,
    cnc_changeover_reduction_pct: float = 30.0,
    qa_automation_boost_pct: float = 20.0,
    margin_per_unit_usd: float = 18.0,
    shifts_per_year: int = 750,
) -> dict:
    baseline = simulate_line(hours=hours, cnc_changeover_reduction_pct=0.0, qa_automation_boost_pct=0.0)
    improved = simulate_line(
        hours=hours,
        cnc_changeover_reduction_pct=cnc_changeover_reduction_pct,
        qa_automation_boost_pct=qa_automation_boost_pct,
    )

    # Throughput final de la línea = unidades buenas de la última estación (ST-40)
    base_out = int(baseline[baseline["station_id"] == "ST-40"]["good_units"].sum())
    imp_out = int(improved[improved["station_id"] == "ST-40"]["good_units"].sum())
    delta_units = imp_out - base_out

    base_scrap_cost = float(baseline["scrap_cost_usd"].sum())
    imp_scrap_cost = float(improved["scrap_cost_usd"].sum())
    scrap_savings_shift = base_scrap_cost - imp_scrap_cost

    annual_throughput_gain_usd = delta_units * margin_per_unit_usd * shifts_per_year
    annual_scrap_savings_usd = scrap_savings_shift * shifts_per_year
    total_annual_roi_usd = annual_throughput_gain_usd + annual_scrap_savings_usd

    return {
        "baseline_df": baseline,
        "improved_df": improved,
        "base_throughput": base_out,
        "improved_throughput": imp_out,
        "delta_units_shift": delta_units,
        "scrap_savings_shift_usd": round(scrap_savings_shift, 2),
        "total_annual_roi_usd": round(total_annual_roi_usd, 2),
    }
