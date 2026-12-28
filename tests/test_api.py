import csv
from io import StringIO

import httpx
import pytest

from pol_horizon.api.main import create_app
from pol_horizon.snapshot import WEB, packaged

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


def client(snapshot=None):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(snapshot)), base_url="http://test"
    )


async def test_packaged_site_and_docs():
    async with client() as c:
        assert (await c.get("/healthz")).json() == {"status": "ok"}
        assert (await c.get("/")).content == (WEB / "index.html").read_bytes()
        for file in WEB.iterdir():
            assert (await c.get("/" + file.name)).text == file.read_text(encoding="utf-8")
        assert "/api/forecast" in (await c.get("/openapi.json")).json()["paths"]


async def test_local_snapshot_is_consistent_across_routes():
    snapshot = packaged()
    snapshot["source"] = "Local aggregates"
    async with client(snapshot) as c:
        assert (await c.get("/api/forecast")).json()["source"] == snapshot["source"]
        assert (await c.get("/api/validation")).json()["source"] == snapshot["source"]
        js = await c.get("/snapshot.js")
        assert "Local aggregates" in js.text
        assert js.headers["cache-control"] == "no-store"


async def test_time_and_values_match_export():
    async with client() as c:
        chosen = (await c.get("/api/forecast?domain=maritime&hour=9")).json()
        assert chosen["sectors"][0]["mean"] == 46.53
        assert chosen["timestamp_utc"] == "2026-12-21T08:00:00Z"
        assert (await c.get("/api/forecast")).json()["horizon_hours"] == 1
        final = (await c.get("/api/forecast?domain=aviation&hour=72")).json()
        assert final["timestamp_utc"] == "2026-12-23T23:00:00Z"
        assert len(final["sectors"]) == 7
        response = await c.get("/api/forecast.csv?domain=aviation")
        assert response.headers["content-type"].startswith("text/csv")
        rows = list(csv.DictReader(StringIO(response.text)))
        assert len(rows) == 504
        for row, sector in zip(rows[-7:], final["sectors"], strict=True):
            assert row["sector"] == sector["sector"]
            assert float(row["mean"]) == sector["mean"]
            assert float(row["p_at_capacity_or_above"]) == sector["p_at_capacity_or_above"]
        stats = (await c.get("/api/validation")).json()
        assert stats["domains"]["aviation"]["n"] == 2352


@pytest.mark.parametrize("query", ["domain=other", "hour=0", "hour=73", "hour=3.5"])
async def test_validation(query):
    async with client() as c:
        assert (await c.get("/api/forecast?" + query)).status_code == 422
