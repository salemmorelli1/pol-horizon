from datetime import timedelta

import pytest

from pol_horizon.config import START, Settings
from pol_horizon.ingestion.counts import Dataset, generate, load_csv, write_csv
from pol_horizon.snapshot import build

HEADER = "timestamp_utc,domain,sector,count\n"
ROW = "2026-08-03T00:00:00Z,maritime,M01,8\n"


def test_round_trip_and_duplicate_utc_forms(tmp_path):
    path = tmp_path / "counts.csv"
    path.write_text(HEADER + ROW + ROW.replace("Z", "+00:00"), encoding="utf-8")
    result = load_csv(path)
    assert result.duplicate_rows == 1
    assert result.rows == [(START, "maritime", "M01", 8)]
    assert result.origin == START + timedelta(hours=1)
    with path.open("w", newline="", encoding="utf-8") as f:
        write_csv(result, f)
    assert path.read_text() == HEADER + ROW
    assert load_csv(path).duplicate_rows == 0


@pytest.mark.parametrize(
    "bad",
    [
        ROW.replace(",8", ",-1"),
        ROW.replace(",8", ",3.4"),
        ROW.replace("Z", ""),
        ROW.replace("Z", "+02:00"),
        ROW.replace("T00:00", "T00:30"),
        ROW.replace("M01", "A01"),
        ROW.replace("maritime", "truck"),
        ROW.replace(",8", ",1000000"),
        ROW.strip() + ",extra",
        ROW + ROW.replace(",8", ",9"),
        "",
    ],
)
def test_invalid_or_conflicting_row(tmp_path, bad):
    path = tmp_path / "bad.csv"
    path.write_text(HEADER + bad, encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(path)


def test_reject_nonaggregate_schema(tmp_path):
    path = tmp_path / "personal.csv"
    path.write_text("timestamp_utc,domain,sector,count,identifier\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        load_csv(path)


def test_short_history():
    with pytest.raises(ValueError, match="four weeks"):
        build(data=Dataset([(START, "maritime", "M01", 1)]))


def test_local_replay_uses_complete_hours(tmp_path):
    sample = generate(Settings(weeks=6, seed=99))
    sample.rows.pop(0)
    sample.rows.append(sample.rows[-1])
    path = tmp_path / "example.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        write_csv(sample, f)
    snapshot = build(data=load_csv(path))
    assert snapshot["source"] == "Local aggregates"
    assert snapshot["seed"] is None
    assert snapshot["duplicates"] == 1
    assert snapshot["domains"]["maritime"]["missingHours"] == 1
    assert snapshot["domains"]["aviation"]["missingHours"] == 0
