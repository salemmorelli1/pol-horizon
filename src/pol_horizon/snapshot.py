"""Produce the portable data contract shared by Pages, the local application and the API."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .config import DOMAINS, HOURS, SECTORS, WEEK, Domain, Settings
from .evaluation.benchmark import evaluate
from .ingestion.counts import Dataset, generate
from .models.seasonal import complete_hours, fit
from .spatial import polygon

WEB = Path(__file__).parent / "web"
PREFIX = "window.POL_HORIZON = "


def iso(t: datetime) -> str:
    return t.isoformat().replace("+00:00", "Z")


def for_domain(data: Dataset, domain: Domain, settings: Settings) -> dict[str, Any]:
    hours = complete_hours(data, domain)
    origin = data.origin
    model = fit(hours, domain, origin, settings.strength)
    future = model.predict()
    validation = evaluate(hours, domain, origin, settings.strength)
    sectors = []
    for j, sector in enumerate(SECTORS[domain]):
        values = [
            [
                round(float(future.mean[i, j]), 2),
                int(future.lower[i, j]),
                int(future.upper[i, j]),
                round(float(future.busy[i, j]), 5),
                round(float(future.share[i, j]), 5),
            ]
            for i in range(HOURS)
        ]
        sectors.append(
            {
                "code": sector.code,
                "name": sector.name,
                "capacity": sector.capacity,
                **polygon(sector),
                "series": values,
            }
        )
    totals = [
        [round(float(m), 2), int(lo), int(hi)]
        for m, lo, hi in zip(future.total, future.total_low, future.total_high, strict=True)
    ]
    first = min(t for t, _, _, _ in data.rows)
    exposures = [int(value) for value in model.exposure]
    return {
        "sectors": sectors,
        "total": totals,
        "validation": validation,
        "completeHours": len(hours),
        "missingHours": int((origin - first).total_seconds() / 3600) - len(hours),
        "minExposure": min(exposures),
        "maxExposure": max(exposures),
    }


def build(settings: Settings | None = None, data: Dataset | None = None) -> dict[str, Any]:
    config = settings or Settings()
    demo = data is None
    if data is None:
        data = generate(config)
    start = min(r[0] for r in data.rows)
    if data.origin - start < timedelta(hours=4 * WEEK):
        raise ValueError("Supply at least four weeks including two weeks for evaluation.")
    return {
        "version": 1,
        "source": "Synthetic" if demo else "Local aggregates",
        "seed": config.seed if demo else None,
        "strength": config.strength,
        "start": iso(start),
        "origin": iso(data.origin),
        "hours": HOURS,
        "rows": len(data.rows),
        "duplicates": data.duplicate_rows,
        "validationStart": iso(data.origin - timedelta(hours=2 * WEEK)),
        "fields": ["mean", "p05", "p95", "pBusy", "share"],
        "domains": {d: for_domain(data, d, config) for d in DOMAINS},
    }


def serialize(snapshot: dict[str, Any]) -> str:
    return PREFIX + json.dumps(snapshot, allow_nan=False, separators=(",", ":")) + ";\n"


def packaged() -> dict[str, Any]:
    raw = (WEB / "snapshot.js").read_text(encoding="utf-8")
    out: dict[str, Any] = json.loads(raw.removeprefix(PREFIX).strip().removesuffix(";"))
    return out
