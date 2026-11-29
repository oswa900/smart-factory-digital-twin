"""
FastAPI REST Backend para Smart Factory Digital Twin.
Endpoints:
- GET  /api/health
- POST /api/simulate
- GET  /api/work-orders
- PATCH /api/work-orders/{order_id}
"""

import sqlite3
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.alert_engine import DB_PATH, generate_work_orders
from src.what_if import evaluate_what_if

app = FastAPI(title="Smart Factory Digital Twin API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SimulationRequest(BaseModel):
    hours: int = Field(default=8, ge=1, le=24)
    cnc_changeover_reduction_pct: float = Field(default=30.0, ge=0.0, le=80.0)
    qa_automation_boost_pct: float = Field(default=20.0, ge=0.0, le=80.0)


class WorkOrderUpdate(BaseModel):
    status: str = Field(..., pattern="^(OPEN|IN_PROGRESS|CLOSED)$")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "digital-twin-api"}


@app.post("/api/simulate")
def run_simulation(req: SimulationRequest):
    res = evaluate_what_if(
        hours=req.hours,
        cnc_changeover_reduction_pct=req.cnc_changeover_reduction_pct,
        qa_automation_boost_pct=req.qa_automation_boost_pct,
    )
    orders_df = generate_work_orders(res["baseline_df"], db_path=DB_PATH)

    base_stations = (
        res["baseline_df"]
        .groupby(["station_id", "station_name"], as_index=False)
        .agg(
            avg_util=("utilization_pct", "mean"),
            max_wip=("wip_queue", "max"),
            scrap_cost=("scrap_cost_usd", "sum"),
            energy_kwh=("energy_kwh", "sum"),
        )
    )
    imp_stations = (
        res["improved_df"]
        .groupby(["station_id", "station_name"], as_index=False)
        .agg(avg_util=("utilization_pct", "mean"))
    )
    merged = base_stations.merge(imp_stations, on=["station_id", "station_name"], suffixes=("_base", "_imp"))

    hourly_df = (
        res["improved_df"]
        .groupby("hour", as_index=False)
        .agg(good_units=("good_units", "sum"), energy_kwh=("energy_kwh", "sum"))
    )

    if not orders_df.empty:
        orders_df = orders_df.copy()
        orders_df.insert(0, "id", range(1, len(orders_df) + 1))

    return {
        "kpis": {
            "base_throughput": res["base_throughput"],
            "improved_throughput": res["improved_throughput"],
            "delta_units_shift": res["delta_units_shift"],
            "scrap_savings_shift_usd": res["scrap_savings_shift_usd"],
            "total_annual_roi_usd": res["total_annual_roi_usd"],
        },
        "stations": merged.to_dict(orient="records"),
        "hourly": hourly_df.to_dict(orient="records"),
        "work_orders": orders_df.to_dict(orient="records") if not orders_df.empty else [],
    }


@app.get("/api/work-orders")
def list_work_orders():
    if not Path(DB_PATH).exists():
        return []
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT rowid AS id, * FROM work_orders").fetchall()
        return [dict(r) for r in rows]


@app.patch("/api/work-orders/{order_id}")
def update_work_order(order_id: int, body: WorkOrderUpdate):
    if not Path(DB_PATH).exists():
        raise HTTPException(status_code=404, detail="Database not initialized")
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("UPDATE work_orders SET status = ? WHERE rowid = ?", (body.status, order_id))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Work order not found")
    return {"id": order_id, "status": body.status}
