"""Read-only local forecast service. The browser also works without a server."""

import csv
from datetime import datetime, timedelta
from io import StringIO
from typing import Annotated, Any

from fastapi import FastAPI, Query, Response
from fastapi.staticfiles import StaticFiles

from ..config import HOURS, Domain
from ..snapshot import WEB, iso, packaged, serialize

Hour = Annotated[int, Query(ge=1, le=HOURS, description="Hour 1 starts at the forecast origin.")]


def read_hour(snapshot: dict[str, Any], domain: Domain, hour: int) -> dict[str, Any]:
    """Transform the dashboard's compact arrays into named records."""
    group = snapshot["domains"][domain]
    start = datetime.fromisoformat(snapshot["origin"])
    sectors = []
    for sector in group["sectors"]:
        mean, low, high, probability, share = sector["series"][hour - 1]
        sectors.append(
            {
                "sector": sector["code"],
                "sector_name": sector["name"],
                "mean": mean,
                "p05": low,
                "p95": high,
                "capacity": sector["capacity"],
                "p_at_capacity_or_above": probability,
                "mean_share": share,
            }
        )
    total, lower, upper = group["total"][hour - 1]
    return {
        "source": snapshot["source"],
        "timestamp_utc": iso(start + timedelta(hours=hour - 1)),
        "horizon_hours": hour,
        "domain": domain,
        "sectors": sectors,
        "total": {"mean": total, "p05": lower, "p95": upper},
    }


def create_app(snapshot: dict[str, Any] | None = None) -> FastAPI:
    data = packaged() if snapshot is None else snapshot
    app = FastAPI(
        title="POL Horizon",
        version="1.0.0",
        description="Aggregate hourly traffic forecasts for a fictional coastal region.",
    )

    @app.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/forecast")
    def forecast(domain: Domain = "maritime", hour: Hour = 1) -> dict[str, Any]:
        """Read a sector breakdown and the predictive interval for the region."""
        return read_hour(data, domain, hour)

    @app.get("/api/validation")
    def validation() -> dict[str, Any]:
        """Compare errors, empirical coverage and probability calibration on held-out hours."""
        return {
            "source": data["source"],
            "start": data["validationStart"],
            "end_exclusive": data["origin"],
            "domains": {key: group["validation"] for key, group in data["domains"].items()},
        }

    @app.get(
        "/api/forecast.csv", response_class=Response, responses={200: {"content": {"text/csv": {}}}}
    )
    def download(domain: Domain = "maritime") -> Response:
        """Download all 72 hours for one domain as a CSV."""
        buf = StringIO(newline="")
        writer = csv.writer(buf)
        writer.writerow(
            (
                "timestamp_utc",
                "horizon_hours",
                "domain",
                "sector",
                "sector_name",
                "mean",
                "p05",
                "p95",
                "capacity",
                "p_at_capacity_or_above",
                "mean_share",
            )
        )
        for h in range(1, HOURS + 1):
            item = read_hour(data, domain, h)
            stamp = item["timestamp_utc"].replace("Z", ".000Z")
            for sector in item["sectors"]:
                writer.writerow([stamp, h, domain, *sector.values()])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="pol-horizon-{domain}-72h.csv"'},
        )

    @app.get("/snapshot.js", include_in_schema=False)
    def browser_data() -> Response:
        return Response(
            serialize(data), media_type="text/javascript", headers={"Cache-Control": "no-store"}
        )

    app.mount("/", StaticFiles(directory=WEB, html=True), name="dashboard")
    return app
