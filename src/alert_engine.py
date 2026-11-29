"""
Motor de Alertas y Generación Automática de Órdenes de Trabajo (SQLite).
Detecta cuellos de botella (WIP > umbral o utilización > 95%) y picos de scrap.
"""

import sqlite3
from datetime import datetime
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "digital_twin.db"


def generate_work_orders(sim_df: pd.DataFrame, db_path: Path = DB_PATH) -> pd.DataFrame:
    """Evalúa la simulación y genera órdenes de trabajo estructuradas en SQLite."""
    orders = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    station_summary = (
        sim_df.groupby(["station_id", "station_name"], as_index=False)
        .agg(
            avg_util=("utilization_pct", "mean"),
            max_wip=("wip_queue", "max"),
            total_scrap_usd=("scrap_cost_usd", "sum"),
        )
    )

    for _, row in station_summary.iterrows():
        if row["max_wip"] >= 40 or row["avg_util"] >= 95.0:
            orders.append({
                "created_at": now_str,
                "station_id": row["station_id"],
                "station_name": row["station_name"],
                "severity": "HIGH",
                "issue": f"Bottleneck detected (Max WIP: {int(row['max_wip'])} u | Util: {row['avg_util']:.1f}%)",
                "recommended_action": "Optimize changeover SMED or rebalance line takt time",
                "status": "OPEN",
            })
        if row["total_scrap_usd"] >= 500.0:
            orders.append({
                "created_at": now_str,
                "station_id": row["station_id"],
                "station_name": row["station_name"],
                "severity": "MEDIUM",
                "issue": f"Elevated scrap cost (${row['total_scrap_usd']:,.2f} USD/shift)",
                "recommended_action": "Calibrate tooling & verify inline sensor tolerances",
                "status": "OPEN",
            })

    orders_df = pd.DataFrame(orders)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        sim_df.to_sql("twin_telemetry", conn, if_exists="replace", index=False)
        if not orders_df.empty:
            orders_df.to_sql("work_orders", conn, if_exists="replace", index=False)

    return orders_df
