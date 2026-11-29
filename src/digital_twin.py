"""
Motor de Gemelo Digital (Digital Twin) para línea de ensamble automotriz de 4 estaciones.
Modela propagación de cuellos de botella, colas WIP, consumo energético (kWh) y costo de scrap.
"""

import random
from dataclasses import dataclass
import pandas as pd


@dataclass(frozen=True)
class StationSpec:
    station_id: str
    name: str
    ideal_cycle_sec: float
    changeover_min: float
    scrap_rate: float
    power_kw: float
    unit_cost_usd: float


DEFAULT_LINE = [
    StationSpec("ST-10", "Stamping", 14.0, 22.0, 0.012, 48.0, 12.5),
    StationSpec("ST-20", "CNC Machining", 21.0, 35.0, 0.024, 62.0, 28.0),
    StationSpec("ST-30", "Laser Welding", 16.5, 18.0, 0.015, 55.0, 34.0),
    StationSpec("ST-40", "EOL Vision QA", 12.0, 10.0, 0.008, 15.0, 8.0),
]


def simulate_line(
    hours: int = 8,
    cnc_changeover_reduction_pct: float = 0.0,
    qa_automation_boost_pct: float = 0.0,
    seed: int = 42,
) -> pd.DataFrame:
    """Simula la operación hora a hora de la línea completa y calcula WIP y cuellos de botella."""
    random.seed(seed)
    records = []
    wip_buffer = {s.station_id: 0 for s in DEFAULT_LINE}

    for hour in range(1, hours + 1):
        incoming_units = 220  # Demanda objetivo por hora

        for spec in DEFAULT_LINE:
            changeover = spec.changeover_min
            scrap_rate = spec.scrap_rate
            cycle_sec = spec.ideal_cycle_sec

            if spec.station_id == "ST-20" and cnc_changeover_reduction_pct > 0:
                changeover *= 1.0 - (cnc_changeover_reduction_pct / 100.0)
            if spec.station_id == "ST-40" and qa_automation_boost_pct > 0:
                cycle_sec *= 1.0 - (qa_automation_boost_pct / 100.0)
                scrap_rate *= 0.7

            # Tiempo disponible efectivo en la hora (60 min - changeover prorrateado)
            effective_min = max(10.0, 60.0 - (changeover / hours) - random.uniform(0.5, 3.5))
            max_capacity = int((effective_min * 60.0) / cycle_sec)

            available_to_process = incoming_units + wip_buffer[spec.station_id]
            processed = min(available_to_process, max_capacity)
            wip_buffer[spec.station_id] = max(0, available_to_process - processed)

            scrap_units = int(round(processed * scrap_rate * random.uniform(0.8, 1.3)))
            good_units = max(0, processed - scrap_units)

            utilization_pct = min(100.0, (processed / max_capacity) * 100.0) if max_capacity > 0 else 0.0
            energy_kwh = spec.power_kw * (effective_min / 60.0)
            scrap_cost_usd = scrap_units * spec.unit_cost_usd

            records.append({
                "hour": hour,
                "station_id": spec.station_id,
                "station_name": spec.name,
                "max_capacity": max_capacity,
                "processed_units": processed,
                "good_units": good_units,
                "scrap_units": scrap_units,
                "wip_queue": wip_buffer[spec.station_id],
                "utilization_pct": round(utilization_pct, 1),
                "energy_kwh": round(energy_kwh, 2),
                "scrap_cost_usd": round(scrap_cost_usd, 2),
            })

            incoming_units = good_units

    return pd.DataFrame(records)
