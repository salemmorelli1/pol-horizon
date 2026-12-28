"""Read counts, never individual movement records. Missing values are not zeros."""

from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TextIO

import duckdb
import numpy as np

from ..config import DOMAINS, SECTORS, START, WEEK, Domain, Settings

Record = tuple[datetime, Domain, str, int]
FIELDS = ("timestamp_utc", "domain", "sector", "count")


@dataclass(frozen=True)
class Dataset:
    rows: list[Record]
    duplicate_rows: int = 0

    @property
    def origin(self) -> datetime:
        return max(r[0] for r in self.rows) + timedelta(hours=1)


def generate(settings: Settings) -> Dataset:
    """Seeded independent synthetic sector counts with daily and weekly seasonality."""
    rng = np.random.default_rng(settings.seed)
    rows: list[Record] = []
    for idx in range(WEEK * settings.weeks):
        stamp = START + timedelta(hours=idx)
        for domain in DOMAINS:
            day = stamp.weekday()
            week_effect = (1.04, 1.08, 1.03, 1.09, 1.16, 0.76, 0.66)[day]
            if domain == "aviation":
                week_effect = (1.15, 0.94, 0.97, 1.04, 1.14, 0.76, 1.11)[day]
            for j, sector in enumerate(SECTORS[domain]):
                angle = (stamp.hour - sector.peak) * math.tau / 24
                wave = 1 + 0.32 * math.cos(angle) + 0.20 * math.cos(2 * angle)
                if domain == "aviation" and stamp.hour < 5:
                    wave *= 0.57
                weekly = 1 + 0.11 * math.cos(day * math.tau / 7 + j)
                n = int(rng.poisson(sector.base * week_effect * wave * weekly))
                rows.append((stamp, domain, sector.code, n))
    return Dataset(rows)


def write_csv(dataset: Dataset, stream: TextIO) -> None:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FIELDS)
    for t, d, s, n in dataset.rows:
        writer.writerow([t.strftime("%Y-%m-%dT%H:00:00Z"), d, s, n])


def load_csv(path: Path) -> Dataset:
    """Constrain the schema, normalize UTC, reject ambiguous keys, then deduplicate in DuckDB."""
    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("Use a count file under 32 MiB.")
    rows: list[Record] = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if tuple(next(reader, [])) != FIELDS:
            raise ValueError(f"Expected columns {','.join(FIELDS)}")
        for i, fields in enumerate(reader, 2):
            if i > 150001:
                raise ValueError("Count file exceeds 150,000 observations.")
            if len(fields) != 4:
                raise ValueError(f"Invalid row at line {i}")
            raw, mode, sector, count = fields
            if mode not in DOMAINS:
                raise ValueError(f"Unknown domain at line {i}")
            domain: Domain = "maritime" if mode == "maritime" else "aviation"
            if sector not in {s.code for s in SECTORS[domain]}:
                raise ValueError(f"Unknown sector at line {i}")
            if not re.fullmatch(r"[0-9]{1,6}", count):
                raise ValueError(f"Expected a nonnegative count below one million at line {i}")
            stamp = datetime.fromisoformat(raw)
            if (
                stamp.tzinfo is None
                or stamp.utcoffset() != timedelta(0)
                or stamp.minute
                or stamp.second
                or stamp.microsecond
            ):
                raise ValueError(f"Expected a UTC hour at line {i}")
            rows.append((stamp.astimezone(UTC), domain, sector, int(count)))
    if not rows:
        raise ValueError("Empty count file.")
    with duckdb.connect(":memory:", config={"threads": 1}) as con:
        # All input stamps are already verified as UTC. Store the UTC wall time and
        # restore its explicit UTC marker on return, avoiding a platform timezone lookup.
        columns = list(map(list, zip(*rows, strict=True)))
        columns[0] = [r[0].replace(tzinfo=None) for r in rows]
        con.execute(
            """CREATE TABLE series AS SELECT unnest(?::TIMESTAMP[]) AS stamp,
            unnest(?::VARCHAR[]) AS domain,unnest(?::VARCHAR[]) AS sector,
            unnest(?::INTEGER[]) AS n""",
            columns,
        )
        if con.execute("""SELECT 1 FROM series GROUP BY stamp,domain,sector
                       HAVING min(n)<>max(n) LIMIT 1""").fetchone():
            raise ValueError("Conflicting counts for the same sector and hour.")
        unique = con.execute(
            "SELECT DISTINCT * FROM series ORDER BY stamp,domain,sector"
        ).fetchall()
    return Dataset(
        [(t.replace(tzinfo=UTC), d, s, n) for t, d, s, n in unique], len(rows) - len(unique)
    )
